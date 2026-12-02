"""COMP-DICT-001: integer prototype dictionaries with sparse residuals.

Represent each row phi_i = C[index_i] + residual_i. A residual budget of
the full row width is lossless relative to the supplied integer table.
Smaller budgets are lossy. No claim of NNUE compatibility or speedup.

Offline reference; NumPy only for explicit dictionary construction.
No automatic fitting, tests, benchmarks, files or engine calls on import.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from math import isqrt, sqrt, isfinite
from .isa001 import Delta, ISA, exact_half
from .fixedpoint import signed_bounds, round_div_even


def integer_rows(matrix):
    rows=tuple(tuple(row) for row in matrix)
    if not rows or not rows[0] or any(len(row)!=len(rows[0]) for row in rows):
        raise ValueError("nonempty rectangular embedding table required")
    if any(type(x) is not int for row in rows for x in row):
        raise TypeError("Python integer entries required")
    return rows


@dataclass(frozen=True)
class Dictionary:
    prototypes: tuple
    assignments: tuple
    residuals: tuple  # one sorted tuple of (coordinate, signed correction) per row

    def __post_init__(self):
        c=integer_rows(self.prototypes)
        a=tuple(self.assignments)
        e=tuple(tuple(tuple(pair) for pair in row) for row in self.residuals)
        if not a or len(a)!=len(e):
            raise ValueError("assignment/residual count mismatch")
        if any(type(j) is not int or not 0<=j<len(c) for j in a):
            raise ValueError("invalid prototype index")
        for row in e:
            last=-1
            for k,v in row:
                if type(k) is not int or not last<k<len(c[0]) or type(v) is not int or not v:
                    raise ValueError("residuals require unique sorted coordinates and nonzero integers")
                last=k
        object.__setattr__(self,"prototypes",c)
        object.__setattr__(self,"assignments",a)
        object.__setattr__(self,"residuals",e)

    @property
    def width(self):
        return len(self.prototypes[0])

    def checked_ids(self,ids):
        ids=tuple(ids)
        if any(type(i) is not int or not 0<=i<len(self.assignments) for i in ids):
            raise ValueError("invalid feature index")
        return ids

    def row(self,i):
        self.checked_ids((i,))
        result=list(self.prototypes[self.assignments[i]])
        for k,v in self.residuals[i]:
            result[k]+=v
        return tuple(result)

    def reconstruct(self):
        return tuple(self.row(i) for i in range(len(self.assignments)))

    def accumulate(self,ids):
        """Group common prototypes, then add sparse residuals, exactly."""
        ids=self.checked_ids(ids)
        out=[0]*self.width
        for j,n in Counter(self.assignments[i] for i in ids).items():
            for k,v in enumerate(self.prototypes[j]):
                out[k]+=n*v
        for i in ids:
            for k,v in self.residuals[i]:
                out[k]+=v
        return tuple(out)

    def correction_table(self,weights):
        """Full scalar ISA self-correction table; its bytes must be counted."""
        w=tuple(weights)
        if len(w)!=self.width or any(type(v) is not int for v in w):
            raise ValueError("one integer weight per coordinate required")
        return tuple(sum(a*v*v for a,v in zip(w,self.row(i)))
                     for i in range(len(self.assignments)))

    def storage(self,*,prototype_bytes=1,residual_bytes=2,dense_bytes=1,
                correction_bytes=8,heads=1,projection_bytes=4):
        """Logical packed layout: dense prototype table, row IDs, CSR residuals.
        Offsets include the terminal entry. Count correction storage on BOTH
        sides. Excludes headers, padding, allocator and cache effects.
        """
        sizes=(prototype_bytes,residual_bytes,dense_bytes,correction_bytes,projection_bytes)
        if any(type(v) is not int or v<=0 for v in sizes) or type(heads) is not int or heads<0:
            raise ValueError("invalid storage widths")
        n,k,r=len(self.assignments),len(self.prototypes),self.width
        nnz=sum(map(len,self.residuals))
        def index_bytes(maximum):
            return max(1,(maximum.bit_length()+7)//8)
        for values,b in (([x for row in self.prototypes for x in row],prototype_bytes),
                         ([v for row in self.residuals for _,v in row],residual_bytes)):
            lo,hi=signed_bounds(8*b)
            if any(not lo<=v<=hi for v in values):
                raise OverflowError("packed width insufficient")
        lo,hi=signed_bounds(8*dense_bytes)
        if any(not lo<=v<=hi for i in range(n) for v in self.row(i)):
            raise OverflowError("decoded dense comparator width insufficient")
        proto=k*r*prototype_bytes
        assignment=n*index_bytes(k-1)
        offsets=(n+1)*index_bytes(nnz)
        residual=nnz*(index_bytes(r-1)+residual_bytes)
        correction=n*heads*correction_bytes
        compressed=proto+assignment+offsets+residual+correction
        dense=n*r*dense_bytes+correction
        return dict(prototype_bytes=proto,assignment_bytes=assignment,
                    offset_bytes=offsets,residual_bytes=residual,
                    correction_table_bytes=correction,
                    dictionary_total=compressed,dense_total=dense,
                    ratio=compressed/dense,bytes_saved=dense-compressed,
                    common_scalar_state_bytes=r*projection_bytes+heads*correction_bytes)

    def transition_cost(self,delta):
        """Logical update counts, not cycles or memory traffic measurements."""
        rem,add=self.checked_ids(delta.removed),self.checked_ids(delta.added)
        net=Counter(self.assignments[i] for i in add)
        net.subtract(self.assignments[i] for i in rem)
        changed=sum(n!=0 for n in net.values())
        sparse=sum(len(self.residuals[i]) for i in rem+add)
        return dict(changed_features=len(rem)+len(add),distinct_prototypes=changed,
                    dense_coordinate_adds=(len(rem)+len(add))*self.width,
                    grouped_prototype_terms=changed*self.width,
                    sparse_residual_terms=sparse,
                    correction_adds=len(rem)+len(add))


def fit_dictionary(matrix,frequency,*,prototypes,residual_budget,iterations=20,seed=1):
    """Explicit activation-weighted integer Lloyd fit, followed by sparse residuals.

    Weighted squared row distortion is a proxy, not chess decision regret.
    Centroids rounded nearest-even using exact integer weighted sums.
    Frequency must be nonnegative integer occurrence counts. Zero-frequency
    rows get a weight of one for fitting. Empty clusters retain their centers.
    Use only development activation counts; freeze choices before holdout.
    """
    import numpy as np
    rows=integer_rows(matrix)
    n,r=len(rows),len(rows[0])
    freq=tuple(frequency)
    if len(freq)!=n or any(type(v) is not int or v<0 for v in freq) or not any(freq):
        raise ValueError("nonzero integer activation counts required")
    if (type(prototypes) is not int or not 1<=prototypes<=n or
            type(residual_budget) is not int or not 0<=residual_budget<=r or
            type(iterations) is not int or iterations<0):
        raise ValueError("invalid dictionary dimensions")
    weights=tuple(max(1,v) for v in freq)
    rng=np.random.default_rng(seed)
    centers=[rows[int(i)] for i in rng.choice(n,prototypes,replace=False)]
    def assign():
        return [min(range(prototypes),
                    key=lambda j:sum((a-b)**2 for a,b in zip(row,centers[j])))
                for row in rows]
    for _ in range(iterations):
        groups=[[] for _ in centers]
        for i,j in enumerate(assign()):
            groups[j].append(i)
        new=[]
        for j,ids in enumerate(groups):
            if not ids:
                new.append(centers[j])
                continue
            mass=sum(weights[i] for i in ids)
            new.append(tuple(round_div_even(sum(weights[i]*rows[i][k] for i in ids),mass)
                             for k in range(r)))
        if new==centers:
            break
        centers=new
    assignments=assign()
    residuals=[]
    for row,j in zip(rows,assignments):
        diff=[(k,a-b) for k,(a,b) in enumerate(zip(row,centers[j])) if a!=b]
        kept=sorted(diff,key=lambda p:(-abs(p[1]),p[0]))[:residual_budget]
        residuals.append(tuple(sorted(kept)))
    return Dictionary(tuple(centers),tuple(assignments),tuple(residuals))


class DictionaryISA:
    """Reversible dictionary-backed ISA, with exact decoded-model semantics.

    Uses grouped prototype updates and sparse residuals, and a full scalar
    correction table. Python integers prevent overflow; native intermediate
    widths must be audited separately, including prototype multiplicities
    and cancellation before adding residuals.
    """
    def __init__(self,dictionary,weights,ids=(),*,max_active=32):
        self.dictionary=dictionary
        self.weights=tuple(weights)
        self.corrections=dictionary.correction_table(self.weights)
        if type(max_active) is not int or max_active<0:
            raise ValueError("invalid active feature bound")
        self.max_active=max_active
        self.active=Counter()
        self.z=[0]*dictionary.width
        self.D=0
        self.apply(Delta((),tuple(ids)))

    def apply(self,delta):
        d=self.dictionary
        rem,add=d.checked_ids(delta.removed),d.checked_ids(delta.added)
        if Counter(rem)-self.active or sum(self.active.values())-len(rem)+len(add)>self.max_active:
            raise ValueError("invalid active multiset transition")
        net=Counter(d.assignments[i] for i in add)
        net.subtract(d.assignments[i] for i in rem)
        for j,n in net.items():
            if n:
                for k,v in enumerate(d.prototypes[j]):
                    self.z[k]+=n*v
        for sign,ids in ((-1,rem),(1,add)):
            for i in ids:
                for k,v in d.residuals[i]:
                    self.z[k]+=sign*v
                self.D+=sign*self.corrections[i]
                self.active[i]+=sign
                if not self.active[i]:
                    del self.active[i]
        return Delta(add,rem)

    def score(self):
        return exact_half(sum(w*v*v for w,v in zip(self.weights,self.z))-self.D)

    def snapshot(self):
        return tuple(sorted(self.active.items())),tuple(self.z),self.D

    def reference(self):
        """Explicit caller-controlled decoded ISA comparison."""
        ids=tuple(self.active.elements())
        model=ISA(self.dictionary.reconstruct(),self.weights,self.max_active)
        return model.pairwise(ids)


def distortion_report(dictionary,original,frequency,feature_sets=(),*,weights=None):
    """Compare row and co-activated accumulator distortion on supplied data.
    Optional exact ISA score differences use the same signed readout in both
    models. No evaluation or playing-strength claims are inferred.
    """
    rows=integer_rows(original)
    decoded=dictionary.reconstruct()
    f=tuple(frequency)
    if (len(rows)!=len(decoded) or len(rows[0])!=dictionary.width or len(f)!=len(rows)
            or any(type(v) is not int or v<0 for v in f) or not sum(f)):
        raise ValueError("incompatible audit inputs")
    errors=[tuple(a-b for a,b in zip(x,y)) for x,y in zip(rows,decoded)]
    mse=sum(n*sum(v*v for v in e) for n,e in zip(f,errors))/(sum(f)*dictionary.width)
    accum=[]
    score_errors=[]
    w=tuple(weights) if weights is not None else None
    if w is not None and (len(w)!=dictionary.width or any(type(v) is not int for v in w)):
        raise ValueError("invalid signed readout")
    def pair_score(table,ids):
        return sum(sum(a*u*v for a,u,v in zip(w,table[i],table[j]))
                   for i,j in combinations(ids,2))
    for ids in feature_sets:
        ids=dictionary.checked_ids(ids)
        residual=[sum(errors[i][k] for i in ids) for k in range(dictionary.width)]
        accum.append(sum(v*v for v in residual))
        if w is not None:
            score_errors.append(abs(pair_score(rows,ids)-pair_score(decoded,ids)))
    return dict(rows=len(rows),weighted_row_rmse=sqrt(mse),
                max_row_coordinate_error=max(abs(v) for e in errors for v in e),
                lossless=rows==decoded,positions=len(accum),
                mean_accumulator_l2=sqrt(0) if accum and not any(accum) else
                    sum(sqrt(v) for v in accum)/len(accum) if accum else None,
                max_accumulator_l2=sqrt(max(accum)) if accum else None,
                mean_abs_isa_score_error=sum(score_errors)/len(score_errors) if score_errors else None,
                max_abs_isa_score_error=max(score_errors,default=None))
