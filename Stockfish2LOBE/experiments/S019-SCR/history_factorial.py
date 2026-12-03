"""Exact offline plan scaling and complete-factorial attribution for S019-H2B/H3."""
from fractions import Fraction
from itertools import combinations
from math import factorial
from collections import defaultdict
import hashlib
import json
import zipfile
import re

H1_SHA = '6ac185f246e70d8bbb19c99f2581c826a5177a3c38964172f76fcc6f6a361185'
ENGINE = 'a43b4ce9aa1bfefb6f248259203f36e4729f1987'
NET = '1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'
H_SHA = '72336f323575712a85cba08cc6f305d899bbdcea1298deed948f7353c61acd5c'
REF_SHA = 'da9fa4db18155ca0cfca3354f2c1187f9d62334e0a9deb68f5b443e8d0e6ff82'
OLD = {0:'ZERO',1:'M',2:'L',4:'C',8:'P',7:'noP',11:'noC',13:'noL',14:'noM',15:'ALL'}
PAIRS = (3,5,6,9,10,12)
STRENGTHS = (25,50,75,150,200)
BITS = (1,2,4,8)
BOUNDS = {1:7183,2:7183,3:30000,4:8192}
FIELDS = ('table','context','a','b','before','bonus','after')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def trunc(n, d):
    return (abs(n)//d) * (-1 if n<0 else 1)


def scale_plan(case, percent):
    require(type(percent) is int and 0<=percent<=200, 'Invalid strength')
    out = dict(case)
    ops = []
    seen = {}
    for i, op in enumerate(case['mutations']):
        require(op['seq']==i and all(type(op[f]) is int for f in FIELDS), 'Operation identity')
        key = tuple(op[f] for f in FIELDS[:4])
        # The frozen H1 cohort has one operation per table. Reject duplicates
        # rather than implicitly changing the meaning of a scaled sequence.
        require(key not in seen and op['table'] not in seen.values(), 'Duplicate table or coordinate')
        seen[key] = op['table']
        d = BOUNDS[op['table']]
        v = op['before']
        b = max(-d,min(d,op['bonus']))
        require(-d<=v<=d and op['after']==v+b-trunc(v*abs(b),d), 'Original arithmetic')
        x = dict(op)
        x['bonus'] = trunc(op['bonus']*percent,100)
        b = max(-d,min(d,x['bonus']))
        x['after'] = v+b-trunc(v*abs(b),d)
        ops.append(x)
    out['mutations'] = ops
    return out


def signature(raw):
    lines = raw.decode('utf-8',errors='replace').splitlines()
    best = [x for x in lines if x.startswith('bestmove ')]
    require(len(best)==1,'Missing bestmove')
    return {'bestmove':best[0],'infos':[re.sub(r'\b(?:time|nps)\s+\d+\s*','',x).strip()
            for x in lines if x.startswith('info depth ') and ' score ' in x]}


def load_frozen(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==H1_SHA,'Frozen H1 archive hash')
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'ZIP integrity')
        m = json.loads(z.read('manifest.json'))
        require(m['status']=='completed' and m['source']==ENGINE and m['network_sha256']==NET
                and m['history_sha256']==H_SHA and m['referee_sha256']==REF_SHA and m['h1_equivalent']
                and m['h2_started'] and not m['smoke'] and m['threads']==1 and m['hash_mib']==32
                and m['cases']==61,'Frozen provenance')
        cases = json.loads(z.read('schedule.json'))
        rows = [json.loads(x) for x in z.read('positions.jsonl').splitlines()]
        records = {(x['case'],x['arm']):x for x in m['results']}
        require(len(cases)==len({c['case'] for c in cases})==61 and len(records)==len(m['results'])==732,'Population')
        require(sum(c['budget'] for c in cases)==13850000,'Budget population')
        require(len(m['equivalence'])==61 and all(all(x[k] for k in ('same_best','same_trace','same_nodes')) for x in m['equivalence']),'H1 equivalence')
        for c in cases:
            k=c['case']; p=records[k,'P0']; b=records[k,'B']
            require(p['best']==c['baseline'] and scale_plan(c,100)==c,'Baseline or journal')
            require([x['table'] for x in c['mutations']] in ([],[1,2,3,4]),'Journal table order')
            def sig(arm): return signature(z.read(f'c{k:03}-{arm}.uci.txt'))
            require(sig('P0')==sig('ZERO') and sig('B')==sig('ALL'),'Archived trace equivalence')
            require(p['summary']['nodes']==records[k,'ZERO']['summary']['nodes'] and b['summary']['nodes']==records[k,'ALL']['summary']['nodes'],'Archived node equivalence')
            for mask,arm in OLD.items():
                x=records[k,arm]; j=x['transaction']
                expected=[{f:v[f] for f in ('seq',*FIELDS)} for v in c['mutations'] if mask&(1<<(v['table']-1))]
                raw=z.read(f'c{k:03}-{arm}.stderr.txt').decode().splitlines()
                ops=[{a:int(b) for a,b in (s.split('=',1) for s in line.split()[1:])} for line in raw if line.startswith('LOBE_H1_MUT ')]
                require(x['mask']==mask and x['id']==c['id'] and x['budget']==c['budget'] and x['baseline']==c['baseline']
                        and x['provenance']['original']==p['provenance']['original'] and x['summary']['fired']==0
                        and x['mutations']==ops==expected and j['parsed']==j['attempted']==j['validated']==1
                        and j['mask']==mask and j['count']==len(c['mutations']) and j['applied']==len(expected)
                        and j['changed']==sum(v['before']!=v['after'] for v in expected)
                        and j['nodes_before']==j['nodes_after']==c['event']['before']
                        and j['stop_before']==j['stop_after']==p['provenance']['original']['stop_after']
                        and j['score']==c['event']['original'] and sig(arm)['bestmove'].split()[1]==x['best'],'Archived transaction')
        return m,rows,cases,records


def attribution(values):
    require(set(values)==set(range(16)),'Incomplete factorial')
    v={k:Fraction(x) for k,x in values.items()}
    phi={}
    for i in BITS:
        phi[i]=sum((Fraction(factorial(s.bit_count())*factorial(3-s.bit_count()),24)*(v[s|i]-v[s])
                    for s in range(16) if not s&i),Fraction(0))
    require(sum(phi.values())==v[15]-v[0],'Shapley efficiency')
    pair={}
    for i,j in combinations(BITS,2):
        pair[i|j]={'at_zero':v[i|j]-v[i]-v[j]+v[0],
                   'mean_over_other_tables':sum((v[s|i|j]-v[s|i]-v[s|j]+v[s] for s in range(16) if not s&(i|j)),Fraction(0))/4}
    return {'shapley':{str(k):float(x) for k,x in phi.items()},'pairs':{str(k):{n:float(x) for n,x in y.items()} for k,y in pair.items()}}


def grade_value(row, strict=True, depth=2):
    g=row.get('grade')
    if not g or (strict and g['verdict']=='unresolved'): return None
    gaps=g.get('gaps_cp')
    if not isinstance(gaps,list) or len(gaps)!=3 or any(type(x) is not int for x in gaps):return None
    return gaps[depth]


def family(pid):
    return 'CF001-family' if pid in ('CF001','CF001-d7') else pid


def factorial_report(cases, data):
    result={'cases':[], 'cohorts':{}}
    for c in cases:
        k=c['case']; rows={m:data[k,m] for m in range(16)}
        strict={m:grade_value(x) for m,x in rows.items()}
        directional=[{m:grade_value(x,False,d) for m,x in rows.items()} for d in range(3)]
        result['cases'].append({'case':k,'id':c['id'],'budget':c['budget'],'family':family(c['id']),
            'moves':{str(m):x['best'] for m,x in rows.items()},
            'strict':None if None in strict.values() else attribution(strict),
            'directional_checkpoints':None if any(None in v.values() for v in directional) else [attribution(v) for v in directional]})
    for label in ('strict','directional_checkpoints'):
        cohort=[x for x in result['cases'] if x[label] is not None]
        groups=defaultdict(list)
        for x in cohort:groups[x['family']].append(x)
        result['cohorts'][label]={'cases':len(cohort),'families':len(groups),'excluded':len(cases)-len(cohort)}
        for depth in ([2] if label=='strict' else [0,1,2]):
            def ph(x,i):return (x[label] if label=='strict' else x[label][depth])['shapley'][str(i)]
            result['cohorts'][label][str((26,28,30)[depth])]={str(i):{
                'case_mean':sum(ph(x,i) for x in cohort)/len(cohort) if cohort else None,
                'family_equal_mean':sum(sum(ph(x,i) for x in g)/len(g) for g in groups.values())/len(groups) if groups else None} for i in BITS}
    return result
