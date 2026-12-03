"""Independent H4-A2 frozen reference and raw telemetry audit (standard library only)."""
import hashlib
import json
import re
import zipfile

H4A_SHA='5f34950ff2417c442c6c73b3c5a3e148538dc1355a5978aead7fde7acb8a8ba4'
H4A_COMMIT='c9f6dee851e01d75904046838d1fbb536e9e3a73'
SMOKE={5,12,60,69,83,107}
REASONS=('unknown','qsearch','repetition','stop_draw_max','mate_window','tt','tb','razor','futility','null','probcut','singular','aborted','full')
FIELDS=('seq','table','context','a','b','before','bonus','after')
BOUNDS={1:7183,2:7183,3:30000,4:8192}

def require(ok,why):
    if not ok:raise ValueError(why)

def trunc(n,d):return (abs(n)//d)*(-1 if n<0 else 1)

def expected(c,pct):
    require(0<=pct<=200,'Strength')
    ops=[]
    for op in c['mutations']:
        x={k:op[k] for k in FIELDS};d=BOUNDS[x['table']];v=x['before']
        b=trunc(x['bonus']*pct,100);x['bonus']=b;b=max(-d,min(d,b))
        x['after']=v+b-trunc(v*abs(b),d);ops.append(x)
    return ops

def records(text,tag):
    rows=[]
    for line in text.splitlines():
        if not line.startswith(tag+' '):continue
        row={}
        for field in line.split()[1:]:
            k,v=field.split('=',1);require(k not in row,'Duplicate field')
            row[k]=int(v) if re.fullmatch(r'-?\d+',v) else v
        rows.append(row)
    return rows

def one(text,tag):
    rows=records(text,tag);require(len(rows)==1,'Expected one '+tag);return rows[0]

def frozen_a1(path,cases,old,base):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==H4A_SHA,'H4A1 archive hash')
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'H4A1 ZIP integrity')
        m=json.loads(z.read('manifest.json'))
        require(m['status']=='completed' and m['source']==H4A_COMMIT and m['network_sha256']==base['network_sha256']
                and m['arch']==base['arch'] and m['baseline']==base['baseline'] and m['threads']==1 and m['hash_mib']==32
                and m['cases']==61 and m['cached_cases']==48 and m['base_equivalent'] and m['strength_complete']
                and not m['smoke'] and len(m['equivalence'])==375 and all(x['passed'] for x in m['equivalence']),'A1 provenance')
        prior={(x['case'],x['arm']):x for x in m['results']}
        require(len(prior)==len(m['results'])==375,'A1 population')
        count=ops=changed=0
        for c in cases:
            k=c['case'];p=old[k,'P0']['provenance']['original'];b=old[k,'B']['provenance']['extra'];e=c['event']
            for arm in ('P0','OBS','ALL100')+ (('C100','C25','C50','LC50') if c['cached'] else ()):
                x=prior[k,arm];require(x['provenance']['original']==p and x['id']==c['id'] and x['budget']==c['budget'],'A1 identity')
                require(x['summary']==one(z.read(f'c{k:03}-{arm}.stderr.txt').decode(),'LOBE_REPLAY'),'A1 raw summary')
                if arm!='P0':require(x['certificate']['status']==(1 if c['cached'] else 2),'A1 coverage')
            if not c['cached']:
                count+=1;ops+=len(c['mutations']);changed+=sum(x['before']!=x['after'] for x in c['mutations'])
                require(p['reason_name']=='full' and p['nodes']>0 and p['requested']==p['hindsight']==e['reduced']
                        and e['nominal']-e['reduced']==1 and e['reduced']>=7 and p['stop_after']>1
                        and b['reason_name']=='tt' and b['requested']==b['hindsight']==b['effective']==e['reduced']
                        and b['tt_hit']==1 and b['tt_value']==b['returned']==p['returned']==-e['original']==-e['alpha']
                        and b['tt_bound']&2 and b['tt_depth']>=b['effective'] and b['probes']==2
                        and b['calls']==1 and b['nodes']==b['writes']==b['penalties']==b['qcalls']==0
                        and b['quiet_hooks']==1 and [x['bonus'] for x in c['mutations']]==[695,483,488,749],'A2 frozen domain')
        require((count,ops,changed)==(13,52,47),'Updated cohort totals')
        require(sum(c['budget'] for c in cases if not c['cached'])==3050000,'Updated budget')
        return prior

def audit(text,c,mask,pct,result,old,a1):
    k=c['case'];p0=old[k,'P0'];ref=old[k,'B']['provenance']['extra']
    s=one(text,'LOBE_REPLAY');p=one(text,'LOBE_REPLAY_PROV')
    require(s['action']==(0 if mask is None else 8) and s['reached']==s['matched']==1 and s['fired']==0
            and s['best']==result['bestmove'].split()[1],'Selector or replay mismatch')
    require(0<p['reason']<len(REASONS),'Original return reason');p['reason_name']=REASONS[p['reason']]
    require(p==p0['provenance']['original'],'Original provenance')
    require(not records(text,'LOBE_SCR_R1_EVENT') and not records(text,'LOBE_H') and not records(text,'LOBE_H_MUT'),'Unexpected replay')
    d=dict(summary=s,provenance={'original':p},best=s['best'],certificate=None,transaction=None,updated=None,plan=[],mutations=[])
    if mask is None:
        require(not any(records(text,tag) for tag in ('LOBE_H4A','LOBE_H4A2','LOBE_H1','LOBE_H4A_PLAN','LOBE_H1_MUT')),'Unexpected action')
        return d
    v=one(text,'LOBE_H4A');u=one(text,'LOBE_H4A2');t=one(text,'LOBE_H1');ops=records(text,'LOBE_H4A_PLAN');ms=records(text,'LOBE_H1_MUT')
    require(v['mask']==t['mask']==mask and v['strength']==pct and v['source']==p['reason']
            and v['key']==a1[k,'OBS']['certificate']['key'] and v['status'] in range(1,8),'Live certificate identity')
    require(t['nodes_before']==t['nodes_after']==c['event']['before'] and t['score']==c['event']['original']
            and t['stop_before']==t['stop_after']==p['stop_after'],'Node/score/cadence invariant')
    if c['cached']:
        require(u['path']==1 and u['stage']==u['reject']==u['probes']==u['moves']==0,'A1 extra work')
        require(v['depth']==p['effective'] and v['tt_move']==p['tt_move'] and v['quiet']==p['quiet_hooks'],'A1 certificate')
    else:
        require(u['path']==2 and u['requested']==c['event']['reduced'] and u['reduction']==1 and u['depth']==u['requested']
                and u['beta']==-c['event']['alpha'] and u['returned']==p['returned'] and u['key']==v['key']
                and 0<=u['probes']<=2 and 0<=u['moves']<=1 and (not u['moves'] or u['restored']==1),'A2 evidence invariants')
        if v['status']==1:
            require(u['stage']==3 and u['reject']==0 and u['probes']==2 and u['moves']==u['restored']==1
                    and u['hit']==1 and 0<=u['successor_key']<2**64 and u['successor_valid'] in (0,1)
                    and u['successor_hit'] in (0,1) and (not u['successor_valid'] or -u['successor_value']>=u['beta'])
                    and all(u[f]==ref[f] for f in ('tt_depth','tt_bound','tt_value','tt_eval','tt_move'))
                    and v['depth']==ref['effective'] and v['tt_move']==ref['tt_move'] and v['quiet']==ref['quiet_hooks'],'Fresh certificate differs from replay oracle')
    if v['status']==1:
        oracle=expected(c,pct);selected=[x for x in oracle if mask&(1<<(x['table']-1))]
        require(v['count']==t['count']==len(oracle) and ops==oracle and ms==selected
                and t['parsed']==t['attempted']==t['validated']==1 and t['applied']==len(ms)
                and t['changed']==sum(x['before']!=x['after'] for x in ms),'Plan or transaction differs from oracle')
    else:
        require(not ops and not ms and t['applied']==t['changed']==t['validated']==0,'Abstention wrote history')
        if v['status']!=7:require(t['count']==v['count']==t['parsed']==t['attempted']==0,'Invalid abstention plan')
    d.update(certificate=v,transaction=t,updated=u,plan=ops,mutations=ms)
    return d
