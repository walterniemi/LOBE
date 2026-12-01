"""Resumable fixed-node E018 competition; one opening block pilot, then bounded batches."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import signal
import threading
import time
import zipfile

import chess
import chess.engine
import chess.pgn
from run_e018 import R, ROOT, RESULTS, F_SHA, NET_SHA, PIN, sha, signature, search, dump
from benchmark_runner import open_engine, replay, scored_line
from run_family import FROZEN, telemetry
from opening_sampler import sample_roots

A_SHA="5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
FAMILY_SHA="7379a1a532f13ef14660ec858f83e256eb3318b1e0ab7219e713f21d0c6141ee"
MODES={"F0":"0","F1":"1","F2":"2","C":"4"}
NODES=100000
ROUNDS=25
PLY_CAP=240
SEED=20261204
WORKERS=4
START_NEXT_BEFORE=240
SCHEMA="e018-fixed-node-match-v1"
MATCH_PREFIX="e018-match-"
FROZEN_FOLDER="e018-fixed-match-frozen"
OPPONENT="Stockfish19"
MENU_KEY="T"
BLOCK_ROUNDS=1
PRINT_LOCK=threading.Lock()
STOP=threading.Event()
DONE=threading.Event()
LOG_PATH=None
SEARCH_TIMEOUT=15
BATCH_SECONDS=300

def request_stop():
    STOP.set()

def check_stop():
    if STOP.is_set():raise InterruptedError("Tournament stopped")

def monitor():
    # Q is deliberately supported while the Python runner, not the batch menu,
    # owns the console. Ctrl+C uses the same cooperative stop flag.
    import msvcrt
    start=time.monotonic();next_report=5
    while not DONE.wait(.1):
        if msvcrt.kbhit() and msvcrt.getwch().lower()=="q":request_stop()
        elapsed=time.monotonic()-start
        if elapsed>=BATCH_SECONDS:request_stop()
        if STOP.is_set():
            log("[Stop] Stop requested. Saving completed games and current move logs.")
            return
        if elapsed>=next_report:
            log(f"[Live] {elapsed:.0f}s elapsed | Q or Ctrl+C stops the batch")
            next_report=elapsed+5

@contextmanager
def search_deadline(engine):
    expired=threading.Event()
    def abort():
        expired.set()
        engine.close()
    timer=threading.Timer(SEARCH_TIMEOUT,abort)
    timer.daemon=True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()
        if expired.is_set():raise TimeoutError("UCI search exceeded 15-second limit")

def log(message):
    with PRINT_LOCK:
        print(message,flush=True)
        if LOG_PATH is not None:
            with LOG_PATH.open('a',encoding='utf8') as f:f.write(str(message)+'\n')

def atomic(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf8")
    os.replace(tmp,path)

def exact_binary(folder,digest):
    for p in sorted(folder.glob("*/src/stockfish.exe")):
        if sha(p)==digest:return p.resolve()
    raise ValueError("Frozen executable missing: "+digest)

def opening_key(board):
    return " ".join(board.fen(en_passant="legal").split()[:4])

def make_plan(arena,book,hashes):
    sys.path.insert(0,str(R/"experiments"/"E020"))
    from run_magnitude import exclusions,parse_opening_root
    # Arena contains the Fastchess distribution, including variant PGN test fixtures.
    # Only top-level Arena match archives and explicit research output locations
    # are evidence of previously used openings. Do not recursively scan software.
    files=sorted(set(arena.glob("*.pgn"))|set((R/"evidence").rglob("*.pgn"))|
                 set(RESULTS.glob("magnitude-*/games.pgn"))|
                 set(RESULTS.glob("e018-match-*/games.pgn"))|
                 set(RESULTS.glob("e047-match-*/games.pgn"))|
                 set(RESULTS.glob("e047-sf-match-*/games.pgn"))|
                 set(RESULTS.glob("e048-match-*/games.pgn")))
    required=[R/"evidence"/"E001-control.pgn",arena/"E020-Magnitude-vs-SF19.pgn"]
    if any(not p.is_file() for p in required):raise ValueError("Required prior match archive missing")
    log(f"[Setup] Checking {len(files)} prior match archives...")
    used=set();records=[]
    for path in files:
        check_stop()
        log(f"[Setup] Reading prior archive {path.name}")
        keys,entries=exclusions([path]);used.update(keys);records.extend(entries)
    log(f"[Setup] Found {len(used)} previously used opening roots.")
    # Also exclude all known E018 and earlier position roots (not whole families).
    for p in [R/"experiments"/"E010"/"discovery.jsonl",RESULTS/"f003-holdout20.jsonl",
              RESULTS/"e025-referee-positions.jsonl",RESULTS/"e018-holdout24-frozen"/"positions.jsonl"]:
        check_stop()
        if not p.is_file():raise ValueError("Required prior corpus missing: "+str(p))
        for line in p.read_bytes().splitlines():
            if line.strip():used.add(opening_key(replay(json.loads(line))))
    # Exclude the frozen E018 opening plan even if a batch ended before playing it.
    if MATCH_PREFIX!="e018-match-":
        for folder_name in ("e018-fixed-match-frozen","e047-fixed-match-frozen","e047-sf-fixed-match-frozen","e048-fixed-match-frozen"):
            if folder_name==FROZEN_FOLDER:continue
            prior=RESULTS/folder_name/"plan.json"
            if prior.is_file():
                used.update(opening_key(chess.Board.from_epd(o)[0]) for o in json.loads(prior.read_bytes())["openings"])
    log(f"[Setup] Selecting {ROUNDS} unused opening roots from {book.name}...")
    def validate(line):
        board=parse_opening_root(line)
        if board.is_game_over(claim_draw=True):return None
        return opening_key(board)
    openings,sampling=sample_roots(book,used,ROUNDS,SEED,validate,log,STOP.is_set)
    log(f"[Setup] Opening selection complete: {len(openings)} roots.")
    return dict(schema=SCHEMA,hashes=hashes,source_pin=PIN,nodes=NODES,threads=1,hash_mib=32,
                rounds=ROUNDS,workers=WORKERS,ply_cap=PLY_CAP,seed=SEED,modes=MODES,
                openings=openings,excluded_roots=len(used),sampling=sampling,prior_pgns=records,
                note=f"Same {ROUNDS} opening roots and reversed colors for each variant vs {OPPONENT}. Known exact roots excluded. No clock, tablebase or score adjudication. Claimable draws automatically claimed; ply-cap results unscored. Warm normal UCI state within each game.")

def inspect_search(engine,board,token):
    events=[];lines=[];counters={}
    check_stop()
    with search_deadline(engine), engine.analysis(board,chess.engine.Limit(nodes=NODES),game=token) as analysis:
        for info in analysis:
            if info.get("string","").startswith("LOBE_E018 "):events.append(info["string"])
            for k in ("nodes","time","nps"):
                if k in info:counters[k]=info[k]
            if "score" in info and info.get("pv") and info.get("multipv",1)==1:
                lines.append(scored_line(info,board.turn))
        move=analysis.wait().move
    if move is None or move not in board.legal_moves:raise ValueError("Invalid bestmove")
    if not isinstance(counters.get("nodes"),int) or counters["nodes"]<=0 or not lines:
        raise ValueError("Missing fixed-node evidence")
    aligned=[x for x in lines if x["pv"][0]==move.uci()]
    return move,dict(move=move.uci(),nodes=counters["nodes"],engine_seconds=counters.get("time"),
                     last_score=aligned[-1] if aligned else None,events=events)

def configure(stack,exe,net,mode):
    check_stop()
    e=stack.enter_context(chess.engine.SimpleEngine.popen_uci(str(exe.resolve()),cwd=str(exe.parent),env={**os.environ,"LOBE_E018":mode},timeout=10))
    e.configure({"Threads":1})
    e.configure({"EvalFile":str(net.resolve()),"Hash":32,"SyzygyProbeLimit":0,"UCI_LimitStrength":False})
    e.ping()
    return e

def activation_gate(paths,net):
    # Known development case for F1/F2; history-free also has a guaranteed
    # observed activation here. All use the same actual go nodes protocol.
    row=json.loads((R/"experiments"/"E010"/"discovery.jsonl").read_bytes().splitlines()[0])
    board=replay(row);results={}
    with ExitStack() as stack:
        for name,mode in {"A":"0",**MODES,"off":"0"}.items():
            log(f"[Gate] Checking {name} at {NODES:,} nodes...")
            e=configure(stack,paths["F1"] if name=="off" else paths[name],net,mode)
            with search_deadline(e):results[name]=search(e,board,NODES)
            log(f"[Gate] {name}: {results[name]['move']}")
    for name in ("A","F0","off"):
        if results[name]["events"]:raise ValueError("Control unexpectedly activated")
    if signature(results["F0"])!=signature(results["off"]):raise ValueError("Disabled equivalence failed")
    for name in ("F1","F2","C"):
        r=results[name];telemetry(r)
        if sum(e.startswith("LOBE_E018 trigger ") for e in r["events"])!=1:
            raise ValueError("Activation gate failed: "+name)
    if results["F1"]["move"]!="e8e2" or results["F2"]["move"]!="e8e2":
        raise ValueError("Known CF001 recovery gate failed")
    log("[Gate] PASS: activation and disabled equivalence verified.")
    return results

def play(task,opening,paths,net,run):
    check_stop()
    rnd,name,white=task
    board,_=chess.Board.from_epd(opening);start=board.fen()
    token=object();moves=[];t0=time.perf_counter()
    tag=f"R{rnd:02d} {name} ({'White' if white else 'Black'})"
    trigger_total=0;last_update=t0
    log(f"[Game] {tag} vs {OPPONENT}: starting engines...")
    journal=run/f"live-{rnd:02d}-{name}-{'white' if white else 'black'}.jsonl"
    with ExitStack() as stack:
        trace=stack.enter_context(journal.open("x",encoding="utf8"))
        trace.write(json.dumps(dict(type="start",round=rnd,variant=name,candidate_white=white,root_fen=start))+"\n");trace.flush()
        engines={"A":configure(stack,paths["A"],net,"0"),
                 name:configure(stack,paths[name],net,MODES[name])}
        while len(moves)<PLY_CAP:
            check_stop()
            outcome=board.outcome(claim_draw=True)
            if outcome:break
            who=name if board.turn==white else "A"
            move,r=inspect_search(engines[who],board,token)
            trigger=sum(e.startswith("LOBE_E018 trigger ") for e in r["events"])
            visit=sum(e.startswith("LOBE_E018 visit ") for e in r["events"])
            if who in ("F1","F2","C"):
                # A single legal move or other ineligible root legitimately disables telemetry.
                if board.legal_moves.count()>1:
                    telemetry(r)
                if trigger>1 or trigger!=visit:raise ValueError("Per-move trigger accounting failed")
            elif r["events"]:raise ValueError("Unexpected control diagnostics")
            r.update(engine=who,fen=board.fen(),ply=len(moves)+1,triggered=trigger)
            san=board.san(move)
            moves.append(r);board.push(move)
            trace.write(json.dumps(dict(type="move",**r),allow_nan=False)+"\n");trace.flush()
            trigger_total+=trigger
            now=time.perf_counter()
            if len(moves)==1 or len(moves)%10==0 or now-last_update>=5:
                score=r["last_score"] or {}
                cp=score.get("cp");mate=score.get("mate")
                bound=">=" if score.get("lowerbound") else "<=" if score.get("upperbound") else ""
                ev=f"{bound}{cp/100:+.2f}" if cp is not None else f"mate {mate}" if mate is not None else "n/a"
                log(f"[Game] {tag} | ply {len(moves):3d}/{PLY_CAP} | {who} {san} | mover eval {ev} | triggers {trigger_total} | {now-t0:.1f}s")
                last_update=now
        outcome=board.outcome(claim_draw=True)
    result=outcome.result() if outcome else "*"
    return dict(round=rnd,variant=name,candidate_white=white,root_fen=start,
                moves=moves,result=result,termination=outcome.termination.name if outcome else "PLY_CAP_UNSCORED",
                final_fen=board.fen(),elapsed_seconds=time.perf_counter()-t0)

def task_path(folder,t):
    r,n,w=t
    return folder/f"{r:02d}-{n}-{'white' if w else 'black'}.json"

def validate_game(g,task,opening):
    rnd,name,white=task
    board,_=chess.Board.from_epd(opening)
    if (g["round"],g["variant"],g["candidate_white"],g["root_fen"])!=(rnd,name,white,board.fen()):
        raise ValueError("Saved game identity mismatch")
    if len(g["moves"])>PLY_CAP:raise ValueError("Saved game exceeds ply cap")
    for i,m in enumerate(g["moves"],1):
        who=name if board.turn==white else "A"
        if board.outcome(claim_draw=True) or (m["ply"],m["engine"],m["fen"])!=(i,who,board.fen()):
            raise ValueError("Saved game history mismatch")
        board.push_uci(m["move"])
    outcome=board.outcome(claim_draw=True)
    expected=outcome.result() if outcome else "*"
    if g["result"]!=expected or g["final_fen"]!=board.fen() or (not outcome and len(g["moves"])!=PLY_CAP):
        raise ValueError("Saved game result mismatch")

def write_pgn(path,games):
    with path.open("w",encoding="utf8") as f:
        for g in games:
            game=chess.pgn.Game();game.setup(chess.Board(g["root_fen"]))
            game.headers["Event"]=SCHEMA
            game.headers["Round"]=str(g["round"])
            game.headers["White"]=g["variant"] if g["candidate_white"] else OPPONENT
            game.headers["Black"] =OPPONENT if g["candidate_white"] else g["variant"]
            game.headers["Result"]=g["result"]
            game.headers["Termination"]=g["termination"]
            node=game
            for m in g["moves"]:
                node=node.add_main_variation(chess.Move.from_uci(m["move"]))
                node.comment=f"nodes {m['nodes']}; E018 triggers {m['triggered']}"
            print(game,file=f,end="\n\n")

def report(games):
    stats={}
    for name in MODES:
        gg=[g for g in games if g["variant"]==name];count=Counter();pairs=[]
        def points(g):
            if g["result"]=="*":return None
            if g["result"]=="1/2-1/2":return .5
            return float((g["result"]=="1-0")==g["candidate_white"])
        for g in gg:
            p=points(g);count[{None:"unscored",0.0:"loss",.5:"draw",1.0:"win"}[p]]+=1
        for rnd in sorted({g["round"] for g in gg}):
            rr=[g for g in gg if g["round"]==rnd]
            if len(rr)==2 and all(points(g) is not None for g in rr):pairs.append(sum(points(g) for g in rr))
        stats[name]=dict(games=len(gg),outcomes=dict(count),complete_scored_pairs=len(pairs),
                         paired_points=sum(pairs),paired_score=sum(pairs)/(2*len(pairs)) if pairs else None,
                         decisions=sum(m["engine"]==name for g in gg for m in g["moves"]),
                         triggers=sum(m["triggered"] for g in gg for m in g["moves"] if m["engine"]==name))
    return stats

def print_scoreboard(games,total):
    stats=report(games)
    with PRINT_LOCK:
        print(f"\n--- SCOREBOARD: {len(games)}/{total} games recorded ---",flush=True)
        print("Engine    Games   W   D   L   *    Score    Triggers",flush=True)
        for name,v in stats.items():
            c=v["outcomes"];w=c.get("win",0);d=c.get("draw",0);l=c.get("loss",0);u=c.get("unscored",0)
            points=w+d/2;scored=w+d+l
            pct=f"{100*points/scored:5.1f}%" if scored else "   n/a"
            print(f"{name:<9}{v['games']:5d}{w:4d}{d:4d}{l:4d}{u:4d}   {pct:>6}   {v['triggers']:8d}",flush=True)
        print("* = ply cap, unscored. Score uses completed scored games only.\n",flush=True)

def default_inputs(arena,net,book):
    fam=exact_binary(RESULTS/"e018-family-builds",FAMILY_SHA)
    paths={"A":arena/"stockfish-e000.exe","F0":arena/"lobe-magnitude.exe",**{m:fam for m in ("F1","F2","C")}}
    hashes={m:sha(paths[m]) for m in ("A","F0")}
    hashes.update({m:FAMILY_SHA for m in ("F1","F2","C")})
    check_stop();log("[Setup] Hashing NNUE and opening-book bytes (no position parsing)...")
    hashes.update(nnue=sha(net),book=sha(book));check_stop()
    if (hashes["A"],hashes["F0"],hashes["nnue"])!=(A_SHA,F_SHA,NET_SHA):
        raise ValueError("Frozen inputs mismatch")
    return paths,hashes

def main(inputs=default_inputs,gate=activation_gate):
    global LOG_PATH
    STOP.clear();DONE.clear();LOG_PATH=None
    log(f"{SCHEMA} | {NODES:,} nodes/move | {WORKERS} workers")
    log("[Setup] Checking research directories and locks...")
    RESULTS.mkdir(parents=True,exist_ok=True)
    if any((RESULTS/n).exists() for n in ("e025-auto.lock","magnitude.lock","referee.lock")):
        raise SystemExit("Another research experiment is active")
    lock=RESULTS/"e018.lock"
    try:lock.mkdir()
    except FileExistsError:raise SystemExit("E018 lock exists; inspect active processes")
    run=RESULTS/(MATCH_PREFIX+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir()
    LOG_PATH=run/"console.log"
    log(f"[Setup] Output directory: {run}")
    atomic(run/"status.json",dict(status="starting"))
    previous_handler=signal.signal(signal.SIGINT,lambda *_:request_stop())
    watcher=None
    if sys.platform=="win32":
        watcher=threading.Thread(target=monitor,daemon=True);watcher.start()
    timer=threading.Timer(BATCH_SECONDS,request_stop);timer.daemon=True;timer.start()
    try:
        log("[Setup] Verifying frozen engines, NNUE and opening book...")
        arena=ROOT.parent/"LOBE-Arena";net=R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        book=arena/"UHO_Lichess_4852_v1.epd"
        paths,hashes=inputs(arena,net,book)
        log("[Setup] Frozen engine and NNUE checksums verified.")
        folder=RESULTS/FROZEN_FOLDER;folder.mkdir(exist_ok=True)
        planpath=folder/"plan.json"
        if not planpath.exists():atomic(planpath,make_plan(arena,book,hashes))
        log(f"[Setup] Reading frozen plan: {planpath}")
        plan=json.loads(planpath.read_bytes())
        if (plan["schema"],plan["hashes"],plan["nodes"],plan["rounds"],plan["modes"],plan["ply_cap"])!=(SCHEMA,hashes,NODES,ROUNDS,MODES,PLY_CAP):
            raise ValueError("Frozen match plan mismatch")
        openings=plan["openings"]
        if len(openings)!=ROUNDS or len({opening_key(chess.Board.from_epd(o)[0]) for o in openings})!=ROUNDS:
            raise ValueError("Frozen opening grid mismatch")
        dump(run/"manifest.json",plan)
        atomic(run/"status.json",dict(status="activation_gate"))
        dump(run/"activation_gate.json",gate(paths,net))
        tasks=[(i,m,w) for i in range(1,ROUNDS+1) for m in MODES for w in (True,False)]
        log("[Setup] Checking saved games for resume...")
        games={}
        for t in tasks:
            p=task_path(folder,t)
            if p.is_file():
                g=json.loads(p.read_bytes());validate_game(g,t,openings[t[0]-1]);games[t]=g
        initial=len(games);started=time.monotonic()
        atomic(run/"status.json",dict(status="playing",completed_games=initial,scheduled_games=len(tasks)))
        print_scoreboard(list(games.values()),len(tasks))
        # First invocation is one configured opening block.
        # Later invocations admit up to 40 games, with a soft admission deadline.
        games_per_block=2*len(MODES)*BLOCK_ROUNDS
        blocks=0;maxblocks=1 if initial<games_per_block else max(1,40//games_per_block)
        for i in range(1,ROUNDS+1,BLOCK_ROUNDS):
            pending=[t for t in tasks if i<=t[0]<i+BLOCK_ROUNDS and t not in games]
            if not pending:continue
            if STOP.is_set() or blocks>=maxblocks or (blocks and time.monotonic()-started>=START_NEXT_BEFORE):break
            log(f"Opening block {i}-{min(i+BLOCK_ROUNDS-1,ROUNDS)}/{ROUNDS}: {len(pending)} games")
            error=None
            with ThreadPoolExecutor(max_workers=WORKERS) as pool:
                fs={pool.submit(play,t,openings[t[0]-1],paths,net,run):t for t in pending}
                for fut in as_completed(fs):
                    t=fs[fut]
                    try:
                        g=fut.result();validate_game(g,t,openings[t[0]-1])
                        atomic(task_path(folder,t),g);games[t]=g
                        atomic(run/"status.json",dict(status="playing",completed_games=len(games),scheduled_games=len(tasks)))
                        log(f"[Result] {t}: {g['result']} | {g['termination']} | {len(g['moves'])} plies")
                        print_scoreboard(list(games.values()),len(tasks))
                    except InterruptedError as exc:
                        if not STOP.is_set():
                            if error is None:error=exc
                        else:log(f"[Stop] {t}: incomplete game retained as live JSONL, not scored.")
                    except Exception as exc:
                        log(f"[Error] {t}: {type(exc).__name__}: {exc}")
                        if error is None:error=exc
                        request_stop()
            if error:raise error
            blocks+=1
        ordered=[games[t] for t in tasks if t in games]
        stats=report(ordered)
        result=dict(status="complete" if len(games)==len(tasks) else "stopped" if STOP.is_set() else "partial",
                    scheduled_games=len(tasks),completed_games=len(games),new_games=len(games)-initial,
                    results=stats,note="Unscored ply caps excluded; no Elo estimate. Same openings across policies; report paired scores. Fixed-node results do not establish timed strength.")
        dump(run/"report.json",result)
        atomic(run/"status.json",result)
        (run/"games.jsonl").write_bytes(b"".join(json.dumps(g,allow_nan=False).encode()+b"\n" for g in ordered))
        write_pgn(run/"games.pgn",ordered)
        print(json.dumps(result,indent=2),flush=True)
        if len(games)<len(tasks):print(f"Run menu {MENU_KEY} again only when ready for next batch.",flush=True)
    except InterruptedError as exc:
        if not STOP.is_set():raise
        atomic(run/"status.json",dict(status="stopped",message=str(exc)))
        log(str(exc))
    except BaseException as exc:
        dump(run/"error.json",dict(type=type(exc).__name__,message=str(exc)))
        atomic(run/"status.json",dict(status="error",message=str(exc)));raise
    finally:
        DONE.set();timer.cancel()
        if watcher is not None:watcher.join(timeout=1)
        signal.signal(signal.SIGINT,previous_handler)
        try:
            bundle=run.with_suffix(".zip")
            with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                for f in sorted(run.iterdir()):
                    if f.is_file():z.write(f,f.name)
            print("Upload:",bundle,flush=True)
        finally:lock.rmdir()

if __name__=="__main__":main()
