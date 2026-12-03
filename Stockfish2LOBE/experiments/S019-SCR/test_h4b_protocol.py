#!/usr/bin/env python3
"""Wrap frozen H4A2 records in synthetic observer framing; no new engine searches."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import zipfile
from h4b_protocol import ACTIONS,one,parse_observation,select,audit_action,referee_queue
from updated_oracle import require
from hashlib import sha256

def line(tag,d):return tag+' '+' '.join(f'{k}={v}' for k,v in d.items())+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);a=p.parse_args()
    require(sha256(a.archive.read_bytes()).hexdigest()=="20bc705471d672ea2c3a82b7e6f1c330093247e3fc5c06dcba90e38d6428bf88","Frozen H4A2 SHA")
    counter=defaultdict(int);acts=[]
    with zipfile.ZipFile(a.archive) as z:
        require(z.testzip() is None,"ZIP integrity")
        cases=json.loads(z.read('schedule.json'))
        for c in cases:
            k=c['case'];e=c['event'];raw=z.read(f'c{k:03}-OBS.stderr.txt').decode();s=one(raw,'LOBE_REPLAY');v=one(raw,'LOBE_H4A')
            trial=dict(ordinal=1,move=e['move'],attempt=e['archived_attempt'],iteration=e['iteration'],order=e['order'],
                reduced=e['reduced'],nominal=e['nominal'],alpha=e['alpha'],original=e['original'],support=e['support'],
                start=c['start'],end=e['before'],admitted=1,complete=1,prior_visits=0,prior_rejections=0,prior_effort=0)
            syn=line('LOBE_H4B_TRIAL',trial)+'\n'.join(x for x in raw.splitlines() if x.startswith(('LOBE_REPLAY_PROV ','LOBE_H4A','LOBE_H1 ')))+'\n'+line('LOBE_H4B_SUMMARY',dict(trials=1,admitted=1,ready=1,empty=int(v['count']==0),nodes=s['nodes'],best=s['best'],overflow=0))
            _,rows=parse_observation(syn,c['budget'],{e['move']},s['best']);row=rows[0]
            counter['observation']+=1;counter['actionable']+=row['actionable']
            pick=select(rows,c['id'],c['budget']);require(pick['random']==(1 if row['actionable'] else None),"Selection")
            for arm in ACTIONS:
                raw2=z.read(f'c{k:03}-{arm}.stderr.txt').decode();best=one(raw2,'LOBE_REPLAY')['best']
                d=audit_action(raw2,row,arm,best);counter['action']+=1
                acts.append(dict(d,id=c['id'],ordinal=1,arm=arm,baseline=c['baseline']))
            try:
                parse_observation(syn.replace('overflow=0','overflow=1'),c['budget'],{e['move']},s['best'])
            except ValueError:counter['corrupt_rejection']+=1
            else:raise ValueError("Accepted corrupt summary")
        roots=[json.loads(s) for s in z.read('positions.jsonl').splitlines()]
        q,mapping=referee_queue(roots,acts);counter['queue_tasks']=len(q['tasks']);counter['changed_mappings']=len(mapping)
    require(dict(counter)==dict(observation=61,actionable=53,action=305,corrupt_rejection=61,queue_tasks=12,changed_mappings=30),"Expected offline counts")
    print(json.dumps(dict(counter),indent=2))
if __name__=="__main__":main()
