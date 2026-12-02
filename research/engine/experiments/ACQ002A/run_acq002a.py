"""ACQ-002A: prospective 30M vs 50M cold referee pilot, eight fresh roots."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
import zipfile

from protocol import select, summarize, nodes, CAPS, ARCHIVE_SHA, SEED

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/'results'
ARENA=ROOT.parent/'LOBE-Arena'
FULL_SHA='5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746'
NET_SHA='1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'


def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def dump(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    tmp.replace(path)


def run_root(row,index,cheap,deep):
    import chess
    import chess.engine
    from recover import replay,analyse
    from deep_referee import limited_search
    b=replay(row)
    if not b.is_valid() or b.fen()!=row['fen'] or b.is_game_over():
        raise ValueError('Invalid frozen board '+row['id'])
    legal={m.uci():m for m in b.legal_moves}
    def search(cap,allowed=None):
        r=analyse(cheap,b,chess.engine.Limit(nodes=cap),allowed,iterations=True)
        nodes(r)
        if r['move'] not in legal or (allowed is not None and legal[r['move']] not in allowed):
            raise ValueError('Illegal or restricted move')
        if allowed is not None and any(legal.get(l['pv'][0]) not in allowed for l in r['uci_lines']):
            raise ValueError('Restricted PV violation')
        return r
    free=search(50000)
    moves=[free['move']]
    discovery={'free':free}
    rest=[legal[m] for m in sorted(set(legal)-set(moves))]
    if rest:
        alt=search(10000,rest)
        discovery['restricted']=alt
        moves.append(alt['move'])
    # Do not drop checking or mating candidates; these may abstain on CP qualification.
    children={}
    for m in moves:
        child=b.copy(stack=True); child.push(legal[m])
        children[m]=dict(fen=child.fen(),in_check=child.is_check(),terminal=child.is_game_over())
    g=dict(root=row,moves=moves,discovery=discovery,children=children,cheap={},deep={str(c):{} for c in CAPS},order=[])
    if len(moves)!=2:
        return g
    for m in moves:
        g['cheap'][m]=search(1000000,[legal[m]])
    # Counterbalance cap order across moves and roots. analyse uses a fresh
    # game token for every invocation, i.e. cold TT, not continuation.
    for j,m in enumerate(moves):
        order=CAPS if (index+j)%2==0 else CAPS[::-1]
        for cap in order:
            print(row['id'],m,cap,flush=True)
            r=limited_search(deep,b,m,30,cap)
            nodes(r)
            if r['move']!=m or any(l['pv'][0]!=m for l in r['uci_lines']):
                raise ValueError('Forced PV mismatch')
            g['deep'][str(cap)][m]=r
            g['order'].append(dict(move=m,cap=cap,nodes=r['nodes']))
    return g


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,default=ARENA/'runs'/'n003c-20261201T213744223335Z.zip')
    p.add_argument('--run',action='store_true')
    p.add_argument('--roots',type=int,choices=range(1,9),default=8,help='Maximum new complete roots')
    p.add_argument('--full',type=Path,default=ARENA/'stockfish-e000.exe')
    p.add_argument('--full-net',type=Path,default=ENGINE/'upstream/stockfish/src/nn-1a298aa575a0.nnue')
    p.add_argument('--stop-file',type=Path)
    a=p.parse_args()
    prior,rows=select(a.archive)
    if prior['full_sha256']!=FULL_SHA or prior['nets'][0]!=NET_SHA:
        raise ValueError('Frozen asset identity mismatch')
    study=RESULTS/'acq002a-study-v1'
    plan=dict(schema='acq002a-v1',archive_sha256=ARCHIVE_SHA,seed=SEED,roots=rows,
              caps=list(CAPS),depths=[26,28,30],margin_cp=25,cheap_threads=1,cheap_hash_mib=32,
              deep_threads=4,deep_hash_mib=512,full_sha256=FULL_SHA,net_sha256=NET_SHA,
              discovery_caps=[50000,10000],cheap_cap=1000000,
              source_sha256={f.name:digest(f) for f in (HERE/'protocol.py',HERE/'run_acq002a.py')},
              candidate_rule='free 50K winner and 10K restricted winner excluding only free winner',
              limitation='Independent fresh-root development pilot; same source pool, not opening-family independent.')
    mp=study/'plan.json'
    if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=plan:
        raise ValueError('Plan mismatch; preserve existing study')
    if not mp.exists() and list(study.glob('root-*.json')):
        raise ValueError('Results without frozen plan')
    print('Frozen fresh cohort:',len(rows),'roots; 2/category',flush=True)
    for r in rows: print(r['id'],r['game'],r['source_pool_id'],flush=True)
    print('Completed:',len(list(study.glob('root-*.json'))),'new root allowance:',a.roots,flush=True)
    print('Nominal fixed-node ceiling per root: 162,060,000; actual overshoot charged.',flush=True)
    if not a.run:
        print('Preview only. No writes or engines.',flush=True)
        return
    if digest(a.full)!=FULL_SHA or digest(a.full_net)!=NET_SHA:
        raise ValueError('Exact frozen engine/network required')
    RESULTS.mkdir(parents=True,exist_ok=True)
    for name in ('acq002a.lock','n003d.lock','n003c.lock','n003.lock','n002.lock','e018.lock',
                 'e025-auto.lock','magnitude.lock','referee.lock','sani-sidecar.lock'):
        if (RESULTS/name).exists(): p.error('Research lock present: '+name)
    if (ARENA/'runs'/'.active.lock').exists(): p.error('Dedicated runner active')
    lock=RESULTS/'acq002a.lock'; lock.mkdir()
    status={}
    try:
        sys.path.insert(0,str(HERE.parent/'N002'))
        from recover import configure
        study.mkdir(parents=True,exist_ok=True)
        if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=plan:
            raise ValueError('Plan changed before lock')
        if not mp.exists(): dump(mp,plan)
        pending=[]
        for i,row in enumerate(rows):
            f=study/f'root-{i:02}.json'
            if f.exists():
                if json.loads(f.read_text(encoding='utf-8'))['root']!=row:
                    raise ValueError('Cached root mismatch')
            else: pending.append((i,row))
        if len(list(study.glob('root-*.json')))!=len(rows)-len(pending):
            raise ValueError('Unexpected cache filenames')
        with ExitStack() as stack:
            if pending:
                cheap=configure(stack,a.full,a.full_net,1,32)
                deep=configure(stack,a.full,a.full_net,4,512)
                for i,row in pending[:a.roots]:
                    if a.stop_file and a.stop_file.exists(): break
                    start=perf_counter()
                    g=run_root(row,i,cheap,deep)
                    g['elapsed_seconds']=perf_counter()-start
                    summarize([g])
                    dump(study/f'root-{i:02}.json',g)
                    print('Saved',row['id'],g['elapsed_seconds'],flush=True)
        groups=[json.loads(f.read_text(encoding='utf-8')) for f in sorted(study.glob('root-*.json'))]
        r=summarize(groups)
        dump(study/'summary.json',r)
        print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2),flush=True)
        status.update(status='ok',completed_roots=len(groups))
    except BaseException as e:
        status.update(status='error',error_type=type(e).__name__,error=str(e))
        raise
    finally:
        try:
            out=ARENA/'runs'; out.mkdir(parents=True,exist_ok=True)
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            dst=out/('acq002a-'+stamp+'.zip')
            with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('run-status.json',json.dumps(status,indent=2))
                for f in sorted(study.glob('*.json')): z.write(f,study.name+'/'+f.name)
            print('Upload:',dst,flush=True)
        finally:
            lock.rmdir()


if __name__=='__main__': main()
