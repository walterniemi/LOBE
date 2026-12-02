"""Train and export three experimental SmallNet challengers. No teacher searches."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
import json
import sys
import zipfile

from forge_sources import load,source,digest,DIAG_SHA,N002_SHA,SMALL_SHA,NET_SHA
from forge_fit import assemble,fit_all

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/'results'
ARENA=ROOT.parent/'LOBE-Arena'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archives',type=Path,default=ARENA/'runs')
    p.add_argument('--small',type=Path);p.add_argument('--small-net',type=Path)
    p.add_argument('--run',action='store_true');a=p.parse_args()
    diag=source(a.archives,'n004-diagnostic-20261202T010933798837Z*.zip',DIAG_SHA)
    n002=source(a.archives,'n002-20261201T163449241177Z*.zip',N002_SHA)
    rows,pairs,inv=load(diag,n002);print('[Intake]',json.dumps(inv),flush=True)
    if not a.run:
        print('Preview only. Use --run to fit and export networks.',flush=True);return
    import numpy as np
    from run_student_diagnostic import assets
    exe,net=assets(a)
    sys.path.insert(0,str(HERE.parent/'N002'))
    from recover import replay
    from smallnet import SmallNet,cp_per_unit
    from networks import static_eval
    from optimizer import fit
    model=SmallNet(net.read_bytes())
    RESULTS.mkdir(parents=True,exist_ok=True)
    for name in ('n004-forge.lock','n004-diagnostic.lock','n003.lock','n003c.lock','n003d.lock','n002.lock','acq002a.lock','acq002b.lock','acq003.lock','referee.lock','magnitude.lock','e025-auto.lock','e018.lock'):
        if (RESULTS/name).exists():p.error('Research lock present: '+name)
    if (ARENA/'runs'/'.active.lock').exists():p.error('Dedicated runner active')
    lock=RESULTS/'n004-forge.lock';lock.mkdir()
    out=ARENA/'n004-forge'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    try:
        out.mkdir(parents=True,exist_ok=False)
        boards={};parents={}
        for i,r in enumerate(rows,1):
            b=parents.get(r['root'])
            if b is None:
                b=replay(r['root_record']);parents[r['root']]=b
                if not b.is_valid() or b.fen()!=r['root_record']['fen']:raise ValueError('Root replay mismatch')
            child=b.copy(stack=True);child.push(child.parse_uci(r['move']))
            if child.fen()!=r['fen'] or child.is_check() or child.is_game_over():raise ValueError('Child eligibility mismatch')
            bucket,h,raw=model.features(child);native=static_eval(exe,net,child)
            if native['status']!='ok' or raw!=native['raw_stm_units'] or raw!=r['archived_raw'] or (r['archived_hidden'] is not None and h.tolist()!=r['archived_hidden']):raise ValueError('Original NNUE parity failure '+r['id'])
            scale=float(cp_per_unit(child));r.update(bucket=bucket,hidden=h.tolist(),scale=scale,base=-native['raw_cp']);boards[r['id']]=child
            if i%10==0 or i==len(rows):print(f'[Features] {i}/{len(rows)} native parity',flush=True)
        data,rows,evidence=assemble(rows,pairs)
        initial=np.concatenate([s[-1][1][0] for s in model.stacks])
        weights=fit_all(data,initial,fit)
        np.savez_compressed(out/'training.npz',**data,initial=initial,**{'delta_'+k:v for k,v in weights.items()})
        (out/'training.json').write_text(json.dumps(dict(rows=rows,pairs=evidence,inventory=inv),indent=2,allow_nan=False),encoding='utf-8')
        report=dict(schema='n004-forge-v1',status='in_progress',archives=dict(diagnostic=DIAG_SHA,n002=N002_SHA),engine_sha256=SMALL_SHA,original_net_sha256=NET_SHA,inventory=inv,
                    training_values=len(rows),training_pairs=len(evidence),corrective_pairs=sum(e['weight']>1 for e in evidence),observed_inferior_pairs=sum(e['wrong_search'] for e in evidence),
                    source_sha256={name:digest(HERE/name) for name in ('forge_fit.py','forge_sources.py','run_forge.py','optimizer.py')},models={},
                    limitations=['Development fit only; no independent holdout or playing-strength claim.','Corrective rank weighting is a new error-focused ablation, not measured efficiency.','Teacher deep score is a proxy for static value; same capacity, fixed step count and max weight movement.','Exact native parity verifies implementation, not quality.'])
        (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        configurations=[]
        for name in ('n0',*weights):
            path=out/('n004-'+name+'.nnue')
            path.write_bytes(model.data if name=='n0' else model.export(weights[name]))
            trained=SmallNet(path.read_bytes())
            changes=np.stack([s[-1][1][0]-t[-1][1][0] for s,t in zip(trained.stacks,model.stacks)])
            if np.max(abs(changes))>4 or len(trained.data)!=len(model.data):raise ValueError('Export constraint failure')
            allowed={j for off in model.offsets for j in range(off,off+128)}
            if any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(model.data,trained.data))):raise ValueError('Changed non-output-layer bytes')
            pred=[]
            for r in rows:
                b=boards[r['id']];native=static_eval(exe,path,b)
                if native['status']!='ok' or trained.features(b)[2]!=native['raw_stm_units']:raise ValueError('Export parity failure '+name+' '+r['id'])
                pred.append(-native['raw_cp'])
            pred=np.asarray(pred);left,right=data['pairs'].T;signed=data['sign']*(pred[left]-pred[right]);bad=data['efficiency_weights']>1
            m=dict(file=path.name,sha256=digest(path),bytes=path.stat().st_size,changed_weights=int(np.count_nonzero(changes)),max_delta=int(np.max(abs(changes))),native_parity=len(pred),development_mae_cp=float(np.mean(abs(pred-data['y']))),correct=int(sum(signed>0)),ties=int(sum(signed==0)),inverted=int(sum(signed<0)),corrective_subset_correct=int(sum(signed[bad]>0)))
            report['models'][name]=m
            configurations.append(dict(name='LOBE-N004-'+name.upper(),executable=str(exe.resolve()),options=dict(EvalFile=str(path.resolve()),Threads=1,Hash=32,SyzygyProbeLimit=0,UCI_LimitStrength=False)))
            print('[Export]',name,json.dumps(m),flush=True)
            (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        report['distinct_networks']=len({m['sha256'] for m in report['models'].values()})
        report['status']='ok';report['production_accepted_labels']=0
        (out/'engines.json').write_text(json.dumps(configurations,indent=2),encoding='utf-8')
        (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        runs=ARENA/'runs';runs.mkdir(exist_ok=True)
        dst=runs/('n004-forge-'+out.name+'.zip')
        with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.iterdir()):z.write(f,f.name)
        print('[Ready] UCI engine:',exe,flush=True);print('[Ready] Models and EvalFile configurations:',out,flush=True);print('Upload:',dst,flush=True)
        if report['distinct_networks']<4:print('Warning: some networks coincide after quantization; do not treat duplicates as distinct engines.',flush=True)
    finally:lock.rmdir()


if __name__=='__main__':main()
