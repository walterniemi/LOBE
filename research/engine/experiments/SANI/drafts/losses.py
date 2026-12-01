"""Small NumPy objectives for SANI residual/policy experiments.

These are independent draft functions; do not replace the neural track's
frozen N004 training arms. All score perspectives and qualification decisions
are supplied by the caller. No fitting or data access on import.
"""
import numpy as np


def normalized_group_weights(groups,weights=None):
    g=list(groups)
    w=np.ones(len(g)) if weights is None else np.asarray(weights,dtype=float)
    if not g or w.shape!=(len(g),) or not np.all(np.isfinite(w)) or np.any(w<=0):
        raise ValueError("positive finite sample weights required")
    sums={}
    for key,a in zip(g,w):
        sums[key]=sums.get(key,0.)+a
    return np.array([a/sums[key]/len(sums) for key,a in zip(g,w)])


def interval_huber(pred,low,high,weights,*,tau=50.):
    """Huber distance to a CP interval; zero penalty inside it.

    One-sided finite UCI bounds may use +/-inf. Those are search constraints,
    not ground truth. Caller must filter qualification and avoid treating
    unknown intervals as supervision. Returns loss and dL/dpred.
    """
    p,l,h,w=map(lambda a:np.asarray(a,dtype=float),(pred,low,high,weights))
    if p.ndim!=1 or any(a.shape!=p.shape for a in (l,h,w)) or not len(p):
        raise ValueError("shape mismatch")
    if (not np.all(np.isfinite(p)) or not np.all(np.isfinite(w)) or
        np.any(w<0) or not np.isclose(w.sum(),1.) or
        np.any(np.isnan(l)) or np.any(np.isnan(h)) or
        np.any(l>h) or np.any(l==np.inf) or np.any(h==-np.inf) or
        np.any((l==-np.inf)&(h==np.inf)) or not np.isfinite(tau) or tau<=0):
        raise ValueError("invalid intervals or weights")
    residual=(p-np.clip(p,l,h))/tau
    ar=np.abs(residual)
    value=w@np.where(ar<=1.,.5*residual**2,ar-.5)
    return float(value),w*np.clip(residual,-1.,1.)/tau


def pair_logistic(scores,preferred,inferior,weights,*,temperature=50.):
    """Logistic ranking loss with repeated-index-safe gradient."""
    p=np.asarray(scores,float)
    a,b=np.asarray(preferred),np.asarray(inferior)
    w=np.asarray(weights,float)
    if (p.ndim!=1 or not np.all(np.isfinite(p)) or a.ndim!=1 or
        b.shape!=a.shape or w.shape!=a.shape or not len(a) or
        a.dtype.kind not in "iu" or b.dtype.kind not in "iu" or
        np.any(a<0) or np.any(b<0) or np.any(a>=len(p)) or np.any(b>=len(p)) or
        np.any(a==b) or not np.all(np.isfinite(w)) or np.any(w<0) or
        not np.isclose(w.sum(),1.) or not np.isfinite(temperature) or temperature<=0):
        raise ValueError("invalid ranking pairs")
    margin=(p[a]-p[b])/temperature
    loss=float(w@np.logaddexp(0.,-margin))
    d=-w*np.exp(-np.logaddexp(0.,margin))/temperature
    grad=np.zeros_like(p)
    np.add.at(grad,a,d)
    np.add.at(grad,b,-d)
    return loss,grad


def gradient_diagnostics(named_gradients,*,epsilon=1e-12):
    """Cosine and norms only; no automatic gradient manipulation."""
    if epsilon<=0 or not np.isfinite(epsilon):
        raise ValueError("invalid epsilon")
    arrays={k:np.asarray(v,float).reshape(-1) for k,v in named_gradients.items()}
    if len({a.shape for a in arrays.values()})>1 or any(not np.all(np.isfinite(a)) for a in arrays.values()):
        raise ValueError("incompatible gradient vectors")
    norms={k:float(np.linalg.norm(a)) for k,a in arrays.items()}
    pairs={}
    names=list(arrays)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            denom=norms[a]*norms[b]
            pairs[(a,b)]=float(np.clip(arrays[a]@arrays[b]/denom,-1,1)) if denom>epsilon else None
    return {"norms":norms,"cosines":pairs}


def expected_regret(probabilities,utilities):
    """One decision set, normalized policy probabilities, common utility scale.
    Not a WDL calibration function and not a search objective proof.
    """
    p,u=np.asarray(probabilities,float),np.asarray(utilities,float)
    if p.ndim!=1 or p.shape!=u.shape or not len(p) or np.any(p<0) or not np.isclose(p.sum(),1.) or not np.all(np.isfinite(p)) or not np.all(np.isfinite(u)):
        raise ValueError("invalid probability/utility set")
    return float(p@(np.max(u)-u))
