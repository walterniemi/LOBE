"""Explicit, short fixed-node SF19 workload probe. No competitive games."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from pathlib import Path
import time
import sys
import platform
from statistics import mean
import chess
import chess.engine
from build_finale import B as b
from protocol import GAME_WORKERS, REVIEW_WORKERS, probe_jobs
from affinity_exec import pin
from run_finale import placement,identity,sampled_roots,BOOK_SHA,verify_match_builds,DEFAULT_STOCK

NODES=2_000_000


def probe_task(ref,net,mask,fen,role,index,barrier):
    pin(mask)
    board=chess.Board(fen)
    with chess.engine.SimpleEngine.popen_uci(ref,cwd=str(Path(ref).parent),timeout=60) as e:
        if e.id.get("name")!="Stockfish 19":
            raise ValueError("unexpected stock referee")
        e.configure(dict(Threads=1,Hash=32 if role=="game" else 16,EvalFile=net,
                         UCI_LimitStrength=False,SyzygyProbeLimit=0))
        e.ping()
        barrier.wait(timeout=90)
        started=time.monotonic()
        infos=e.analyse(board,chess.engine.Limit(nodes=NODES),
                       multipv=1 if role=="game" else 2,game=object())
        elapsed=time.monotonic()-started
        nodes=max(x.get("nodes",0) for x in infos)
        if nodes<=0 or elapsed<=0:
            raise ValueError("probe has no measurable nodes")
        return dict(role=role,index=index,fen=fen,nodes=nodes,elapsed_seconds=elapsed,
                    nps=nodes/elapsed,depth=infos[0].get("depth"))


def phase(ref,net,cpus,fens,with_reviews):
    tasks=probe_jobs(cpus,fens,with_reviews)
    with mp.Manager() as manager:
        barrier=manager.Barrier(len(tasks))
        with ProcessPoolExecutor(max_workers=len(tasks)) as pool:
            futures=[pool.submit(probe_task,ref,net,mask,fen,role,i,barrier)
                     for role,i,mask,fen in tasks]
            return [f.result() for f in futures]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--builds",type=Path,default=b.DEFAULT_BUILD)
    p.add_argument("--stock-builds",type=Path,default=DEFAULT_STOCK)
    p.add_argument("--book",type=Path,default=b.ARENA/"UHO_Lichess_4852_v1.epd")
    p.add_argument("--game-cpus",required=True)
    p.add_argument("--review-cpus",required=True)
    p.add_argument("--out",type=Path,default=b.ARENA/"relay-bastion-probe.json")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    cpus=placement(a)
    a.builds=a.builds.resolve(strict=True)
    bp,binaries=verify_match_builds(a)
    ref=binaries["Stockfish19"]
    net=identity(bp["net"],b.NET_SHA)
    a.out=a.out.resolve()
    b.outside(a.out,b.ROOT)
    b.outside(a.out,a.builds)
    book=identity(a.book,BOOK_SHA)
    roots,_=sampled_roots(Path(book["path"]),set())
    fens=[chess.Board.from_epd(x)[0].fen() for x in roots[:GAME_WORKERS]]
    b.log(f"RESOURCE PROBE | {GAME_WORKERS} game searches alone, then {GAME_WORKERS} game + {REVIEW_WORKERS} review searches | {NODES:,} nodes each")
    if not a.run:
        b.log("Preview only. No engine launched.")
        return
    if a.out.exists():
        raise ValueError("probe output already exists; use a new filename")
    original=Path(bp["upstream_dir"]).parent.parent
    if list((original/"results").glob("*.lock")):
        raise RuntimeError("Original LOBE research job active")
    with b.lab_lock():
        b.log("PROBE 1/2 | isolated six game searches")
        alone=phase(ref["path"],net["path"],cpus,fens,False)
        b.log("PROBE 2/2 | concurrent six game + four review searches")
        concurrent=phase(ref["path"],net["path"],cpus,fens,True)
        isolated=mean(r["nps"] for r in alone)
        loaded=mean(r["nps"] for r in concurrent if r["role"]=="game")
        ratio=loaded/isolated
        result=dict(schema="relay-bastion-resource-probe-v1",referee=ref,network=net,placement=cpus,
                    book=book,benchmark_fens=fens,
                    environment=dict(python=sys.version,chess=chess.__version__,platform=platform.platform()),
                    nodes_requested=NODES,isolated=alone,concurrent=concurrent,
                    isolated_mean_game_nps=isolated,concurrent_mean_game_nps=loaded,
                    throughput_ratio=ratio,
                    note="Short fixed-node proxy, single pass per condition, not a thermal or timed Elo guarantee.")
        a.out.parent.mkdir(parents=True,exist_ok=True)
        b.dump(a.out,result)
        b.log(f"Concurrent game throughput: {ratio:.1%} of isolated; report: {a.out}")
        if ratio<.90:
            b.log("WARNING: >10% measured throughput loss; investigate affinity or explicitly accept before timed play.")

if __name__=="__main__":
    main()
