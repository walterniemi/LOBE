"""Frozen timing selectors and independent H4-A1 oracle; never send journal to engine."""
import hashlib
import json
import zipfile
from history_factorial import load_frozen, scale_plan, FIELDS, require

H2B_SHA = '26828d3f5e6adad8c7da73e7fa1c7f8f46c0a485e06bf3ce2fb80bc268db09af'
H2B_COMMIT = 'fd70265419a574035a090c08981e665a1971afa6'
SMOKE = {5,12,60,79}
SELECTIVE = {'C100':(4,100),'C25':(4,25),'C50':(4,50),'LC50':(6,50)}

def frozen(path):
    m,rows,cases,old=load_frozen(path)
    active=0; cached=0; changed=0; ops=0
    for c in cases:
        k=c['case']; p=old[k,'P0']['provenance']['original']; b=old[k,'B']; q=b['provenance']['extra']; e=c['event']
        c['cached']=p['reason_name']=='tt'
        if not c['cached']:
            require(p['reason_name']=='full','Unexpected non-TT source')
            continue
        cached+=1; active+=bool(c['mutations']); changed+=b['best']!=c['baseline']
        require(p['nodes']==p['qcalls']==p['writes']==p['changed']==p['penalties']==p['correction']==0
                and p['calls']==1 and p['tt_hit']==1 and p['probes'] in (1,2) and p['stop_after']>1
                and p['requested']==p['effective']==p['hindsight']==e['reduced']
                and p['tt_value']==p['returned']==-e['original'] and p['returned']>=-e['alpha']
                and p['tt_bound']&2 and p['tt_depth']>p['effective']-int(p['tt_value']<=-e['alpha'])
                and p['history']==4*p['quiet_hooks']==len(c['mutations'])
                and p['quiet_hooks'] in (0,1) and p['continuation_hooks'] in (0,1),'Cached certificate')
        require(all(p[f]==q[f] for f in ('tt_hit','tt_depth','tt_bound','tt_value','tt_move','tt_eval','effective','returned')),'Cached evidence mismatch')
        base=min(112*p['effective'],695)
        for op in c['mutations']:
            native={1:base,2:base*712//1024,3:(base*750//1024)*520*(103 if op['before']>0 else 94)//65536+73,4:base*1104//1024}[op['table']]
            require(op['bonus']==native,'Live native formula differs from archive')
            if op['table']<=2:require(op['a']==p['tt_move'],'TT move coordinate')
            else:require(op['b']==p['tt_move']&63,'TT destination coordinate')
            ops+=1
    require((cached,active,changed,ops)==(48,40,7,160),'Frozen H4A1 cohort')
    require(sum(c['budget'] for c in cases if c['cached'])==10800000,'Cached budget')
    return m,rows,cases,old

def expected(c,percent):
    return [{k:o[k] for k in ('seq',*FIELDS)} for o in scale_plan(c,percent)['mutations']]

def strength_reference(path,base,cases):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==H2B_SHA,'Frozen H2B archive SHA')
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'H2B ZIP integrity')
        m=json.loads(z.read('manifest.json'))
        require(m['status']=='completed' and m['runner_commit']==H2B_COMMIT and m['engine_source']==base['source']
                and m['h1_sha256']=='6ac185f246e70d8bbb19c99f2581c826a5177a3c38964172f76fcc6f6a361185'
                and m['network_sha256']==base['network_sha256'] and m['h3_complete'] and m['h2b_complete']
                and m['exact_archived_binary'] and m['build']['sha256']==base['builds']['H1']['sha256']
                and m['cases']==61 and not m['smoke'] and m['threads']==1 and m['hash_mib']==32,'H2B provenance')
        all_rows=json.loads(z.read('strength_cases.json'))
        index={(x['case'],x['mask'],x['strength']):x for x in all_rows}
        require(len(index)==len(all_rows)==854,'H3 dose population')
        for c in cases:
            for mask,pct in SELECTIVE.values():
                x=index[c['case'],mask,pct]
                require(x['id']==c['id'] and x['budget']==c['budget'] and x['baseline']==c['baseline']
                        and x['mutations']==[o for o in expected(c,pct) if mask&(1<<(o['table']-1))]
                        and x['log']+'.uci.txt' in z.namelist(),'H3 reference identity')
        return index
