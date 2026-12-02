"""ISA shared projection with multiple fixed signed readouts.

Three algebraically equivalent implementations can now be compared:
single-head ISA, per-coordinate correction, and shared scalar corrections.
Pure Python exact integers; no native NNUE changes.
"""
from collections import Counter
from dataclasses import dataclass
from .isa001 import ISA, Delta, exact_half


@dataclass(frozen=True)
class SharedISA:
    embeddings: tuple
    heads: tuple  # tuple of (name, signed integer weights)
    max_active: int = 32

    def __post_init__(self):
        heads=tuple((name,tuple(w)) for name,w in self.heads)
        if not heads or any(not isinstance(n,str) or not n for n,_ in heads):
            raise ValueError("named heads required")
        if len({n for n,_ in heads})!=len(heads):
            raise ValueError("duplicate head name")
        models=tuple(ISA(self.embeddings,w,self.max_active) for _,w in heads)
        object.__setattr__(self,"embeddings",models[0].embeddings)
        object.__setattr__(self,"heads",heads)
        object.__setattr__(self,"_models",models)
        object.__setattr__(self,"corrections",tuple(
            tuple(m.corrections[i] for m in models)
            for i in range(len(models[0].embeddings))))

    @property
    def rank(self):
        return self._models[0].rank

    def checked(self,ids):
        return self._models[0].checked(ids)

    def state(self,ids=(),*,correction="scalar"):
        return SharedState(self,ids,correction)

    def reference(self,ids):
        ids=self.checked(ids)
        return {n:m.pairwise(ids) for (n,_),m in zip(self.heads,self._models)}

    def bounds(self):
        return {n:m.bounds() for (n,_),m in zip(self.heads,self._models)}

    def logical_bytes(self,*,embedding_bytes,weight_bytes,projection_bytes,
                      correction_bytes):
        """Scalar mode needs H correction coordinates, vector mode R.
        Includes logical correction tables; excludes object/padding overhead.
        Caller must independently prove chosen widths.
        """
        if any(type(v) is not int or v<=0 for v in (
                embedding_bytes,weight_bytes,projection_bytes,correction_bytes)):
            raise ValueError("positive integer byte sizes required")
        n,r,h=len(self.embeddings),self.rank,len(self.heads)
        common=n*r*embedding_bytes+h*r*weight_bytes
        return {
            "shared_parameters":common,
            "scalar_table":n*h*correction_bytes,
            "vector_square_table_if_precomputed":n*r*correction_bytes,
            "scalar_state":r*projection_bytes+h*correction_bytes,
            "vector_state":r*(projection_bytes+correction_bytes),
            "independent_scalar_state":h*(r*projection_bytes+correction_bytes),
            "note":"logical bytes; correction table may use a different width from state"}


class SharedState:
    def __init__(self,model,ids,correction):
        if correction not in ("scalar","vector"):
            raise ValueError("unknown correction mode")
        self.model=model
        self.mode=correction
        self.active=Counter()
        self.z=[0]*model.rank
        self.c=[0]*(len(model.heads) if correction=="scalar" else model.rank)
        self.apply(Delta((),tuple(ids)))

    def apply(self,delta):
        m=self.model
        rem,add=m.checked(delta.removed),m.checked(delta.added)
        if Counter(rem)-self.active:
            raise ValueError("inactive removal")
        if sum(self.active.values())-len(rem)+len(add)>m.max_active:
            raise ValueError("too many active features")
        for sign,ids in ((-1,rem),(1,add)):
            for i in ids:
                self.active[i]+=sign
                if not self.active[i]:
                    del self.active[i]
                row=m.embeddings[i]
                for k,v in enumerate(row):
                    self.z[k]+=sign*v
                correction=m.corrections[i] if self.mode=="scalar" else (v*v for v in row)
                for k,v in enumerate(correction):
                    self.c[k]+=sign*v
        return Delta(add,rem)

    def score(self,name):
        for j,(n,w) in enumerate(self.model.heads):
            if n==name:
                if self.mode=="scalar":
                    return exact_half(sum(a*z*z for a,z in zip(w,self.z))-self.c[j])
                return exact_half(sum(a*(z*z-c) for a,z,c in zip(w,self.z,self.c)))
        raise KeyError(name)

    def scores(self,names=None):
        names=[n for n,_ in self.model.heads] if names is None else names
        return {n:self.score(n) for n in names}

    def snapshot(self):
        return tuple(sorted(self.active.items())),tuple(self.z),tuple(self.c)

    def verify(self):
        ids=tuple(self.active.elements())
        return (self.snapshot()==self.model.state(ids,correction=self.mode).snapshot()
                and self.scores()==self.model.reference(ids))


def move_delta_score(state,delta,name):
    """Transactional score of a candidate feature update; restores state.
    This oracle mutates temporarily and must NOT be shared across threads.
    """
    before=state.score(name)
    inverse=state.apply(delta)
    try:
        return state.score(name)-before
    finally:
        state.apply(inverse)
