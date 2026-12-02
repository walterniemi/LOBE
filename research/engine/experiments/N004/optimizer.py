"""N004 matched optimizer foundation. No automatic training or label acceptance."""
import numpy as np

ARMS=("value","rank","efficiency")


def root_weights(roots, importance):
    """Correct for pair multiplicity, then normalize globally across roots."""
    roots=np.asarray(roots)
    importance=np.asarray(importance,dtype=float)
    if roots.ndim!=1 or importance.shape!=roots.shape or not len(roots):
        raise ValueError("Expected nonempty aligned roots and weights")
    if not np.all(np.isfinite(importance)) or np.any(importance<=0):
        raise ValueError("Unknown/nonpositive ranking weight")
    _, inverse, counts=np.unique(roots,return_inverse=True,return_counts=True)
    # Scaling first preserves the ratios and avoids overflow in the sum.
    adjusted=(importance/importance.max())/counts[inverse]
    return adjusted/adjusted.sum()


def fit(data, arm, initial, *, steps=64, lr=.08, tau=50., max_change=4.,
        regularization=.01):
    """Matched guarded N002-style update; only ranking coefficients differ.

    Data must come from a separately frozen training corpus and acceptance policy.
    All arms use the SAME eligible values and pairs, including efficiency weights.
    """
    if arm not in ARMS or steps<1 or min(lr,tau,max_change)<=0 or regularization<0:
        raise ValueError("Invalid optimizer configuration")
    x=np.asarray(data["x"],dtype=float)
    base=np.asarray(data["base"],dtype=float)
    y=np.asarray(data["y"],dtype=float)
    initial=np.asarray(initial,dtype=float).reshape(-1)
    pairs=np.asarray(data["pairs"],dtype=int)
    sign=np.asarray(data["sign"],dtype=float)
    if x.ndim!=2 or x.shape[1]!=1024 or initial.shape!=(1024,) or not len(x):
        raise ValueError("Expected final-layer design with 1024 columns")
    if (base.shape!=y.shape or base.shape!=(len(x),) or pairs.ndim!=2
            or pairs.shape[1]!=2 or not len(pairs) or sign.shape!=(len(pairs),)
            or not np.all(np.isin(sign,[-1,1])) or np.any(pairs<0) or np.any(pairs>=len(x))
            or np.any(pairs[:,0]==pairs[:,1])):
        raise ValueError("Invalid value or pair labels")
    if not all(np.all(np.isfinite(v)) for v in (x,base,y,initial)):
        raise ValueError("Nonfinite value input")
    roots=np.asarray(data["value_roots"])
    pr=np.asarray(data["pair_roots"])
    if roots.shape!=(len(x),) or pr.shape!=(len(pairs),):
        raise ValueError("Missing root identities")
    left,right=pairs.T
    if not np.all(roots[left]==pr) or not np.all(roots[right]==pr):
        raise ValueError("Cross-root sibling pair")
    vw=root_weights(roots,np.ones(len(x)))
    importance=np.asarray(data["efficiency_weights"],dtype=float)
    ew=root_weights(pr,importance)
    rw=root_weights(pr,np.ones(len(pairs)))
    w=ew if arm=="efficiency" else rw
    diff=x[left]-x[right]
    delta,m,v=(np.zeros(1024) for _ in range(3))
    for step in range(1,steps+1):
        effective=np.clip(np.rint(initial+delta),-128,127)-initial
        pred=base+x@effective
        grad=x.T@(vw*np.clip((pred-y)/tau,-1,1))/tau
        margin=sign*(pred[left]-pred[right])/tau
        rank_grad=diff.T@(-w*sign*np.exp(-np.logaddexp(0,margin)))/tau
        grad+=float(arm!="value")*rank_grad+regularization*delta/len(delta)
        m=.9*m+.1*grad
        v=.999*v+.001*grad*grad
        delta=np.clip(delta-lr*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8),
                      -max_change,max_change)
    return delta.reshape(8,128)
