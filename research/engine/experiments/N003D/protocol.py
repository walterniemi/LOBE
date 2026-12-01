"""Frozen N003-D selection and accounting; no chess/engine dependencies."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'N003C'))
from candidate_metrics import ALT_BUDGETS, stable_pair, interval, direction, nodes

ARCHIVE_SHA='f0f252dfe196467a3ad27b4365c79235d1cf674e47ddce284a408360f4eed185'
SEED=20261201
DEPTHS=(26,28,30)
CAP=50_000_000
CHEAP=1_000_000
AUDIT_N=6


def load(path):
    if sha256(path.read_bytes()).hexdigest()!=ARCHIVE_SHA:
        raise ValueError('Expected exact completed N003-C archive SHA-256 '+ARCHIVE_SHA)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError('Archive integrity failure')
        m=json.loads(z.read('n003c-study-v1/manifest.json'))
        raw=z.read('n003c-corpus/roots.jsonl')
        sel=z.read('n003c-corpus/selection.json')
        if (m['schema']!='n003c-v1' or sha256(raw).hexdigest()!=m['pool_sha256']
                or sha256(sel).hexdigest()!=m['selection_sha256'] or len(m['roots'])!=20):
            raise ValueError('N003-C manifest mismatch')
        groups=[json.loads(z.read(f'n003c-study-v1/root-{i:02}.json')) for i in range(20)]
        if [g['root'] for g in groups]!=m['roots']:
            raise ValueError('Root identity mismatch')
    return m,groups


def inventory(groups):
    pairs=[]
    for g in groups:
        root=g['root']['id']; base=set(g['baseline_candidates'])
        members=defaultdict(list)
        for arm,b in [('baseline',None),*((str(t),t) for t in ALT_BUDGETS)]:
            alt=None if b is None else g['alternatives'][str(b)]
            eligible=sorted(m for m in base|({alt['move']} if alt else set())
                            if g['children'][m]['static_candidate'])
            for a,b in combinations(eligible,2):
                members[a,b].append(arm)
        for (a,b),arms in sorted(members.items()):
            p=stable_pair(g['grades'],a,b)
            pairs.append(dict(id=root+'/'+a+'/'+b,root=root,moves=[a,b],group=g['root']['group'],
                              arms=arms,provisional=p))
    if len({p['id'] for p in pairs})!=len(pairs):
        raise ValueError('Duplicate pair identity')
    return sorted(pairs,key=lambda p:p['id'])


def make_plan(groups):
    pairs=inventory(groups)
    pos=[p for p in pairs if p['provisional']]
    unresolved=defaultdict(list)
    for p in pairs:
        if not p['provisional']:
            unresolved[p['root']].append(p)
    if (len(pairs),len(pos),sum(map(len,unresolved.values())))!=(43,16,27):
        raise ValueError('Expected frozen 43/16/27 inventory')
    rng=random.Random(SEED)
    chosen=rng.sample(sorted(unresolved),AUDIT_N)
    audit=[]
    for root in chosen:
        p=rng.choice(unresolved[root])
        audit.append(dict(p,inclusion_probability=AUDIT_N/len(unresolved)/len(unresolved[root])))
    # Spread priority across roots before returning to another pair at a root.
    per=defaultdict(list)
    for p in sorted(pos,key=lambda p:(p['provisional']['min_gap_cp'],p['id'])):
        per[p['root']].append(dict(p,inclusion_probability=1.0))
    priority=[]
    while per:
        order=sorted(per,key=lambda k:(per[k][0]['provisional']['min_gap_cp'],k))
        for k in order:
            priority.append(per[k].pop(0))
            if not per[k]: del per[k]
    # Alternate provisional and audit work while both remain. Shared moves paid once.
    selected=[]
    for i in range(max(len(priority),len(audit))):
        if i<len(priority): selected.append(priority[i])
        if i<len(audit): selected.append(audit[i])
    targets=list(dict.fromkeys(p['root']+'/'+m for p in selected for m in p['moves']))
    return dict(schema='n003d-plan-v1',archive_sha256=ARCHIVE_SHA,seed=SEED,
                inventory=pairs,selected=selected,targets=targets,
                audit_root_population=len(unresolved),audit_pair_population=27,
                cheap_cap=CHEAP,deep_cap=CAP,deep_depths=list(DEPTHS),
                limitation='Frozen development cohort. Bound-derived margins are lower limits, not measured difficulty. No correctability estimator or training acceptance.')


def deep_value(r,move,d):
    ck=r.get('checkpoints',{}).get(str(d),{})
    v=ck.get('report') or {}
    if (r.get('move')!=move or ck.get('status')!='cp' or type(v.get('cp')) is not int
            or v.get('depth')!=d or (v.get('pv') or [None])[0]!=move
            or v.get('mate') is not None or v.get('lowerbound') or v.get('upperbound')):
        return None
    return v['cp']


def deep_pair(a,b,moves):
    gaps=[]
    for d in DEPTHS:
        x,y=deep_value(a,moves[0],d),deep_value(b,moves[1],d)
        if x is None or y is None: return 0,None,'missing_or_bounded'
        gaps.append(x-y)
    if min(gaps)>=25: return 1,gaps[-1],'stable'
    if max(gaps)<=-25: return -1,gaps[-1],'stable'
    return 0,gaps[-1],'no_stable_margin'


def pair_result(p,cheap,deep):
    a,b=p['moves']; keys=[p['root']+'/'+m for m in (a,b)]
    pred=0 if p['provisional'] is None else (1 if p['provisional']['preferred']==a else -1)
    cd,cgap=direction(interval(cheap[keys[0]],a),interval(cheap[keys[1]],b)) if all(k in cheap for k in keys) else (0,None)
    dd,gap,status=deep_pair(deep[keys[0]],deep[keys[1]],[a,b]) if all(k in deep for k in keys) else (0,None,'pending')
    outcome=('pending' if status=='pending' else 'unresolved' if not dd else
             'missed_preference' if not pred else 'confirmed' if dd==pred else 'reversed')
    return dict(p,cheap_direction=cd,cheap_min_gap_cp=cgap,deep_direction=dd,deep_gap_cp=gap,
                deep_status=status,outcome=outcome)


def report(plan,cheap,deep):
    rows=[pair_result(p,cheap,deep) for p in plan['selected']]
    pos=[r for r in rows if r['provisional']]; audit=[r for r in rows if not r['provisional']]
    c=Counter(r['outcome'] for r in pos); a=Counter(r['outcome'] for r in audit)
    # Design-weighted descriptive bounds only after the full audit sample is searched.
    # Unresolved checkpoints could conceal stable preferences, so do not count them as negatives.
    bounds=None
    if all(r['outcome']!='pending' for r in audit):
        w=sum(1/r['inclusion_probability'] for r in audit)
        yes=sum(1/r['inclusion_probability'] for r in audit if r['deep_direction'])
        unknown=sum(1/r['inclusion_probability'] for r in audit if r['deep_status']=='missing_or_bounded')
        bounds=[yes/w,(yes+unknown)/w]
    return dict(cheap_moves=len(cheap),deep_moves=len(deep),planned_moves=len(plan['targets']),
                cheap_nodes=sum(nodes(r) for r in cheap.values()),deep_nodes=sum(nodes(r) for r in deep.values()),
                provisional_outcomes=dict(c),audit_outcomes=dict(a),
                stable_deep_pairs=sum(bool(r['deep_direction']) for r in rows),
                roots_with_stable_pairs=len({r['root'] for r in rows if r['deep_direction']}),
                audit_weighted_sample_fraction_bounds=bounds,rows=rows,
                qualified_production_labels=None,
                limitation='Audit bounds describe the weighted sample, not a confidence interval. Deep stable scores are reference evidence, not ground truth. No fit or strength test.')


def replay_policies(plan,cheap,deep,budget):
    """Complete-vault replay. Reveal only the cost of a purchased deep action.

    No deep scores select work. Adaptive pays for ALL prerequisite 1M grades.
    """
    if type(budget) is not int or budget<0 or set(cheap)!=set(plan['targets']) or set(deep)!=set(plan['targets']):
        raise ValueError('Policy replay requires complete cheap and deep vaults and a nonnegative budget')
    fixed=list(plan['selected']); random.Random(SEED+1).shuffle(fixed)
    priority=plan['selected']
    def rank(p):
        a,b=p['moves']; x,y=(cheap[p['root']+'/'+m] for m in (a,b))
        d,_=direction(interval(x,a),interval(y,b))
        pred=0 if p['provisional'] is None else (1 if p['provisional']['preferred']==a else -1)
        # Illustrative priority only: stable cheap confirmation, then remaining pairs.
        return (0 if d and d==pred else 1 if d else 2,)
    adaptive=sorted(priority,key=rank)
    out={}
    for name,order,setup in [('random',fixed,0),('frozen_priority',priority,0),
                              ('cheap_priority',adaptive,sum(nodes(r) for r in cheap.values()))]:
        spent=setup; bought={}
        if setup>budget:
            out[name]=dict(status='unaffordable_prerequisite',prerequisite_nodes=setup)
            continue
        for k in dict.fromkeys(p['root']+'/'+m for p in order for m in p['moves']):
            if budget-spent<CAP: break
            bought[k]=deep[k]; spent+=nodes(deep[k])
        r=report(plan,{},bought)
        out[name]=dict(status='ok',prerequisite_nodes=setup,total_nodes=spent,budget_exceeded=spent>budget,
                       deep_moves=len(bought),provisional_outcomes=r['provisional_outcomes'],
                       audit_outcomes=r['audit_outcomes'],stable_deep_pairs=r['stable_deep_pairs'],
                       roots_with_stable_pairs=r['roots_with_stable_pairs'],
                       stable_pairs_per_million_nodes=r['stable_deep_pairs']*1e6/spent if spent else None)
    return dict(budget=budget,policies=out,limitation='Development-only counterfactual on preselected 22-pair frame. No independent policy validation. Actual deep costs charged after selection; nominal cap reserved before each action.')
