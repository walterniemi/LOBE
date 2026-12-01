"""Offline adaptive evaluation cascade reference.

Each row holds information available BEFORE escalation and independently
graded alternative decision utilities. Cost is complete incremental cost.
No inference, engine calls, or automatic threshold optimization.
"""
from dataclasses import dataclass
from math import isfinite
from .evidence import Identity, require_development, check_splits


@dataclass(frozen=True)
class Tier:
    name: str
    utility: float | None
    incremental_cost: float


@dataclass(frozen=True)
class Case:
    identity: Identity
    risk: float
    tiers: tuple[Tier,...]

    def __post_init__(self):
        if not isfinite(self.risk):
            raise ValueError("invalid pre-escalation risk")
        if not self.tiers or len({t.name for t in self.tiers})!=len(self.tiers):
            raise ValueError("invalid tiers")
        for t in self.tiers:
            if not isfinite(t.incremental_cost) or t.incremental_cost<0:
                raise ValueError("invalid cost")
            if t.utility is not None and not isfinite(t.utility):
                raise ValueError("invalid utility")


def choose(case, threshold, budget, *, cheap_index=0, expensive_index=1):
    """One threshold gate; tiers include total cost relative to common base.
    Never inspect alternative utility when selecting.
    """
    if not isfinite(threshold) or not isfinite(budget) or budget<0:
        raise ValueError("invalid policy parameters")
    cheap,expensive=case.tiers[cheap_index],case.tiers[expensive_index]
    if cheap.incremental_cost>budget:
        return None
    return expensive if case.risk>=threshold and expensive.incremental_cost<=budget else cheap


def report(cases, threshold, budget, price, *, cheap_index=0, expensive_index=1):
    check_splits([c.identity for c in cases])
    if len({c.identity.split for c in cases})>1:
        raise ValueError("report one split at a time")
    if not isfinite(price) or price<0:
        raise ValueError("nonnegative utility cost price required")
    gains=[]
    costs=[]
    escalated=unresolved=unaffordable=0
    for c in cases:
        selected=choose(c,threshold,budget,cheap_index=cheap_index,expensive_index=expensive_index)
        if selected is None:
            unaffordable+=1
            continue
        cheap=c.tiers[cheap_index]
        escalated+=int(selected.name!=cheap.name)
        costs.append(selected.incremental_cost-cheap.incremental_cost)
        if selected.name==cheap.name:
            gains.append(0.)
        elif selected.utility is None or cheap.utility is None:
            unresolved+=1
        else:
            gains.append(selected.utility-cheap.utility-price*costs[-1])
    return {"cases":len(cases),"escalated":escalated,"unresolved":unresolved,
            "unaffordable":unaffordable,"qualified":len(gains),
            "mean_net_gain":sum(gains)/len(gains) if gains else None,
            "mean_extra_cost":sum(costs)/len(costs) if costs else None}


def screen_thresholds(cases, thresholds, budget, price):
    """Development-only sweep. No automatic selection of best threshold.
    User must freeze a threshold and independent test before confirmation.
    """
    require_development([c.identity for c in cases])
    return [{"threshold":t,**report(cases,t,budget,price)} for t in thresholds]
