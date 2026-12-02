"""Error-focused development fit; same final-layer capacity for all three arms."""
import numpy as np

ARMS=('value','rank','corrective')


def assemble(rows, pairs):
    """Parent-side targets and design; drop duplicate child boards before fitting."""
    from collections import Counter
    counts=Counter(r['board_key'] for r in rows)
    rows=[r for r in rows if counts[r['board_key']]==1]
    if len({r['id'] for r in rows})!=len(rows): raise ValueError('Duplicate example identity')
    index={r['id']:i for i,r in enumerate(rows)}
    x=np.zeros((len(rows),1024)); base=[]; target=[]; roots=[]
    for i,r in enumerate(rows):
        h=np.asarray(r['hidden'],dtype=float); b=r['bucket']; scale=r['scale']
        if type(b) is not int or not 0<=b<8 or h.shape!=(128,) or not np.all(np.isfinite(h)) or not np.isfinite(scale) or scale<=0:
            raise ValueError('Invalid frozen features')
        x[i,b*128:(b+1)*128]=-scale*(600/16384)*h
        base.append(r['base']); target.append(r['target']); roots.append(r['root'])
    ps=[]; signs=[]; pr=[]; weights=[]; evidence=[]; seen=set()
    for p in pairs:
        a,b=p['ids']; s=p['sign']
        if a not in index or b not in index: continue
        if s not in (-1,1) or a==b: raise ValueError('Invalid preference')
        i,j=index[a],index[b]
        if roots[i]!=roots[j] or roots[i]!=p['root']: raise ValueError('Cross-root preference')
        k=tuple(sorted((a,b)))
        if k in seen: raise ValueError('Duplicate pair')
        seen.add(k)
        wrong_static=s*(base[i]-base[j])<=0
        inferior=b if s>0 else a
        # Only observed selection of the qualified inferior sibling counts.
        wrong_search=inferior in p['selected_ids']
        w=4.0 if wrong_static or wrong_search else 1.0
        ps.append((i,j)); signs.append(s); pr.append(p['root']); weights.append(w)
        evidence.append(dict(ids=[a,b],wrong_static=bool(wrong_static),wrong_search=bool(wrong_search),weight=w))
    if not rows or not ps: raise ValueError('No matched training data')
    data=dict(x=x,base=np.asarray(base),y=np.asarray(target),value_roots=np.asarray(roots),pairs=np.asarray(ps,dtype=int),sign=np.asarray(signs),pair_roots=np.asarray(pr),efficiency_weights=np.asarray(weights))
    return data,rows,evidence


def fit_all(data,initial,fit):
    # Reuse the guarded optimizer. Its weighted rank slot is an error-focus
    # ablation here, NOT the original N004 efficiency objective.
    return {name:fit(data,slot,initial) for name,slot in zip(ARMS,('value','rank','efficiency'))}
