"""N004 development-only diagnostic, no fitting, export, or engine changes."""
import argparse
from contextlib import ExitStack
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
import zipfile

from diagnostic_metrics import SOURCES,BUDGETS,load,inventory,consequence

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/'results'
ARENA=ROOT.parent/'LOBE-Arena'
SMALL_SHA='7ad764f99fb7bac6b948ee1881b11c8528088d625dcef43ec3ca5887733f66fa'
NET_SHA='61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b'


def digest(p):
    h=sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def dump(p,data):
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data,allow_nan=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(p)


def assets(a):
    sys.path.insert(0,str(HERE.parent/'N003'))
    from asset_resolver import resolve_exact
    cache=RESULTS/'n002-builds'; name='nn-61e7af4bb97d.nnue'
    exe=resolve_exact(a.small,[ARENA/'stockfish-smallnet.exe',*sorted(cache.glob('*/src/stockfish.exe')),*sorted(ARENA.glob('*small*.exe')),*sorted(RESULTS.glob('*/src/stockfish.exe'))],SMALL_SHA,'frozen N002 student',prompt=lambda _: '')
    net=resolve_exact(a.small_net,[cache/name,ROOT/'app/engine'/name,ARENA/name,ENGINE/'upstream/stockfish/src'/name,*sorted(cache.glob('*/src/'+name)),*sorted((ROOT/'app').rglob(name)),*sorted(RESULTS.glob('*/'+name)),*sorted(ARENA.glob('*/'+name))],NET_SHA,'frozen SmallNet',prompt=lambda _: '')
    return exe,net


def run_group(g,engine,model,exe,net):
    import chess.engine
    from recover import replay,analyse
    from networks import static_eval
    from smallnet import cp_per_unit
    board=replay(g['root'])
    if not board.is_valid() or board.fen()!=g['root']['fen'] or board.is_game_over(): raise ValueError('Root replay mismatch')
    children={}
    for m,c in g['children'].items():
        child=board.copy(stack=True); child.push(board.parse_uci(m))
        if child.fen()!=c['child']['fen'] or child.is_check()!=c['child']['in_check'] or child.is_game_over()!=c['child']['terminal']: raise ValueError('Child replay mismatch')
        if not c['eligible'] or c['duplicate']: continue
        native=static_eval(exe,net,child)
        bucket,hidden,raw=model.features(child)
        if native['status']!='ok' or native['raw_stm_units']!=raw: raise ValueError('Native/Python parity failure: '+g['root']['id']+'/'+m)
        children[m]=dict(bucket=bucket,hidden=hidden.tolist(),cp_per_unit=float(cp_per_unit(child)),native=native,
                         teacher_parent_cp=c['parent_cp'][-1],parent_raw_cp=-native['raw_cp'])
    searches={str(n):analyse(engine,board,chess.engine.Limit(nodes=n),iterations=True) for n in BUDGETS}
    for r in searches.values():
        if type(r['nodes']) is not int or r['nodes']<0 or board.parse_uci(r['move']) not in board.legal_moves: raise ValueError('Search record invalid')
    choices={k:r['move'] for k,r in searches.items()}
    pairs=[]
    for p in g['pairs']:
        c=consequence(p,choices)
        if c is None: continue
        a,b=p['moves']; d=None
        if a in children and b in children:
            d=p['sign']*(children[a]['parent_raw_cp']-children[b]['parent_raw_cp'])
        pairs.append(dict(p,student=c,static_signed_gap_cp=d))
    return dict(root=g['root'],children=children,searches=searches,pairs=pairs)


def summarize(records):
    pairs=[p for r in records for p in r['pairs']]; values=[c for r in records for c in r['children'].values()]
    static=[p['static_signed_gap_cp'] for p in pairs if p['static_signed_gap_cp'] is not None]
    common=[p for p in pairs if p['static_signed_gap_cp'] is not None and p['student']['weight'] is not None]
    return dict(roots=len(records),native_parity_values=len(values),qualified_pairs=len(pairs),
        static_pair_correct=sum(x>0 for x in static),static_pair_tied=sum(x==0 for x in static),static_pair_inverted=sum(x<0 for x in static),
        mae_parent_cp=sum(abs(c['parent_raw_cp']-c['teacher_parent_cp']) for c in values)/len(values) if values else None,
        by_budget={str(n):{s:sum(p['student']['states'][str(n)]==s for p in pairs) for s in ('preferred','inferior','unknown')} for n in BUDGETS},
        eligible_weighted_pairs=len(common),nonunit_weights=sum(p['student']['weight']>1 for p in common),
        search_nodes=sum(r['nodes'] for g in records for r in g['searches'].values()),
        production_accepted_labels=0,limitation='Historical development only. Pairwise comparisons do not establish global bestmove. Consequence weight is a sampled-budget proxy, not wasted nodes. No fitting.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archives',type=Path,default=ARENA/'runs'); p.add_argument('--small',type=Path); p.add_argument('--small-net',type=Path)
    p.add_argument('--run',action='store_true'); p.add_argument('--roots',type=int,default=43); p.add_argument('--stop-file',type=Path)
    a=p.parse_args()
    if not 1<=a.roots<=43: p.error('Expected 1..43 new roots')
    groups=load(a.archives); print(json.dumps(inventory(groups),indent=2),flush=True)
    if not a.run: print('Preview only; no writes or engine searches.',flush=True); return
    exe,net=assets(a)
    sys.path.insert(0,str(HERE.parent/'N002'))
    from recover import configure
    from smallnet import SmallNet
    model=SmallNet(net.read_bytes())
    RESULTS.mkdir(parents=True,exist_ok=True)
    for n in ('n004-diagnostic.lock','n003.lock','n003c.lock','n003d.lock','n002.lock','acq002a.lock','acq002b.lock','acq003.lock','referee.lock','magnitude.lock','e025-auto.lock','e018.lock'):
        if (RESULTS/n).exists(): p.error('Research lock present: '+n)
    if (ARENA/'runs'/'.active.lock').exists(): p.error('Dedicated runner active')
    lock=RESULTS/'n004-diagnostic.lock'; lock.mkdir(); study=RESULTS/'n004-diagnostic-v1'; status={}
    try:
        study.mkdir(exist_ok=True)
        plan=dict(schema='n004-diagnostic-v1',archives=SOURCES,small_sha256=SMALL_SHA,small_net_sha256=NET_SHA,budgets=list(BUDGETS),threads=1,hash_mib=32,
                  roots=groups,source_sha256={f.name:digest(f) for f in (HERE/'diagnostic_metrics.py',HERE/'run_student_diagnostic.py')})
        # JSON roundtrip normalizes source tuples for cache equality.
        plan=json.loads(json.dumps(plan)); mp=study/'plan.json'
        if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=plan: raise ValueError('Plan changed')
        if not mp.exists():
            if list(study.glob('root-*.json')): raise ValueError('Orphaned cached results')
            dump(mp,plan)
        pending=[]; records={}
        for i,g in enumerate(groups):
            f=study/f'root-{i:02}.json'
            if f.exists():
                r=json.loads(f.read_text(encoding='utf-8'))
                if r['root']!=g['root']: raise ValueError('Cached root mismatch')
                records[i]=r
            else: pending.append((i,g))
        if len(list(study.glob('root-*.json')))!=len(records): raise ValueError('Unexpected cached files')
        with ExitStack() as stack:
            if pending:
                engine=configure(stack,exe,net,1,32)
                for i,g in pending[:a.roots]:
                    if a.stop_file and a.stop_file.exists(): break
                    start=perf_counter(); r=run_group(g,engine,model,exe,net); r['elapsed_seconds']=perf_counter()-start
                    dump(study/f'root-{i:02}.json',r); records[i]=r
                    print('Saved',g['root']['id'],len(records),'/',len(groups),flush=True)
        summary=summarize(list(records.values())); dump(study/'summary.json',summary); print(json.dumps(summary,indent=2),flush=True)
        status=dict(status='ok',completed_roots=len(records),planned_roots=len(groups))
    except BaseException as e:
        status=dict(status='error',error_type=type(e).__name__,error=str(e)); raise
    finally:
        try:
            out=ARENA/'runs'; out.mkdir(parents=True,exist_ok=True)
            dst=out/('n004-diagnostic-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.zip')
            with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('run-status.json',json.dumps(status,indent=2))
                for f in sorted(study.glob('*.json')): z.write(f,study.name+'/'+f.name)
            print('Upload:',dst,flush=True)
        finally: lock.rmdir()


if __name__=='__main__': main()
