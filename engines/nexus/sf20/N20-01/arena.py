#!/usr/bin/env python3
"""Resumable paired SinglePV games; explicit --run. No extra analysis probes."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import json
import math
from pathlib import Path
import random
import time
import chess
import chess.engine
import chess.pgn
from build import ARMS, BASE, NET, REG, sha, checked_manifest
from activation_audit import boards

def atomic(path, obj):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,indent=2),encoding="utf8");tmp.replace(path)

def key(fen):
    b=chess.Board(fen if len(fen.split())==6 else fen+" 0 1")
    return " ".join(b.fen().split()[:4])

def read_openings(path):
    # Ordinals refer to the frozen file's records, before deduplication.
    text=path.read_text(encoding="utf-8-sig")
    if text.lstrip().startswith("["):
        data=json.loads(text)
        return [r if isinstance(r,str) else r["fen"] for r in data]
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]

def normalized(row):
    parts=row.split()
    fen=" ".join(parts[:6]) if len(parts)>=6 and parts[4].isdigit() and parts[5].isdigit() else " ".join(parts[:4])+" 0 1"
    b=chess.Board(fen)
    if not b.is_valid() or b.is_game_over():raise RuntimeError("Invalid or terminal opening: "+row)
    return b.fen()

def competition_outcome(b):
    """Engine-competition game end, as fastchess applies it in the SF19 Arena (no draw claims in advance):
    checkmate, stalemate, insufficient material, a position that has actually occurred three times,
    or 100 plies without a capture or pawn move. Checkmate takes precedence."""
    o=b.outcome(claim_draw=False)  # checkmate, stalemate, insufficient material (75-move/fivefold unreachable)
    if o is not None:return o
    if b.is_repetition(3):return chess.Outcome(chess.Termination.THREEFOLD_REPETITION,None)
    if b.is_fifty_moves():return chess.Outcome(chess.Termination.FIFTY_MOVES,None)
    return None

def score_points(result, white, arm):
    if result=="1/2-1/2":return .5
    return float((result=="1-0")== (white==arm))

def play(task, cfg, paths, out, timeout):
    ident=task["id"];folder=out/"games"/ident
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/"accepted.json").exists(): raise RuntimeError("Already accepted: "+ident)
    # An interrupted attempt remains preserved, never append to a previous trace.
    attempt=folder/("attempt-"+str(time.time_ns()));attempt.mkdir()
    atomic(attempt/"task.json",task)
    arm=task["arm"];white=arm if task["color"]=="white" else "CONTROL"
    black="CONTROL" if white==arm else arm
    b=chess.Board(cfg["openings"][task["opening"]])
    g=chess.pgn.Game();g.setup(b)
    g.headers.update(Event="NEXUS-N20-01",Round=ident,White=white,Black=black)
    node=g;engines={};rows=[];start=time.perf_counter()
    try:
        for name in (white,black):
            exe=paths[name]
            engine=chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=timeout)
            engines[name]=engine
            engine.configure({"Threads":1,"Hash":32,"EvalFile":str(exe.parent/NET),
                              "SyzygyProbeLimit":0,"UCI_LimitStrength":False,"Skill Level":20})
            engine.ping()
        tokens={n:object() for n in engines}
        limit=chess.engine.Limit(nodes=cfg["nodes"]) if cfg["mode"]=="nodes" else chess.engine.Limit(time=cfg["ms"]/1000)
        with (attempt/"moves.jsonl").open("w",encoding="utf8") as f:
            for ply in range(1,301):
                if competition_outcome(b) is not None:break
                name=white if b.turn else black
                t=time.perf_counter()
                res=engines[name].play(b,limit,game=tokens[name],info=chess.engine.INFO_ALL)
                wall=time.perf_counter()-t
                if res.move is None or res.move not in b.legal_moves:raise RuntimeError("Illegal move: "+ident)
                info=res.info;v=info.get("score");v=v.white() if v is not None else None
                row={"ply":ply,"engine":name,"fen":b.fen(),"uci":res.move.uci(),"san":b.san(res.move),
                     "capture":b.is_capture(res.move),"gives_check":b.gives_check(res.move),
                     "quiet_complex_proxy":not b.is_capture(res.move) and not res.move.promotion and not b.gives_check(res.move) and not b.is_check() and sum(len(b.pieces(t,c)) for t in (chess.KNIGHT,chess.BISHOP,chess.ROOK,chess.QUEEN) for c in (chess.WHITE,chess.BLACK))>=8 and b.legal_moves.count()>=25,
                     "in_check":b.is_check(),"depth":info.get("depth"),"nodes":info.get("nodes"),
                     "engine_seconds":info.get("time"),"wall_seconds":wall,
                     "score_cp_white":v.score() if v is not None else None,
                     "mate_white":v.mate() if v is not None else None,
                     "pv":[x.uci() for x in info.get("pv",[])]}
                if row["nodes"] is None or row["depth"] is None:raise RuntimeError("Missing node/depth telemetry")
                rows.append(row);f.write(json.dumps(row)+"\n");f.flush()
                b.push(res.move);node=node.add_variation(res.move)
                node.comment=" ".join(f"{k}={row[k]}" for k in ("depth","nodes","engine_seconds","score_cp_white","mate_white"))
        outcome=competition_outcome(b);cap=outcome is None
        result="1/2-1/2" if cap else outcome.result()
        g.headers["Result"]=result
        g.headers["Termination"]="PLY_CAP_DRAW" if cap else outcome.termination.name
        (attempt/"games.pgn").write_text(str(g)+"\n\n",encoding="utf8")
        # Replay the saved PGN, including the SetUp FEN, before accepting.
        with (attempt/"games.pgn").open(encoding="utf8") as f:
            replay=chess.pgn.read_game(f)
        if replay.errors or [m.uci() for m in replay.mainline_moves()]!=[x["uci"] for x in rows]:
            raise RuntimeError("PGN replay mismatch")
        replayed=competition_outcome(replay.end().board())
        if not cap and (replayed is None or replayed.result()!=result):
            raise RuntimeError("PGN result mismatch")
        if cap and len(rows)!=300:raise RuntimeError("Premature cap")
        receipt={**task,"white":white,"black":black,"result":result,"cap_draw":cap,"plies":len(rows),
                 "seconds":time.perf_counter()-start,"attempt":attempt.name,
                 "pgn_sha256":sha(attempt/"games.pgn"),"moves_sha256":sha(attempt/"moves.jsonl")}
        atomic(folder/"accepted.json",receipt)
        return receipt
    except Exception as exc:
        atomic(attempt/"failed.json",{"error":str(exc)});raise
    finally:
        for engine in engines.values():
            try:engine.quit()
            except Exception:engine.close()

def elo(p):
    return 400*math.log10(p/(1-p)) if 0<p<1 else None

def metrics(rows):
    def group(xs):
        timed=[r for r in xs if r["engine_seconds"] is not None and r["engine_seconds"]>0]
        seconds=sum(r["engine_seconds"] for r in timed)
        return {"moves":len(xs),"nps":sum(r["nodes"] for r in timed)/seconds if seconds else None,
                "nodes_per_move":sum(r["nodes"] for r in xs)/len(xs) if xs else None,
                "depth":sum(r["depth"] for r in xs)/len(xs) if xs else None,
                "total_reported_nodes":sum(r["nodes"] for r in xs),
                "reported_seconds":seconds,"nps_coverage":len(timed)/len(xs) if xs else None}
    all_=group(rows);quiet=group([r for r in rows if r["quiet_complex_proxy"]])
    quiet["reported_node_share"]=quiet["total_reported_nodes"]/all_["total_reported_nodes"] if all_["total_reported_nodes"] else None
    return {"all":all_,"quiet_complex_proxy":quiet}

def summary(receipts,cfg,out):
    leaders=[]
    for arm in ARMS[1:]:
        rs=[r for r in receipts if r["arm"]==arm]
        groups={}
        for r in rs:groups.setdefault(r["opening"],[]).append(r)
        complete=[g for g in groups.values() if len(g)==2 and {r["color"] for r in g}=={"white","black"}]
        pts=[score_points(r["result"],r["white"],arm) for r in rs]
        pair=[sum(score_points(r["result"],r["white"],arm) for r in g)/2 for g in complete]
        p=sum(pts)/len(pts) if pts else None
        pp=sum(pair)/len(pair) if pair else None
        ci=None
        if len(pair)>=2:
            rng=random.Random(781)
            means=sorted(sum(rng.choices(pair,k=len(pair)))/len(pair) for _ in range(4000))
            ci=[means[99],means[3899]]
        rows=[json.loads(line) for r in rs for line in (out/"games"/r["id"]/r["attempt"]/"moves.jsonl").read_text().splitlines()]
        leaders.append({"engine":arm,"games":len(rs),"wins":pts.count(1),"draws":pts.count(.5),"losses":pts.count(0),
            "score":p,"elo":elo(p) if p is not None else None,"complete_pairs":len(complete),"paired_score":pp,
            "paired_elo":elo(pp) if pp is not None else None,"paired_score_ci95":ci,
            "paired_elo_ci95":[elo(x) for x in ci] if ci else None,
            "pentanomial":[pair.count(k/4) for k in range(5)],"cap_draws":sum(r["cap_draw"] for r in rs),
            "engine_metrics":metrics([r for r in rows if r["engine"]==arm]),
            "control_metrics":metrics([r for r in rows if r["engine"]=="CONTROL"])})
    atomic(out/"summary.json",{"schema":"lobe20-arena-v1","mode":cfg["mode"],"accepted":len(receipts),
        "scheduled":len(cfg["tasks"]),"leaderboard":leaders})
    print("ARENA",len(receipts),"/",len(cfg["tasks"]),flush=True)
    for x in sorted(leaders,key=lambda x:x["score"] if x["score"] is not None else -1,reverse=True):
        a=x["engine_metrics"]["all"];b=x["control_metrics"]["all"]
        print(x["engine"],f'{x["wins"]}/{x["draws"]}/{x["losses"]}',"Elo",x["elo"],"pairs",x["complete_pairs"],
              "kNPS",round(a["nps"]/1000) if a["nps"] else "-", "/",round(b["nps"]/1000) if b["nps"] else "-",
              "depth",round(a["depth"],2) if a["depth"] else "-", "/",round(b["depth"],2) if b["depth"] else "-",flush=True)

def collect(out,cfg):
    result=[]
    expected={x["id"]:x for x in cfg["tasks"]}
    for p in sorted((out/"games").glob("*/accepted.json")):
        r=json.loads(p.read_text());task=expected.get(r["id"])
        if task is None or any(r[k]!=v for k,v in task.items()):raise RuntimeError("Receipt mismatch "+str(p))
        a=p.parent/r["attempt"]
        if sha(a/"games.pgn")!=r["pgn_sha256"] or sha(a/"moves.jsonl")!=r["moves_sha256"]:
            raise RuntimeError("Receipt payload changed "+str(p))
        result.append(r)
    if len({r["id"] for r in result})!=len(result):raise RuntimeError("Duplicate receipt")
    return result

def export(out,receipts):
    # Canonical exports reconstructed only from accepted immutable attempts.
    with (out/"games.pgn").open("w",encoding="utf8") as pgn,(out/"moves.jsonl").open("w",encoding="utf8") as mv:
        for r in sorted(receipts,key=lambda x:x["id"]):
            a=out/"games"/r["id"]/r["attempt"]
            pgn.write((a/"games.pgn").read_text())
            for line in (a/"moves.jsonl").read_text().splitlines():
                mv.write(json.dumps({"game_id":r["id"],"arm":r["arm"],**json.loads(line)})+"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("build","audit","openings","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--mode",choices=("nodes",),default="nodes")
    p.add_argument("--nodes",type=int,default=100000);p.add_argument("--ms",type=int,default=200)
    p.add_argument("--pairs",type=int,required=True);p.add_argument("--workers",type=int,required=True)
    p.add_argument("--start",type=int,required=True,help="One-based opening record")
    p.add_argument("--exclude",type=Path,action="append",required=True,help="Explicit prior-cohort FEN/EPD file; repeat for all previous cohorts")
    p.add_argument("--seed",type=int,default=20261204);p.add_argument("--timeout",type=float,default=60)
    p.add_argument("--pilot",action="store_true");p.add_argument("--run",action="store_true")
    p.add_argument("--limit",type=int,default=0,help="play at most this many outstanding games this session (smoke check); 0 = all")
    a=p.parse_args()
    if min(a.start,a.pairs,a.workers,a.nodes,a.ms,a.timeout)<=0:p.error("Positive limits required")
    if a.nodes not in (100000,500000,1000000):p.error("approved fixed-node stages only")
    build=a.build.resolve();out=a.out.resolve();mp=build/"build-manifest.json"
    m=checked_manifest(build);audit=json.loads(a.audit.read_text())
    if audit.get("schema")!="lobe20-activation-v1" or not audit["passed"] or audit["build_manifest_sha256"]!=sha(mp):
        raise RuntimeError("Activation audit required for this exact build")
    paths={}
    for arm in ARMS:
        asset=m["builds"][arm];exe=(build/asset["executable"]).resolve()
        if sha(exe)!=asset["sha256"] or sha(exe.parent/NET)!=m["network_sha256"]:raise RuntimeError("Asset changed "+arm)
        if arm!="CONTROL" and (not audit["arms"][arm]["passed"] or audit["arms"][arm]["competitive_sha256"]!=asset["sha256"]):
            raise RuntimeError("Activation/competitive binary mismatch")
        paths[arm]=exe
    records=read_openings(a.openings)
    if len(records)<a.start-1+a.pairs:raise RuntimeError("Frozen opening block is too short")
    exclude={key(f) for f in audit["cohort"]}
    for path in a.exclude:
        for row in read_openings(path):
            # Historical exclusions may include terminal positions; parse only FEN4.
            exclude.add(key(" ".join(row.split()[:4])))
    # Reject overlap rather than silently resample the requested block.
    for row in records[:a.start-1]:
        exclude.add(key(" ".join(row.split()[:4])))
    opens=[normalized(r) for r in records[a.start-1:a.start-1+a.pairs]]
    keys=[key(f) for f in opens]
    if len(set(keys))!=len(keys) or set(keys)&exclude:
        raise RuntimeError("Opening block contains duplicate or previously used roots; choose a new predeclared block")
    tasks=[{"id":f"{i+1:03d}-{arm}-{color}","opening":i,"arm":arm,"color":color}
           for i in range(a.pairs) for arm in ARMS[1:] for color in ("white","black")]
    # Pilot is one complete reversed pair per arm. Keep every subsequent pair together.
    pilot_size=2*(len(ARMS)-1)
    pairs=[tasks[i:i+2] for i in range(pilot_size,len(tasks),2)]
    random.Random(a.seed+1).shuffle(pairs)
    rng=random.Random(a.seed+2)
    pilot=[tasks[i:i+2] for i in range(0,pilot_size,2)]
    for pair in pilot+pairs:
        if rng.randrange(2):pair.reverse()
    tasks=[t for pair in pilot+pairs for t in pair]
    cfg={"schema":"lobe20-arena-v1","build_manifest_sha256":sha(mp),"audit_sha256":sha(a.audit),
         "opening_file_sha256":sha(a.openings),"runner_sha256":sha(Path(__file__)),
         "opening_start_one_based":a.start,"exclusion_sha256":[sha(x) for x in a.exclude],
         "mode":a.mode,"nodes":a.nodes if a.mode=="nodes" else None,"ms":a.ms if a.mode=="time" else None,
         "workers":a.workers,"seed":a.seed,"openings":opens,"tasks":tasks,"threads":1,"hash_mb":32}
    if (out/"plan.json").exists():
        frozen=json.loads((out/"plan.json").read_text())
        # At fixed nodes the worker count changes only speed, never a game, so it may differ on resume
        # (the plan keeps the value of the first start). In time mode it is frozen like everything else.
        free={"workers"} if a.mode=="nodes" else set()
        if {k:v for k,v in frozen.items() if k not in free}!={k:v for k,v in cfg.items() if k not in free}:
            raise RuntimeError("Frozen plan mismatch; use a new output directory")
    print("LOBE20",len(tasks),"games; mode",a.mode,"workers",a.workers,"pilot",a.pilot,flush=True)
    if not a.run:return
    out.mkdir(parents=True,exist_ok=True);(out/"games").mkdir(exist_ok=True)
    lock=out/"RUNNING"
    with lock.open("x") as f:f.write(str(time.time_ns()))
    try:
        if not (out/"plan.json").exists():atomic(out/"plan.json",cfg)
        receipts=collect(out,cfg);done={r["id"] for r in receipts}
        if not a.pilot and not all(t["id"] in done for t in tasks[:pilot_size]):
            raise RuntimeError("Complete and inspect the explicit pilot before screen")
        todo=iter([t for t in (tasks[:pilot_size] if a.pilot else tasks) if t["id"] not in done][:a.limit or None])
        failure=None
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            active={}
            def fill():
                while len(active)<a.workers and failure is None and not (out/"STOP").exists():
                    t=next(todo,None)
                    if t is None:break
                    print("START",t["id"],flush=True)
                    active[pool.submit(play,t,cfg,paths,out,a.timeout)]=t
            fill()
            while active:
                ready,_=wait(active,return_when=FIRST_COMPLETED)
                for f in ready:
                    t=active.pop(f)
                    try:
                        r=f.result();receipts.append(r);print("FINISH",r["id"],r["result"],flush=True)
                        if len(receipts)%100==0:
                            print("Progress",len(receipts),"/",len(tasks),flush=True)
                        if len(receipts)%500==0:summary(receipts,cfg,out)
                    except Exception as exc:
                        failure=exc;print("FAILED",t["id"],str(exc),flush=True)
                fill()
        checked_manifest(build)
        export(out,receipts);summary(receipts,cfg,out)
        if failure:raise RuntimeError("Game failure; inspect preserved attempts before resuming") from failure
    finally:lock.unlink()

if __name__=="__main__":main()
