"""NX-CTRL-001: opt-in coordination reference (DRAFT).

Connect POL fixed-point residuals, RISK logit gates and VOC matched-budget
allocation without launching engines or changing NNUE. Default: no learned
intervention. Keep training/acquisition outside runtime search.

The caller owns model qualification, legal move generation, exact mate/TB
handling, real timing and node accounting. This file proposes actions only.
Do not interpret any learned score as a search bound or proof of safety.
No tests, engines, training, file writes or automatic execution on import.
"""
from dataclasses import dataclass, asdict
from fractions import Fraction
from math import isfinite
from collections.abc import Mapping
from numbers import Real
from hashlib import sha256
import json
from collections import defaultdict
from .fixedpoint import LinearQ
from .voc_policy import Policy, pilot_context, FEATURE_NAMES
from .risk001 import integer_gate
from .evidence import check_splits


def fingerprint(value):
    """Canonical hash of frozen configuration/parameter records."""
    return sha256(json.dumps(asdict(value),sort_keys=True,
                             separators=(",",":"),allow_nan=False).encode()).hexdigest()


def require_count(value,name):
    if type(value) is not int or value<0:
        raise ValueError(name+" must be a nonnegative integer")


@dataclass(frozen=True)
class Config:
    enable_pol: bool=False
    enable_voc: bool=False
    require_risk: bool=False
    pilot_nodes: int=25000
    total_nodes: int=100000
    forced_each: int=37500
    reserve_nodes: int=0  # explicit allowance for unmodeled node expenditure
    risk_threshold: int=0  # integer logit units, not probability
    pol_residual_cap: int=0  # common integer ordering units
    voc_sha256: str | None=None
    risk_sha256: str | None=None
    pol_sha256: str | None=None

    def __post_init__(self):
        for name in ("enable_pol","enable_voc","require_risk"):
            if type(getattr(self,name)) is not bool:
                raise ValueError("explicit boolean switch required")
        for name in ("pilot_nodes","total_nodes","forced_each","reserve_nodes","pol_residual_cap"):
            require_count(getattr(self,name),name)
        if not self.pilot_nodes or not self.forced_each or self.total_nodes<=self.pilot_nodes:
            raise ValueError("invalid root schedule")
        if self.pilot_nodes+2*self.forced_each+self.reserve_nodes>self.total_nodes:
            raise ValueError("nominal plan exceeds budget")
        if type(self.risk_threshold) is not int:
            raise ValueError("integer risk threshold required")
        if self.require_risk and not self.enable_voc:
            raise ValueError("risk gate requires VOC")
        for name,enabled in (("voc_sha256",self.enable_voc),
                             ("risk_sha256",self.require_risk),
                             ("pol_sha256",self.enable_pol)):
            h=getattr(self,name)
            if enabled and (not isinstance(h,str) or len(h)!=64 or
                            any(c not in "0123456789abcdef" for c in h)):
                raise ValueError("enabled component requires pinned model hash: "+name)


@dataclass(frozen=True)
class Decision:
    action: str  # restart, verify_two, delegate_exact, stop
    reason: str
    pilot_nodes: int
    remaining_nodes: int
    search_caps: tuple
    candidates: tuple=()
    voc_scaled: int | None=None
    risk_scaled: int | None=None

    def __post_init__(self):
        if self.action not in ("restart","verify_two","delegate_exact","stop"):
            raise ValueError("unknown decision action")
        if not isinstance(self.reason,str) or not self.reason:
            raise ValueError("decision reason required")
        require_count(self.pilot_nodes,"pilot_nodes")
        require_count(self.remaining_nodes,"remaining_nodes")
        caps=tuple(self.search_caps)
        candidates=tuple(self.candidates)
        for cap in caps:
            require_count(cap,"search cap")
            if not cap:
                raise ValueError("search caps must be positive")
        if sum(caps)>self.remaining_nodes:
            raise ValueError("decision exceeds remaining node budget")
        for name in ("voc_scaled","risk_scaled"):
            value=getattr(self,name)
            if value is not None and type(value) is not int:
                raise TypeError(name+" must be an integer or None")
        if self.action=="verify_two":
            if len(caps)!=2 or caps[0]!=caps[1]:
                raise ValueError("verification requires two equal search caps")
            if (len(candidates)!=2 or any(not isinstance(v,str) or not v for v in candidates)
                    or candidates[0]==candidates[1]):
                raise ValueError("verification requires two distinct moves")
        elif self.action=="restart":
            if len(caps)!=1 or candidates:
                raise ValueError("restart requires one cap and no forced candidates")
        elif caps or candidates:
            raise ValueError("delegation/stop cannot propose a search")
        object.__setattr__(self,"search_caps",caps)
        object.__setattr__(self,"candidates",candidates)

    @property
    def planned_nodes(self):
        return sum(self.search_caps)


@dataclass(frozen=True)
class Candidate:
    uci: str
    stage: int  # lower stage first; caller supplies native priority
    baseline: int  # common integer ordering units
    features: tuple=()

    def __post_init__(self):
        if not isinstance(self.uci,str) or not self.uci:
            raise ValueError("move identity required")
        require_count(self.stage,"stage")
        if type(self.baseline) is not int:
            raise ValueError("integer baseline ordering required")
        object.__setattr__(self,"features",tuple(self.features))


class Controller:
    def __init__(self,config=None,*,voc=None,risk=None,pol=None):
        self.config=Config() if config is None else config
        c=self.config
        for enabled,model,kind,pinned in (
                (c.enable_voc,voc,Policy,c.voc_sha256),
                (c.require_risk,risk,LinearQ,c.risk_sha256),
                (c.enable_pol,pol,LinearQ,c.pol_sha256)):
            if enabled and (not isinstance(model,kind) or fingerprint(model)!=pinned):
                raise ValueError("missing or mismatched frozen model")
        if c.enable_voc:
            if type(voc.threshold) is not int or voc.threshold<0:
                raise ValueError("nonnegative integer VOC threshold required")
            if not isinstance(voc.linear,LinearQ) or len(voc.linear.weights)!=len(FEATURE_NAMES):
                raise ValueError("VOC feature dimension mismatch")
            if voc.utility_kind not in ("root_cp","expected_game_score"):
                raise ValueError("unknown VOC utility scale")
        if c.require_risk and not risk.weights:
            raise ValueError("risk readout requires features")
        if c.enable_pol and (len(pol.weights)<=8 or (len(pol.weights)-8)%4):
            raise ValueError("POL requires 4*rank+8 feature layout")
        self.voc,self.risk,self.pol=voc,risk,pol

    def order(self,candidates,*,exact_boundary=True):
        """Stage-preserving residual ordering. Caller certifies legal moves.

        Default delegates to baseline ordering. If any candidate in a stage
        cannot be scored safely, revert the entire stage to baseline. Do not
        move a TT/capture/quiet candidate across native stages; the caller
        must also isolate any protected singleton priorities within stages.
        Return ordering only, never remove a move or modify a search bound.
        """
        if type(exact_boundary) is not bool:
            raise TypeError("exact_boundary must be boolean")
        rows=tuple(candidates)
        if any(not isinstance(r,Candidate) for r in rows):
            raise TypeError("Candidate records required")
        if len({r.uci for r in rows})!=len(rows):
            raise ValueError("duplicate candidate")
        groups=defaultdict(list)
        for row in rows:
            groups[row.stage].append(row)
        ordered=[]
        fallback=[]
        c=self.config
        for stage,group in sorted(groups.items()):
            scores=[r.baseline for r in group]
            if c.enable_pol and not exact_boundary and c.pol_residual_cap:
                try:
                    trial=[]
                    for r in group:
                        raw=self.pol.evaluate(self.pol.encode(r.features))
                        if type(raw) is not int:
                            raise TypeError("POL output must be an integer")
                        # Caller baseline and cap use pol.output_scale units.
                        trial.append(r.baseline+max(-c.pol_residual_cap,
                                                  min(c.pol_residual_cap,raw)))
                    scores=trial
                except (ArithmeticError,ValueError,TypeError,KeyError):
                    fallback.append(stage)
            ordered.extend(r.uci for r,_ in sorted(zip(group,scores),key=lambda p:-p[1]))
        return {"moves":tuple(ordered),"fallback_stages":tuple(fallback)}

    def allocate(self,pilot,*,legal_moves,exact_boundary=True,
                 risk_features=None,extra_nodes_spent=0):
        """One root decision AFTER a common pilot, before forced/restart arms.

        Exact boundary defaults to True until the caller clears it. This
        delegates to authoritative engine mate/TB/terminal handling.
        Compare E050 opportunity to E050 restart, not uninterrupted search.
        Do not silently change trained forced-search budgets to fit overshoot.
        Unspent reserve is not a measured wall-clock safety margin.
        """
        c=self.config
        if type(exact_boundary) is not bool:
            raise TypeError("exact_boundary must be boolean")
        if not isinstance(pilot,Mapping):
            raise TypeError("pilot mapping required")
        require_count(extra_nodes_spent,"extra_nodes_spent")
        nodes=pilot.get("nodes")
        require_count(nodes,"pilot nodes")
        if isinstance(legal_moves,(str,bytes)):
            raise TypeError("legal_moves must be a collection of move IDs")
        legal_rows=tuple(legal_moves)
        if any(not isinstance(m,str) or not m for m in legal_rows):
            raise ValueError("invalid legal move ID")
        if len(set(legal_rows))!=len(legal_rows):
            raise ValueError("duplicate legal move ID")
        legal=set(legal_rows)
        leader=pilot.get("move")
        available=max(0,c.total_nodes-nodes-extra_nodes_spent-c.reserve_nodes)
        def fallback(reason,v=None,r=None):
            return Decision("restart" if available and legal else "stop",reason,
                            nodes,available,(available,) if available and legal else (),
                            voc_scaled=v,risk_scaled=r)
        if exact_boundary or not legal or pilot.get("mate") is not None:
            return Decision("delegate_exact","authoritative_boundary",nodes,available,())
        if not isinstance(leader,str) or leader not in legal:
            return fallback("invalid_pilot_leader")
        if not available:
            return fallback("budget_exhausted")
        if not c.enable_voc:
            return fallback("voc_disabled")
        if available<2*c.forced_each:
            return fallback("insufficient_actual_budget")
        # The upstream feature extractor must receive the same pilot/schedule
        # as training. Reject malformed telemetry rather than fabricate data.
        try:
            # Freeze the event sequence for both feature extraction and
            # displaced-leader nomination. Do not exhaust a generator twice.
            events=pilot.get("uci_lines",[])
            if not isinstance(events,(list,tuple)):
                raise TypeError("expected a recorded event sequence")
            frozen=[]
            for line in events:
                if not isinstance(line,Mapping):
                    raise TypeError("expected event mapping")
                line=dict(line)
                pv=line.get("pv")
                if pv is not None:
                    if not isinstance(pv,(list,tuple)) or any(
                            not isinstance(m,str) or not m for m in pv):
                        raise ValueError("invalid PV sequence")
                    line["pv"]=tuple(pv)
                    if pv and pv[0] not in legal:
                        raise ValueError("illegal root PV move")
                frozen.append(line)
            pilot=dict(pilot)
            pilot["uci_lines"]=tuple(frozen)
            context=pilot_context(pilot,total_nodes=c.total_nodes,
                                  planned_forced_each=c.forced_each)
        except (ArithmeticError,ValueError,TypeError,KeyError):
            return fallback("invalid_telemetry")
        if not context.eligible:
            return fallback(context.reason)
        challenger=None
        for line in reversed(pilot.get("uci_lines",[])):
            pv=line.get("pv",[])
            if (pv and pv[0]!=leader and type(line.get("cp")) is int
                    and line.get("mate") is None and not line.get("lowerbound")
                    and not line.get("upperbound")):
                challenger=pv[0]
                break
        if challenger not in legal or challenger==leader:
            return fallback("invalid_challenger")
        risk_value=None
        if c.require_risk:
            if risk_features is None:
                return fallback("risk_features_missing")
            flag,risk_value,status=integer_gate(self.risk,risk_features,c.risk_threshold)
            if status!="ok" or type(flag) is not bool or type(risk_value) is not int:
                return fallback("risk_unresolved")
            if not flag:
                return fallback("risk_gate_closed",r=risk_value)
        selected,value,reason=self.voc.decide(context)
        if (type(selected) is not bool or not isinstance(reason,str)
                or (value is not None and type(value) is not int)
                or (selected and (value is None or value<=self.voc.threshold))):
            return fallback("voc_invalid_output",r=risk_value)
        if not selected:
            return fallback("voc_"+reason,v=value,r=risk_value)
        return Decision("verify_two","matched_budget_gate",nodes,available,
                        (c.forced_each,c.forced_each),(leader,challenger),value,risk_value)


def replay_report(decisions,outcomes,*,tolerance=.01):
    """Common-arm offline replay of frozen decisions versus recorded restart.

    Only replay exact matching E050 schedules supplied by the caller.
    The caller must verify root identity, the candidate pair, full recorded
    action, model hashes and resource conditions before pairing these rows.
    Delegate/stop are outside the counterfactual support; no imputation.
    Missing labels, unmatched resources and boundary errors remain visible.
    """
    decisions,outcomes=tuple(decisions),tuple(outcomes)
    if len(decisions)!=len(outcomes):
        raise ValueError("decision/outcome count mismatch")
    if not isfinite(tolerance) or tolerance<0:
        raise ValueError("invalid tolerance")
    if any(not isinstance(d,Decision) for d in decisions):
        raise TypeError("Decision records required")
    check_splits([o.identity for o in outcomes])
    if len({o.identity.split for o in outcomes})>1 or len({o.utility_kind for o in outcomes})>1:
        raise ValueError("one split and utility scale required")
    if len({o.identity.root_id for o in outcomes})!=len(outcomes):
        raise ValueError("one paired observation per root required")
    report=dict(roots=len(decisions),restart=0,verify_two=0,unsupported=0,
                unmatched=0,unresolved=0,boundary_errors=0,invalid_gain=0,
                positive=0,negative=0,zero=0)
    gains=[]
    groups=defaultdict(list)
    for d,o in zip(decisions,outcomes):
        if d.action not in ("restart","verify_two"):
            report["unsupported"]+=1
            continue
        report[d.action]+=1
        if not o.matched("nodes",tolerance):
            report["unmatched"]+=1
            continue
        if d.action=="verify_two" and o.boundary_error:
            report["boundary_errors"]+=1
        try:
            value=o.gain if d.action=="verify_two" else 0.
            if value is None:
                report["unresolved"]+=1
                continue
            if isinstance(value,bool) or not isinstance(value,Real) or not isfinite(value):
                raise ValueError("nonfinite or nonnumeric realized gain")
            exact=Fraction(str(value))
        except (ArithmeticError,ValueError,TypeError):
            report["invalid_gain"]+=1
            report["unresolved"]+=1
            continue
        gains.append(exact)
        groups[o.identity.lineage].append(exact)
        report["positive" if value>0 else "negative" if value<0 else "zero"]+=1
    report["qualified"]=len(gains)
    report["coverage"]=len(gains)/len(decisions) if decisions else None
    # Exact rational aggregation prevents intermediate overflow in sums
    # of finite floats. Convert only the final averages for JSON reporting.
    report["mean_signed_gain"]=float(sum(gains)/len(gains)) if gains else None
    report["lineage_balanced_gain"]=(float(sum(sum(g)/len(g) for g in groups.values())/len(groups))
                                     if groups else None)
    return report


def factorial_switches():
    """Independent draft ablation definitions, not an execution launcher."""
    return (("baseline",False,False,False),
            ("POL",True,False,False),
            ("VOC",False,True,False),
            ("VOC_RISK",False,True,True),
            ("POL_VOC",True,True,False),
            ("POL_VOC_RISK",True,True,True))
