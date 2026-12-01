"""ISA-GEO-001: target-conditioned signed relational accumulation.

Each pseudo-attack contributes a piece-square embedding to its target square.
Same-color pairs model coordination; opposite-color pairs model contested
squares. These are geometric proxies, not legal moves or tactical proofs.

Exact integer reference, not native NNUE. Board extraction deliberately
recomputes attack edges to catch discovered attacks and special moves.
Only changed edge contributions and dirty target scores are updated.
No engine, training or tests run on import.
"""
from dataclasses import dataclass, field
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
        if any(not isinstance(e,Edge) for e in self.removed|self.added):
            raise TypeError("Edge instances required in delta")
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
    corrections: tuple = field(init=False, repr=False, compare=False)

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
        """Validate the abstract edge domain, not chess-board correspondence.

        Arbitrary structural edge sets are supported for arithmetic tests.
        Only attack_edges(board) establishes the actual pseudo-attack graph
        of a board; BoardGeometryISA.verify compares against that graph.
        """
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

    def state(self,edges=(),*,debug=False):
        return GeometryState(self,edges,debug=debug)

    def pairwise_targets(self,edges):
        """Independent explicit enumeration, with one score per target."""
        bins=[[] for _ in range(64)]
        for e in self.checked_edges(edges):
            bins[e.target].append(e)
        scores=[]
        for group in bins:
            value=0
            for a,b in combinations(group,2):
                w=(self.contest_weights if a.color!=b.color else
                   self.white_weights if a.color else self.black_weights)
                value+=sum(c*u*v for c,u,v in
                           zip(w,self.embeddings[a.feature],self.embeddings[b.feature]))
            scores.append(value)
        return tuple(scores)

    def pairwise(self,edges):
        return sum(self.pairwise_targets(edges))

    def bounds(self):
        """Conservative absolute bounds for the declared graph domain.

        s=max_attackers is a combined-color cap per target; r=rank,
        q=max absolute embedding, W=max absolute readout weight.
        projection is per coordinate/color/target; scalar_correction is
        per color/target. within_color_numerator is BEFORE division by two.
        cross_dot bounds the cross-color sum, including prefix sums.
        cross_dot_tight uses the shared attacker cap: n_black*n_white
        is at most floor(s*s/4), rather than s*s.
        target_score is the final sum of all three interaction classes.
        board_score bounds the sum across 64 targets. The local score
        difference may be twice target_score. board_delta_sum bounds
        the sum (including prefixes) of up to 64 such differences.
        This matters because apply sums differences before adding the old
        board total; board_score alone does not bound that intermediate.
        Intermediate products and all signed operations need widening.
        These bounds apply to synthetic valid edge sets as well as boards;
        they do not assert that the cap is attainable in legal chess.
        They are sufficient magnitude bounds, not native width selections.
        """
        q=max(abs(v) for row in self.embeddings for v in row)
        W=max(abs(v) for w in (self.black_weights,self.white_weights,self.contest_weights) for v in w)
        s,r=self.max_attackers,self.rank
        pair=r*W*q*q
        local=pair*s*(s-1)//2
        return dict(projection=s*q,scalar_correction=s*pair,
                    within_color_numerator=pair*(s*s+s),
                    cross_dot=pair*s*s,
                    target_score=local,board_score=64*local,
                    feature_square=q*q,feature_correction=pair,
                    projection_square=(s*q)**2,
                    weighted_square_prefix=pair*s*s,
                    target_score_difference=2*local,
                    cross_dot_tight=pair*(s*s//4),
                    board_delta_sum=128*local)

    def reference_snapshot(self,edges):
        """Independent recomputation; does not call GeometryState.apply.

        Compute scalar corrections directly from embeddings and weights,
        not from the precomputed correction table. Compute local scores
        by explicit pair enumeration, not the factorized readout or
        exact_half. The reference shares model parameters, edge identities
        and weight-class conventions: it is an independent arithmetic path,
        not an independent specification of chess geometry.
        """
        edges=self.checked_edges(edges)
        z=[[[0]*self.rank for _ in range(2)] for _ in range(64)]
        D=[[0,0] for _ in range(64)]
        for e in edges:
            row=self.embeddings[e.feature]
            weights=self.white_weights if e.color else self.black_weights
            for k,v in enumerate(row):
                z[e.target][e.color][k]+=v
            D[e.target][e.color]+=sum(w*v*v for w,v in zip(weights,row))
        local=self.pairwise_targets(edges)
        return (edges,tuple(tuple(tuple(v) for v in t) for t in z),
                tuple(map(tuple,D)),local,sum(local))


class GeometryState:
    def __init__(self,model,edges,*,debug=False):
        if type(debug) is not bool:
            raise TypeError("debug must be boolean")
        self.model=model
        self.debug=debug
        self.edges=frozenset()
        self.z=[[[0]*model.rank for _ in range(2)] for _ in range(64)]
        self.D=[[0,0] for _ in range(64)]
        self.local=[0]*64
        self.total=0
        self.apply(EdgeDelta(frozenset(),frozenset(edges)))

    def _readout(self,z,D):
        m=self.model
        a,b=z
        black=exact_half(sum(w*v*v for w,v in zip(m.black_weights,a))-D[0])
        white=exact_half(sum(w*v*v for w,v in zip(m.white_weights,b))-D[1])
        cross=sum(w*u*v for w,u,v in zip(m.contest_weights,a,b))
        return black+white+cross

    def target_score(self,t):
        if type(t) is not int or not 0<=t<64:
            raise ValueError("invalid target square")
        return self._readout(self.z[t],self.D[t])

    @staticmethod
    def _differences(actual,expected):
        """Categorical and numeric differences for valid-shape snapshots.

        Nonzero numeric fields indicate divergence. When a target's
        coordinate shape is malformed, the categorical target mismatch
        remains authoritative and numeric maxima describe only comparable
        coordinates. Do not combine magnitudes across different quantities.
        """
        a_edges,a_z,a_D,a_local,a_total=actual
        e_edges,e_z,e_D,e_local,e_total=expected
        return dict(
            edges=a_edges!=e_edges,
            projection_targets=tuple(t for t in range(64) if a_z[t]!=e_z[t]),
            correction_targets=tuple(t for t in range(64) if a_D[t]!=e_D[t]),
            local_score_targets=tuple(t for t in range(64) if a_local[t]!=e_local[t]),
            total=a_total!=e_total,
            missing_edges=len(e_edges-a_edges),
            unexpected_edges=len(a_edges-e_edges),
            max_abs_projection_error=max(
                (abs(a-b) for az,ez in zip(a_z,e_z)
                 for ac,ec in zip(az,ez) for a,b in zip(ac,ec)),default=0),
            max_abs_correction_error=max(
                (abs(a-b) for ad,ed in zip(a_D,e_D) for a,b in zip(ad,ed)),default=0),
            max_abs_local_score_error=max(
                (abs(a-b) for a,b in zip(a_local,e_local)),default=0),
            abs_total_error=abs(a_total-e_total))

    def diagnostics(self):
        """Localize arithmetic divergence relative to the stored edge graph.

        This cannot detect a coherent but incorrect edge graph on its own.
        BoardGeometryISA.verify separately checks actual board correspondence.
        Every returned value is falsey when the snapshots agree.
        """
        return self._differences(self.snapshot(),self.model.reference_snapshot(self.edges))

    def apply(self,delta):
        """Validate and stage dirty targets before committing any mutation.

        Invalid input or an arithmetic/debug-check failure leaves the
        original snapshot untouched. This is single-threaded reference
        code; not a concurrency or process-failure atomicity guarantee.
        """
        if not isinstance(delta,EdgeDelta):
            raise TypeError("EdgeDelta required")
        if not delta.removed<=self.edges or delta.added & self.edges:
            raise ValueError("invalid removal or duplicate addition")
        target=self.model.checked_edges((self.edges-delta.removed)|delta.added)
        dirty=delta.dirty_targets
        staged_z={t:[list(v) for v in self.z[t]] for t in dirty}
        staged_D={t:list(self.D[t]) for t in dirty}
        for sign,edges in ((-1,delta.removed),(1,delta.added)):
            for e in edges:
                row=self.model.embeddings[e.feature]
                z=staged_z[e.target][e.color]
                for k,v in enumerate(row):
                    z[k]+=sign*v
                staged_D[e.target][e.color]+=sign*self.model.corrections[e.feature]
        staged_local={t:self._readout(staged_z[t],staged_D[t]) for t in dirty}
        total=self.total+sum(v-self.local[t] for t,v in staged_local.items())
        inverse=delta.inverse()
        if self.debug:
            proposed=(target,
                      tuple(tuple(tuple(v) for v in staged_z.get(t,self.z[t])) for t in range(64)),
                      tuple(tuple(staged_D.get(t,self.D[t])) for t in range(64)),
                      tuple(staged_local.get(t,self.local[t]) for t in range(64)),
                      total)
            differences=self._differences(proposed,self.model.reference_snapshot(target))
            if any(differences.values()):
                raise ArithmeticError("geometry consistency failure: "+repr(differences))
        for t in dirty:
            self.z[t]=staged_z[t]
            self.D[t]=staged_D[t]
            self.local[t]=staged_local[t]
        self.total=total
        self.edges=target
        return inverse

    def snapshot(self):
        return (self.edges,tuple(tuple(tuple(v) for v in t) for t in self.z),
                tuple(map(tuple,self.D)),tuple(self.local),self.total)

    def verify(self):
        """Current-state parity only; does not certify saved rollback history."""
        return not any(self.diagnostics().values())


class BoardGeometryISA:
    """Caller-driven legal make/unmake and complete attack-graph oracle.

    geo001.state_key returns Chess960 mode, root/current FEN generated
    with en_passant="fen", and available UCI move history. Standard FEN
    contains serialized castling rights and clocks. These fields guard
    rollback identity, not the geometry function itself. This is a key
    for serialized public state, not a guarantee of detecting arbitrary
    mutation of private Board internals, raw uncleaned rights, promoted
    metadata or custom subclass state.
    """
    def __init__(self,board,model,*,debug=False):
        self.board=board.copy(stack=True)
        self.state=model.state(attack_edges(self.board),debug=debug)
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
        child_key=state_key(child)
        delta=EdgeDelta.between(self.state.edges,attack_edges(child))
        inverse=self.state.apply(delta)
        self._history.append((self.board,inverse,self._key))
        self.board=child
        self._key=child_key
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
        """Check current board/key and geometry; not every saved undo entry.

        Caller must exercise multi-push/multi-pop histories to establish
        restoration of clocks, rights, en passant and available history.
        """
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
    """Logical counts; all three readouts traverse the full rank.

    Excludes graph extraction, validation, staging/copying, debug checks
    and cache effects. Not a speed estimate.
    """
    if not isinstance(delta,EdgeDelta):
        raise TypeError("EdgeDelta required")
    if type(rank) is not int or rank<=0:
        raise ValueError("positive rank required")
    k=len(delta.removed)+len(delta.added)
    d=len(delta.dirty_targets)
    return dict(changed_edges=k,dirty_targets=d,projection_adds=k*rank,
                correction_adds=k,readout_channel_terms=3*d*rank,
                note="not measured runtime; full attack extraction remains expensive")
