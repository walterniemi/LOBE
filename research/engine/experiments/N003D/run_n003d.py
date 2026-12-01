"""N003-D: precommitted selective verification; no training or engine changes."""
import argparse
from contextlib import ExitStack
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import zipfile

from protocol import load,make_plan,report,replay_policies,CAP,CHEAP,nodes

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/'results'
ARENA=ROOT.parent/'LOBE-Arena'
DEFAULT=ARENA/'runs'/'n003c-20261201T213744223335Z.zip'
FULL_SHA='5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746'
NET_SHA='1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def dump(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    tmp.replace(path)


def cached(study,stage,plan):
    out={}
    for i,k in enumerate(plan['targets']):
        f=study/f'{stage}-{i:03}.json'
        if not f.exists(): continue
        rec=json.loads(f.read_text(encoding='utf-8'))
        if rec['target']!=k or rec['stage']!=stage or rec['report']['move']!=k.split('/')[1]:
            raise ValueError('Cached target identity mismatch: '+f.name)
        nodes(rec['report'])
        out[k]=rec['report']
    if len(list(study.glob(stage+'-*.json')))!=len(out):
        raise ValueError('Unexpected cached result filenames')
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,default=DEFAULT)
    p.add_argument('--stage',choices=('plan','cheap','deep','replay'),default='plan')
    p.add_argument('--max-new',type=int,choices=range(1,36),metavar='1-35')
    p.add_argument('--node-budget',type=int,help='Additional nominal allocation per invocation; actual overshoot charged')
    p.add_argument('--full',type=Path,default=ARENA/'stockfish-e000.exe')
    p.add_argument('--full-net',type=Path,default=ENGINE/'upstream/stockfish/src/nn-1a298aa575a0.nnue')
    p.add_argument('--stop-file',type=Path)
    a=p.parse_args()
    if a.node_budget is not None and a.node_budget<0: p.error('Nonnegative budget required')
    manifest,groups=load(a.archive)
    if manifest['full_sha256']!=FULL_SHA or manifest['nets'][0]!=NET_SHA:
        raise ValueError('N003-C frozen engine mismatch')
    plan=make_plan(groups)
    plan['source_sha256']={f.name:digest(f) for f in (HERE/'protocol.py',HERE/'run_n003d.py',HERE.parent/'N003C'/'candidate_metrics.py')}
    plan['full_sha256']=FULL_SHA; plan['net_sha256']=NET_SHA
    plan['cheap_threads']=1; plan['cheap_hash_mib']=32
    plan['deep_threads']=4; plan['deep_hash_mib']=512
    study=RESULTS/'n003d-study-v1'
    mp=study/'plan.json'
    if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=plan:
        raise ValueError('Frozen plan or implementation changed; do not mix results')
    cheap=cached(study,'cheap',plan); deep=cached(study,'deep',plan)
    print('Inventory:',len(plan['inventory']),'selected pairs:',len(plan['selected']),
          'distinct moves:',len(plan['targets']),'cheap done:',len(cheap),'deep done:',len(deep),flush=True)
    if a.stage=='plan':
        for r in plan['selected']:
            print(r['id'],'provisional' if r['provisional'] else 'random audit',flush=True)
        print('Preview only. No writes or engines. Run --stage cheap, then --stage deep.',flush=True)
        return
    if a.stage=='replay':
        r=replay_policies(plan,cheap,deep,a.node_budget if a.node_budget is not None else 200_000_000)
        print(json.dumps(r,indent=2),flush=True)
        return
    if (cheap or deep) and not mp.exists(): raise ValueError('Cached grades without frozen plan')
    if a.stage=='deep' and len(cheap)!=len(plan['targets']):
        p.error('Complete the cheap stage first; deep selection is already frozen')
    limit=a.max_new if a.max_new is not None else (35 if a.stage=='cheap' else 4)
    cap=CHEAP if a.stage=='cheap' else CAP
    budget=a.node_budget if a.node_budget is not None else limit*cap+(1_000_000 if a.stage=='cheap' else 0)
    RESULTS.mkdir(parents=True,exist_ok=True)
    for name in ('n003d.lock','n003c.lock','n003.lock','n002.lock','e018.lock','e025-auto.lock',
                 'magnitude.lock','referee.lock','sani-sidecar.lock'):
        if (RESULTS/name).exists(): p.error('Research lock present: '+name)
    if (ARENA/'runs'/'.active.lock').exists(): p.error('Dedicated runner active')
    lock=RESULTS/'n003d.lock'; lock.mkdir()
    status=dict(stage=a.stage,requested_new=limit,nominal_budget=budget)
    spent=0; new=0
    try:
        study.mkdir(parents=True,exist_ok=True)
        if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=plan:
            raise ValueError('Plan changed before lock')
        if not mp.exists(): dump(mp,plan)
        cheap=cached(study,'cheap',plan); deep=cached(study,'deep',plan)
        if a.stage=='deep' and len(cheap)!=len(plan['targets']):
            raise ValueError('Cheap stage incomplete after lock')
        if digest(a.full)!=FULL_SHA or digest(a.full_net)!=NET_SHA:
            raise ValueError('Frozen executable/network mismatch')
        sys.path.insert(0,str(HERE.parent/'N002'))
        import chess
        import chess.engine
        from recover import configure,replay,analyse
        from deep_referee import limited_search
        by_root={g['root']['id']:g for g in groups}
        boards={}
        for k in plan['targets']:
            rid,m=k.split('/'); g=by_root[rid]
            b=boards.get(rid)
            if b is None:
                b=replay(g['root']); boards[rid]=b
                if b.fen()!=g['root']['fen'] or not b.is_valid(): raise ValueError('Root history mismatch')
            child=b.copy(stack=True); child.push_uci(m)
            if child.fen()!=g['children'][m]['fen'] or child.is_check() or child.is_game_over():
                raise ValueError('Child eligibility mismatch: '+k)
        done=cheap if a.stage=='cheap' else deep
        pending=[(i,k) for i,k in enumerate(plan['targets']) if k not in done]
        with ExitStack() as stack:
            if pending and budget>=cap:
                e=configure(stack,a.full,a.full_net,1 if a.stage=='cheap' else 4,32 if a.stage=='cheap' else 512)
                for i,k in pending[:limit]:
                    if a.stop_file and a.stop_file.exists(): break
                    if budget-spent<cap: break
                    rid,m=k.split('/'); b=boards[rid]
                    print(a.stage,k,'remaining nominal allowance',budget-spent,flush=True)
                    start=time.perf_counter()
                    r=(analyse(e,b,chess.engine.Limit(nodes=cap),[b.parse_uci(m)],iterations=True)
                       if a.stage=='cheap' else limited_search(e,b,m,30,cap))
                    if r['move']!=m or any((l.get('pv') or [None])[0]!=m for l in r['uci_lines']):
                        raise ValueError('Forced-root mismatch: '+k)
                    spent+=nodes(r)
                    dump(study/f'{a.stage}-{i:03}.json',dict(target=k,stage=a.stage,report=r,
                         elapsed_seconds=time.perf_counter()-start))
                    done[k]=r; new+=1
                    print('Saved',k,'actual nodes',r['nodes'],flush=True)
        status['status']='ok'
    except BaseException as e:
        status.update(status='error',error_type=type(e).__name__,error=str(e))
        raise
    finally:
        try:
            status.update(new_moves=new,actual_nodes=spent,budget_exceeded=spent>budget)
            r=report(plan,cheap,deep)
            dump(study/'summary.json',r)
            output=ARENA/'runs'; output.mkdir(parents=True,exist_ok=True)
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            dst=output/('n003d-'+stamp+'.zip')
            with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('run-status.json',json.dumps(status,indent=2))
                for f in sorted(study.glob('*.json')): z.write(f,study.name+'/'+f.name)
            print('Cheap/deep moves:',len(cheap),len(deep),'of',len(plan['targets']),flush=True)
            print('Provisional outcomes:',r['provisional_outcomes'],'audit:',r['audit_outcomes'],flush=True)
            print('Upload:',dst,flush=True)
        finally:
            lock.rmdir()


if __name__=='__main__': main()
