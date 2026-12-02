"""Read-only development evidence intake for N004/POL. No fitting or acceptance."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import zipfile

DEPTHS=(26,28,30)
MARGIN=25

def digest(b): return sha256(b).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def load(z,n): return json.loads(z.read(n))
def roots(z,prefix):
    return [load(z,n) for n in sorted(z.namelist()) if n.startswith(prefix+'/root-') and n.endswith('.json')]
def exact(report,move,depth):
    if report is None: return None
    r=report.get('checkpoints',{}).get(str(depth),{})
    if r.get('status')!='cp': return None
    v=r.get('report') or {}
    if (type(v.get('cp')) is not int or v.get('depth')!=depth or v.get('mate') is not None
            or v.get('lowerbound') or v.get('upperbound') or not v.get('pv') or v['pv'][0]!=move):
        raise ValueError('invalid exact checkpoint')
    if report.get('move')!=move: raise ValueError('forced move mismatch')
    return v['cp']

def build(paths):
    archives={k:zipfile.ZipFile(p) for k,p in paths.items()}
    hashes={k:digest(p.read_bytes()) for k,p in paths.items()}
    try:
        for z in archives.values():
            if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())): raise ValueError('archive integrity')
        c=archives['c']; d=archives['d']; dp=load(d,'n003d-study-v1/plan.json')
        if dp['archive_sha256']!=hashes['c']: raise ValueError('N003C link mismatch')
        cg={g['root']['id']:g for g in roots(c,'n003c-study-v1')}
        dr={}
        for n in sorted(d.namelist()):
            if n.startswith('n003d-study-v1/deep-') and n.endswith('.json'):
                r=load(d,n)
                if r['stage']!='deep' or r['target'] in dr: raise ValueError('duplicate deep target')
                dr[r['target']]=r['report']
        if set(dr)!=set(dp['targets']): raise ValueError('incomplete N003D')
        candidates=[]; pairs=[]; seen_roots={}; seen_games={}; source_models={}
        def consume(g,primary,alternatives,selected,free,cohort,plan):
            root=g['root']; rid=root['id']; game=root['game']; key=' '.join(root['fen'].split()[:4])
            if rid in seen_roots or key in seen_roots.values() or game in seen_games: raise ValueError('duplicate root or source game')
            seen_roots[rid]=key;seen_games[game]=rid
            source_models[cohort]={'engine_sha256':plan['full_sha256'],'net_sha256':plan['net_sha256'],'plan_sha256':digest(canonical(plan))}
            local={}
            for move,rep in sorted(primary.items()):
                child=g['children'][move]; fen=child['fen']; board=' '.join(fen.split()[:4]); eligible=not child['in_check'] and not child['terminal']
                cp=[exact(rep,move,t) for t in DEPTHS]
                observed={digest(canonical(r)):exact(r,move,30) for r in alternatives.get(move,[]) if r is not None}
                observed={k:v for k,v in observed.items() if v is not None}
                row=dict(id=rid+'/'+move,root_id=rid,game=game,group=root['group'],split='development',cohort=cohort,
                         root=root,move=move,child_fen=fen,board_key=board,board_eligible=eligible,
                         checkpoints_parent_cp=cp,d30_child_stm_cp=-cp[-1] if cp[-1] is not None else None,
                         checkpoint_range_cp=max(cp)-min(cp) if None not in cp else None,
                         exact_d30_repeat_scores=observed,repeat_range_cp=max(observed.values())-min(observed.values()) if len(observed)>1 else None,
                         primary_nodes=rep['nodes'] if rep is not None else None,archive_sha256=hashes[cohort],
                         primary_report_sha256=digest(canonical(rep)) if rep is not None else None,
                         production_accepted=False)
                candidates.append(row);local[move]=row
            for a,b in selected:
                if a not in local or b not in local: raise ValueError('missing sibling')
                x,y=local[a],local[b]; va,vb=x['checkpoints_parent_cp'],y['checkpoints_parent_cp']
                gap=[u-v if u is not None and v is not None else None for u,v in zip(va,vb)]
                sign=1 if None not in gap and min(gap)>=MARGIN else -1 if None not in gap and max(gap)<=-MARGIN else 0
                preferred=a if sign==1 else b if sign==-1 else None
                inferior=b if sign==1 else a if sign==-1 else None
                # Only a descriptive search observation, NOT a native ordering score or trained weight.
                first=None
                if preferred:
                    for line in free.get('uci_lines',[]):
                        if line.get('pv',[None])[:1]==[preferred] and type(line.get('nodes')) is int and type(line.get('cp')) is int and not line.get('lowerbound') and not line.get('upperbound') and line.get('mate') is None:
                            first=line['nodes'];break
                pairs.append(dict(root_id=rid,game=game,cohort=cohort,moves=[a,b],direction=sign,
                                  checkpoint_gap_cp=gap,preferred=preferred,inferior=inferior,
                                  both_board_eligible=x['board_eligible'] and y['board_eligible'],
                                  free_final_move=free.get('move'),free_nodes=free.get('nodes'),
                                  first_exact_preferred_leader_nodes=first,
                                  known_inferior_selected=bool(inferior and free.get('move')==inferior),
                                  efficiency_weight=None,production_accepted=False))
        for rid in sorted({r['root'] for r in dp['selected']}):
            g=cg[rid]; primary={k.split('/')[-1]:r for k,r in dr.items() if k.rsplit('/',1)[0]==rid}
            consume(g,primary,{m:[r] for m,r in primary.items()},[r['moves'] for r in dp['selected'] if r['root']==rid],g['reference'],'d',dp)
        for cohort,prefix in [('a','acq002a-study-v1'),('b','acq002b-study-v1'),('three','acq003-study-v1')]:
            z=archives[cohort]; plan=load(z,prefix+'/plan.json')
            for field,source in [('archive_sha256','c'),('c_archive_sha256','c'),('a_archive_sha256','a'),('b_archive_sha256','b')]:
                if field in plan and plan[field]!=hashes[source]:raise ValueError('historical link mismatch: '+field)
            expected={r['id']:r for r in plan['roots']}; gs=roots(z,prefix)
            if len(gs)!=len(expected):raise ValueError('incomplete ACQ roots')
            for g in gs:
                if expected.pop(g['root']['id'])!=g['root']:raise ValueError('root mismatch')
                moves=g['moves']; grades=g['deep'] if cohort=='a' else {k:v['grades'] for k,v in g['arms'].items()}
                chosen=grades['30000000' if cohort=='a' else 'fixed']
                primary={m:chosen.get(m) for m in moves}
                consume(g,primary,{m:[v[m] for v in grades.values() if m in v] for m in moves},[moves],g['discovery']['free'],cohort,plan)
        counts=Counter(r['board_key'] for r in candidates)
        for r in candidates:r['duplicate_board']=counts[r['board_key']]>1
        vals=[r for r in candidates if r['board_eligible'] and r['d30_child_stm_cp'] is not None and not r['duplicate_board']]
        qualified=[p for p in pairs if p['direction']]
        return dict(schema='n004-pol-development-intake-v1',archives=hashes,source_models=source_models,
                    summary=dict(roots=len(seen_roots),candidates=len(candidates),selected_pairs=len(pairs),
                                 exact_board_eligible_unique_values=len(vals),qualified_ranking_pairs=len(qualified),
                                 board_eligible_qualified_pairs=sum(p['both_board_eligible'] for p in qualified),
                                 qualified_roots=len({p['root_id'] for p in qualified}),
                                 selected_known_inferior=sum(p['known_inferior_selected'] for p in qualified),
                                 production_labels=0),candidates=candidates,pairs=pairs,
                    limitations=['Development only; historical cohorts are not confirmation holdout.',
                                 'Primary grade frozen to N003D or fixed 30M; alternate arms are diagnostics only.',
                                 'Exact D30 is not calibrated static value supervision. No native parity, legal replay, opening-family split or fit.',
                                 'Unknown efficiency weights remain null; no automatic acceptance or training.'])
    finally:
        for z in archives.values():z.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('c','d','a','b','three'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    data=build({k:getattr(a,k) for k in ('c','d','a','b','three')})
    with a.out.open('x') as f:json.dump(data,f,indent=2,allow_nan=False)
    print(json.dumps(data['summary'],indent=2))
if __name__=='__main__':main()
