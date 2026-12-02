"""ACQ-001: budgeted teacher-acquisition planning (DRAFT).

Complementary to N003-C/D, not a replacement for their frozen schemas.
Maximize estimated learning utility less a declared node price. Utility is a
caller-supplied proxy until independent post-training benefit is established.
One action per distinct target per planning round; no engine calls, labels,
training, tests, file writes or automatic escalation.
"""
from collections import defaultdict, Counter
from dataclasses import dataclass
from math import isfinite
from random import Random
from .evidence import Identity, check_splits


@dataclass(frozen=True)
class Action:
    name: str
    kind: str  # search, accept, reject
    node_cap: int
    expected_utility: float

    def __post_init__(self):
        if not self.name or self.kind not in ("search","accept","reject"):
            raise ValueError("invalid acquisition action")
        if type(self.node_cap) is not int or self.node_cap<0:
            raise ValueError("nonnegative integer node cap required")
        if (self.kind=="search")!=(self.node_cap>0):
            raise ValueError("only search actions consume nodes")
        if not isfinite(self.expected_utility):
            raise ValueError("finite utility required")
        if self.kind=="reject" and self.expected_utility!=0:
            raise ValueError("reject is the zero-utility reference")


@dataclass(frozen=True)
class Target:
    identity: Identity
    target_key: str  # canonical distinct child or sibling-pair identity
    label_kind: str
    qualified: bool
    actions: tuple[Action,...]

    def __post_init__(self):
        if not self.target_key or self.label_kind not in ("cp","preference","mate","tablebase"):
            raise ValueError("target and explicit label type required")
        actions=tuple(self.actions)
        if len({a.name for a in actions})!=len(actions):
            raise ValueError("duplicate action")
        if any(a.kind=="accept" for a in actions) and not self.qualified:
            raise ValueError("cannot accept unqualified evidence")
        object.__setattr__(self,"actions",actions)


@dataclass(frozen=True)
class Selection:
    target_key: str
    identity: Identity
    label_kind: str
    action: Action
    net_utility: float
    source: str
    audit_inclusion_probability: float | None = None


@dataclass(frozen=True)
class Plan:
    selections: tuple[Selection,...]
    budget: int
    reserved_nodes: int
    audit_nodes: int
    targets: int
    unselected: int
    utility_kind: str

    @property
    def remaining(self):
        return self.budget-self.reserved_nodes


def _validate(targets,budget,price,utility_kind,lineage_cap):
    if type(budget) is not int or budget<0 or not isfinite(price) or price<0:
        raise ValueError("invalid budget or node price")
    if not isinstance(utility_kind,str) or not utility_kind:
        raise ValueError("declare common utility units")
    if type(lineage_cap) is not int or lineage_cap<1:
        raise ValueError("positive lineage cap required")
    check_splits([t.identity for t in targets])
    if len({t.identity.split for t in targets})>1:
        raise ValueError("plan one split at a time")
    if len({t.target_key for t in targets})!=len(targets):
        raise ValueError("duplicate target; deduplicate child/pair identities upstream")
    if len({t.label_kind for t in targets})>1:
        raise ValueError("plan one label kind at a time")
    # Identity is caller-issued; also check opening/transposition leakage upstream.


def _selection(t,a,price,source,prob=None):
    return Selection(t.target_key,t.identity,t.label_kind,a,
                     a.expected_utility-price*a.node_cap,source,prob)


def plan(targets,*,budget,price,utility_kind,lineage_cap=2,
         audit_action=None,audit_budget=0,audit_lineages=0,seed=1):
    """One-round heuristic multiple-choice allocation, not an optimal knapsack.

    Audit first: randomly sample distinct lineages, then one eligible target
    uniformly within each sampled lineage. All selected audit targets receive
    the same named search action. Worst-case cap per action determines how
    many lineages fit, so inclusion probabilities are known before sampling.
    Greedy phase: repeatedly choose the highest positive net utility among
    affordable remaining alternatives, subject to the total lineage cap.

    Audit selection is independent of predicted utility. Audit probabilities
    apply ONLY to the audit sampling frame, not the greedy or combined cohort.
    A zero budget can still accept already-qualified zero-cost targets.
    Predicted node caps must include all incremental searches for the action.
    Actual engine overshoot must be enforced/accounted for by the caller.
    """
    targets=tuple(sorted(targets,key=lambda t:t.target_key))
    _validate(targets,budget,price,utility_kind,lineage_cap)
    if (type(audit_budget) is not int or not 0<=audit_budget<=budget or
            type(audit_lineages) is not int or audit_lineages<0):
        raise ValueError("invalid audit reservation")
    if audit_lineages and not audit_action:
        raise ValueError("named fixed audit action required")
    chosen=[]
    selected=set()
    counts=Counter()
    spent=0
    groups=defaultdict(list)
    if audit_lineages and audit_budget:
        for t in targets:
            for a in t.actions:
                if a.kind=="search" and a.name==audit_action:
                    groups[t.identity.lineage].append((t,a))
    if groups:
        cap=max(a.node_cap for group in groups.values() for _,a in group)
        n=min(audit_lineages,len(groups),audit_budget//cap)
        rng=Random(seed)
        for lineage in rng.sample(sorted(groups),n):
            t,a=rng.choice(groups[lineage])
            p=(n/len(groups))/len(groups[lineage])
            chosen.append(_selection(t,a,price,"random_audit",p))
            selected.add(t.target_key)
            counts[lineage]+=1
            spent+=a.node_cap
    audit_spent=spent
    # Recompute feasible alternatives after each selection. An expensive
    # preferred action may be infeasible while a cheaper tier still fits.
    while True:
        best=None
        for t in targets:
            if t.target_key in selected or counts[t.identity.lineage]>=lineage_cap:
                continue
            for a in t.actions:
                if a.kind=="reject" or a.node_cap>budget-spent:
                    continue
                value=a.expected_utility-price*a.node_cap
                if value<=0:
                    continue
                key=(-value,a.node_cap,t.target_key,a.name)
                if best is None or key<best[0]:
                    best=(key,t,a)
        if best is None:
            break
        _,t,a=best
        chosen.append(_selection(t,a,price,"greedy"))
        selected.add(t.target_key)
        counts[t.identity.lineage]+=1
        spent+=a.node_cap
    return Plan(tuple(chosen),budget,spent,audit_spent,len(targets),
                len(targets)-len(selected),utility_kind)


@dataclass(frozen=True)
class Result:
    target_key: str
    action_name: str
    actual_nodes: int
    status: str  # qualified, provisional, unresolved, rejected, boundary
    realized_utility: float | None = None

    def __post_init__(self):
        if type(self.actual_nodes) is not int or self.actual_nodes<0:
            raise ValueError("invalid actual cost")
        if self.status not in ("qualified","provisional","unresolved","rejected","boundary"):
            raise ValueError("invalid evidence status")
        if self.realized_utility is not None and not isfinite(self.realized_utility):
            raise ValueError("finite realized utility required")


def reconcile(plan,results):
    """Accounting for caller-executed actions, never a label acceptance rule.

    Missing actions are pending, not zero-cost failures. Overshoots remain
    visible; plans reserve caps but cannot enforce engine stopping.
    Qualified target counts are distinct IDs, not tier or comparison counts.
    Audit and greedy observations are reported separately. Realized utility
    must use the same declared scale as the estimates.
    """
    results=tuple(results)
    lookup={s.target_key:s for s in plan.selections}
    seen=set()
    totals={}
    total_nodes=0
    for r in results:
        if r.target_key in seen or r.target_key not in lookup:
            raise ValueError("duplicate or unplanned result")
        seen.add(r.target_key)
        s=lookup[r.target_key]
        if r.action_name!=s.action.name:
            raise ValueError("executed action differs from plan")
        g=totals.setdefault(s.source,dict(completed=0,nodes=0,qualified=0,
                    provisional=0,unresolved=0,rejected=0,boundary=0,
                    cap_violations=0,utility_sum=0.,utility_known=0))
        g["completed"]+=1
        g["nodes"]+=r.actual_nodes
        g[r.status]+=1
        g["cap_violations"]+=int(r.actual_nodes>s.action.node_cap)
        total_nodes+=r.actual_nodes
        if r.realized_utility is not None:
            g["utility_sum"]+=r.realized_utility
            g["utility_known"]+=1
    pending=sum(s.action.node_cap for s in plan.selections if s.target_key not in seen)
    for g in totals.values():
        g["nodes_per_qualified_target"]=g["nodes"]/g["qualified"] if g["qualified"] else None
        g["mean_known_utility"]=g["utility_sum"]/g["utility_known"] if g["utility_known"] else None
    return dict(planned=len(lookup),completed=len(seen),pending=len(lookup)-len(seen),
                reserved_nodes=plan.reserved_nodes,actual_nodes=total_nodes,
                pending_node_caps=pending,remaining_actual_budget=plan.budget-total_nodes,
                remaining_after_pending_reservations=plan.budget-total_nodes-pending,
                budget_exceeded=total_nodes>plan.budget,
                utility_kind=plan.utility_kind,by_source=totals)


def audit_qualification_rate(plan,results):
    """Hajek inverse-probability estimate for the fixed audit sampling frame.

    Only completed random-audit actions are eligible. A missing audit result
    makes the estimate unresolved rather than silently assuming failure or
    ignorability. Reports label yield, NOT true accuracy or learning gain.
    No uncertainty estimate: lineage-level design inference is separate.
    """
    audit=[s for s in plan.selections if s.source=="random_audit"]
    results=tuple(results)
    lookup={r.target_key:r for r in results}
    if len(lookup)!=len(results):
        raise ValueError("duplicate result")
    if not audit or any(s.target_key not in lookup for s in audit):
        return None
    numerator=denominator=0.
    for s in audit:
        r=lookup[s.target_key]
        if r.action_name!=s.action.name:
            raise ValueError("audit action mismatch")
        p=s.audit_inclusion_probability
        if p is None or not 0<p<=1:
            raise ValueError("missing audit inclusion probability")
        denominator+=1./p
        numerator+=(r.status=="qualified")/p
    return numerator/denominator
