"""ISA-001 learning reference. NumPy; explicit fit calls only.

Train a residual over an unchanged evaluator with signed factorized pair
channels. All labels must be root/position perspective aligned by the caller.
This is not NNUE training or a network export. Dataset stays caller-owned.
"""
from dataclasses import dataclass
import numpy as np
from .isa001 import ISA
from .evidence import Identity, require_development


@dataclass(frozen=True)
class Example:
    identity: Identity
    active: tuple[int,...]
    baseline_cp: float
    target_cp: float
    weight: float = 1.


@dataclass
class RelationalModel:
    embedding: np.ndarray
    readout: np.ndarray
    bias: float
    max_active: int

    def predict(self, active, baseline=0.):
        ids=checked_ids(active,len(self.embedding),self.max_active)
        rows=self.embedding[ids]
        z=rows.sum(axis=0)
        g=.5*(z*z-(rows*rows).sum(axis=0))
        return float(baseline+self.bias+self.readout@g)

    def integer_export(self, feature_scale, readout_scale):
        if any(not np.isfinite(v) or v<=0 for v in (feature_scale,readout_scale)):
            raise ValueError("positive finite scales required")
        phi=np.rint(self.embedding*feature_scale)
        w=np.rint(self.readout*readout_scale)
        if not np.all(np.isfinite(phi)) or not np.all(np.isfinite(w)):
            raise OverflowError("nonfinite integer export")
        model=ISA(tuple(tuple(int(v) for v in row) for row in phi),
                  tuple(int(v) for v in w),self.max_active)
        return model,feature_scale**2*readout_scale,self.bias


def checked_ids(active, n, s):
    a=tuple(active)
    if len(a)>s or any(type(i) is not int or not 0<=i<n for i in a):
        raise ValueError("invalid active features")
    return np.asarray(a,dtype=np.int64)


def objective_and_gradient(model, examples, *, huber_cp=50., l2=1e-4):
    """Root-lineage-balanced Huber loss on CP residuals, analytic derivatives.

    Counts repeated feature IDs correctly using np.add.at.
    Output is in CP; objective uses dimensionless residual / Huber scale.
    Signed readout supports indefinite interactions. No search differentiation.
    """
    if not examples or not np.isfinite(huber_cp) or huber_cp<=0 or not np.isfinite(l2) or l2<0:
        raise ValueError("invalid objective")
    E,w=model.embedding,model.readout
    gE=np.zeros_like(E)
    gw=np.zeros_like(w)
    gb=0.
    loss=0.
    groups={}
    for e in examples:
        if any(not np.isfinite(v) for v in (e.baseline_cp,e.target_cp,e.weight)) or e.weight<=0:
            raise ValueError("invalid label or weight")
        groups[e.identity.lineage]=groups.get(e.identity.lineage,0.)+e.weight
    for e in examples:
        weight=e.weight/groups[e.identity.lineage]/len(groups)
        ids=checked_ids(e.active,len(E),model.max_active)
        rows=E[ids]
        z=rows.sum(axis=0)
        pair=.5*(z*z-(rows*rows).sum(axis=0))
        pred=e.baseline_cp+model.bias+w@pair
        err=(pred-e.target_cp)/huber_cp
        loss+=weight*(.5*err*err if abs(err)<=1 else abs(err)-.5)
        d=weight*float(np.clip(err,-1,1))/huber_cp
        # d/d phi_i [sum_{j<k} phi_j * phi_k] = z - phi_i.
        np.add.at(gE,ids,d*(z[None,:]-rows)*w[None,:])
        gw+=d*pair
        gb+=d
    loss+=.5*l2*(np.sum(E*E)+np.sum(w*w))
    return float(loss),(gE+l2*E,gw+l2*w,gb)


def fit(examples, n_features, *, rank=8, max_active=32, epochs=50,
        lr=.05, huber_cp=50., l2=1e-4, seed=1):
    require_development([e.identity for e in examples])
    if min(n_features,rank,max_active)<=0 or epochs<0 or not np.isfinite(lr) or lr<=0:
        raise ValueError("invalid fit options")
    rng=np.random.default_rng(seed)
    model=RelationalModel(rng.normal(0,.1,(n_features,rank)),
                          rng.normal(0,.1,rank),0.,max_active)
    losses=[]
    for _ in range(epochs):
        loss,(dE,dw,db)=objective_and_gradient(model,examples,huber_cp=huber_cp,l2=l2)
        losses.append(loss)
        model.embedding-=lr*dE
        model.readout-=lr*dw
        model.bias-=lr*db
        if not np.isfinite(model.bias) or not np.all(np.isfinite(model.embedding)) or not np.all(np.isfinite(model.readout)):
            raise FloatingPointError("nonfinite model")
    return model,losses


def quantization_report(model, examples, feature_scale, readout_scale):
    integer,scale,bias=model.integer_export(feature_scale,readout_scale)
    diff=[]
    for e in examples:
        pred=e.baseline_cp+bias+integer.state(e.active).score()/scale
        diff.append(pred-model.predict(e.active,e.baseline_cp))
    return {"positions":len(diff),"mean_abs_cp":float(np.mean(np.abs(diff))) if diff else None,
            "max_abs_cp":max(map(abs,diff),default=None),
            "signed_widths":integer.signed_widths()}
