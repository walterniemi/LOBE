"""N011: representative replay and preservation diagnostics for N004.

No automatic model selection or training. Construct root-balanced replay
weights and compare the actual exported model against N0 on an untouched
representative cohort. Keep training and evaluation replay strictly separate.
"""
import numpy as np


def replay_weights(buckets, games, *, uniform_fraction=.5):
    """Blend empirical game-balanced mass with uniform occupied-bucket mass.

    Equal game mass inside the empirical component, equal occupied bucket mass
    inside the balanced component. Within a bucket, each represented game
    has equal mass regardless of number of positions. Empty buckets stay empty.
    """
    b=np.asarray(buckets)
    g=np.asarray(games)
    if (b.ndim!=1 or g.shape!=b.shape or not len(b)
            or not np.all(np.isin(b,np.arange(8))) or not 0<=uniform_fraction<=1):
        raise ValueError("Invalid replay identities or mixing fraction")
    _,inv,n=np.unique(g,return_inverse=True,return_counts=True)
    empirical=1/n[inv]/len(n)
    balanced=np.zeros(len(b))
    occupied=np.unique(b)
    for bucket in occupied:
        mask=b==bucket
        _,ix,c=np.unique(g[mask],return_inverse=True,return_counts=True)
        balanced[mask]=1/c[ix]/len(c)/len(occupied)
    return (1-uniform_fraction)*empirical+uniform_fraction*balanced


def preservation_loss(x, original, effective_delta, weights, tau=50.):
    """Weighted Huber anchor to frozen N0; returns scalar and exact proxy gradient.

    x contains leaf-STM CP sensitivities from the N002 final-layer design.
    original is N0 CP, not a teacher label. Integer-forward STE may supply
    effective_delta; no claim this differentiates actual Stockfish search.
    """
    x=np.asarray(x,dtype=float)
    original=np.asarray(original,dtype=float)
    d=np.asarray(effective_delta,dtype=float).reshape(-1)
    w=np.asarray(weights,dtype=float)
    if (x.ndim!=2 or x.shape[1]!=1024 or d.shape!=(1024,)
            or original.shape!=(len(x),) or w.shape!=(len(x),) or not len(x)
            or not all(np.all(np.isfinite(a)) for a in (x,original,d,w))
            or np.any(w<0) or not np.isclose(w.sum(),1.) or not np.isfinite(tau) or tau<=0):
        raise ValueError("Invalid preservation dataset")
    # Original predictions cancel algebraically; retain argument for shape/identity validation.
    err=(x@d)/tau
    abs_err=np.abs(err)
    loss=float(w@np.where(abs_err<=1.,.5*err*err,abs_err-.5))
    grad=x.T@(w*np.clip(err,-1.,1.))/tau
    return loss,grad


def drift_report(n0,candidate,buckets,games):
    """Native-evaluated replay drift, not a measure of true chess accuracy."""
    a,b=np.asarray(n0,dtype=float),np.asarray(candidate,dtype=float)
    if a.shape!=b.shape or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("Invalid native evaluation arrays")
    w=replay_weights(buckets,games)
    if a.shape!=w.shape:
        raise ValueError("Replay metadata mismatch")
    shift=b-a
    return dict(positions=len(a),games=len(set(games)),
                weighted_mae=float(w@abs(shift)),max_abs_cp=float(max(abs(shift))),
                mean_shift_cp=float(w@shift),over_50cp=int(np.sum(abs(shift)>50)),
                by_bucket={str(i):dict(n=int(np.sum(np.asarray(buckets)==i)),
                    mae=float(np.mean(abs(shift[np.asarray(buckets)==i])))
                    if np.any(np.asarray(buckets)==i) else None) for i in range(8)})
