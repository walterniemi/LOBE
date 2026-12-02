"""ISA exact integer reference. Fixed embeddings and signed readout weights.

Feature IDs may repeat (distinct active occurrences). All integer arithmetic
uses Python's arbitrary precision. This is NOT a native engine evaluator.
"""
from collections import Counter
from itertools import combinations
from dataclasses import dataclass, field


def exact_half(value):
    if type(value) is not int:
        raise TypeError("exact integer numerator required")
    if value % 2:
        raise ArithmeticError("non-even relational numerator")
    return value // 2


@dataclass(frozen=True)
class Delta:
    removed: tuple[int, ...] = ()
    added: tuple[int, ...] = ()

    def __post_init__(self):
        for name in ("removed","added"):
            ids=tuple(getattr(self,name))
            if any(type(i) is not int or i<0 for i in ids):
                raise ValueError("nonnegative integer feature IDs required")
            object.__setattr__(self,name,ids)

    def inverse(self):
        return Delta(self.added, self.removed)

    @classmethod
    def between(cls, before, after):
        before,after=tuple(before),tuple(after)
        if any(type(i) is not int or i<0 for i in before+after):
            raise ValueError("nonnegative integer feature IDs required")
        a, b = Counter(before), Counter(after)
        return cls(tuple(sorted((a-b).elements())),
                   tuple(sorted((b-a).elements())))


@dataclass(frozen=True)
class ISA:
    embeddings: tuple
    weights: tuple
    max_active: int = 32
    corrections: tuple = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        phi = tuple(tuple(row) for row in self.embeddings)
        w = tuple(self.weights)
        if not phi or not w or any(len(row) != len(w) for row in phi):
            raise ValueError("nonempty rectangular embeddings required")
        if type(self.max_active) is not int or self.max_active < 0:
            raise ValueError("invalid feature bound")
        if any(type(v) is not int for row in phi for v in row) or any(type(v) is not int for v in w):
            raise TypeError("integer parameters required")
        object.__setattr__(self, "embeddings", phi)
        object.__setattr__(self, "weights", w)
        object.__setattr__(self, "corrections",
                           tuple(sum(a*x*x for a,x in zip(w,row)) for row in phi))

    @property
    def rank(self):
        return len(self.weights)

    def checked(self, ids):
        ids = tuple(ids)
        if len(ids) > self.max_active:
            raise ValueError("active count exceeded")
        if any(type(i) is not int or not 0 <= i < len(self.embeddings) for i in ids):
            raise ValueError("invalid feature ID")
        return ids

    def pairwise(self, ids):
        ids = self.checked(ids)
        return sum(sum(w*a*b for w,a,b in
                       zip(self.weights,self.embeddings[i],self.embeddings[j]))
                   for i,j in combinations(ids,2))

    def dual(self, ids):
        ids = self.checked(ids)
        z = [sum(self.embeddings[i][k] for i in ids) for k in range(self.rank)]
        h = [sum(self.embeddings[i][k]**2 for i in ids) for k in range(self.rank)]
        return exact_half(sum(w*(a*a-b) for w,a,b in zip(self.weights,z,h)))

    def state(self, ids=()):
        return Accumulator(self, ids)

    def bounds(self):
        r,s = self.rank,self.max_active
        q = max(abs(x) for row in self.embeddings for x in row)
        W = max(map(abs,self.weights))
        return {"projection":s*q, "feature_square":q*q,
                "projection_square":(s*q)**2,
                "vector_correction":s*q*q,
                "feature_correction":r*W*q*q,
                "scalar_correction":s*r*W*q*q,
                "quadratic_sum":r*W*(s*q)**2,
                "numerator":r*W*q*q*(s*s+s),
                "final_score":r*W*q*q*s*max(0,s-1)//2}

    def signed_widths(self):
        # Symmetric magnitude bound, including positive endpoint.
        return {name:max(2,b.bit_length()+1) for name,b in self.bounds().items()}


class Accumulator:
    def __init__(self, model, ids=()):
        self.model = model
        self.active = Counter()
        self.z = [0]*model.rank
        self.D = 0
        self.apply(Delta((),tuple(ids)))

    def apply(self, delta):
        if not isinstance(delta,Delta):
            raise TypeError("Delta required")
        m = self.model
        removed,added = m.checked(delta.removed),m.checked(delta.added)
        if Counter(removed)-self.active:
            raise ValueError("removal of inactive occurrence")
        if sum(self.active.values())-len(removed)+len(added)>m.max_active:
            raise ValueError("active count exceeded")
        for sign,ids in ((-1,removed),(1,added)):
            for i in ids:
                self.active[i] += sign
                if not self.active[i]:
                    del self.active[i]
                for k,v in enumerate(m.embeddings[i]):
                    self.z[k] += sign*v
                self.D += sign*m.corrections[i]
        return Delta(added,removed)

    def score(self):
        return exact_half(sum(w*z*z for w,z in zip(self.model.weights,self.z))-self.D)

    def snapshot(self):
        return tuple(sorted(self.active.items())),tuple(self.z),self.D

    def verify(self):
        ids = tuple(self.active.elements())
        rebuilt = self.model.state(ids)
        return (self.snapshot()==rebuilt.snapshot()
                and self.score()==self.model.pairwise(ids)==self.model.dual(ids))


def quantize_parameters(embeddings, weights, feature_scale, weight_scale):
    """Banker's rounding; exported score units are 1/(feature_scale^2*weight_scale).
    No clipping: caller must select bounds and compare float/integer outputs.
    """
    from math import isfinite
    if any(not isfinite(s) or s<=0 for s in (feature_scale,weight_scale)):
        raise ValueError("positive finite scales required")
    return ISA(tuple(tuple(round(float(x)*feature_scale) for x in row)
                     for row in embeddings),
               tuple(round(float(w)*weight_scale) for w in weights))
