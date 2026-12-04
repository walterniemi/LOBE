#!/usr/bin/env python3
"""Resumable paired native-engine research matches. python-chess required."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import time

import chess
import chess.engine
import chess.pgn
from build import ARMS, BASE, NET, NET_SHA, sha

def atomic_json(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    os.replace(tmp, path)

def cohort(path, count, seed):
    if path.suffix.lower() == ".json":
        rows = json.loads(path.read_text(encoding="utf-8-sig"))["openings"]
        if len(rows) != count:
            raise ValueError("Frozen JSON cohort must have exactly --pairs roots")
    else:
        # Uniform reservoir of EPD rows; reject duplicate or invalid sampled roots.
        rng = random.Random(seed)
        rows = []
        seen = 0
        with path.open(encoding="utf-8-sig") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                row = " ".join(parts[:4])
                seen += 1
                if len(rows) < count:
                    rows.append(row)
                else:
                    j = rng.randrange(seen)
                    if j < count:
                        rows[j] = row
        if len(rows) != count:
            raise ValueError("Not enough openings")
    roots = []
    for row in rows:
        b = chess.Board(row if len(row.split()) == 6 else row + " 0 1")
        if not b.is_valid() or b.is_game_over(claim_draw=True):
            raise ValueError("Invalid or terminal root: " + row)
        roots.append(b.fen())
    if len(set(roots)) != len(roots):
        raise ValueError("Duplicate sampled roots; use a deduplicated cohort or different seed")
    return roots

def points(r):
    return .5 if r["result"] == "1/2-1/2" else float((r["result"] == "1-0") == (r["color"] == "white"))

def elo(s):
    return 400 * math.log10(s/(1-s)) if 0 < s < 1 else None

def summary(rows, arms, bootstrap=False):
    result = {}
    for arm in arms:
        games = [r for r in rows if r["arm"] == arm]
        scores = [points(r) for r in games]
        pair = {}
        for r in games:
            pair.setdefault(r["opening"], []).append(r)
        paired = [sum(points(r) for r in p)/2 for p in pair.values()
                  if len(p) == 2 and {r["color"] for r in p} == {"white","black"}]
        pent = [paired.count(k/4) for k in range(5)]
        ci = None
        if bootstrap and len(paired) >= 2:
            rng = random.Random(781)
            sims = sorted(sum(rng.choices(paired,k=len(paired)))/len(paired) for _ in range(4000))
            ci = [sims[99],sims[3899]]
        s = sum(scores)/len(scores) if scores else None
        ps = sum(paired)/len(paired) if paired else None
        row = dict(games=len(scores),wins=scores.count(1),draws=scores.count(.5),losses=scores.count(0),
                   score=s,elo=elo(s) if s is not None else None,complete_pairs=len(paired),
                   paired_score=ps,paired_elo=elo(ps) if ps is not None else None,
                   pentanomial=pent,paired_score_ci95=ci,
                   paired_elo_ci95=[elo(x) for x in ci] if ci else None,
                   cap_draws=sum(r["termination"]=="PLY_CAP_DRAW" for r in games))
        for side in ("arm","control"):
            buckets = [r["metrics"][side] for r in games]
            m = {k:sum(b[k] for b in buckets) for k in ("moves","nodes","seconds","depth","quiet_moves","quiet_nodes","quiet_seconds","quiet_depth")}
            row[side+"_metrics"] = dict(moves=m["moves"],nps=m["nodes"]/m["seconds"] if m["seconds"] else None,
                depth=m["depth"]/m["moves"] if m["moves"] else None,
                nodes_per_move=m["nodes"]/m["moves"] if m["moves"] else None,
                quiet_complex_proxy=dict(moves=m["quiet_moves"],nps=m["quiet_nodes"]/m["quiet_seconds"] if m["quiet_seconds"] else None,
                depth=m["quiet_depth"]/m["quiet_moves"] if m["quiet_moves"] else None,
                node_share=m["quiet_nodes"]/m["nodes"] if m["nodes"] else None))
        result[arm] = row
    return result

def dashboard(rows, arms, total, active, failed, started):
    def fmt(x, scale=1, decimals=0):
        return "--" if x is None else f"{x/scale:.{decimals}f}"
    print(f'[{time.strftime("%H:%M:%S")}] ARENA | {len(rows)}/{total} accepted | active {active} | failed {failed} | session {time.monotonic()-started:.0f}s')
    print(" ENGINE                  W/D/L      SCORE    Elo    PAIRS   kNPS / CTRL    DEPTH / CTRL   N/MOVE / CTRL")
    ranked=sorted(summary(rows,arms).items(),key=lambda x:x[1]["score"] if x[1]["score"] is not None else -1,reverse=True)
    for arm,r in ranked:
        a,b=r["arm_metrics"],r["control_metrics"]
        wdl=f'{r["wins"]}/{r["draws"]}/{r["losses"]}'
        score=fmt(r["score"],.01,1)+"%"
        er="--" if r["elo"] is None else f'{r["elo"]:+.0f}'
        nps=fmt(a["nps"],1000)+"/"+fmt(b["nps"],1000)
        depth=fmt(a["depth"],1,1)+"/"+fmt(b["depth"],1,1)
        nm=fmt(a["nodes_per_move"])+"/"+fmt(b["nodes_per_move"])
        print(f' {arm:<23} {wdl:<10} {score:>7} {er:>6} {r["complete_pairs"]:>6} {nps:>14} {depth:>15} {nm:>16}')
    print(" QUIET COMPLEX PROXY | played move class only")
    for arm,r in ranked:
        a,b=[r[s+"_metrics"]["quiet_complex_proxy"] for s in ("arm","control")]
        print(f' {arm:<23} moves {a["moves"]}/{b["moves"]} | kNPS {fmt(a["nps"],1000)}/{fmt(b["nps"],1000)} | depth {fmt(a["depth"],1,1)}/{fmt(b["depth"],1,1)} | share {fmt(a["node_share"],.01,1)}%/{fmt(b["node_share"],.01,1)}%')
    print(flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",required=True,type=Path)
    p.add_argument("--openings",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--pairs",type=int,default=40)
    p.add_argument("--nodes",type=int,default=100000)
    p.add_argument("--ms",type=int,default=0,help="Positive value selects equal movetime instead of nodes")
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--seed",type=int,default=20261204)
    p.add_argument("--hash",type=int,default=32)
    p.add_argument("--max-plies",type=int,default=300)
    p.add_argument("--arms",nargs="+",default=list(ARMS[1:]))
    p.add_argument("--allow-identical",action="store_true")
    p.add_argument("--retry-failed",action="store_true")
    a=p.parse_args()
    if min(a.pairs,a.nodes,a.workers,a.hash,a.max_plies)<=0 or a.ms<0:
        p.error("Invalid budget or limits")
    arms=tuple(a.arms)
    if not arms or len(arms)!=len(set(arms)) or "CONTROL" in arms:
        p.error("Unique experimental arms required")
    build,out=a.build.resolve(),a.out.resolve()
    manifest=build/"build-manifest.json"
    m=json.loads(manifest.read_text(encoding="utf8"))
    if m["schema"]!="final-quartet-build-v1" or m["status"]!="verified_builds" or m["source"]!=BASE or m["network_sha256"]!=NET_SHA or m.get("audit"):
        raise RuntimeError("Non-audit verified build required")
    paths={}
    for arm in ("CONTROL",*arms):
        row=m["builds"][arm]
        exe=(build/row["executable"]).resolve(strict=True)
        if build not in exe.parents or sha(exe)!=row["sha256"] or sha(exe.parent/NET)!=NET_SHA:
            raise RuntimeError("Binary or NNUE mismatch: "+arm)
        proof=row["source_verification"]
        if proof["roundtrip_verified"] is not True or (arm=="CONTROL")!= (not proof["targets"]):
            raise RuntimeError("Invalid source verification: "+arm)
        for rel,v in proof["targets"].items():
            if sha(build/arm/rel)!=v["after"] or v["before"]==v["after"]:
                raise RuntimeError("Source mismatch: "+arm)
        if arm!="CONTROL" and m["search_gates"][arm]["identical"] and not (a.allow_identical or arm=="TRINITY-MASK-0"):
            raise RuntimeError("Identical bench arm; inspect or explicitly allow: "+arm)
        paths[arm]=exe
    cfg=dict(schema="final-quartet-arena-v1",build_manifest_sha256=sha(manifest),
             runner_sha256=sha(Path(__file__)),opening_source_sha256=sha(a.openings),
             pairs=a.pairs,arms=list(arms),nodes=a.nodes if not a.ms else None,ms=a.ms or None,
             hash_mb=a.hash,threads=1,max_plies=a.max_plies,seed=a.seed,cap_policy="draw; separately reported")
    plan_path=out/"plan.json"
    if out.exists():
        plan=json.loads(plan_path.read_text(encoding="utf8"))
        if plan["config"]!=cfg:
            raise RuntimeError("Resume configuration changed")
        roots,tasks=plan["openings"],plan["tasks"]
    else:
        roots=cohort(a.openings,a.pairs,a.seed)
        tasks=[dict(id=f"{i+1:04d}-{arm}-{color}",opening=i,arm=arm,color=color)
               for i in range(len(roots)) for arm in arms for color in ("white","black")]
        out.mkdir(parents=True)
        atomic_json(plan_path,dict(config=cfg,openings=roots,tasks=tasks))
        atomic_json(out/"cohort.json",dict(openings=roots))
    games=out/"games"
    games.mkdir(exist_ok=True)
    rows=[]
    todo=[]
    failures=[]
    for task in tasks:
        work=games/task["id"]
        receipt=work/"result.json"
        if receipt.exists():
            r=json.loads(receipt.read_text(encoding="utf8"))
            if any(r[k]!=v for k,v in task.items()) or any(sha(work/k)!=v for k,v in r["files"].items()) or set(r["files"])!={"game.pgn","moves.jsonl"}:
                raise RuntimeError("Corrupt accepted receipt: "+task["id"])
            rows.append(r)
        elif (work/"failure.json").exists() and not a.retry_failed:
            failures.append(task["id"])
        else:
            todo.append(task)
    def play(task):
        work=games/task["id"]
        work.mkdir(exist_ok=True)
        if (work/"failure.json").exists():
            (work/"failure.json").unlink()
        arm=task["arm"]
        white,black=(arm,"CONTROL") if task["color"]=="white" else ("CONTROL",arm)
        board=chess.Board(roots[task["opening"]])
        game=chess.pgn.Game()
        game.setup(board)
        game.headers.update(Event="FINAL-QUARTET",Round=task["id"],White=white,Black=black)
        node=game
        engines={}
        metric=lambda:dict(moves=0,nodes=0,seconds=0.,depth=0,quiet_moves=0,quiet_nodes=0,quiet_seconds=0.,quiet_depth=0)
        metrics={"arm":metric(),"control":metric()}
        try:
            for name in (white,black):
                exe=paths[name]
                engine=chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=90)
                engines[name]=engine
                engine.configure({"Threads":1,"Hash":a.hash,"EvalFile":str(exe.parent/NET)})
                engine.ping()
            token=object()
            limit=chess.engine.Limit(time=a.ms/1000) if a.ms else chess.engine.Limit(nodes=a.nodes)
            plies=0
            with (work/"moves.jsonl").open("w",encoding="utf8") as trace:
                while not board.is_game_over(claim_draw=True) and plies<a.max_plies:
                    name=white if board.turn else black
                    start=time.monotonic()
                    res=engines[name].play(board,limit,game=token,info=chess.engine.INFO_ALL)
                    elapsed=time.monotonic()-start
                    move,info=res.move,res.info
                    if move is None or move not in board.legal_moves:
                        raise RuntimeError("Illegal or missing bestmove")
                    if any(k not in info for k in ("nodes","depth","score")):
                        raise RuntimeError("Missing required search telemetry")
                    capture=board.is_capture(move)
                    quiet=not capture and not move.promotion and not board.is_check() and not board.gives_check(move) and sum(len(board.pieces(pt,c)) for pt in (2,3,4,5) for c in (True,False))>=8 and board.legal_moves.count()>=25
                    score=info["score"].white()
                    row=dict(game_id=task["id"],engine=name,ply=plies+1,fen=board.fen(),uci=move.uci(),san=board.san(move),capture=capture,
                             recapture=bool(capture and board.move_stack and last_capture and move.to_square==board.peek().to_square),
                             quiet_complex_proxy=quiet,nodes=info["nodes"],depth=info["depth"],seldepth=info.get("seldepth"),
                             engine_seconds=info.get("time"),wall_seconds=elapsed,nps=info.get("nps"),cp_white=score.score(),mate_white=score.mate(),
                             pv=[m.uci() for m in info.get("pv",[])])
                    trace.write(json.dumps(row)+"\n")
                    bucket=metrics["arm" if name==arm else "control"]
                    seconds=info.get("time") or elapsed
                    for k,v in (("moves",1),("nodes",info["nodes"]),("seconds",seconds),("depth",info["depth"])):
                        bucket[k]+=v
                        if quiet: bucket["quiet_"+k]+=v
                    last_capture=capture
                    board.push(move)
                    node=node.add_variation(move)
                    node.comment=f'depth={info["depth"]} nodes={info["nodes"]} cp_white={score.score()} mate_white={score.mate()}'
                    plies+=1
            outcome=board.outcome(claim_draw=True)
            game.headers["Result"]=outcome.result() if outcome else "1/2-1/2"
            game.headers["Termination"]=outcome.termination.name if outcome else "PLY_CAP_DRAW"
            (work/"game.pgn").write_text(str(game)+"\n\n",encoding="utf8")
            r=dict(task,white=white,black=black,result=game.headers["Result"],termination=game.headers["Termination"],plies=plies,metrics=metrics,
                   files={k:sha(work/k) for k in ("game.pgn","moves.jsonl")})
            atomic_json(work/"result.json",r)
            return r
        finally:
            for e in engines.values():
                try: e.quit()
                except Exception: e.close()
    def checkpoint(active=0,final=False):
        atomic_json(out/"summary.json",dict(schema=cfg["schema"],accepted=len(rows),scheduled=len(tasks),active=active,failed=failures,
                    session_seconds=time.monotonic()-started,leaderboard=summary(rows,arms,bootstrap=final)))
    started=time.monotonic()
    pending={}
    it=iter(todo)
    pool=ThreadPoolExecutor(max_workers=a.workers)
    def fill():
        while len(pending)<a.workers and not (out/"STOP").exists():
            t=next(it,None)
            if t is None: break
            pending[pool.submit(play,t)]=t
            print("START",t["id"],flush=True)
    try:
        fill()
        dashboard(rows,arms,len(tasks),len(pending),len(failures),started)
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED,timeout=15)
            for fut in done:
                t=pending.pop(fut)
                try: rows.append(fut.result())
                except Exception as exc:
                    failures.append(t["id"])
                    atomic_json(games/t["id"]/"failure.json",dict(error=str(exc)))
                    print("FAIL",t["id"],str(exc),flush=True)
            fill()
            checkpoint(len(pending))
            dashboard(rows,arms,len(tasks),len(pending),len(failures),started)
    except KeyboardInterrupt:
        print("Interrupted; draining active games. Accepted receipts remain on disk.",flush=True)
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
        # Re-read accepted receipts after drain, including games completed during interruption.
        rows=[]
        for t in tasks:
            receipt=games/t["id"]/"result.json"
            if receipt.exists(): rows.append(json.loads(receipt.read_text(encoding="utf8")))
        checkpoint(final=True)
        with (out/"games.pgn").open("wb") as pgn, (out/"moves.jsonl").open("wb") as trace:
            for r in rows:
                for k,d in (("game.pgn",pgn),("moves.jsonl",trace)):
                    with (games/r["id"]/k).open("rb") as f: shutil.copyfileobj(f,d)
        dashboard(rows,arms,len(tasks),0,len(failures),started)

if __name__=="__main__":
    main()
