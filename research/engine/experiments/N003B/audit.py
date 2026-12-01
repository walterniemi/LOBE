"""N003-B: read-only ranking evidence audit on a frozen N003 snapshot."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import zipfile

TIERS = (50000, 200000, 1000000)
GAP = 25


def interval(r):
    """None endpoint means unbounded, None interval means unavailable."""
    cp = r.get('cp')
    lo, hi = r.get('lowerbound'), r.get('upperbound')
    if not r.get('score_reported') or type(cp) is not int or r.get('mate') is not None or (lo and hi):
        return None
    return (None if hi else cp, None if lo else cp)


def preference(a, b, exact_only=False):
    x, y = interval(a), interval(b)
    if x is None or y is None or (exact_only and (x[0] != x[1] or y[0] != y[1])):
        return 0, None
    if x[0] is not None and y[1] is not None and x[0]-y[1] >= GAP:
        return 1, x[0]-y[1]
    if y[0] is not None and x[1] is not None and y[0]-x[1] >= GAP:
        return -1, y[0]-x[1]
    return 0, None


def deep_direction(a, b):
    gaps = []
    for d in ('26','28','30'):
        x, y = (r.get('checkpoints', {}).get(d, {}) for r in (a,b))
        if x.get('status') != 'cp' or y.get('status') != 'cp':
            return 0
        u,v = (r.get('report',{}).get('cp') for r in (x,y))
        if type(u) is not int or type(v) is not int:
            return 0
        gaps.append(u-v)
    return 1 if min(gaps)>=GAP else -1 if max(gaps)<=-GAP else 0


def load(path):
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != len(set(z.namelist())) or z.testzip() is not None:
            raise ValueError('Duplicate ZIP members or CRC failure')
        raw=z.read('n003-corpus/roots.jsonl')
        sel=z.read('n003-corpus/selection.json')
        selection=json.loads(sel)
        manifest=json.loads(z.read('n003-study-v2/manifest.json'))
        rows=[json.loads(l) for l in raw.splitlines() if l.strip()]
        if (manifest['schema']!='n003-calibration-v2' or manifest['tiers']!=list(TIERS)
            or sha256(raw).hexdigest()!=manifest['roots_sha256']
            or sha256(raw).hexdigest()!=selection['roots_sha256']
            or sha256(sel).hexdigest()!=manifest['selection_sha256']
            or len(rows)!=100 or len({r['id'] for r in rows})!=100
            or len({r['game'] for r in rows})!=100
            or sum(r['deep_audit'] for r in rows)!=20):
            raise ValueError('Frozen corpus or manifest mismatch')
        groups=[]
        for i,row in enumerate(rows):
            name=f'n003-study-v2/group-{i:03}.json'
            if name not in z.namelist():
                continue
            g=json.loads(z.read(name))
            if g['root']!=row or ('deep' in g)!=row['deep_audit']:
                raise ValueError('Group identity mismatch: '+name)
            for t in TIERS:
                grades=g['tiers'][str(t)]
                if set(grades)!=set(g['candidates']) or any(r['move']!=m for m,r in grades.items()):
                    raise ValueError('Forced candidate mismatch: '+name)
            if not set(g['candidates'])<=set(g['children']):
                raise ValueError('Missing child record: '+name)
            groups.append(g)
        if sum(n.startswith('n003-study-v2/group-') and n.endswith('.json') for n in z.namelist())!=len(groups):
            raise ValueError('Unexpected group filenames')
    return manifest,groups


def assess(rows, field):
    count=Counter()
    for r in rows:
        pred=r[field]
        truth=r['deep_direction']
        count['pairs']+=1
        count['audit_pairs']+=int(r['audit'])
        count['reference_qualified']+=bool(truth)
        count['predicted']+=bool(pred)
        if truth:
            count['correct' if pred==truth else 'incorrect' if pred else 'abstain']+=1
        elif pred:
            count['predicted_without_qualified_reference']+=1
    keys=('pairs','audit_pairs','reference_qualified','predicted','correct','incorrect','abstain','predicted_without_qualified_reference')
    out={k:count[k] for k in keys}
    n=count['correct']+count['incorrect']
    out['direction_accuracy']=count['correct']/n if n else None
    out['qualified_root_count']=len({r['root'] for r in rows if r['deep_direction']})
    return out


def analyze(groups):
    pairs=[]
    estimates=0
    child_keys=set()
    value_keys=set()
    position_keys=set()
    value_positions=set()
    forced={str(t):0 for t in TIERS}
    screen=discovery=deep_nodes=0
    candidate_counts=Counter()
    for g in groups:
        pid=g['root']['id']
        candidate_counts[len(g['candidates'])]+=1
        screen+=sum(r['nodes'] for r in g['screen'].values())
        discovery+=g['candidate_reference']['nodes']
        deep=g.get('deep',{}).get('forced',{})
        if deep:
            deep_nodes+=g['deep']['reference']['nodes']+sum(r['nodes'] for r in deep.values())
        eligible=sorted(m for m,c in g['children'].items() if c['static_eligible'])
        for m in eligible:
            child_keys.add((pid,m))
            key=' '.join(g['children'][m]['child_fen'].split()[:4])
            position_keys.add(key)
            for t in TIERS:
                x=interval(g['tiers'][str(t)].get(m,{}))
                if x is not None and x[0]==x[1]:
                    estimates+=1
                    value_keys.add((pid,m))
                    value_positions.add(key)
        for t in TIERS:
            forced[str(t)]+=sum(r['nodes'] for r in g['tiers'][str(t)].values())
        for a,b in combinations(eligible,2):
            truth=deep_direction(deep.get(a,{}),deep.get(b,{}))
            for t in TIERS:
                grades=g['tiers'][str(t)]
                x,y=(grades.get(m,{}) for m in (a,b))
                e,_=preference(x,y,True)
                p,gap=preference(x,y)
                pairs.append(dict(root=pid,group=g['root']['group'],moves=[a,b],tier=t,
                    audit='deep' in g,deep_direction=truth,exact=e,bound=p,minimum_gap_cp=gap))
    tiers={}
    for t in TIERS:
        rs=[r for r in pairs if r['tier']==t]
        extra=[r for r in rs if r['bound'] and not r['exact']]
        tiers[str(t)]=dict(exact=assess(rs,'exact'),bound=assess(rs,'bound'),
                          additional=assess(extra,'bound'))
    # Adjacent-tier agreement on the SAME pair, with no missing-evidence imputation.
    agreements={}
    for t0,t1 in zip(TIERS,TIERS[1:]):
        early={(r['root'],tuple(r['moves'])):r for r in pairs if r['tier']==t0}
        late=[r for r in pairs if r['tier']==t1]
        agreeing=[r for r in late if r['bound'] and r['bound']==early[(r['root'],tuple(r['moves']))]['bound']]
        reversing=[r for r in late if r['bound'] and r['bound']==-early[(r['root'],tuple(r['moves']))]['bound']]
        agreements[f'{t0}-{t1}']=dict(agree=assess(agreeing,'bound'),reverse=assess(reversing,'bound'),
                                        other_or_unresolved=len(late)-len(agreeing)-len(reversing))
    total=screen+discovery+sum(forced.values())+deep_nodes
    return dict(schema='n003b-v1',roots=len(groups),deep_roots=sum('deep' in g for g in groups),
        minimum_gap_cp=GAP,candidate_count_histogram=dict(sorted(candidate_counts.items())),
        static_eligible_root_move_children=len(child_keys),static_eligible_board_keys=len(position_keys),
        provisional_value_estimates=estimates,distinct_root_move_value_examples=len(value_keys),
        distinct_value_board_keys=len(value_positions),screen_nodes=screen,discovery_nodes=discovery,
        forced_nodes=forced,deep_nodes=deep_nodes,total_search_nodes=total,
        distinct_value_examples_per_million_total_nodes=len(value_keys)*1e6/total if total else None,
        tiers=tiers,adjacent_tier_agreement=agreements,pair_rows=pairs,production_acceptance=None,
        limitation='Exploratory search-report intervals, not proven chess values. Pairs and tiers within roots are dependent. Board keys omit clocks/history; no label merging. Missing deep evidence is not accuracy.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    manifest,groups=load(a.archive)
    report=analyze(groups)
    report['source_manifest']=manifest
    report['archive_sha256']=sha256(a.archive.read_bytes()).hexdigest()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write('\n')
    print(f"Analyzed {report['roots']} roots, {report['deep_roots']} audited; saved {a.out}")


if __name__=='__main__':
    main()
