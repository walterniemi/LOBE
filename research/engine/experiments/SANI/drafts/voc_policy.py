"""VOC-POLICY-001: pre-intervention features and frozen root allocation gate.

Offline draft for E050 restart versus opportunity, not a native search policy.
No imports of engine launchers, no fitting or experiments on import. Raw UCI
score events are not certified completed iterations. No future grades/features.
"""
from dataclasses import dataclass
from math import isfinite
import numpy as np
from .evidence import check_splits
from .voc001 import fit as fit_value
from .fixedpoint import LinearQ

FEATURE_NAMES = (
    "pilot_nodes_25k", "reported_depth_16", "has_challenger",
    "exact_pilot_score_400", "pilot_score_known",
    "distinct_exact_leaders", "leader_changes", "leader_persistence",
    "leader_score_gap_400", "leader_gap_known",
    "same_move_score_drift_100", "drift_known",
    "bounded_event_fraction", "mate_event_fraction",
)


def _integer(value):
    return value if type(value) is int else None


def _exact(report):
    if report.get("lowerbound") or report.get("upperbound") or report.get("mate") is not None:
        return None
    return _integer(report.get("cp"))


def _clip(value, scale):
    return max(-4., min(4., value/scale))


@dataclass(frozen=True)
class Context:
    features: tuple[float, ...]
    eligible: bool
    pilot_nodes: int
    remaining_nodes: int
    reason: str


def pilot_context(pilot, *, total_nodes=100000, planned_forced_each=37500):
    """Build context from the archived pilot alone, before any forced search.

    Replay E050's displaced-leader nomination on exact score events. Event
    summaries are descriptive; an exact UCI score is not an exact game value.
    Overshoot beyond the requested budget can make a nominal plan infeasible.
    Missing numbers get explicit masks, not fabricated score observations.
    """
    nodes = _integer(pilot.get("nodes"))
    leader = pilot.get("move")
    if (nodes is None or nodes<0 or not isinstance(leader,str) or not leader
            or type(total_nodes) is not int or total_nodes<=0
            or type(planned_forced_each) is not int or planned_forced_each<=0):
        raise ValueError("invalid pilot/budget")
    events = list(pilot.get("uci_lines",[]))
    valid = []
    for r in events:
        n = _integer(r.get("nodes"))
        if n is None or n<0 or n>nodes:
            raise ValueError("event outside completed pilot")
        valid.append(r)
    exact = [(r["pv"][0],_exact(r)) for r in valid
             if r.get("pv") and _exact(r) is not None]
    challenger = next((m for m,_ in reversed(exact) if m!=leader),None)
    latest = {}
    for m,score in exact:
        latest[m] = score
    leader_score = _exact(pilot) if pilot.get("score_reported") else None
    gap = (leader_score-latest[challenger]
           if leader_score is not None and challenger is not None else None)
    changes = sum(a[0]!=b[0] for a,b in zip(exact,exact[1:]))
    persistence = 0
    for m,_ in reversed(exact):
        if m!=leader:
            break
        persistence+=1
    drift = [abs(b[1]-a[1]) for a,b in zip(exact,exact[1:]) if a[0]==b[0]]
    depth = _integer(pilot.get("depth"))
    features = (
        nodes/25000., (depth if depth is not None else 0)/16.,
        float(challenger is not None),
        _clip(leader_score,400.) if leader_score is not None else 0.,
        float(leader_score is not None),
        float(len(latest)),float(changes),float(persistence),
        _clip(gap,400.) if gap is not None else 0.,float(gap is not None),
        _clip(sum(drift)/len(drift),100.) if drift else 0.,float(bool(drift)),
        sum(bool(r.get("lowerbound") or r.get("upperbound")) for r in valid)/max(1,len(valid)),
        sum(r.get("mate") is not None for r in valid)/max(1,len(valid)),
    )
    remaining = max(0,total_nodes-nodes)
    reason = ("no_challenger" if challenger is None else
              "mate_pilot" if pilot.get("mate") is not None else
              "insufficient_budget" if remaining<2*planned_forced_each else "eligible")
    return Context(features,reason=="eligible",nodes,remaining,reason)


@dataclass(frozen=True)
class Policy:
    linear: LinearQ
    threshold: int  # output-scale integer units
    utility_kind: str

    def decide(self, context):
        """Return action, scaled prediction (or None), and reason.
        All arithmetic errors fail closed to the restart baseline.
        Threshold must be frozen outside this module before holdout.
        """
        if not context.eligible:
            return False,None,context.reason
        try:
            score=self.linear.evaluate(self.linear.encode(context.features))
        except (ArithmeticError,ValueError,TypeError):
            return False,None,"fixedpoint_range"
        return score>self.threshold,score,"gate"


def fit_policy(contexts, outcomes, *, threshold, ridge=1., tolerance=.01,
               feature_scale=256,weight_scale=256,output_scale=256):
    """Explicit development-only fit, on eligible matched observations.

    Reuses VOC's lineage-balanced ridge. The returned predictor uses fixed
    point; no clipping or holdout threshold selection. Unresolved observations
    are excluded by fit_value; coverage and selection bias must be reported.
    Threshold is an integer in output units (e.g. CP * output_scale).
    """
    if len(contexts)!=len(outcomes) or type(threshold) is not int or threshold<0:
        raise ValueError("mismatched inputs or negative gate")
    if any(o.identity.split!="development" for o in outcomes):
        raise ValueError("fit requires development only")
    check_splits([o.identity for o in outcomes])
    keep=[i for i,c in enumerate(contexts) if c.eligible]
    if not keep:
        raise ValueError("no eligible contexts")
    x=np.array([contexts[i].features for i in keep],dtype=float)
    model=fit_value(x,[outcomes[i] for i in keep],ridge=ridge,tolerance=tolerance)
    w,b=model.export_linear()
    integer=LinearQ.from_float(w,b,feature_scale=feature_scale,
                               weight_scale=weight_scale,output_scale=output_scale)
    return Policy(integer,threshold,model.utility_kind),model


def replay_policy(policy, contexts, outcomes, *, tolerance=.01):
    """Offline complete-arm replay, no counterfactual imputation of changed moves.

    If gate abstains, policy chooses recorded restart and gain is zero.
    If it intervenes, require matched actual nodes; unknown referee outcomes
    stay unresolved. Actual native runtime/overhead is not measured here.
    """
    if len(contexts)!=len(outcomes):
        raise ValueError("mismatched inputs")
    check_splits([o.identity for o in outcomes])
    if len({o.identity.split for o in outcomes})>1:
        raise ValueError("report each split separately")
    if any(o.utility_kind!=policy.utility_kind for o in outcomes):
        raise ValueError("mixed utility scales")
    out=dict(roots=len(contexts),eligible=0,interventions=0,abstentions=0,
             unmatched=0,unresolved=0,boundary_errors=0,
             positive=0,negative=0,zero=0,fixedpoint_failures=0)
    gains=[]
    from collections import defaultdict
    by_lineage=defaultdict(list)
    for c,o in zip(contexts,outcomes):
        selected,_,reason=policy.decide(c)
        out["eligible"]+=int(c.eligible)
        out["interventions"]+=int(selected)
        out["abstentions"]+=int(not selected)
        out["fixedpoint_failures"]+=int(reason=="fixedpoint_range")
        # Both arms must match even for abstention in this complete-arm report.
        if not o.matched("nodes",tolerance):
            out["unmatched"]+=1
            continue
        if selected and o.boundary_error:
            out["boundary_errors"]+=1
        value=o.gain if selected else 0.
        if value is None:
            out["unresolved"]+=1
            continue
        gains.append(value)
        by_lineage[o.identity.lineage].append(value)
        out["positive" if value>0 else "negative" if value<0 else "zero"]+=1
    out["qualified"]=len(gains)
    out["coverage"]=len(gains)/len(contexts) if contexts else None
    out["mean_signed_gain"]=float(np.mean(gains)) if gains else None
    out["lineage_balanced_gain"]=float(np.mean([np.mean(v) for v in by_lineage.values()])) if by_lineage else None
    return out
