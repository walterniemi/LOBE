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
from math import isfinite
import numpy as np
from .isa001 import Delta, exact_half
from .geo001 import piece_features, state_key, PIECE_VALUE
from .evidence import Identity, require_development, check_splits
from .fixedpoint import LinearQ


@dataclass(frozen=True)
class MoveFeatures:
    uci: str
    values: tuple
    changed_entries: int


class RootProjection:
    """Frozen root cache backed by the existing ISA embedding table.

    Works with both ISA Accumulator and SharedState; no new position network.
    Reconstruct per-coordinate self terms once, because scalar correction
    heads do not retain them. Include this preparation in cost accounting.
    """
    def __init__(self,board,state):
        self.board=board.copy(stack=True)
        self.key=state_key(self.board)
        self.ids=piece_features(self.board)
        self.model=state.model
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
        """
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
        if state_key(self.board)!=self.key:
            raise RuntimeError("root board was mutated")
        if not self.board.is_legal(move):
            raise ValueError("illegal candidate")
        b=self.board
        child=b.copy(stack=False)
        child.push(move)
        delta=Delta.between(self.ids,piece_features(child))
        d,mixed,square,dg=self.delta_channels(delta)
        p=b.piece_at(move.from_square)
        victim=b.piece_at(move.to_square)
        capture=b.is_capture(move)
        captured_value=(100 if b.is_en_passant(move) else
                        PIECE_VALUE[victim.piece_type] if capture and victim else 0)
        import chess
        cheap=(p.piece_type,captured_value,PIECE_VALUE.get(move.promotion,0),
               int(capture),int(b.gives_check(move)),int(b.is_castling(move)),
               int(b.is_check()),int(b.turn==chess.WHITE))
        return MoveFeatures(move.uci(),d+mixed+square+dg+cheap,
                            len(delta.removed)+len(delta.added))

    def candidates(self,moves):
        return tuple(self.candidate(m) for m in moves)

    def verify_candidate(self,move):
        """Independent full recomputation control; caller chooses when to run."""
        candidate=self.candidate(move)
        child=self.board.copy(stack=False)
        child.push(move)
        ids=piece_features(child)
        z=tuple(sum(self.model.embeddings[i][k] for i in ids)
                for k in range(self.rank))
        h=tuple(sum(self.model.embeddings[i][k]**2 for i in ids)
                for k in range(self.rank))
        expected=tuple(exact_half(a*a-b-c*c+d)
                       for a,b,c,d in zip(z,h,self.z,self.h))
        return candidate.values[3*self.rank:4*self.rank]==expected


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
        if len(self.preferred.values)!=len(self.inferior.values):
            raise ValueError("feature shape mismatch")
        if not isfinite(self.weight) or self.weight<=0 or not isfinite(self.baseline_gap):
            raise ValueError("invalid weight or baseline gap")


@dataclass(frozen=True)
class RankingModel:
    scale: tuple
    weights: tuple
    feature_schema: str

    def residual(self,candidate):
        if len(candidate.values)!=len(self.weights):
            raise ValueError("feature shape mismatch")
        return sum(w*x/s for w,x,s in zip(self.weights,candidate.values,self.scale))

    def export_integer(self,*,feature_scale=256,weight_scale=256,output_scale=256,
                       feature_bits=32,weight_bits=32,accumulator_bits=64):
        """Export raw-feature affine readout with one common feature scale.
        Calibration must check actual feature bounds and gate overflow.
        Absorb training normalization into the weights.
        """
        return LinearQ.from_float([w/s for w,s in zip(self.weights,self.scale)],0.,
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
    scale=np.maximum(1.,np.max(np.abs(np.concatenate((a,b),axis=0)),axis=0))
    x=(a-b)/scale
    gap=np.asarray([p.baseline_gap for p in pairs],dtype=float)
    totals={}
    for p in pairs:
        key=p.identity.lineage
        totals[key]=totals.get(key,0.)+p.weight
    mass=np.asarray([p.weight/totals[p.identity.lineage]/len(totals) for p in pairs])
    w=np.zeros(x.shape[1])
    history=[]
    for _ in range(epochs):
        margin=gap+x@w
        history.append(float(mass@np.logaddexp(0.,-margin)+.5*l2*(w@w)))
        gradient=x.T@(-mass*np.exp(-np.logaddexp(0.,margin)))+l2*w
        w-=lr*gradient
        if not np.all(np.isfinite(w)):
            raise FloatingPointError("nonfinite ranking coefficients")
    return RankingModel(tuple(scale),tuple(w),"pol-shared-v1"),history


def ordered_candidates(model,candidates,baseline_logits,*,residual_cap):
    """Stable residual ordering, not pruning. Preserve every supplied candidate.
    Baseline must be a common ordering-logit scale. Caller retains search stage
    priority (TT move, captures, quiet moves etc.); score only within a stage.
    """
    candidates=tuple(candidates)
    if not isfinite(residual_cap) or residual_cap<0:
        raise ValueError("invalid residual cap")
    if len({c.uci for c in candidates})!=len(candidates):
        raise ValueError("duplicate candidates")
    scored=[]
    for c in candidates:
        base=baseline_logits[c.uci]
        r=model.residual(c)
        if not isfinite(base) or not isfinite(r):
            raise ValueError("nonfinite ordering score")
        scored.append((c.uci,base+max(-residual_cap,min(residual_cap,r))))
    return sorted(scored,key=lambda item:-item[1])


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
        new=old+clip(a)-clip(b)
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
