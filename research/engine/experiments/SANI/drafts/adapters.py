"""Minimal opt-in research bridges; no engine execution or live schema changes.

POL uses actual native stage/baseline telemetry supplied by caller, never CP
as ordering points. ACQ consumes ONLY already revealed teacher reports.
"""
from collections import Counter
from math import isfinite
from .acquisition import Action,Target
from .evidence import Identity,check_splits

MAGNITUDE=(384,384,0)
TIERS=(50000,200000,1000000)


def magnitude_bonus(quiet_normal_pawn,passed_seventh_proxy,attacks_major):
    if any(type(x) is not bool for x in (quiet_normal_pawn,passed_seventh_proxy,attacks_major)):
        raise ValueError("explicit native boolean flags required")
    return MAGNITUDE[0]*int(passed_seventh_proxy)+MAGNITUDE[1]*int(attacks_major) if quiet_normal_pawn else 0


def ordering_rows(rows,*,legal_moves,magnitude=False):
    """One row per legal candidate at one move-picker invocation.

    sf_score is the unmodified Stockfish ordering score before Magnitude.
    stage supplied by native caller, protected priorities isolated.
    Caller must export exactly the actual E020-F flags (not true passed pawn).
    Missing/duplicate/illegal candidates fail closed; no pruning.
    """
    from .nx_controller import Candidate  # ordering-only dependency
    if type(magnitude) is not bool:
        raise ValueError("explicit magnitude switch required")
    legal=tuple(legal_moves)
    if any(not isinstance(m,str) or not m for m in legal) or len(set(legal))!=len(legal):
        raise ValueError("invalid legal-move list")
    rows=tuple(rows)
    if len(rows)!=len(legal) or {r["uci"] for r in rows}!=set(legal):
        raise ValueError("candidate coverage differs from legal set")
    out=[]
    for r in rows:
        if type(r["sf_score"]) is not int:
            raise ValueError("integer native ordering score required")
        bonus=magnitude_bonus(r["quiet_normal_pawn"],r["passed_seventh_proxy"],r["attacks_major"])
        out.append(Candidate(r["uci"],r["stage"],r["sf_score"]+(bonus if magnitude else 0),
                             tuple(r["features"])))
    return tuple(out)


def exact_cp(report):
    v=report.get("cp")
    return v if (type(v) is int and report.get("score_reported") is True
                 and not report.get("lowerbound") and not report.get("upperbound")
                 and report.get("mate") is None) else None


def acquisition_targets(observed,*,next_tier,utility):
    """Build ACQ actions using prior reports only; reject future-tier leakage.

    One distinct static-compatible child per target. No auto-accept: exact cheap
    score does not establish reliability. Utility is a caller-chosen development
    proxy, not an estimate fitted on these same audit outcomes.
    """
    if next_tier not in TIERS or not isfinite(utility) or utility<=0:
        raise ValueError("invalid tier or utility")
    observed=tuple(observed)
    check_splits([r["identity"] for r in observed])
    if len({r["identity"].split for r in observed})>1:
        raise ValueError("mixed splits")
    if len({r["target_key"] for r in observed})!=len(observed):
        raise ValueError("duplicate target")
    out=[]
    previous={str(t) for t in TIERS if t<next_tier}
    for r in observed:
        if set(r["reports"])!=previous:
            raise ValueError("missing or future tier in pre-action evidence")
        if r["static_eligible"] is not True:
            continue
        out.append(Target(r["identity"],r["target_key"],"cp",False,
                   (Action(str(next_tier),"search",next_tier,utility),)))
    return tuple(out)


def provisional_target(reports,*,drift_cp=25):
    """Simple escalation stop: two consecutive unbounded tier scores agree.

    This is a frozen illustrative policy, NOT a calibrated acceptance rule.
    """
    if type(drift_cp) is not int or drift_cp<0:
        raise ValueError("nonnegative integer drift required")
    stages=sorted(int(t) for t in reports)
    if not stages or stages!=list(TIERS[:len(stages)]) or len(stages)<2:
        return None
    x,y=(exact_cp(reports[str(t)]) for t in stages[-2:])
    return y if x is not None and y is not None and abs(x-y)<=drift_cp else None
