"""ISA-GEO-001: target-conditioned signed relational accumulation.

Each pseudo-attack contributes a piece-square embedding to its target square.
Same-color pairs model coordination; opposite-color pairs model contested
squares. These are geometric proxies, not legal moves or tactical proofs.

Exact integer reference, not native NNUE. Board extraction deliberately
recomputes attack edges to catch discovered attacks and special moves.
Only changed edge contributions and dirty target scores are updated.
No engine, training or tests run on import.
"""
from dataclasses import dataclass
from itertools import combinations
import chess
from .geo001 import piece_id, state_key
from .isa001 import exact_half


@dataclass(frozen=True, order=True)
class Edge:
    source: int
    target: int
    feature: int

    def __post_init__(self):
        if any(type(v) is not int for v in (self.source,self.target,self.feature)):
            raise TypeError("integer edge fields required")
        if not (0<=self.source<64 and 0<=self.target<64
                and 0<=self.feature<768 and self.feature%64==self.source
                and self.source!=self.target):
            raise ValueError("invalid attack edge")

    @property
    def color(self):
        # geo001.piece_id: black=0, white=1.
        return self.feature//384


def attack_edges(board):
    """Include defended friendly squares, pinned pseudo-attacks and empty targets."""
    if not board.is_valid():
        raise ValueError("invalid board")
    return frozenset(Edge(s,t,piece_id(p,s))
                     for s,p in board.piece_map().items()
                     for t in board.attacks(s))


@dataclass(frozen=True)
class EdgeDelta:
    removed: frozenset
    added: frozenset

    def __post_init__(self):
        object.__setattr__(self,"removed",frozenset(self.removed))
        object.__setattr__(self,"added",frozenset(self.added))
        if self.removed & self.added:
            raise ValueError("edge delta contains unchanged edges")

    @classmethod
    def between(cls,before,after):
        a,b=frozenset(before),frozenset(after)
        return cls(a-b,b-a)

    def inverse(self):
        return EdgeDelta(self.added,self.removed)

    @property
    def dirty_targets(self):
        return frozenset(e.target for e in self.removed|self.added)


@dataclass(frozen=True)
class GeometryISA:
    embeddings: tuple
    black_weights: tuple
    white_weights: tuple
    contest_weights: tuple
    max_attackers: int = 32

    def __post_init__(self):
        phi=tuple(tuple(row) for row in self.embeddings)
        ws=tuple(tuple(getattr(self,n)) for n in
                 ("black_weights","white_weights","contest_weights"))
        if len(phi)!=768 or not ws[0] or any(len(row)!=len(ws[0]) for row in (*phi,*ws)):
            raise ValueError("768 embedding rows and three equal-rank readouts required")
        if any(type(v) is not int for row in (*phi,*ws) for v in row):
            raise TypeError("integer parameters required")
        if type(self.max_attackers) is not int or not 1<=self.max_attackers<=64:
            raise ValueError("invalid target occupancy bound")
        object.__setattr__(self,"embeddings",phi)
        for n,w in zip(("black_weights","white_weights","contest_weights"),ws):
            object.__setattr__(self,n,w)
        object.__setattr__(self,"corrections",tuple(
            sum(w*v*v for w,v in zip(ws[i//384],row)) for i,row in enumerate(phi)))

    @property
    def rank(self):
        return len(self.black_weights)

    def checked_edges(self, edges):
        edges=frozenset(edges)
        if any(not isinstance(e,Edge) for e in edges):
            raise TypeError("Edge instances required")
        if len({(e.source,e.target) for e in edges})!=len(edges):
            raise ValueError("multiple identities for one directed edge")
        identities={}
        counts=[0]*64
        for e in edges:
            if identities.setdefault(e.source,e.feature)!=e.feature:
                raise ValueError("inconsistent source piece identity")
            counts[e.target]+=1
        if max(counts)>self.max_attackers:
            raise ValueError("target attacker bound exceeded")
        return edges

    def state(self,edges=()):
        return GeometryState(self,edges)

    def pairwise(self,edges):
        """Explicit reference: enumerate unordered pairs with the same target."""
        bins=[[] for _ in range(64)]
        for e in self.checked_edges(edges):
            bins[e.target].append(e)
        total=0
        for group in bins:
            for a,b in combinations(group,2):
                w=(self.contest_weights if a.color!=b.color else
                   self.white_weights if a.color else self.black_weights)
                total+=sum(c*u*v for c,u,v in
                           zip(w,self.embeddings[a.feature],self.embeddings[b.feature]))
        return total

    def bounds(self):
        """Conservative absolute bounds, not a native-width selection."""
        q=max(abs(v) for row in self.embeddings for v in row)
        W=max(abs(v) for w in (self.black_weights,self.white_weights,self.contest_weights) for v in w)
        s,r=self.max_attackers,self.rank
        return dict(projection=s*q,scalar_correction=s*r*W*q*q,
                    within_color_numerator=r*W*q*q*(s*s+s),
                    cross_dot=r*W*q*q*s*s,
                    target_score=r*W*q*q*s*(s-1)//2,
                    board_score=64*r*W*q*q*s*(s-1)//2)


class GeometryState:
    def __init__(self,model,edges):
        self.model=model
        self.edges=frozenset()
        self.z=[[[0]*model.rank for _ in range(2)] for _ in range(64)]
        self.D=[[0,0] for _ in range(64)]
        self.local=[0]*64
        self.total=0
        self.apply(EdgeDelta(frozenset(),frozenset(edges)))

    def target_score(self,t):
        m=self.model
        a,b=self.z[t]
        black=exact_half(sum(w*v*v for w,v in zip(m.black_weights,a))-self.D[t][0])
        white=exact_half(sum(w*v*v for w,v in zip(m.white_weights,b))-self.D[t][1])
        cross=sum(w*u*v for w,u,v in zip(m.contest_weights,a,b))
        return black+white+cross

    def apply(self,delta):
        if not delta.removed<=self.edges or delta.added & self.edges:
            raise ValueError("invalid removal or duplicate addition")
        target=self.model.checked_edges((self.edges-delta.removed)|delta.added)
        # Validate complete resulting graph before changing any state.
        for sign,edges in ((-1,delta.removed),(1,delta.added)):
            for e in edges:
                row=self.model.embeddings[e.feature]
                z=self.z[e.target][e.color]
                for k,v in enumerate(row):
                    z[k]+=sign*v
                self.D[e.target][e.color]+=sign*self.model.corrections[e.feature]
        for t in delta.dirty_targets:
            value=self.target_score(t)
            self.total+=value-self.local[t]
            self.local[t]=value
        self.edges=target
        return delta.inverse()

    def snapshot(self):
        return (self.edges,tuple(tuple(tuple(v) for v in t) for t in self.z),
                tuple(map(tuple,self.D)),tuple(self.local),self.total)

    def verify(self):
        return (self.snapshot()==self.model.state(self.edges).snapshot()
                and self.total==self.model.pairwise(self.edges))


class BoardGeometryISA:
    """Caller-driven legal make/unmake and complete attack-graph oracle."""
    def __init__(self,board,model):
        self.board=board.copy(stack=True)
        self.state=model.state(attack_edges(self.board))
        self._history=[]
        self._key=state_key(self.board)

    def _check(self):
        if state_key(self.board)!=self._key:
            raise RuntimeError("external board mutation")

    def push(self,move):
        self._check()
        if not self.board.is_legal(move):
            raise ValueError("illegal move")
        child=self.board.copy(stack=True)
        child.push(move)
        delta=EdgeDelta.between(self.state.edges,attack_edges(child))
        inverse=self.state.apply(delta)
        self._history.append((self.board,inverse,self._key))
        self.board=child
        self._key=state_key(child)
        return dict(score=self.state.total,removed=len(delta.removed),
                    added=len(delta.added),dirty_targets=len(delta.dirty_targets))

    def pop(self):
        self._check()
        if not self._history:
            raise IndexError("no locally pushed move")
        board,inverse,key=self._history[-1]
        if state_key(board)!=key:
            raise RuntimeError("external mutation of rollback board")
        self.state.apply(inverse)
        self._history.pop()
        self.board,self._key=board,key
        return self.state.total

    def verify(self):
        self._check()
        return self.state.edges==attack_edges(self.board) and self.state.verify()

    def candidate_gain(self,move):
        before=self.state.total
        result=self.push(move)
        try:
            return result["score"]-before
        finally:
            self.pop()


def transition_cost(delta,rank):
    """Logical counts, excluding graph extraction, validation and cache effects."""
    if type(rank) is not int or rank<=0:
        raise ValueError("positive rank required")
    k=len(delta.removed)+len(delta.added)
    d=len(delta.dirty_targets)
    return dict(changed_edges=k,dirty_targets=d,projection_adds=k*rank,
                correction_adds=k,readout_channel_terms=3*d*rank,
                note="not measured runtime; full attack extraction remains expensive")
