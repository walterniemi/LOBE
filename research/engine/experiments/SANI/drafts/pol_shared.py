"""POL-SHARED-001: reuse ISA projections for candidate ranking (draft).

For a root projection z and a move's signed embedding delta d, use
    g(z,d) = [d, z*d, d*d, delta_pair_channels, cheap_move_features].
All products are coordinatewise. The candidate readout is an additive
ordering residual, not a CP value, a search bound, or a legal move filter.
Reuse the root projection once across candidates. No mutation of caller's
ISA state. Full child feature extraction is intentionally a reference oracle.

Python 3.10+, numpy, python-chess. No tests, training or engine calls on import.
"""
from dataclasses import dataclass
from collections import Counter
from math import isfinite, fsum
from itertools import combinations
import numpy as np
from .isa001 import Delta, exact_half
from .geo001 import piece_features, piece_id, state_key, PIECE_VALUE
from .evidence import Identity, require_development, check_splits
from .fixedpoint import LinearQ


FEATURE_SCHEMA = "pol-shared-v1"
CHEAP_FEATURE_NAMES = (
    "moving_piece_type", "captured_value", "promotion_value", "is_capture",
    "gives_check", "is_castling", "root_in_check", "mover_is_white",
)


def feature_rank(width):
    if type(width) is not int or width<=len(CHEAP_FEATURE_NAMES) or (width-len(CHEAP_FEATURE_NAMES))%4:
        raise ValueError("expected 4*rank+8 feature layout")
    return (width-len(CHEAP_FEATURE_NAMES))//4


@dataclass(frozen=True)
class MoveFeatures:
    uci: str
    values: tuple
    changed_entries: int
    feature_schema: str=FEATURE_SCHEMA

    def __post_init__(self):
        values=tuple(self.values)
        if not isinstance(self.uci,str) or not self.uci:
            raise ValueError("move identity required")
        if self.feature_schema!=FEATURE_SCHEMA:
            raise ValueError("unknown feature schema")
        feature_rank(len(values))
        if any(type(v) is not int for v in values):
            raise TypeError("exact integer features required")
        if type(self.changed_entries) is not int or self.changed_entries<0:
            raise ValueError("invalid changed entry count")
        object.__setattr__(self,"values",values)


def checked_move_layout(board,move,child):
    """Independent piece-map transition check, conditional on legal generation.

    Handles ordinary chess and python-chess Chess960 castling encoding.
    Not a second legal move generator; the caller still uses Board.is_legal.
    Returns the moved piece and actual captured piece (None on noncaptures).
    """
    import chess  # board-level move semantics only
    before=board.piece_map()
    expected=dict(before)
    piece=expected.pop(move.from_square,None)
    if piece is None or piece.color!=board.turn:
        raise ValueError("missing or wrong-color moving piece")
    capture=board.is_capture(move)
    victim=None
    if board.is_castling(move):
        if capture or move.promotion or piece.piece_type!=chess.KING:
            raise ValueError("invalid castling metadata")
        rank=chess.square_rank(move.from_square)
        short=board.is_kingside_castling(move)
        rook_from=(move.to_square if board.chess960 else
                   chess.square(7 if short else 0,rank))
        rook=expected.pop(rook_from,None)
        if rook!=chess.Piece(chess.ROOK,piece.color):
            raise ValueError("missing castling rook")
        king_to=chess.square(6 if short else 2,rank)
        rook_to=chess.square(5 if short else 3,rank)
        if king_to in expected or rook_to in expected:
            raise ValueError("occupied castling destination")
        expected[king_to]=piece
        expected[rook_to]=rook
    else:
        if capture:
            ep=board.is_en_passant(move)
            victim_square=(move.to_square+(-8 if piece.color else 8)
                           if ep else move.to_square)
            victim=expected.pop(victim_square,None)
            if victim is None or victim.color==piece.color or victim.piece_type==chess.KING:
                raise ValueError("invalid captured piece")
            if ep and (piece.piece_type!=chess.PAWN or victim.piece_type!=chess.PAWN):
                raise ValueError("invalid en-passant pieces")
        if move.to_square in expected:
            raise ValueError("unexpected destination occupant")
        if move.promotion is not None:
            if piece.piece_type!=chess.PAWN or move.promotion not in (
                    chess.KNIGHT,chess.BISHOP,chess.ROOK,chess.QUEEN):
                raise ValueError("invalid promotion metadata")
        expected[move.to_square]=(chess.Piece(move.promotion,piece.color)
                                  if move.promotion else piece)
    if expected!=child.piece_map():
        raise ValueError("child piece map differs from move semantics")
    return piece,victim,Delta.between(
        (piece_id(p,sq) for sq,p in before.items()),
        (piece_id(p,sq) for sq,p in expected.items()))


class RootProjection:
    """Frozen root cache backed by the existing ISA embedding table.

    Works with both ISA Accumulator and SharedState; no new position network.
    Reconstruct per-coordinate self terms once, because scalar correction
    heads do not retain them. Include this preparation in cost accounting.
    """
    def __init__(self,board,state):
        self.board=board.copy(stack=True)
        self.key=state_key(self.board)
        self._initialize(piece_features(self.board),state)

    @classmethod
    def from_features(cls,ids,state):
        """Board-free projection arithmetic; candidate() requires a real board."""
        obj=cls.__new__(cls)
        obj.board=None
        obj.key=None
        obj._initialize(ids,state)
        return obj

    def _initialize(self,ids,state):
        self.model=state.model
        self.ids=self.model.checked(ids)
        if len(self.model.embeddings)!=768:
            raise ValueError("absolute 768-row piece-square embedding required")
        if Counter(self.ids)!=state.active:
            raise ValueError("ISA state does not match root")
        self.rank=self.model.rank
        self.z=tuple(state.z)
        self.h=tuple(sum(self.model.embeddings[i][k]**2 for i in self.ids)
                     for k in range(self.rank))
        expected=tuple(sum(self.model.embeddings[i][k] for i in self.ids)
                       for k in range(self.rank))
        if self.z!=expected:
            raise ValueError("root projection mismatch")

    def delta_channels(self,delta):
        """Nonmutating exact delta for pair interaction channels.

        2*delta_g = 2*z*d + d*d - delta_h.
        The subtraction removes self-interactions including captures.
        Validate the resulting active multiset before using the delta.
        All four returned blocks contain rank coordinates, not scalar norms.
        """
        if not isinstance(delta,Delta):
            raise TypeError("Delta required")
        rem=self.model.checked(delta.removed)
        add=self.model.checked(delta.added)
        active=Counter(self.ids)
        if Counter(rem)-active:
            raise ValueError("inactive removal")
        child=(active-Counter(rem))+Counter(add)
        self.model.checked(tuple(child.elements()))
        d=[0]*self.rank
        dh=[0]*self.rank
        for sign,ids in ((-1,rem),(1,add)):
            for i in ids:
                for k,v in enumerate(self.model.embeddings[i]):
                    d[k]+=sign*v
                    dh[k]+=sign*v*v
        mixed=tuple(z*v for z,v in zip(self.z,d))
        square=tuple(v*v for v in d)
        dg=tuple(exact_half(2*a+b-c) for a,b,c in zip(mixed,square,dh))
        return tuple(d),mixed,square,dg

    def candidate(self,move):
        """Use pre-search information only, including legal child piece layout."""
        import chess  # real legal candidate path only
        if self.board is None:
            raise ValueError("feature-only projection has no legal board")
        if state_key(self.board)!=self.key or piece_features(self.board)!=self.ids:
            raise RuntimeError("root board was mutated")
        if not self.board.is_legal(move):
            raise ValueError("illegal candidate")
        b=self.board
        child=b.copy(stack=False)
        child.push(move)
        delta=Delta.between(self.ids,piece_features(child))
        p,victim,expected_delta=checked_move_layout(b,move,child)
        if delta!=expected_delta:
            raise ValueError("piece-feature delta differs from move semantics")
        d,mixed,square,dg=self.delta_channels(delta)
        # These are root/mover flags, not child-side flags.
        cheap=(p.piece_type,PIECE_VALUE[victim.piece_type] if victim else 0,
               PIECE_VALUE.get(move.promotion,0),int(victim is not None),
               int(child.is_check()),int(b.is_castling(move)),
               int(b.is_check()),int(p.color==chess.WHITE))
        return MoveFeatures(move.uci(),d+mixed+square+dg+cheap,
                            len(delta.removed)+len(delta.added))

    def candidates(self,moves):
        return tuple(self.candidate(m) for m in moves)

    def verify_candidate(self,move):
        """Compare all four channel blocks to fresh projections and direct pairs.

        Shares legal board generation and embedding conventions, but the
        pairwise control does not use exact_half or incremental arithmetic.
        """
        candidate=self.candidate(move)
        child=self.board.copy(stack=False)
        child.push(move)
        ids=piece_features(child)
        z=tuple(sum(self.model.embeddings[i][k] for i in ids)
                for k in range(self.rank))
        root_z=tuple(sum(self.model.embeddings[i][k] for i in self.ids)
                     for k in range(self.rank))
        d=tuple(a-b for a,b in zip(z,root_z))
        def pairs(active,k):
            return sum(self.model.embeddings[i][k]*self.model.embeddings[j][k]
                       for i,j in combinations(active,2))
        dg=tuple(pairs(ids,k)-pairs(self.ids,k) for k in range(self.rank))
        expected=d+tuple(a*b for a,b in zip(root_z,d))+tuple(v*v for v in d)+dg
        return candidate.values[:4*self.rank]==expected


@dataclass(frozen=True)
class Preference:
    identity: Identity
    preferred: MoveFeatures
    inferior: MoveFeatures
    baseline_gap: float=0.  # ordering-logit units, NOT raw CP
    weight: float=1.

    def __post_init__(self):
        if self.preferred.uci==self.inferior.uci:
            raise ValueError("distinct candidates required")
        if (len(self.preferred.values)!=len(self.inferior.values) or
                self.preferred.feature_schema!=self.inferior.feature_schema):
            raise ValueError("feature schema/shape mismatch")
        if not isfinite(self.weight) or self.weight<=0 or not isfinite(self.baseline_gap):
            raise ValueError("invalid weight or baseline gap")


@dataclass(frozen=True)
class RankingModel:
    scale: tuple
    weights: tuple
    feature_schema: str

    def __post_init__(self):
        scale=tuple(float(v) for v in self.scale)
        weights=tuple(float(v) for v in self.weights)
        if self.feature_schema!=FEATURE_SCHEMA or len(scale)!=len(weights):
            raise ValueError("ranking schema/shape mismatch")
        feature_rank(len(weights))
        if not all(isfinite(v) and v>0 for v in scale) or not all(isfinite(v) for v in weights):
            raise ValueError("nonfinite weights or invalid normalization")
        object.__setattr__(self,"scale",scale)
        object.__setattr__(self,"weights",weights)

    def residual(self,candidate):
        if candidate.feature_schema!=self.feature_schema or len(candidate.values)!=len(self.weights):
            raise ValueError("feature schema/shape mismatch")
        terms=[w*(x/s) for w,x,s in zip(self.weights,candidate.values,self.scale)]
        if not all(isfinite(v) for v in terms):
            raise FloatingPointError("nonfinite residual term")
        result=fsum(terms)
        if not isfinite(result):
            raise FloatingPointError("nonfinite residual")
        return result

    def export_integer(self,*,feature_scale=256,weight_scale=256,output_scale=256,
                       feature_bits=32,weight_bits=32,accumulator_bits=64):
        """Export raw-feature affine readout with one common feature scale.
        Calibration must check actual feature bounds and gate overflow.
        Absorb training normalization into the weights.
        """
        raw=[w/s for w,s in zip(self.weights,self.scale)]
        if not all(isfinite(v) for v in raw):
            raise FloatingPointError("nonfinite export coefficients")
        return LinearQ.from_float(raw,0.,
                                  feature_scale=feature_scale,weight_scale=weight_scale,
                                  output_scale=output_scale,feature_bits=feature_bits,
                                  weight_bits=weight_bits,accumulator_bits=accumulator_bits)


def fit(pairs,*,epochs=100,lr=.03,l2=.01):
    """Lineage-balanced pairwise logistic fit on caller-qualified preferences.

    Frozen embeddings are not trained. Feature normalization comes only
    from development pairs. No automatic model/threshold selection.
    """
    pairs=tuple(pairs)
    require_development([p.identity for p in pairs])
    if not pairs or type(epochs) is not int or epochs<0 or not isfinite(lr) or lr<=0 or not isfinite(l2) or l2<0:
        raise ValueError("invalid fit settings")
    a=np.asarray([p.preferred.values for p in pairs],dtype=float)
    b=np.asarray([p.inferior.values for p in pairs],dtype=float)
    if a.ndim!=2 or a.shape!=b.shape or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("invalid pair features")
    feature_rank(a.shape[1])
    if any(p.preferred.feature_schema!=FEATURE_SCHEMA or p.inferior.feature_schema!=FEATURE_SCHEMA for p in pairs):
        raise ValueError("mixed feature schema")
    # Unit floor is intentional; scale before subtracting to avoid overflow.
    scale=np.maximum(1.,np.max(np.abs(np.concatenate((a,b),axis=0)),axis=0))
    x=a/scale-b/scale
    gap=np.asarray([p.baseline_gap for p in pairs],dtype=float)
    if gap.shape!=(len(pairs),) or not np.all(np.isfinite(gap)):
        raise ValueError("invalid baseline gaps")
    peaks={}
    for p in pairs:
        if not isfinite(p.weight) or p.weight<=0:
            raise ValueError("invalid pair weight")
        key=p.identity.lineage
        peaks[key]=max(peaks.get(key,0.),p.weight)
    totals={}
    for p in pairs:
        key=p.identity.lineage
        totals[key]=totals.get(key,0.)+p.weight/peaks[key]
    mass=np.asarray([(p.weight/peaks[p.identity.lineage])/totals[p.identity.lineage]/len(totals)
                     for p in pairs])
    if not np.all(np.isfinite(mass)) or np.any(mass<=0):
        raise ValueError("unrepresentable lineage-normalized weights")
    w=np.zeros(x.shape[1])
    history=[]
    for _ in range(epochs):
        margin=gap+x@w
        if not np.all(np.isfinite(margin)):
            raise FloatingPointError("nonfinite ranking margin")
        loss=float(mass@np.logaddexp(0.,-margin)+.5*l2*(w@w))
        if not isfinite(loss):
            raise FloatingPointError("nonfinite ranking loss")
        history.append(loss)
        gradient=x.T@(-mass*np.exp(-np.logaddexp(0.,margin)))+l2*w
        w-=lr*gradient
        if not np.all(np.isfinite(w)):
            raise FloatingPointError("nonfinite ranking coefficients")
    return RankingModel(tuple(scale),tuple(w),FEATURE_SCHEMA),history


def ordered_candidates(model,candidates,baseline_logits,*,residual_cap,stages):
    """Stable stage-preserving ordering, not pruning; offline draft only.

    Require an explicit UCI -> nonnegative integer stage mapping. Lower
    stages precede higher stages regardless of score. Caller assigns
    protected priorities (e.g. TT move) distinct stages if necessary.
    Supply all-zero stages only for a deliberate single-stage experiment.
    Ties within a stage preserve input order.
    """
    candidates=tuple(candidates)
    if not isfinite(residual_cap) or residual_cap<0:
        raise ValueError("invalid residual cap")
    if len({c.uci for c in candidates})!=len(candidates):
        raise ValueError("duplicate candidates")
    scored=[]
    for c in candidates:
        try:
            base=baseline_logits[c.uci]
            stage=stages[c.uci]
        except KeyError as exc:
            raise ValueError("missing baseline or stage for "+c.uci) from exc
        if type(stage) is not int or stage<0:
            raise ValueError("invalid stage for "+c.uci)
        r=model.residual(c)
        if not isfinite(base) or not isfinite(r):
            raise ValueError("nonfinite ordering score")
        adjusted=fsum((base,max(-residual_cap,min(residual_cap,r))))
        if not isfinite(adjusted):
            raise FloatingPointError("nonfinite adjusted ordering score")
        scored.append((stage,c.uci,adjusted))
    return [(uci,score) for _,uci,score in sorted(scored,key=lambda item:(item[0],-item[2]))]


def evaluate_pairs(model,pairs,*,residual_cap):
    """Report preference recovery, regression and ties on one frozen split.
    Observations within roots/lineages are dependent; counts are descriptive.
    """
    pairs=tuple(pairs)
    check_splits([p.identity for p in pairs])
    if len({p.identity.split for p in pairs})>1:
        raise ValueError("report one split at a time")
    if not isfinite(residual_cap) or residual_cap<0:
        raise ValueError("invalid cap")
    result=dict(pairs=len(pairs),baseline_correct=0,model_correct=0,
                recovered=0,regressed=0,baseline_ties=0,model_ties=0)
    for p in pairs:
        a=model.residual(p.preferred)
        b=model.residual(p.inferior)
        if not isfinite(a) or not isfinite(b):
            raise ValueError("nonfinite residual")
        clip=lambda v:max(-residual_cap,min(residual_cap,v))
        old=p.baseline_gap
        new=fsum((old,clip(a),-clip(b)))
        if not isfinite(new):
            raise FloatingPointError("nonfinite adjusted preference gap")
        result["baseline_correct"]+=int(old>0)
        result["model_correct"]+=int(new>0)
        result["recovered"]+=int(old<=0 and new>0)
        result["regressed"]+=int(old>0 and new<=0)
        result["baseline_ties"]+=int(old==0)
        result["model_ties"]+=int(new==0)
    return result


def logical_candidate_cost(changed_entries,rank):
    """Arithmetic coordinates only; excludes legality, child extraction,
    root cache preparation, scalar readout, integer scaling and memory traffic.
    """
    if type(changed_entries) is not int or changed_entries<0 or type(rank) is not int or rank<=0:
        raise ValueError("invalid dimensions")
    return {"delta_projection_adds":changed_entries*rank,
            "delta_self_square_adds":changed_entries*rank,
            "delta_self_squares":changed_entries*rank,
            "mixed_products":rank,"delta_squares":rank,
            "pair_delta_channels":rank,"readout_features":4*rank+8}
