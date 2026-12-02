"""VOC-001: offline matched-budget intervention value and cheap policy fit.

Outcome utility must be aligned and independently refereed. This is not a
search controller and does not start an engine. No CP/mate mixing.
"""
from dataclasses import dataclass
from collections import defaultdict
from math import isfinite
import numpy as np
from .evidence import Identity, require_development, check_splits


@dataclass(frozen=True)
class Outcome:
    identity: Identity
    baseline_move: str
    intervention_move: str
    baseline_utility: float | None
    intervention_utility: float | None
    baseline_nodes: int
    intervention_nodes: int
    baseline_seconds: float
    intervention_seconds: float
    budget: int
    utility_kind: str
    boundary_error: bool = False

    def __post_init__(self):
        if self.budget<=0 or min(self.baseline_nodes,self.intervention_nodes)<0:
            raise ValueError("invalid node counts")
        if any(not isfinite(v) or v<0 for v in
               (self.baseline_seconds,self.intervention_seconds)):
            raise ValueError("invalid timing")
        if self.utility_kind not in ("root_cp","expected_game_score"):
            raise ValueError("unknown utility scale")
        for v in (self.baseline_utility,self.intervention_utility):
            if v is not None and (not isfinite(v) or
                    self.utility_kind=="expected_game_score" and not 0<=v<=1):
                raise ValueError("invalid utility")

    @property
    def gain(self):
        if self.boundary_error:
            return None
        if self.baseline_move==self.intervention_move:
            return 0.0
        if self.baseline_utility is None or self.intervention_utility is None:
            return None
        return self.intervention_utility-self.baseline_utility

    def matched(self, mode="nodes", tolerance=.01):
        if not isfinite(tolerance) or tolerance<0:
            raise ValueError("invalid tolerance")
        if mode=="nodes":
            return all(abs(n-self.budget)<=tolerance*self.budget for n in
                       (self.baseline_nodes,self.intervention_nodes))
        if mode=="seconds":
            a,b=self.baseline_seconds,self.intervention_seconds
            return min(a,b)>0 and abs(a-b)<=tolerance*max(a,b)
        raise ValueError("unknown comparison mode")


def summarize(rows, *, mode="nodes", tolerance=.01, bootstrap=0, seed=1):
    """Lineage-cluster bootstrap. Caller elects repetitions; default no resampling.
    Matched seconds compares actual durations, not requested wall-clock caps.
    Unknowns remain unknown; boundary errors stay separate from numeric means.
    """
    check_splits([r.identity for r in rows])
    if len({r.utility_kind for r in rows})>1:
        raise ValueError("do not combine utility scales")
    if len({r.identity.split for r in rows})>1:
        raise ValueError("report splits separately")
    groups=defaultdict(list)
    result=dict(total=len(rows),unmatched=0,unresolved=0,boundary_errors=0,
                beneficial=0,harmful=0,unchanged=0,same_move=0)
    gains=[]
    for r in rows:
        if not r.matched(mode,tolerance):
            result["unmatched"]+=1
            continue
        if r.boundary_error:
            result["boundary_errors"]+=1
        if r.gain is None:
            result["unresolved"]+=1
            continue
        v=r.gain
        result["same_move"]+=int(r.baseline_move==r.intervention_move)
        result["beneficial" if v>0 else "harmful" if v<0 else "unchanged"]+=1
        gains.append(v)
        groups[r.identity.lineage].append(v)
    result["qualified"]=len(gains)
    result["lineages"]=len(groups)
    result["mean_gain"]=float(np.mean(gains)) if gains else None
    result["mean_gain_lineage_balanced"]=float(np.mean([np.mean(g) for g in groups.values()])) if groups else None
    result["coverage"]=len(gains)/len(rows) if rows else None
    result["cluster_ci95"]=None
    if bootstrap<0:
        raise ValueError("invalid resampling count")
    if bootstrap and len(groups)>=2:
        a=np.array([np.mean(g) for g in groups.values()])
        rng=np.random.default_rng(seed)
        samples=[float(np.mean(rng.choice(a,len(a),replace=True))) for _ in range(bootstrap)]
        result["cluster_ci95"]=np.quantile(samples,[.025,.975]).tolist()
    return result


@dataclass
class ValueModel:
    mean: np.ndarray
    scale: np.ndarray
    coefficients: np.ndarray
    intercept: float
    utility_kind: str

    def predict(self, features):
        x=np.asarray(features,dtype=float)
        if x.shape[-1]!=len(self.mean) or not np.all(np.isfinite(x)):
            raise ValueError("invalid feature matrix")
        return self.intercept+((x-self.mean)/self.scale)@self.coefficients

    def export_linear(self):
        """Absorb standardization into plain linear readout (floating reference)."""
        w=self.coefficients/self.scale
        return w,float(self.intercept-self.mean@w)


def fit(features, rows, *, ridge=1., tolerance=.01):
    """Lineage-balanced ridge fit on signed gains; no test data or auto tuning."""
    require_development([r.identity for r in rows])
    x=np.asarray(features,dtype=float)
    if x.ndim!=2 or len(x)!=len(rows) or not np.all(np.isfinite(x)):
        raise ValueError("invalid features")
    if ridge<=0 or not isfinite(ridge):
        raise ValueError("positive ridge required")
    if len({r.utility_kind for r in rows})!=1:
        raise ValueError("one utility scale required")
    keep=[i for i,r in enumerate(rows) if r.matched("nodes",tolerance) and r.gain is not None]
    if not keep:
        raise ValueError("no qualified matched observations")
    groups=defaultdict(int)
    for i in keep: groups[rows[i].identity.lineage]+=1
    w=np.array([1/(len(groups)*groups[rows[i].identity.lineage]) for i in keep])
    x=x[keep]
    y=np.array([rows[i].gain for i in keep])
    mean=w@x
    scale=np.sqrt(w@((x-mean)**2))
    scale=np.where(scale>1e-12,scale,1.)
    a=(x-mean)/scale
    intercept=float(w@y)
    coeff=np.linalg.solve(a.T@(w[:,None]*a)+ridge*np.eye(a.shape[1]),
                          a.T@(w*(y-intercept)))
    return ValueModel(mean,scale,coeff,intercept,rows[0].utility_kind)


def choose_action(actions, remaining_nodes, opportunity_cost_per_node=0.):
    """One-step net utility heuristic, NOT globally optimal sequential policy.
    Each (name, predicted_signed_gain, additional_nodes) is precomputed.
    For already matched-budget gains, use zero penalty to avoid double counting
    displaced search. Always allow abstention.
    """
    if remaining_nodes<0 or not isfinite(opportunity_cost_per_node) or opportunity_cost_per_node<0:
        raise ValueError("invalid budget or cost")
    best=("abstain",0.,0)
    for name,gain,cost in actions:
        if not isfinite(gain) or type(cost) is not int or cost<0:
            raise ValueError("invalid action")
        net=gain-opportunity_cost_per_node*cost
        if cost<=remaining_nodes and net>best[1]:
            best=(name,net,cost)
    return best
