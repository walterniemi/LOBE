"""Raw H4-A telemetry validation; no engine dependencies."""
import re
from build_live_schedule import require, expected

REASONS=('unknown','qsearch','repetition','stop_draw_max','mate_window','tt','tb','razor','futility','null','probcut','singular','aborted','full')

def records(text,tag):
    rows=[]
    for line in text.splitlines():
        if not line.startswith(tag+' '):continue
        row={}
        for field in line.split()[1:]:
            k,v=field.split('=',1)
            require(k not in row,'Duplicate diagnostic field')
            row[k]=int(v) if re.fullmatch(r'-?\d+',v) else v
        rows.append(row)
    return rows

def one(text,tag):
    rows=records(text,tag);require(len(rows)==1,'Expected one '+tag);return rows[0]

def audit(text,c,mask,percent,result,prior):
    s=one(text,'LOBE_REPLAY'); p=one(text,'LOBE_REPLAY_PROV')
    action=0 if mask is None else 7
    require(s['action']==action and s['reached']==s['matched']==1 and s['fired']==0
            and s['best']==result['bestmove'].split()[1],'Selector or replay mismatch')
    require(0<p['reason']<len(REASONS),'Original return reason');p['reason_name']=REASONS[p['reason']]
    require(p==prior['provenance']['original'],'Original search changed')
    require(not records(text,'LOBE_SCR_R1_EVENT') and not records(text,'LOBE_H') and not records(text,'LOBE_H_MUT'),'Unexpected replay')
    d=dict(summary=s,provenance={'original':p},best=s['best'],certificate=None,transaction=None,plan=[],mutations=[])
    if mask is None:
        require(not records(text,'LOBE_H4A') and not records(text,'LOBE_H1'),'Unexpected direct action')
        return d
    v=one(text,'LOBE_H4A');t=one(text,'LOBE_H1');ops=records(text,'LOBE_H4A_PLAN');ms=records(text,'LOBE_H1_MUT')
    require(v['mask']==t['mask']==mask and v['strength']==percent and v['source']==p['reason']
            and v['depth']==p['effective'] and v['tt_move']==p['tt_move'] and v['quiet']==p['quiet_hooks']
            and 0<=v['key']<2**64 and v['status'] in range(1,8),'Live certificate identity')
    require(t['nodes_before']==t['nodes_after']==c['event']['before'] and t['score']==c['event']['original']
            and t['stop_before']==t['stop_after']==p['stop_after'],'Direct operation changed nodes, score or cadence')
    if v['status']==1:
        require(c['cached'],'Unexpected non-TT reconstruction')
        oracle=expected(c,percent)
        selected=[x for x in oracle if mask&(1<<(x['table']-1))]
        require(v['count']==t['count']==len(oracle) and ops==oracle and ms==selected
                and t['parsed']==t['attempted']==t['validated']==1 and t['applied']==len(ms)
                and t['changed']==sum(x['before']!=x['after'] for x in ms),'Live plan or transaction differs from oracle')
    else:
        require(not ops and not ms and t['applied']==t['changed']==t['validated']==0,'Abstention wrote history')
        if v['status']!=7:require(t['count']==v['count']==t['parsed']==t['attempted']==0,'Invalid abstention plan')
    d.update(certificate=v,transaction=t,plan=ops,mutations=ms)
    return d
