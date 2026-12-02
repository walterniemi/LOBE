"""Read-only consumer of accepted QUANTUM pairs. Bounded local analysis workers.

No runner edits, no game launches. Explicit --allow-live required to overlap
a timed tournament. CPU priority reduces, but does not eliminate, interference.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile
from types import SimpleNamespace
from statistics import mean

import analyze_game as ag
import chess
import chess.engine

sys.path.insert(0,str(ag.ROOT/"engines/quantum/tournament"))
import run_four as tournament


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def jobs(study,plan):
    """Only runner-validated pairs. Never read an in-progress PGN."""
    done=tournament.scan(study,plan)
    for task in plan["tasks"]:
        key=(task["round"],task["variant"])
        if key not in done:
            continue
        attempt, games=done[key]
        pgn=attempt/"games.pgn"
        receipt=ag.load(attempt/"accepted.json")
        for n,g in enumerate(games,1):
            yield dict(id=f"{key[0]:02d}-{key[1]}-g{n}",pgn=str(pgn),
                       sha256=receipt["pgn_sha256"],game=n,variant=key[1],
                       round=key[0],color="white" if g["white"] else "black",
                       plies=g["plies"],result=g["result"],points=g["points"],
                       cause=g["cause"])


@contextmanager
def queue_lock(out):
    out.mkdir(parents=True,exist_ok=True)
    # One coordinator across all review profiles on this Arena.
    lock=ag.ARENA/"runs"/".review-queue.lock"
    lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open("x",encoding="utf-8") as f:
        f.write(str(os.getpid())+"\n")
    try:
        yield
    finally:
        lock.unlink()


def policy(a):
    # The match runner holds .active.lock. Other workloads remain excluded.
    if a.allow_live:
        if sys.platform!="win32":
            raise RuntimeError("live mode currently supports Windows only")
        import ctypes
        kernel=ctypes.windll.kernel32
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000):
            raise OSError("cannot set below-normal process priority")
        # This is a conservative logical-CPU admission check, not proof of
        # physical-core, memory-bandwidth, or thermal isolation.
        if (os.cpu_count() or 1)<a.workers+4:
            raise RuntimeError("insufficient logical CPUs; reduce --workers or use offline mode")
        return subprocess.BELOW_NORMAL_PRIORITY_CLASS
    return 0


def eligible(a):
    if getattr(a,"offline_owned",False):
        return True
    lock=ag.ARENA/"runs/.active.lock"
    if not lock.exists():
        return True
    if not a.allow_live:
        return False
    # The QUANTUM builder and match share this lock prefix; the operator must
    # not launch a build alongside live review. Other named locks are refused.
    try:
        content=lock.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return content.startswith("QUANTUM four ")


def session(a,plan):
    base=plan["inputs"]
    ref=ag.ident(Path(base["binaries"]["Stockfish19"]["path"]))
    net=ag.ident(Path(base["net"]["path"]))
    if ref["sha256"]!=base["binaries"]["Stockfish19"]["sha256"] or net["sha256"]!=ag.NET_SHA:
        raise ValueError("referee or network differs from frozen match")
    ev=Path(ref["path"]).parents[2]/"validated.json"
    if ag.sha(ev)!=base["binaries"]["Stockfish19"]["evidence_sha256"]:
        raise ValueError("referee evidence mismatch")
    if ag.load(ev)["id"]!="Stockfish19":
        raise ValueError("not the stock referee")
    if net!=base["net"]:
        raise ValueError("network identity mismatch")
    cj=ag.ident(a.chess_js)
    # Verify the pinned JS and chess.js dependency without launching Stockfish.
    subprocess.run([a.node,str(ag.HERE/"review.js"),cj["path"]],
                   input='{"positions":[],"moves":[]}',text=True,encoding="utf-8",
                   stdout=subprocess.PIPE,check=True,timeout=60)
    return dict(schema="lobbychess-production-review-v2",study=str(a.study),
                tournament_plan_sha256=ag.sha(a.study/"plan.json"),referee=ref,
                network=net,chess_js=cj,book=ag.ident(a.chess_js.resolve().parent/"opening_book.8fa1135a.js"),depth=15,node_cap=None,great_verify_depth=20,
                threads=1,hash_mib=16,multipv=2,
                sources={p.name:ag.sha(p) for p in [Path(__file__),ag.HERE/"analyze_game.py",
                                                  ag.HERE/"review.js",ag.HERE/"provenance.json"]})


def checkpoint(out,j):
    folder=out/j["id"]
    s=folder/"status.json"
    if not s.exists():
        return 0,False
    data=ag.load(s)
    if data["job"]!=j:
        raise ValueError("job identity changed: "+j["id"])
    return data["positions"],data["complete"]


def evaluate(e,b,depth):
    # LobbyChess service evaluates the FEN, not the game history. Fresh hash
    # per search is intentional for deterministic checkpoint/restart semantics.
    if b.is_game_over():
        return ag.analyze(e,b,SimpleNamespace(depth=depth,nodes=None))
    return ag.analyze(e,b.copy(stack=False),SimpleNamespace(depth=depth,nodes=None))


def classify(a,s,data,positions,checks,loser):
    payload=dict(data,positions=positions,greatChecks=checks,loser=loser)
    r=subprocess.run([a.node,str(ag.HERE/"review.js"),s["chess_js"]["path"]],
                     input=json.dumps(payload),text=True,encoding="utf-8",
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=60)
    return payload,json.loads(r.stdout)


def worker(a,s,j,flags,deadline):
    folder=a.out/j["id"]
    folder.mkdir(exist_ok=True)
    pgn=Path(j["pgn"])
    if ag.sha(pgn)!=j["sha256"]:
        raise ValueError("accepted PGN changed")
    data,boards=ag.game_data(pgn,j["game"])
    if len(boards)!=j["plies"]+1:
        raise ValueError("accepted ply count mismatch")
    manifest=folder/"job.json"
    frozen=dict(job=j,session=s)
    if manifest.exists():
        if ag.load(manifest)!=frozen:
            raise ValueError("job manifest mismatch")
    else:
        if any(folder.iterdir()):
            raise ValueError("unexpected files in unplanned job")
        ag.save(manifest,frozen)
    positions=[None]*len(boards)
    for i,b in enumerate(boards):
        f=folder/f"position-{i:04d}.json"
        if f.exists():
            r=ag.load(f)
            if r["fen"]!=b.fen(en_passant="fen"):
                raise ValueError("position checkpoint mismatch")
            positions[i]=r
    todo=[i for i,r in enumerate(positions) if r is None][:a.chunk_positions]
    if todo and eligible(a) and time.monotonic()<deadline and not (a.out/"STOP").exists():
        kw={"creationflags":flags} if sys.platform=="win32" else {}
        with chess.engine.SimpleEngine.popen_uci(s["referee"]["path"],
                  cwd=str(Path(s["referee"]["path"]).parent),timeout=60,**kw) as e:
            if e.id.get("name")!="Stockfish 19":
                raise ValueError("unexpected referee UCI id")
            e.configure(dict(Threads=1,Hash=16,EvalFile=s["network"]["path"],
                             SyzygyProbeLimit=0,UCI_LimitStrength=False))
            for i in todo:
                if time.monotonic()>=deadline or (a.out/"STOP").exists() or not eligible(a):
                    break
                start=time.monotonic()
                r=evaluate(e,boards[i],15)
                r["elapsed_seconds"]=time.monotonic()-start
                ag.save(folder/f"position-{i:04d}.json",r)
                positions[i]=r
                ag.say(f"{j['id']} | position {i}/{len(boards)-1} | {r['status']} D{r['depth']} | {r['nodes']:,} nodes")
    # Production Great pass at D20. Retain explicit unverified state if
    # interrupted, and resume the remaining candidates before marking complete.
    loser=None
    if boards[-1].is_checkmate():
        loser="white" if boards[-1].turn else "black"
    elif j["cause"]=="time_forfeit" or "resign" in str(data["headers"].get("Termination","")).lower():
        loser={"1-0":"black","0-1":"white"}.get(j["result"])
    checks={}
    for f in folder.glob("great-*.json"):
        i=int(f.stem.split("-")[1])
        checks[str(i)]=ag.load(f)
    payload,review=classify(a,s,data,positions,checks,loser)
    n=sum(r is not None for r in positions)
    q=sum(bool(r and r["qualified"]) for r in positions)
    pending=[i for i in review["greatCandidates"] if str(i) not in checks]
    if n==len(boards) and pending and time.monotonic()<deadline and eligible(a) and not (a.out/"STOP").exists():
        kw={"creationflags":flags} if sys.platform=="win32" else {}
        with chess.engine.SimpleEngine.popen_uci(s["referee"]["path"],
                  cwd=str(Path(s["referee"]["path"]).parent),timeout=60,**kw) as e:
            if e.id.get("name")!="Stockfish 19":
                raise ValueError("unexpected referee UCI id")
            e.configure(dict(Threads=1,Hash=16,EvalFile=s["network"]["path"],SyzygyProbeLimit=0,UCI_LimitStrength=False))
            for i in pending:
                if time.monotonic()>=deadline or not eligible(a) or (a.out/"STOP").exists():
                    break
                r=evaluate(e,boards[i],20)
                ag.save(folder/f"great-{i:04d}.json",r)
                checks[str(i)]=r
                ag.say(f"{j['id']} | GREAT VERIFY ply {i+1} | {r['status']} D20")
        payload,review=classify(a,s,data,positions,checks,loser)
    pending=[i for i in review["greatCandidates"] if str(i) not in checks]
    ag.save(folder/"review.json",dict(payload,**review))
    summary=dict(job=j,positions=n,total=len(boards),qualified=q,
                 complete=n==len(boards) and not pending,grades=review["stats"],accuracy=review["accuracy"],
                 game_rating=review["gameRating"],great_checks=len(checks),great_pending=len(pending),
                 phase_accuracy=review["phases"],nodes=sum(r["nodes"] for r in positions if r)+sum(r["nodes"] for r in checks.values()))
    ag.save(folder/"status.json",summary)
    ag.say(f"{j['id']} | {n}/{len(boards)} attempted | {q} qualified | {'DONE' if summary['complete'] else 'checkpoint'}")
    return summary


def snapshot(a,known,s):
    rows=[]
    for j in known:
        p=a.out/j["id"]/"status.json"
        if p.exists():
            rows.append(ag.load(p))
    accepted=len(known)
    summary=dict(session=s,accepted_games_seen=accepted,attempted_games=len(rows),
                 completed_reviews=sum(r["complete"] for r in rows),
                 qualified_positions=sum(r["qualified"] for r in rows),
                 attempted_positions=sum(r["positions"] for r in rows),
                 games=rows,
                 note="Complete means every position attempted, not every position qualified. Live analysis may affect timed games.")
    # Only games with both sides rated enter a paired rating average.
    variants={}
    for v in sorted({j["variant"] for j in known}):
        subset=[r for r in rows if r["job"]["variant"]==v and r["complete"]]
        paired=[]
        for r in subset:
            scores=r.get("game_rating")
            side=r["job"]["color"]
            other="black" if side=="white" else "white"
            if scores and scores[side]["rating"] is not None and scores[other]["rating"] is not None:
                paired.append((scores[side]["rating"],scores[other]["rating"],scores[side]["accuracy"],scores[other]["accuracy"]))
        variants[v]=dict(completed_games=len(subset),rated_pairs=len(paired),
            variant_mean_rating=mean(p[0] for p in paired) if paired else None,
            stockfish_mean_rating=mean(p[1] for p in paired) if paired else None,
            mean_rating_delta=mean(p[0]-p[1] for p in paired) if paired else None,
            variant_mean_accuracy=mean(p[2] for p in paired) if paired else None,
            stockfish_mean_accuracy=mean(p[3] for p in paired) if paired else None)
    summary["variants"]=variants
    ag.save(a.out/"summary.json",summary)
    for v,r in variants.items():
        ag.say(f"{v:10} | {r['completed_games']}/40 reviewed | {r['rated_pairs']} rated games | Game Rating {r['variant_mean_rating']} vs {r['stockfish_mean_rating']}")
    ag.say(f"REVIEW QUEUE | {summary['completed_reviews']}/{accepted} games attempted in full | "
           f"{summary['qualified_positions']}/{summary['attempted_positions']} qualified positions")
    return summary


def run(a,s,plan,flags):
    deadline=time.monotonic()+a.batch_seconds
    known=list(jobs(a.study,plan))
    active={}
    failed=set()
    next_scan=0
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        while True:
            now=time.monotonic()
            stop=now>=deadline or (a.out/"STOP").exists()
            if now>=next_scan and not stop:
                known=list(jobs(a.study,plan))
                next_scan=now+(60 if not a.allow_live else 5)
            busy={j["id"] for j in active.values()}
            if not stop and eligible(a):
                # Complete earliest games first rather than spreading partial
                # reviews over the whole archive.
                pending=[]
                for j in known:
                    if j["id"] in busy or j["id"] in failed:
                        continue
                    count,complete=checkpoint(a.out,j)
                    if not complete:
                        pending.append((j["round"],j["variant"],j["game"],count,j))
                for *_,j in sorted(pending,key=lambda x:x[:4])[:max(0,a.workers-len(active))]:
                    ag.say("ASSIGN "+j["id"])
                    active[pool.submit(worker,a,s,j,flags,deadline)]=j
            if active:
                done,_=wait(active,timeout=1,return_when=FIRST_COMPLETED)
                for f in done:
                    j=active.pop(f)
                    try:
                        f.result()
                    except Exception as exc:
                        failed.add(j["id"])
                        ag.say(f"FAILED {j['id']}: {type(exc).__name__}: {exc}")
                        (a.out/j["id"]).mkdir(exist_ok=True)
                        ag.save(a.out/j["id"]/"error.json",dict(job=j,error=repr(exc)))
                if done:
                    snapshot(a,known,s)
            elif stop:
                break
            elif len(known)==160 and all(checkpoint(a.out,j)[1] or j["id"] in failed for j in known):
                break
            else:
                time.sleep(1)
    snapshot(a,known,s)
    bundle=a.out.parent/(a.out.name+"-"+stamp()+".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(a.out.rglob("*.json")):
            z.write(p,p.relative_to(a.out).as_posix())
    ag.say("Upload: "+str(bundle))
    if failed:
        raise RuntimeError("review failures: "+", ".join(sorted(failed)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path,default=ag.ARENA/"quantum-four-study-v1")
    p.add_argument("--out",type=Path)
    p.add_argument("--chess-js",type=Path,default=ag.ROOT.parent/"lobbychess/static/js/chess.min.js")
    p.add_argument("--node",default="node")
    p.add_argument("--workers",type=int,choices=range(1,5),default=4)
    p.add_argument("--chunk-positions",type=int,default=1000)
    p.add_argument("--batch-seconds",type=int,default=240)
    p.add_argument("--run",action="store_true")
    p.add_argument("--allow-live",action="store_true")
    a=p.parse_args()
    if not (1<=a.chunk_positions<=1000 and 1<=a.batch_seconds<=3600):
        p.error("invalid analysis limits")
    a.study=a.study.resolve(strict=True)
    plan=ag.load(a.study/"plan.json")
    tournament.validate_plan(plan)
    a.out=(a.out or ag.ARENA/"game-reviews"/(a.study.name+"-lobbychess-d15-d20-v2")).resolve()
    if a.out==a.study or a.study in a.out.parents or a.out==ag.ROOT or ag.ROOT in a.out.parents:
        p.error("review output must be separate from match evidence and checkout")
    ag.say(f"LOBBYCHESS QUEUE | {a.workers} workers | D15 MultiPV2 | D20 Great verification | no node cap")
    s=session(a,plan)
    known=list(jobs(a.study,plan))
    ag.say(f"{len(known)} accepted games available | {os.cpu_count()} logical CPUs | output {a.out}")
    if not a.run:
        ag.say("Preview only; no engine started.")
        return
    flags=policy(a)
    # Offline mode takes the same global lock as the tournament, preventing a
    # race with a newly started tournament. Live mode intentionally does not.
    from contextlib import nullcontext
    guard=nullcontext() if a.allow_live else ag.lock()
    with guard,queue_lock(a.out):
        mp=a.out/"session.json"
        if mp.exists():
            if ag.load(mp)!=s:
                raise ValueError("review session inputs changed")
        else:
            if any(a.out.iterdir()):
                raise ValueError("unplanned review output")
            ag.save(mp,s)
        # In offline mode own the global lock; eligible must recognize it.
        if not a.allow_live:
            a.offline_owned=True
        run(a,s,plan,flags)


if __name__=="__main__":
    main()
