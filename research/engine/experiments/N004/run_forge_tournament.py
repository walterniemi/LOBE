"""FORGE I: three frozen N004 challengers vs N0, 120 games.
Preview by default. Resumable, reverse-color pairs, live Fastchess output.
No model fitting, teacher search, tuning or auto-promotion.
"""
if __name__=="__main__":
    print("THE FORGE | starting Python and loading tournament modules...",flush=True)

import argparse
from contextlib import contextmanager, nullcontext
from collections import Counter
from datetime import datetime, timezone
import io
import json
import math
import hashlib
import os
from pathlib import Path
import platform
import random
import re
import signal
import subprocess
import sys
import threading
import time
import zipfile

import chess
import chess.pgn

HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
ROOT=R.parents[1]
ARENA=ROOT.parent/"LOBE-Arena"
BASELINE="LOBE-N004-N0"
VARIANTS=("LOBE-N004-VALUE","LOBE-N004-RANK","LOBE-N004-CORRECTIVE")
MODELS=dict(zip((BASELINE,*VARIANTS),("n0","value","rank","corrective")))
NETS={
    "n0":"61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b",
    "value":"68bff92c7e103d7e27f927378652c187363ab020769fb893e33f20d475be981a",
    "rank":"e844ebe51748650c3288965d3f1097ae62313f81c332d92c11def01f43865f93",
    "corrective":"bc1e6baaa03467719dd73a989d44e2c09c0b6a27c1611bb440962ccd2bfe8f00",
}
ENGINE_SHA="7ad764f99fb7bac6b948ee1881b11c8528088d625dcef43ec3ca5887733f66fa"
TRAINING_SHA="3187d83e7346a5a06b9394ef178125f38c8a99bf058b178dd338421ac3b9d92e"
SUMMARY_SHA="7cf15cc445c8e6c9f8796f03e4763b0b970af20f515fbd5898c1c55f79344030"
DEFAULT_FORGE=ARENA/"n004-forge/20261202T014621276005Z"
DEFAULT_EXE=Path(r"C:\Users\walte\chessprogram\LOBE\research\engine\results\n002-builds\18959cbb45ac9989-20261201T160951701417Z\src\stockfish.exe")
sys.path.insert(0,str(R/"experiments/E020"))
from run_magnitude import parse_opening_root,exclusions,key,BOOK_SHA
from forge_scheduler import schedule
from forge_dashboard import Dashboard

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def dump(path,data):
    path=Path(path)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def git(cwd,*args):
    return subprocess.run(["git","-C",str(cwd),*map(str,args)],check=True,
                          stdout=subprocess.PIPE,timeout=120).stdout

def log(message):
    print(message,flush=True)

def outside(path,root):
    path,root=path.resolve(),root.resolve()
    if path==root or root in path.parents:
        raise ValueError("output must not be inside "+str(root))

@contextmanager
def lab_lock():
    # Shared file lock is compatible with other runners' existence checks
    # and directory-based lock creation. Never remove a pre-existing lock.
    locations={R/"results",ARENA.parent/"LOBE/research/engine/results"}
    for loc in locations:
        if list(loc.glob("*.lock")):raise RuntimeError("research lock exists in "+str(loc))
    shared=ARENA/"runs";shared.mkdir(parents=True,exist_ok=True)
    if (shared/".review-queue.lock").exists():
        raise RuntimeError("Review session still active: "+str(shared/".review-queue.lock"))
    lock=shared/".active.lock"
    if lock.exists():
        raise RuntimeError("Another Arena session owns "+str(lock)+"; stop it before resuming.")
    with lock.open("x",encoding="utf-8") as f:f.write("FORGE "+str(os.getpid())+"\n")
    try:
        for loc in locations:
            if list(loc.glob("*.lock")):raise RuntimeError("research lock exists in "+str(loc))
        yield
    finally:lock.unlink()

SCHEMA="n004-forge-match-v1"
PAIRS=20
TOTAL=PAIRS*len(VARIANTS)
SEED=20261209
SCORES={"1-0":1.0,"0-1":0.0,"1/2-1/2":.5}
TC="10+0.1"
PAIR_WATCHDOG=300


@contextmanager
def heartbeat(label, detail=None):
    """Print elapsed status even when the underlying operation emits nothing."""
    start=time.monotonic()
    done=threading.Event()
    log(label)
    def pulse():
        while not done.wait(10):
            extra=""
            if detail is not None:
                try:
                    extra=" | "+detail()
                except OSError:
                    extra=""
            log(f"  HEARTBEAT {label} | {time.monotonic()-start:.0f}s elapsed"+extra)
    thread=threading.Thread(target=pulse,daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def select_book_live(path,excluded,rounds,seed):
    """Sample raw line indices without constructing millions of chess boards.

    Uniform sampling without replacement of raw lines, not unique board
    identities. Reject blanks, comments, terminal and previously used roots.
    The sampled cohort is frozen by the existing plan mechanism.
    """
    log("  BOOK | counting raw lines (no chess parsing)")
    before=path.stat()
    n=0
    last=b""
    with path.open("rb") as f:
        for block in iter(lambda:f.read(4*1024*1024),b""):
            n+=block.count(b"\n")
            last=block[-1:]
    if last and last!=b"\n":n+=1
    if n<rounds:raise ValueError("Insufficient opening book lines")
    limit=min(n,max(2048,rounds*100))
    indices=random.Random(seed).sample(range(n),limit)
    wanted=set(indices)
    raw={}
    log(f"  BOOK | {n:,} raw lines; collecting {limit:,} seeded candidates")
    with path.open("rb") as f:
        for i,line in enumerate(f):
            if i in wanted:
                raw[i]=line
                if len(raw)==limit:break
    after=path.stat()
    if len(raw)!=limit or (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
        raise ValueError("Opening book changed during sampling")
    chosen=[]
    seen=set(excluded)
    tested=0
    for i in indices:
        tested+=1
        line=raw[i].decode("utf-8-sig")
        if not line.strip() or line.lstrip().startswith("#"):continue
        try:
            board=parse_opening_root(line)
        except ValueError as exc:
            raise ValueError(f"Invalid sampled opening in {path}:{i+1}: {exc}") from exc
        if board.is_game_over(claim_draw=True):continue
        k=key(board)
        if k in seen:continue
        seen.add(k)
        chosen.append(board.epd(en_passant="legal"))
        log(f"  BOOK | selected {len(chosen)}/{rounds} | tested {tested} sampled lines")
        if len(chosen)==rounds:break
    if len(chosen)!=rounds:
        raise ValueError(f"Only {len(chosen)} eligible openings among {tested} sampled lines; no plan written")
    log(f"  BOOK DONE | {tested} chess candidates checked; {rounds} selected")
    return chosen,dict(raw_lines=n,sample_limit=limit,tested_lines=tested,selected=rounds)


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def identity(path,expected=None):
    path=path.resolve(strict=True)
    h=sha(path)
    if expected is not None and h!=expected:
        raise ValueError("asset hash mismatch: "+str(path))
    return dict(path=str(path),sha256=h)


def inputs(a):
    forge=a.forge.resolve(strict=True)
    with heartbeat("STARTUP 1/3 | verifying original Forge networks and executable"):
        engine=identity(a.engine,ENGINE_SHA)
        training=identity(forge/"training.json",TRAINING_SHA)
        summary=identity(forge/"summary.json",SUMMARY_SHA)
        saved=load(forge/"summary.json")
        if saved["status"]!="ok" or saved["distinct_networks"]!=4:
            raise ValueError("incomplete Forge exports")
        nets={}
        for name,model in MODELS.items():
            entry=identity(forge/("n004-"+model+".nnue"),NETS[model])
            if Path(entry["path"]).stat().st_size!=1166381 or saved["models"][model]["sha256"]!=entry["sha256"] or saved["models"][model]["native_parity"]!=85:
                raise ValueError("Forge model mismatch: "+name)
            nets[name]=entry
            log("  VERIFIED "+name+" | "+entry["sha256"][:12])
    head=git(ROOT,"rev-parse","HEAD").decode().strip()
    paths=[Path(__file__).resolve(),HERE/"forge_scheduler.py",HERE/"forge_dashboard.py",R/"experiments/E020/run_magnitude.py"]
    with heartbeat("STARTUP 2/3 | hashing opening book and Fastchess"):
        book=identity(a.book,BOOK_SHA)
        fast=identity(a.fastchess)
    return dict(schema=SCHEMA,source_commit=head,forge=str(forge),
                engine=engine,nets=nets,training=training,forge_summary=summary,
                book=book,fastchess=fast,
                sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
                pairs_per_variant=PAIRS,variants=list(VARIANTS),opponent=BASELINE,
                time_control=TC,threads=1,hash_mib=32,concurrency=2,seed=SEED,
                watchdog_seconds=PAIR_WATCHDOG,
                environment=dict(python=sys.version,chess=chess.__version__,
                                 platform=platform.platform()))

def freeze(a,base,extra_excluded=()):
    required=[R/"evidence/E001-control.pgn",ARENA/"E020-Magnitude-vs-SF19.pgn"]
    if any(not p.is_file() for p in required):
        raise ValueError("required prior E001 and Magnitude PGNs missing")
    if any(not p.is_file() for p in a.exclude_pgn):
        raise ValueError("explicit exclusion PGN missing")
    candidates=[*required,*ARENA.glob("E0*.pgn"),*(R/"evidence").rglob("*.pgn"),
                *(R/"results").glob("e0*/games.pgn"),*(R/"results").glob("magnitude-*/games.pgn"),
                *ARENA.glob("forge-tournament-*/variants/*/games.pgn"),
                *ARENA.glob("forge-tournament-*/pairs/*/*/games.pgn"),*a.exclude_pgn]
    # Only parse complete/partial PGNs that exist, not software test fixtures.
    old=sorted({p.resolve() for p in candidates if p.is_file()})
    used,records=set(extra_excluded),[]
    # Exclude every recorded training root, child, and historical position
    # on each training root's legal source trajectory (except startpos).
    for row in load(base["training"]["path"])["rows"]:
        rr=row["root_record"]
        b=chess.Board(rr["root_fen"])
        if b.fen()!=chess.Board().fen():used.add(key(b))
        for move in rr["history"]:
            b.push(b.parse_uci(move));used.add(key(b))
        if b.fen()!=rr["fen"]:raise ValueError("training root replay mismatch")
        b.push(b.parse_uci(row["move"]))
        if b.fen()!=row["fen"]:raise ValueError("training child replay mismatch")
        used.add(key(b))
    training_excluded=len(used)
    log(f"  Excluding {training_excluded:,} training-history position keys")
    log(f"STARTUP 3/3 | scanning {len(old)} historical PGNs for excluded roots")
    for i,path in enumerate(old,1):
        with heartbeat(f"  PGN {i}/{len(old)} | {path.name}"):
            roots,rows=exclusions([path])
        used.update(roots)
        records.extend(rows)
    log(f"  Excluded {len(used):,} previously recorded roots")
    if not used:
        raise ValueError("no previously recorded opening roots found")
    with heartbeat("Selecting shared opening cohort (first invocation only)"):
        openings,sampling=select_book_live(Path(base["book"]["path"]),used,PAIRS,SEED)
    tasks=[]
    for i,opening in enumerate(openings,1):
        k=(i-1)%len(VARIANTS)
        order=list(VARIANTS[k:]+VARIANTS[:k])
        if ((i-1)//len(VARIANTS))%2:
            order.reverse()
        tasks.extend(dict(round=i,variant=v,opening=opening) for v in order)
    return dict(inputs=base,openings=openings,tasks=tasks,prior_pgns=records,
                excluded_roots=len(used),training_excluded=training_excluded,book_sampling=sampling,
                note="Shared 20 unused recorded exact roots, excluding Forge training histories; opening-family independence not established.")


def result_chunks(raw):
    text=raw.decode("utf-8-sig",errors="strict")
    chunks=re.split(r'(?m)(?=^\[Event ")',text)
    if chunks[0].strip():
        raise ValueError("unexpected text before first PGN event")
    for chunk in chunks[1:]:
        # Check the movetext marker independently of the PGN parser.
        parts=re.split(r"\r?\n[ \t]*\r?\n",chunk,maxsplit=1)
        if len(parts)!=2:
            raise ValueError("missing PGN header/body separation")
        body=re.sub(r"\{[^}]*\}|;[^\n]*"," ",parts[1])
        markers=re.findall(r"(?<!\S)(?:1-0|0-1|1/2-1/2|\*)(?!\S)",body)
        if len(markers)!=1 or markers[0] not in SCORES or body.split()[-1]!=markers[0]:
            raise ValueError("incomplete or ambiguous PGN result")
        yield chunk,markers[0]


def read_pair(raw,task):
    games=[]
    v=task["variant"]
    opening=key(chess.Board.from_epd(task["opening"])[0])
    for chunk,marker in result_chunks(raw):
        g=chess.pgn.read_game(io.StringIO(chunk))
        if g is None or g.errors:
            raise ValueError("PGN parse error")
        h=g.headers
        if {h.get("White"),h.get("Black")}!={v,BASELINE} or h.get("Result")!=marker:
            raise ValueError("unexpected players/result")
        if h.get("TimeControl")!=TC:
            raise ValueError("unexpected time control")
        term=h.get("Termination","").strip().lower()
        if term not in ("normal","time forfeit","timeout","time loss","time"):
            raise ValueError("unrecognized/abnormal termination: "+repr(term))
        b=g.board()
        if b.chess960 or not b.is_valid() or key(b)!=opening:
            raise ValueError("wrong opening")
        initial=b.fen()
        plies=0
        for m in g.mainline_moves():
            if m not in b.legal_moves or b.is_game_over():
                raise ValueError("illegal game continuation")
            b.push(m)
            plies+=1
        if not plies or ("PlyCount" in h and int(h["PlyCount"])!=plies):
            raise ValueError("empty game or incorrect ply count")
        natural=b.result(claim_draw=False)
        claim=b.result(claim_draw=True)
        if natural!="*" and natural!=marker:
            raise ValueError("reported result contradicts terminal board")
        # Time forfeits are real competitive outcomes. Keep them separate.
        # Do not infer the cause of a nonterminal manager result.
        final_comment=g.end().comment.lower()
        timeout=(term!="normal" or bool(re.search(r"loses on time|time forfeit|time loss|flag fell|time expired",final_comment)))
        if timeout and natural!="*":
            raise ValueError("time termination contradicts terminal board")
        cause=("time_forfeit" if timeout else "board_supported" if claim==marker
               else "manager_nonterminal")
        white=h["White"]==v
        points=SCORES[marker] if white else 1-SCORES[marker]
        games.append(dict(variant=v,white=white,fen=initial,result=marker,
                          points=points,plies=plies,termination=term,cause=cause,
                          duration=h.get("GameDuration"),final_comment=g.end().comment))
    if len(games)!=2 or sorted(g["white"] for g in games)!=[False,True] or games[0]["fen"]!=games[1]["fen"]:
        raise ValueError("expected exactly one completed reversed-color pair")
    return games


def task_dir(folder,task):
    return folder/"pairs"/f"{task['round']:02d}-{task['variant']}"


def validate_plan(plan):
    if len(plan["openings"])!=PAIRS or len(set(plan["openings"]))!=PAIRS:
        raise ValueError("invalid frozen opening count")
    expected=[]
    for i,opening in enumerate(plan["openings"],1):
        k=(i-1)%len(VARIANTS)
        order=list(VARIANTS[k:]+VARIANTS[:k])
        if ((i-1)//len(VARIANTS))%2:
            order.reverse()
        expected.extend(dict(round=i,variant=v,opening=opening) for v in order)
    if plan["tasks"]!=expected:
        raise ValueError("invalid frozen task schedule")


def scan(folder,plan):
    validate_plan(plan)
    done={}
    for task in plan["tasks"]:
        d=task_dir(folder,task)
        for attempt in sorted(d.glob("attempt-*")):
            receipt=attempt/"accepted.json"
            if not receipt.is_file():
                continue
            raw=(attempt/"games.pgn").read_bytes()
            saved=load(receipt)
            games=read_pair(raw,task)
            expected=dict(task=task,pgn_sha256=sha(attempt/"games.pgn"),games=games)
            if saved!=expected:
                raise ValueError("accepted pair evidence mismatch")
            k=(task["round"],task["variant"])
            if k in done:
                raise ValueError("duplicate accepted opening pair")
            done[k]=(attempt,games)
    return done


def command(base,task,epd,pgn):
    cmd=[base["fastchess"]["path"]]
    p=Path(base["engine"]["path"])
    for name in (task["variant"],BASELINE):
        cmd += ["-engine","cmd="+p.name,"dir="+str(p.parent),"name="+name,
                "option.EvalFile="+base["nets"][name]["path"]]
    cmd += ["-each","proto=uci","tc="+TC,"option.Threads=1","option.Hash=32",
            "option.SyzygyProbeLimit=0","option.UCI_LimitStrength=false","option.Ponder=false",
            "-openings","file="+str(epd),"format=epd","order=sequential",
            "-srand",str(SEED),"-rounds","1","-games","2","-repeat",
            "-concurrency","2","-scoreinterval","1","-pgnout","file="+str(pgn)]
    return cmd


def play(folder,base,task,execution,dash=None):
    folder.mkdir(parents=True,exist_ok=False)
    dump(folder/"execution.json",execution)
    epd=folder/"opening.epd"
    epd.write_text(task["opening"]+"\n",encoding="utf-8")
    pgn=folder/"games.pgn"
    cmd=command(base,task,epd,pgn)
    if execution.get("live_uci"):
        cmd += ["-log","file="+str(folder/"uci.log"),"level=warn","engine=true","realtime=false","compress=false","append=false"]
    dump(folder/"command.json",dict(task=task,command=cmd))
    if dash is None:
        log(f"PAIR {task['round']:02d}/{PAIRS} | {task['variant']} vs {BASELINE} | {TC}")
        log(f"  Opening: {task['opening']}")
    expired=threading.Event()
    start=time.monotonic()
    proc=None
    def detail():
        size=pgn.stat().st_size if pgn.exists() else 0
        return f"PGN bytes on disk: {size:,}; watchdog {PAIR_WATCHDOG}s"
    def stop():
        expired.set()
        if proc is not None and proc.poll() is None:
            subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    try:
        with (heartbeat(f"LIVE {task['variant']} opening {task['round']}/{PAIRS}",detail) if dash is None else nullcontext()), (folder/"fastchess.log").open("x",encoding="utf-8") as f:
            proc=subprocess.Popen(cmd,cwd=ARENA,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                  text=True,encoding="utf-8",errors="replace",
                                  creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
            timer=threading.Timer(PAIR_WATCHDOG,stop)
            timer.start()
            try:
                for line in proc.stdout:
                    if dash is None:log(f"[{task['variant']} R{task['round']:02d}] {line.rstrip()}")
                    else:dash.line(task,line)
                    f.write(line);f.flush()
                rc=proc.wait()
            except BaseException:
                stop()
                proc.wait(timeout=30)
                raise
            finally:
                timer.cancel()
        if expired.is_set() or rc:
            raise RuntimeError(f"Fastchess failed: rc={rc}, watchdog={expired.is_set()}")
        if dash is None:log("  Fastchess finished; validating both games and saving checkpoint.")
        games=read_pair(pgn.read_bytes(),task)
        if dash is None:
            for game in games:
                log(f"  GAME | {task['variant']} as {'White' if game['white'] else 'Black'} | {game['result']} | {game['plies']} plies | {game['cause']}")
        dump(folder/"accepted.json",dict(task=task,pgn_sha256=sha(pgn),games=games))
        dump(folder/"attempt-status.json",dict(status="accepted",elapsed_seconds=time.monotonic()-start))
        return games
    except BaseException as exc:
        dump(folder/"attempt-status.json",dict(status="failed",error_type=type(exc).__name__,
                                             error=str(exc),elapsed_seconds=time.monotonic()-start))
        raise


def elo(rate):
    return 400*math.log10(rate/(1-rate)) if 0<rate<1 else None


def bootstrap(scores):
    if len(scores)<2:
        return None
    rng=random.Random(SEED)
    means=sorted(sum(rng.choices(scores,k=len(scores)))/len(scores) for _ in range(10000))
    lo,hi=means[249],means[9749]
    return dict(method="descriptive opening-pair bootstrap, not simultaneous inference",
                score_95=[lo,hi],elo_95=[elo(lo),elo(hi)])


def summarize(done,folder=None):
    out={}
    for v in VARIANTS:
        pairs=[(i,g) for (i,name),(_,g) in sorted(done.items()) if name==v]
        games=[g for _,pair in pairs for g in pair]
        c=Counter(g["points"] for g in games)
        causes=Counter(g["cause"] for g in games)
        pts=sum(g["points"] for g in games)
        rate=pts/len(games) if games else None
        pent=[0]*5
        for _,p in pairs:
            pent[round(2*sum(g["points"] for g in p))]+=1
        # Legacy receipts predate the six-game scheduler and ran at two slots.
        by_slots={}
        for i,pair in pairs:
            ep=done[i,v][0]/"execution.json"
            slots=str(load(ep)["workers"]) if ep.is_file() else "2"
            x=by_slots.setdefault(slots,dict(games=0,points=0.0))
            x["games"]+=2; x["points"]+=sum(g["points"] for g in pair)
        record=dict(games_by_scheduler_slots=by_slots,games=len(games),target_games=2*PAIRS,pairs=len(pairs),
                    wins=c[1],draws=c[.5],losses=c[0],points=pts,score=rate,
                    descriptive_elo=elo(rate) if rate is not None else None,
                    pentanomial=pent,termination_counts=dict(causes),
                    time_forfeit_wins=sum(g["cause"]=="time_forfeit" and g["points"]==1 for g in games),
                    time_forfeit_losses=sum(g["cause"]=="time_forfeit" and g["points"]==0 for g in games),
                    colors={color:dict(games=len(q),points=sum(g["points"] for g in q))
                            for color,q in (("white",[g for g in games if g["white"]]),
                                            ("black",[g for g in games if not g["white"]]))},
                    paired_bootstrap=bootstrap([sum(g["points"] for g in p)/2 for _,p in pairs]),
                    opening_pairs=[dict(round=i,points=sum(g["points"] for g in p)) for i,p in pairs])
        out[v]=record
        if folder is not None:
            d=folder/"variants"/v
            d.mkdir(parents=True,exist_ok=True)
            dump(d/"report.json",record)
            # Regenerate from accepted immutable pairs; incomplete attempts
            # are retained separately and never interpreted as games.
            raw=b"\n\n".join((done[i,v][0]/"games.pgn").read_bytes().rstrip()
                             for i,_ in pairs)
            target=d/"games.pgn"
            tmp=target.with_suffix(".tmp")
            tmp.write_bytes(raw+b"\n" if raw else b"")
            tmp.replace(target)
    common=sorted(set.intersection(*(set(i for i,name in done if name==v) for v in VARIANTS)))
    contrasts={}
    # Each difference compares ONLY games against SF on the same opening.
    for v in VARIANTS:
        others={}
        for w in VARIANTS:
            if v==w:
                continue
            vals=[(sum(g["points"] for g in done[i,v][1])-sum(g["points"] for g in done[i,w][1]))/2
                  for i in common]
            others[w]=sum(vals)/len(vals) if vals else None
        contrasts[v]=others
    return dict(schema=SCHEMA,completed_games=sum(x["games"] for x in out.values()),
                planned_games=2*TOTAL,completed_pairs=len(done),planned_pairs=TOTAL,
                complete=len(done)==TOTAL,variants=out,
                common_completed_openings=common,common_opening_score_differences=contrasts,
                note="40 games/variant is exploratory. If scheduler slots changed, pooled results mix resource conditions; inspect games_by_scheduler_slots before comparing.")


def scoreboard(report):
    log("\n=== THE FORGE | "+str(report["completed_games"])+f"/{2*TOTAL} accepted games ===")
    for v,r in report["variants"].items():
        rate="n/a" if r["score"] is None else f"{100*r['score']:.1f}%"
        e="n/a" if r["descriptive_elo"] is None else f"{r['descriptive_elo']:+.1f}"
        log(f"{v:10} {r['games']:2}/40 | W/D/L {r['wins']:2}/{r['draws']:2}/{r['losses']:2} | "
            f"score {rate:>6} | Elo* {e:>6} | time losses {r['time_forfeit_losses']}")
    log("*Descriptive estimates only; all opponents are the original N004-N0.")
    log("Common completed opening pairs: "+str(len(report["common_completed_openings"])))


def archive(folder,status):
    bundle=folder.parent/("forge-tournament-"+stamp()+".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("run-status.json",json.dumps(status,allow_nan=False))
        paths=[folder/"plan.json",folder/"live.json",*sorted((folder/"pairs").rglob("*")),
               *sorted((folder/"sessions").glob("*.json"))]
        if status.get("summary_current"):
            paths += [folder/"summary.json",*sorted((folder/"variants").rglob("*"))]
        for p in paths:
            if p.is_file() and not p.name.endswith(".tmp"):
                z.write(p,p.relative_to(folder).as_posix())
    log("Upload: "+str(bundle))


def run(a,plan,base):
    folder=a.out
    status=dict(status="error",accepted_plan=False)
    log("Acquiring shared Arena lock...")
    with lab_lock():
        log("Arena lock acquired.")
        try:
            folder.mkdir(parents=True,exist_ok=True)
            mp=folder/"plan.json"
            if mp.exists():
                if load(mp)!=plan:
                    raise ValueError("frozen plan changed before lock")
            else:
                if any(folder.iterdir()):
                    raise ValueError("nonempty unplanned output folder")
                dump(mp,plan)
            status["accepted_plan"]=True
            done=scan(folder,plan)
            if a.resume_stop and (folder/"STOP").exists():
                (folder/"STOP").unlink()
                log("Cleared previous tournament STOP under the Arena lock.")
            started=time.monotonic()
            initial=len(done)
            scoreboard(summarize(done))
            session_id=stamp()
            sessions=folder/"sessions"; sessions.mkdir(exist_ok=True)
            execution=dict(session=session_id,workers=a.workers,pair_concurrency=2,
                           live_uci=bool(a.live_uci and not a.plain),
                           source_commit=base["source_commit"],sources=base["sources"],
                           legacy_plan_inputs=plan["inputs"]!=base,
                           previously_accepted_pairs=initial)
            dump(sessions/(session_id+".json"),execution)
            pending=[t for t in plan["tasks"] if (t["round"],t["variant"]) not in done]
            stop_event=threading.Event()
            previous=signal.signal(signal.SIGINT,lambda *_:stop_event.set())
            dash=None if a.plain else Dashboard(folder,a.workers,summarize(done),trace=a.live_uci)
            try:
                def stopped():
                    return stop_event.is_set() or (folder/"STOP").exists()
                def start(task):
                    k=(task["round"],task["variant"])
                    d=task_dir(folder,task)
                    if list(d.glob("attempt-*")) and not a.retry_pair:
                        raise ValueError("prior failed/pending pair "+str(k)+"; inspect before --retry-pair")
                    attempt=d/("attempt-"+stamp())
                    if dash is None:log(f"Preparing {task['variant']} opening {task['round']}/{PAIRS} | {a.workers} total game slots")
                    else:dash.add(task,attempt)
                    try:
                        games=play(attempt,plan["inputs"],task,execution,dash)
                    except BaseException as exc:
                        if dash is not None:dash.failed(task,exc)
                        raise
                    return attempt,games
                def accept(task,result):
                    k=(task["round"],task["variant"])
                    if k in done:raise ValueError("duplicate accepted pair")
                    done[k]=result
                    # Only the main thread writes aggregate reports. Pair workers
                    # own disjoint folders; no repeated global replay per pair.
                    report=summarize(done,folder)
                    dump(folder/"summary.json",report)
                    if dash is None:scoreboard(report)
                    else:dash.accepted(task,result[1],report)
                log(f"Scheduler: {a.workers//2} independent pairs, {a.workers} simultaneous games. Ctrl+C/STOP drains active pairs.")
                with (dash if dash is not None else nullcontext()):
                    result=schedule(pending,start=start,accept=accept,stopped=stopped,
                                    max_pairs=a.batch_pairs,seconds=a.batch_seconds,workers=a.workers)
            finally:
                signal.signal(signal.SIGINT,previous)
            stop="complete" if len(done)==TOTAL else result["reason"]
            status.update(status=stop,pairs_completed_this_invocation=len(done)-initial,
                          workers=a.workers,session=session_id,pairs_admitted=result["admitted"])
            log("Batch status: "+stop+f" | batch elapsed {time.monotonic()-started:.1f}s")
        except BaseException as exc:
            status.update(status="error",error_type=type(exc).__name__,error=str(exc))
            log("ERROR: "+str(exc))
            raise
        finally:
            if status["accepted_plan"]:
                try:
                    durable=scan(folder,plan)
                    report=summarize(durable,folder)
                    dump(folder/"summary.json",report)
                    status["summary_current"]=True
                    status["accepted_games"]=report["completed_games"]
                    status["unfinished_pairs"]=TOTAL-len(durable)
                    status["unaccepted_attempts"]=sum(not (d/"accepted.json").is_file()
                        for d in (folder/"pairs").glob("*/attempt-*") if d.is_dir())
                except Exception as exc:
                    status.update(summary_current=False,summary_error=str(exc))
                    # Do not archive stale summaries as current evidence.
                    log("WARNING summary unavailable: "+str(exc))
                with heartbeat("Writing cumulative ZIP archive"):
                    archive(folder,status)
    if status["status"]!="complete":
        log("Resume with same frozen command. Remove STOP only when ready to resume.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--forge",type=Path,default=DEFAULT_FORGE)
    p.add_argument("--engine",type=Path,default=DEFAULT_EXE)
    p.add_argument("--book",type=Path,default=ARENA/"UHO_Lichess_4852_v1.epd")
    p.add_argument("--fastchess",type=Path,default=ARENA/"fastchess/fastchess-windows-x86-64/fastchess.exe")
    p.add_argument("--out",type=Path,default=ARENA/"forge-tournament-study-v1")
    p.add_argument("--exclude-pgn",type=Path,action="append",default=[])
    p.add_argument("--batch-pairs",type=int,choices=range(1,TOTAL+1),default=TOTAL)
    p.add_argument("--batch-seconds",type=int,default=0,help="soft admission deadline; zero means no batch time limit")
    p.add_argument("--retry-pair",action="store_true")
    p.add_argument("--resume-only",action="store_true",help="require existing frozen plan; never sample new openings")
    p.add_argument("--resume-stop",action="store_true",help="clear only this tournament STOP after acquiring the Arena lock")
    p.add_argument("--workers",type=int,choices=(2,4,6,8),default=6,help="total simultaneous games, two per opening pair")
    p.add_argument("--resume-scheduler-upgrade",action="store_true",help="explicitly allow scheduler-only source migration, retaining original plan and receipts")
    p.add_argument("--plain",action="store_true",help="original streaming console (no UCI trace)")
    p.add_argument("--live-uci",action="store_true",help="enable experimental live move/eval/clock trace; extra logging may affect timed games")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32":
        p.error("Windows Fastchess workflow")
    if a.batch_seconds<0:
        p.error("batch seconds must be nonnegative")
    if a.plain and a.live_uci:p.error("--plain and --live-uci are mutually exclusive")
    a.out=a.out.resolve()
    outside(a.out,ROOT)
    outside(a.out,a.forge)
    log(f"Output: {a.out} | max {a.batch_pairs} pairs this batch | {a.workers} concurrent games")
    log(f"Forge: {a.forge} | engine: {a.engine}")
    for label,path in (("Forge export",a.forge),("engine",a.engine),("opening book",a.book),("Fastchess",a.fastchess)):
        if not path.exists():p.error(f"{label} missing: {path.resolve()}")
    mp=a.out/"plan.json"
    if a.resume_only and not mp.is_file():
        p.error(f"Existing frozen tournament plan not found: {mp}; no games or opening selection started")
    base=inputs(a)
    if mp.exists():
        log("STARTUP 3/3 | loading previously frozen opening cohort")
        plan=load(mp)
    else:
        plan=freeze(a,base)
    if plan["inputs"]!=base:
        # The frozen historical inputs and plan remain byte-for-byte unchanged.
        # Only source provenance for this scheduler/runner may differ.
        from forge_scheduler import compatible_inputs
        if not a.resume_scheduler_upgrade or not compatible_inputs(plan["inputs"],base):
            raise ValueError("frozen settings changed; --resume-scheduler-upgrade permits only scheduler source changes")
        log("Explicit scheduler upgrade: retaining existing openings and accepted games; record new concurrency separately.")
    validate_plan(plan)
    log(f"THE FORGE | 3 variants x 40 games | {TC} | maximum {a.workers} concurrent games")
    log(f"Opening roots excluded: {plan['excluded_roots']} | output: {a.out}")
    log("STOP file: "+str(a.out/"STOP"))
    if not a.run:
        with heartbeat("Checking accepted pair checkpoints"):
            done=scan(a.out,plan)
        scoreboard(summarize(done))
        log("Preview only; no writes, matches or D30 searches.")
        return
    run(a,plan,base)


if __name__=="__main__":
    main()
