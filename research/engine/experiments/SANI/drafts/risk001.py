"""RISK-001: predict consequential candidate-set regret (DRAFT).

Risk is NOT intervention value: a risky decision may not be repairable at
the available budget. A low risk estimate is not a pruning bound.
Only pre-decision features are permitted. Deep evidence defines labels,
never inputs. No tests, training, or engines run on import.
"""
from dataclasses import dataclass
from math import exp, isfinite, log, fsum
from collections import defaultdict
import numpy as np
from .evidence import Identity, require_development, check_splits
from .fixedpoint import LinearQ

DEPTHS = ("26", "28", "30")


@dataclass(frozen=True)
class Grade:
    move: str
    cp: tuple[int | None, ...]  # root-aligned exact reports at D26/D28/D30

    def __post_init__(self):
        cp=tuple(self.cp)
        if not isinstance(self.move,str) or not self.move or len(cp)!=3:
            raise ValueError("move and three checkpoints required")
        if any(v is not None and type(v) is not int for v in cp):
            raise ValueError("CP checkpoints must be integers or missing")
        object.__setattr__(self,"cp",cp)


@dataclass(frozen=True)
class Label:
    event: int | None
    threshold_cp: int
    status: str
    severity_lower_cp: int | None = None

    def __post_init__(self):
        if self.event is not None and (type(self.event) is not int or self.event not in (0,1)):
            raise ValueError("invalid risk label")
        if type(self.threshold_cp) is not int or self.threshold_cp<=0:
            raise ValueError("positive CP threshold required")
        expected={"stable_missed_sibling":1,"covered_below_threshold":0,
                  "boundary_error":None,"chosen_unresolved":None,"unresolved":None}
        if self.status not in expected or self.event!=expected[self.status]:
            raise ValueError("risk status/event mismatch")
        v=self.severity_lower_cp
        if self.event is None:
            if v is not None:
                raise ValueError("unresolved risk cannot carry severity")
        elif (type(v) is not int or v<0 or
              (self.event==1 and v<self.threshold_cp) or
              (self.event==0 and v>=self.threshold_cp)):
            raise ValueError("invalid qualified severity")


def grade_from_audit(move,forced):
    """Adapt caller-verified N003-style raw forced checkpoints.

    Caller verifies frozen source, root/history identity, root perspective,
    referee configuration and checkpoint qualification. No mate coercion.
    """
    values=[]
    checkpoints=forced.get(move,{}).get("checkpoints",{})
    for depth in DEPTHS:
        c=checkpoints.get(depth,{})
        r=c.get("report",{})
        valid=(c.get("status")=="cp" and not r.get("lowerbound")
               and not r.get("upperbound") and r.get("mate") is None
               and type(r.get("cp")) is int)
        values.append(r["cp"] if valid else None)
    return Grade(move,tuple(values))


def label_decision(chosen,grades,candidates,*,threshold_cp,
                   candidate_set_verified=False,boundary_error=False):
    """Label a consequential missed sibling in a declared candidate set.

    Positive: one sibling beats chosen by >=threshold at all three depths.
    Negative: every declared sibling has all three aligned scores and no
    gap reaches threshold at any depth. Complete declared set is required.
    Mixed, missing, mate/tablebase boundaries remain unresolved.
    Even a negative is limited to this sampled set and referee, not a proof
    that no better legal move exists. No threshold tuning here.
    """
    if type(threshold_cp) is not int or threshold_cp<=0:
        raise ValueError("positive integer threshold required")
    if type(candidate_set_verified) is not bool or type(boundary_error) is not bool:
        raise TypeError("explicit boolean evidence flags required")
    candidates=tuple(candidates)
    grades=tuple(grades)
    if any(not isinstance(m,str) or not m for m in candidates):
        raise ValueError("invalid move ID")
    if any(not isinstance(g,Grade) for g in grades):
        raise TypeError("Grade records required")
    if len(set(candidates))!=len(candidates) or chosen not in candidates:
        raise ValueError("invalid declared candidate set")
    lookup={g.move:g.cp for g in grades}
    if len(lookup)!=len(grades) or set(lookup)-set(candidates):
        raise ValueError("duplicate or undeclared grade")
    if boundary_error:
        return Label(None,threshold_cp,"boundary_error")
    ref=lookup.get(chosen,(None,)*3)
    if any(v is None for v in ref):
        return Label(None,threshold_cp,"chosen_unresolved")
    witnesses=[]
    complete=True
    negative=True
    d30_gaps=[]
    for move in candidates:
        if move==chosen:
            continue
        cp=lookup.get(move,(None,)*3)
        if any(v is None for v in cp):
            complete=False
            continue
        gaps=tuple(a-b for a,b in zip(cp,ref))
        d30_gaps.append(gaps[-1])
        if min(gaps)>=threshold_cp:
            witnesses.append(min(gaps))
        if max(gaps)>=threshold_cp:
            negative=False
    if witnesses:
        return Label(1,threshold_cp,"stable_missed_sibling",max(witnesses))
    if candidate_set_verified and complete and negative:
        return Label(0,threshold_cp,"covered_below_threshold",max([0]+d30_gaps))
    return Label(None,threshold_cp,"unresolved")


@dataclass(frozen=True)
class Example:
    identity: Identity
    features: tuple
    label: Label

    def __post_init__(self):
        if not isinstance(self.identity,Identity) or not isinstance(self.label,Label):
            raise TypeError("Identity and Label records required")
        x=tuple(float(v) for v in self.features)
        if not x or not all(isfinite(v) for v in x):
            raise ValueError("nonempty finite pre-decision features required")
        object.__setattr__(self,"features",x)


def sigmoid(x):
    # Stable for either sign.
    if x>=0:
        return 1./(1.+exp(-x))
    a=exp(x)
    return a/(1.+a)


@dataclass(frozen=True)
class Model:
    mean: tuple
    scale: tuple
    coefficients: tuple
    intercept: float
    threshold_cp: int
    schema: str
    development_roots: frozenset
    development_lineages: frozenset

    def __post_init__(self):
        for name in ("mean","scale","coefficients"):
            values=tuple(float(v) for v in getattr(self,name))
            if not values or not all(isfinite(v) for v in values):
                raise ValueError("invalid risk model parameters")
            object.__setattr__(self,name,values)
        if len({len(self.mean),len(self.scale),len(self.coefficients)})!=1 or any(s<=0 for s in self.scale):
            raise ValueError("risk model dimension/scale mismatch")
        if not isfinite(self.intercept) or type(self.threshold_cp) is not int or self.threshold_cp<=0:
            raise ValueError("invalid risk model intercept/threshold")
        if not isinstance(self.schema,str) or not self.schema:
            raise ValueError("missing risk schema")
        for name in ("development_roots","development_lineages"):
            object.__setattr__(self,name,frozenset(getattr(self,name)))

    def logit(self,features):
        x=tuple(float(v) for v in features)
        if len(x)!=len(self.mean) or not all(isfinite(v) for v in x):
            raise ValueError("feature schema mismatch")
        terms=[w*((v-m)/s) for v,m,s,w in
               zip(x,self.mean,self.scale,self.coefficients)]
        if not all(isfinite(v) for v in terms):
            raise ArithmeticError("nonfinite risk logit term")
        value=fsum((self.intercept,*terms))
        if not isfinite(value):
            raise ArithmeticError("nonfinite risk logit")
        return value

    def probability(self,features):
        """Uncalibrated model probability until independent calibration audit."""
        return sigmoid(self.logit(features))

    def export_integer(self,*,feature_scale=256,weight_scale=4096,output_scale=1024,
                       feature_bits=32,weight_bits=32,accumulator_bits=64):
        """Absorb standardization into affine logit readout.
        Threshold on integer logit avoids runtime exponential. Validate
        feature ranges and arithmetic before any prospective native port.
        """
        w=[a/s for a,s in zip(self.coefficients,self.scale)]
        b=self.intercept-sum(a*m for a,m in zip(w,self.mean))
        return LinearQ.from_float(w,b,feature_scale=feature_scale,
                                  weight_scale=weight_scale,output_scale=output_scale,
                                  feature_bits=feature_bits,weight_bits=weight_bits,
                                  accumulator_bits=accumulator_bits)


def fit(examples,*,schema,epochs=100,lr=.05,l2=.02):
    """Explicit lineage-balanced logistic fit; use qualified development rows.

    No class reweighting: preserve observed label proportions under lineage
    weighting. Unresolved rows excluded, so calibration is conditional on
    label coverage. Reject single-class datasets. Caller controls execution.
    """
    rows=tuple(examples)
    require_development([r.identity for r in rows])
    if not rows or not isinstance(schema,str) or not schema or type(epochs) is not int or epochs<=0:
        raise ValueError("invalid fit configuration")
    if not isfinite(lr) or lr<=0 or not isfinite(l2) or l2<0:
        raise ValueError("invalid optimizer settings")
    thresholds={r.label.threshold_cp for r in rows}
    if len(thresholds)!=1 or len({len(r.features) for r in rows})!=1:
        raise ValueError("mixed targets or dimensions")
    if len({r.identity.root_id for r in rows})!=len(rows):
        raise ValueError("one decision per root required")
    known=[r for r in rows if r.label.event is not None]
    if {r.label.event for r in known}!={0,1}:
        raise ValueError("both qualified classes required")
    x=np.array([r.features for r in known],float)
    y=np.array([r.label.event for r in known],float)
    counts=defaultdict(int)
    for r in known:
        counts[r.identity.lineage]+=1
    mass=np.array([1./(len(counts)*counts[r.identity.lineage]) for r in known])
    mean=mass@x
    scale=np.sqrt(mass@((x-mean)**2))
    if not np.all(np.isfinite(mean)) or not np.all(np.isfinite(scale)):
        raise FloatingPointError("risk normalization overflow")
    scale=np.where(scale>1e-12,scale,1.)
    x=(x-mean)/scale
    if not np.all(np.isfinite(x)):
        raise FloatingPointError("nonfinite normalized features")
    prior=float(mass@y)
    if not 0<prior<1:
        raise FloatingPointError("unrepresentable class prior")
    b=log(prior/(1.-prior))
    w=np.zeros(x.shape[1])
    history=[]
    for _ in range(epochs):
        z=b+x@w
        loss=float(mass@np.logaddexp(0.,(1.-2.*y)*z)+.5*l2*(w@w))
        if not np.all(np.isfinite(z)) or not isfinite(loss):
            raise FloatingPointError("nonfinite risk margin/loss")
        history.append(loss)
        p=np.exp(-np.logaddexp(0.,-z))
        err=mass*(p-y)
        w-=lr*(x.T@err+l2*w)
        b-=lr*float(np.sum(err))
        if not np.all(np.isfinite(w)) or not isfinite(b):
            raise FloatingPointError("nonfinite fitted parameters")
    model=Model(tuple(mean),tuple(scale),tuple(w),b,thresholds.pop(),schema,
                frozenset(r.identity.root_id for r in rows),
                frozenset(r.identity.lineage for r in rows))
    return model,{"loss_history":history,"roots":len(rows),"qualified":len(known),
                  "positive":int(y.sum()),"unresolved":len(rows)-len(known),
                  "weighted_positive_rate":prior}


def _report_inputs(model,rows,schema):
    check_splits([r.identity for r in rows])
    if schema!=model.schema or len({r.identity.split for r in rows})>1:
        raise ValueError("schema/split mismatch")
    if any(r.label.threshold_cp!=model.threshold_cp for r in rows):
        raise ValueError("risk target mismatch")
    if len({r.identity.root_id for r in rows})!=len(rows):
        raise ValueError("one decision per root required")
    if any(r.identity.split!="development" for r in rows) and (
            not model.development_roots or not model.development_lineages):
        raise ValueError("missing fitted-cohort provenance")
    for r in rows:
        if r.identity.split!="development" and (
                r.identity.root_id in model.development_roots or
                r.identity.lineage in model.development_lineages):
            raise ValueError("development overlap")


def report(model,examples,*,schema,probability_threshold=.5,bins=10):
    """Frozen threshold and reliability report. No calibration or gate tuning.

    Report unknown labels and boundary cases explicitly. Brier and log loss
    are lineage balanced among known labels; reliability bins and confusion
    counts are unweighted descriptive statistics, not independent trials.
    """
    rows=tuple(examples)
    _report_inputs(model,rows,schema)
    if not isfinite(probability_threshold) or not 0<=probability_threshold<=1 or type(bins) is not int or bins<2:
        raise ValueError("invalid reporting settings")
    groups=defaultdict(list)
    reliability=[{"count":0,"prob_sum":0.,"positive":0} for _ in range(bins)]
    result=dict(roots=len(rows),qualified=0,unresolved=0,boundary_errors=0,
                flagged=0,flagged_unresolved=0,tp=0,fp=0,tn=0,fn=0)
    for r in rows:
        z=model.logit(r.features)
        p=sigmoid(z)
        flag=p>=probability_threshold
        result["flagged"]+=int(flag)
        y=r.label.event
        if y is None:
            result["unresolved"]+=1
            result["flagged_unresolved"]+=int(flag)
            result["boundary_errors"]+=int(r.label.status=="boundary_error")
            continue
        result["qualified"]+=1
        result["tp" if flag and y else "fp" if flag else "fn" if y else "tn"]+=1
        groups[r.identity.lineage].append(((p-y)**2,float(np.logaddexp(0.,(1.-2*y)*z))))
        bucket=reliability[min(bins-1,int(p*bins))]
        bucket["count"]+=1
        bucket["prob_sum"]+=p
        bucket["positive"]+=y
    result["coverage"]=result["qualified"]/len(rows) if rows else None
    result["sensitivity"]=result["tp"]/(result["tp"]+result["fn"]) if result["tp"]+result["fn"] else None
    result["precision"]=result["tp"]/(result["tp"]+result["fp"]) if result["tp"]+result["fp"] else None
    means=[np.mean(v,axis=0) for v in groups.values()]
    result["lineage_balanced_brier"]=float(np.mean(means,axis=0)[0]) if means else None
    result["lineage_balanced_log_loss"]=float(np.mean(means,axis=0)[1]) if means else None
    result["reliability"]=[dict(low=i/bins,high=(i+1)/bins,count=b["count"],
        mean_predicted=b["prob_sum"]/b["count"] if b["count"] else None,
        empirical_rate=b["positive"]/b["count"] if b["count"] else None)
        for i,b in enumerate(reliability)]
    return result


def integer_gate(linear,features,threshold):
    """Pure inference only: (flag, scaled logit, status).

    Overflow is unknown, not low risk. Does not execute any action or
    authorize a search; the NX controller owns runtime intervention gating.
    """
    if type(threshold) is not int:
        raise ValueError("integer logit threshold required")
    try:
        value=linear.evaluate(linear.encode(features))
    except (ArithmeticError,ValueError,TypeError):
        return None,None,"range_failure"
    return value>=threshold,value,"ok"
