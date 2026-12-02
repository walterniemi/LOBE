"""ACQ-003: frozen depth-24 screening and nested exploration."""
from collections import Counter
import json
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ACQ002B'))
from policy import (select as select_b, execute as execute_b, digest, board_key,
                    GROUPS, A_SHA, LONG, DEPTHS, value, nodes, arm_metrics)

B_SHA='f5b5a34e40fd0dd978c54e4aa0f125d0b30e492148bdc53be30bf047d7975fdc'
SEED='ACQ-003-v1'
THRESHOLD=24
PRIMARY=('fixed','hard_first','depth_select')
ARMS=('fixed','hard_first','hard_audit','depth_select','depth_audit')


def rank(tag,s):
    return digest((SEED+'/'+tag+'/'+s).encode())


def select(c_archive,a_archive,b_archive):
    prior,used_b,audit_b=select_b(c_archive,a_archive)
    if digest(b_archive.read_bytes())!=B_SHA:
        raise ValueError('Expected exact completed ACQ-002B archive '+B_SHA)
    with zipfile.ZipFile(b_archive) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError('ACQ-002B ZIP integrity failure')
        p=json.loads(z.read('acq002b-study-v1/plan.json'))
        if p['roots']!=used_b or p['audit_roots']!=audit_b or any(json.loads(z.read(f'acq002b-study-v1/root-{i:02}.json'))['root']!=r for i,r in enumerate(used_b)):
            raise ValueError('ACQ-002B cohort mismatch')
    with zipfile.ZipFile(a_archive) as z:
        used_a=json.loads(z.read('acq002a-study-v1/plan.json'))['roots']
    with zipfile.ZipFile(c_archive) as z:
        pool=[json.loads(l) for l in z.read('n003c-corpus/roots.jsonl').splitlines() if l.strip()]
    used=prior['roots']+used_a+used_b
    games={r['game'] for r in used}; boards={board_key(r) for r in used}
    fresh=[r for r in pool if r['game'] not in games and board_key(r) not in boards]
    if len(fresh)!=64 or Counter(r['group'] for r in fresh)!=dict.fromkeys(GROUPS,16):
        raise ValueError('Expected 64 unused roots, 16/category')
    buckets={g:sorted((r for r in fresh if r['group']==g),key=lambda r:rank('cohort',r['game']+'/'+r['fen']))[:3] for g in GROUPS}
    rows=[dict(buckets[g][i],source_pool_id=buckets[g][i]['id'],id=f'acq003-{g}-{i+1:02}') for i in range(3) for g in GROUPS]
    audits=sorted((r['id'] for r in rows),key=lambda k:rank('audit',k))[:3]
    return prior,rows,audits


def high(r):
    d=r.get('depth')
    return type(d) is int and d>=THRESHOLD


def execute(arm,moves,cheap,search,*,audit=False,hard_result=None):
    if arm in ('fixed','hard_first','hard_audit'):
        return execute_b(arm,moves,cheap,search,audit=audit,hard_result=hard_result)
    if arm not in ('depth_select','depth_audit') or len(moves)!=2 or len(set(moves))!=2 or set(cheap)!=set(moves):
        raise ValueError('Invalid depth policy request')
    order=sorted(moves,key=lambda m:(not high(cheap[m]),m))
    if arm=='depth_select':
        grades={}; attempts=[]; deferred=[m for m in order if not high(cheap[m])]
        buy=[m for m in order if high(cheap[m])]
    else:
        if hard_result is None or hard_result['arm']!='depth_select':
            raise ValueError('Depth audit requires nested fast-path record')
        grades=dict(hard_result['grades']); attempts=list(hard_result['attempts']); deferred=list(hard_result['deferred'])
        buy=list(deferred) if audit else []
    for m in buy:
        r=search(m,LONG); nodes(r)
        if r.get('move')!=m: raise ValueError('Wrong forced move')
        grades[m]=r; attempts.append(dict(move=m,cap=LONG,report=r))
        if m in deferred: deferred.remove(m)
    return dict(arm=arm,order=order,grades=grades,attempts=attempts,deferred=deferred,
                audit_assigned=bool(audit) if arm=='depth_audit' else False)


def stability(r,m):
    scores={str(d):value(r,m,d) for d in DEPTHS}
    v=list(scores.values())
    return dict(checkpoint_cp=scores,range_cp=max(v)-min(v) if None not in v else None)


def summarize(groups):
    shared=actual=0; rows=[]; totals={a:Counter() for a in ARMS}; keys={a:set() for a in ARMS}; confusion=Counter()
    for g in groups:
        s=sum(nodes(r) for r in g['discovery'].values())+sum(nodes(r) for r in g['cheap'].values())
        shared+=s; actual+=s
        row=dict(root=g['root']['id'],group=g['root']['group'],shared_nodes=s,arms={})
        if len(g['moves'])!=2:
            row['status']='no_pair'; rows.append(row); continue
        for m in g['moves']:
            pred=high(g['cheap'][m]); exact=value(g['arms']['fixed']['grades'][m],m) is not None
            confusion[('high_' if pred else 'low_')+('exact' if exact else 'unresolved')]+=1
        for a in ARMS:
            arm=g['arms'][a]; r=arm_metrics(arm,g['moves'],g['children']); row['arms'][a]=r
            t=totals[a]
            for k in ('exact_d30','board_eligible_values','complete_moves','attempted_moves','searches','deferred_moves','deep_nodes'): t[k]+=r[k]
            keys[a].update(r['value_board_keys'])
            q=r['qualification']; t['qualified_pairs']+=bool(q['direction']); t['small_margin_pairs']+=bool(q['direction'] and abs(q['gap'])<100)
            t['pair_'+q['status']]+=1
            r['value_diagnostics']={m:dict(stability(v,m),board_key=g['children'][m]['board_key'],cheap_depth=g['cheap'][m].get('depth')) for m,v in arm['grades'].items() if value(v,m) is not None}
            t['exact_values_range_gt50']+=sum(x['range_cp'] is not None and x['range_cp']>50 for x in r['value_diagnostics'].values())
        actual+=sum(row['arms'][a]['deep_nodes'] for a in PRIMARY)
        for parent,child in (('hard_first','hard_audit'),('depth_select','depth_audit')):
            p=g['arms'][parent]; c=g['arms'][child]
            if c['attempts'][:len(p['attempts'])]!=p['attempts']: raise ValueError('Nested audit mismatch')
            actual+=row['arms'][child]['deep_nodes']-row['arms'][parent]['deep_nodes']
            row[child+'_restored']=len(c['attempts'])-len(p['attempts'])
        base=row['arms']['fixed']['qualification']['direction']
        for a in ARMS[1:]:
            x=row['arms'][a]['qualification']['direction']
            totals[a]['both_same' if x and x==base else 'opposite' if x and base else 'policy_only' if x else 'fixed_only' if base else 'both_unresolved']+=1
        rows.append(row)
    for a,t in totals.items():
        t['standalone_nodes']=shared+t['deep_nodes']; t['distinct_board_eligible_values']=len(keys[a]); t['fixed_value_boards_retained']=len(keys[a]&keys['fixed'])
    return dict(roots=len(groups),threshold=THRESHOLD,shared_nodes=shared,actual_experiment_nodes=actual,
                fixed_depth_confusion=dict(confusion),arms={a:dict(t) for a,t in totals.items()},rows=rows,
                limitations=['Fixed threshold from development data; fresh roots from same source pool, not opening-family independent.',
                    'Nested audit arms share searches with parents; exact D30 is not truth or training acceptance.',
                    'Audit clusters preassigned; 4-thread cold searches can vary; no fitted correctability or population CI.'])
