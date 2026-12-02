"""Four independent games and four FIFO production-style LobbyChess reviewers.

Explicit --run only. Never launches another research experiment automatically.
Immutable single-game receipts; source/assets/openings/CPU masks frozen.
"""
if __name__=="__main__":
    print("QREL II | loading tournament and review modules...",flush=True)

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, wait, FIRST_COMPLETED
import io
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import time
from types import SimpleNamespace
import zipfile
import math
import signal
import threading

import chess
import chess.pgn
import build_generation2 as b
from affinity_exec import available_mask,pin

sys.path.insert(0,str(b.ROOT/"research/engine/game_review"))
import review_queue as review
# The old runner is used only for pure PGN parsing and statistics helpers.
from run_four import result_chunks, key, exclusions, parse_opening_root, BOOK_SHA, elo, bootstrap, heartbeat, stamp
from build_generation2 import BASELINE, ARENA, ROOT, sha, dump, load, log

SCHEMA="qrel-generation2-individual-v1"
TC="10+0.1"
PAIRS=20
SEED=20261219
SCORES={"1-0":1.0,"0-1":0.0,"1/2-1/2":.5}
DESCENDANTS=tuple(v for v in b.VARIANTS if v!="QREL-1")
GAME_WORKERS=4
REVIEW_WORKERS=4
WATCHDOG=300
SAMPLE_LINES=4096


def read_one(raw,task,baseline=BASELINE):
    games=[]
    v=task["variant"]
    opening=key(chess.Board.from_epd(task["opening"])[0])
    for chunk,marker in result_chunks(raw):
        g=chess.pgn.read_game(io.StringIO(chunk))
        if g is None or g.errors:
            raise ValueError("PGN parse error")
        h=g.headers
        if {h.get("White"),h.get("Black")}!={v,baseline} or h.get("Result")!=marker:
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
    if len(games)!=1 or games[0]["white"]!=(task["color"]=="white"):
        raise ValueError("expected one completed game with scheduled color")
    return games[0]



def mask_of(spec):
    ids=[int(x.strip()) for x in spec.split(",")]
    if len(ids)<4 or len(set(ids))!=len(ids) or min(ids)<0 or max(ids)>=64:
        raise ValueError("specify at least four distinct logical CPU indices, 0..63")
    return sum(1<<i for i in ids)


def placement(a):
    if not a.game_cpus or not a.review_cpus:
        raise ValueError("explicit --game-cpus and --review-cpus required; choose separate physical cores where possible")
    g,r=mask_of(a.game_cpus),mask_of(a.review_cpus)
    if g&r or (g|r)&~available_mask():
        raise ValueError("CPU assignments overlap or are outside allowed affinity")
    return dict(game_mask=g,review_mask=r,allowed_mask=available_mask(),
                game_workers=4,review_workers=4,physical_isolation_verified=False)


def source_paths():
    reviewdir=ROOT/"research/engine/game_review"
    return [Path(__file__).resolve(),b.HERE/"affinity_exec.py",b.HERE/"build_generation2.py",
            b.HERE/"variants.json",b.HERE/"probe_resources.py",ROOT/"engines/quantum/tournament/run_four.py",
            ROOT/"engines/quantum/tournament/build_four.py",
            ROOT/"research/engine/experiments/E020/run_magnitude.py",
            *sorted(p for p in reviewdir.rglob("*") if p.is_file() and p.suffix in (".py",".js",".json",".md"))]


def identity(path,expected=None):
    p=Path(path).resolve(strict=True)
    h=sha(p)
    if expected is not None and h!=expected:
        raise ValueError("asset hash mismatch: "+str(p))
    return dict(path=str(p),sha256=h)


def input_plan(a):
    with heartbeat("Verifying six native builds and source identities"):
        bp,binmap=b.verify_builds(a.builds)
        head=b.git(ROOT,"rev-parse","HEAD").decode().strip()
        if any(b.patch_identity(v,head)[1]!=bp["patches"][v["id"]] for v in b.CONFIG["variants"]):
            raise ValueError("native patch does not match validated build")
    chessjs=identity(a.chess_js)
    bookjs=identity(a.chess_js.resolve().parent/"opening_book.8fa1135a.js")
    node=identity(Path(__import__("shutil").which(a.node) or a.node))
    # Same preflight as the already working production-style review queue.
    subprocess.run([node["path"],str(review.ag.HERE/"review.js"),chessjs["path"]],
                   input='{"positions":[],"moves":[]}',text=True,encoding="utf-8",
                   stdout=subprocess.PIPE,check=True,timeout=60)
    cpu=placement(a)
    probe=load(a.probe_report)
    if (probe.get("schema")!="qrel-resource-probe-v1" or probe.get("placement")!=cpu
            or probe.get("referee")!=binmap["Stockfish19"] or probe.get("network")!=identity(bp["net"],b.NET_SHA)
            or probe.get("environment")!=dict(python=sys.version,chess=chess.__version__,platform=platform.platform())):
        raise ValueError("resource probe does not match frozen CPU assignment, referee, network or runtime")
    ratio=probe["throughput_ratio"]
    if not isinstance(ratio,(float,int)) or not math.isfinite(ratio) or ratio<=0:
        raise ValueError("invalid throughput ratio")
    if ratio<.90 and not a.accept_contention:
        raise ValueError("probe measured >10% throughput loss; investigate or explicitly --accept-contention")
    log(f"Resource probe | game throughput {ratio:.1%} of isolated")
    result=dict(schema=SCHEMA,source_commit=head,upstream=b.PIN,
                build_folder=str(a.builds),build_plan_sha256=sha(a.builds/"build-plan.json"),
                binaries=binmap,net=identity(bp["net"],b.NET_SHA),
                book=identity(a.book,BOOK_SHA),fastchess=identity(a.fastchess),
                chess_js=chessjs,opening_book_js=bookjs,node=node,
                sources={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths()},
                variants=list(b.VARIANTS if a.include_control else DESCENDANTS),
                opponent=BASELINE,seed=SEED,pairs_per_variant=PAIRS,
                time_control=TC,game_threads=1,game_hash_mib=32,
                review_depth=15,great_depth=20,review_multipv=2,review_hash_mib=16,
                review_threads=1,review_node_cap=None,placement=cpu,resource_probe=identity(a.probe_report),
                measured_throughput_ratio=ratio,accept_contention=a.accept_contention,
                environment=dict(python=sys.version,chess=chess.__version__,platform=platform.platform()),
                review_origin_commit="9abf22f525d973d25ebbcded34964c425494b386")
    if a.forge_export is not None:
        sys.path.insert(0,str(ROOT/"research/engine/experiments/N004"))
        import run_forge_tournament as forge
        fp=forge.inputs(SimpleNamespace(forge=a.forge_export,engine=a.forge_engine,book=a.book,fastchess=a.fastchess))
        result.update(schema="sani-arena-forge-v1",variants=list(forge.VARIANTS),opponent=forge.BASELINE,
                      forge_inputs=fp,game_nets=fp["nets"])
        result["binaries"].update({name:fp["engine"] for name in (forge.BASELINE,*forge.VARIANTS)})
        for p in (Path(forge.__file__),Path(forge.__file__).with_name("forge_scheduler.py")):
            result["sources"][p.relative_to(ROOT).as_posix()]=sha(p)
    return result


def schedule(openings,variants):
    # Independent color jobs; rotate/reverse variant order across roots.
    tasks=[]
    for i,opening in enumerate(openings,1):
        k=(i-1)%len(variants)
        order=variants[k:]+variants[:k]
        if ((i-1)//len(variants))%2:
            order=order[::-1]
        for color in ("white","black") if i%2 else ("black","white"):
            for v in order:
                tasks.append(dict(id=f"{i:02d}-{v}-{color}",round=i,variant=v,
                                  color=color,opening=opening))
    return tasks


def sampled_roots(path,used):
    """Uniform reservoir of noncomment raw lines, NOT of unique legal roots.
    Pinned seed, 4096 sampled lines, then shuffled filtering. No 2.6M board
    constructions. Duplicate positions in source have greater sampling weight.
    """
    rng=random.Random(SEED)
    reservoir=[]
    n=0
    last=time.monotonic()
    with path.open(encoding="utf-8-sig") as f:
        for lineno,line in enumerate(f,1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            n+=1
            item=(lineno,line)
            if len(reservoir)<SAMPLE_LINES:
                reservoir.append(item)
            else:
                j=rng.randrange(n)
                if j<SAMPLE_LINES:
                    reservoir[j]=item
            if time.monotonic()-last>=5:
                log(f"BOOK | {n:,} source records scanned")
                last=time.monotonic()
    rng.shuffle(reservoir)
    roots=[]
    lines=[]
    seen=set(used)
    for lineno,line in reservoir:
        board=parse_opening_root(line)
        k=key(board)
        if k in seen or board.is_game_over(claim_draw=False):
            continue
        seen.add(k)
        roots.append(board.epd(en_passant="legal"))
        lines.append(lineno)
        if len(roots)==PAIRS:
            break
    if len(roots)!=PAIRS:
        raise ValueError("insufficient unique eligible roots in frozen reservoir")
    return roots,dict(method="seeded raw-line reservoir; not uniform over unique roots",
                     source_records=n,sample_size=len(reservoir),selected_line_numbers=lines)


def freeze(a,base):
    if base.get('forge_inputs'):
        return freeze_forge(a,base)
    required=[ROOT/"research/engine/evidence/E001-control.pgn",ARENA/"E020-Magnitude-vs-SF19.pgn"]
    if any(not p.is_file() for p in required):
        raise ValueError("required historical E001/Magnitude PGNs missing")
    # Generation I is required and all its frozen roots are excluded.
    prior=ARENA/"quantum-four-study-v1/plan.json"
    prior_summary=ARENA/"quantum-four-study-v1/summary.json"
    if not prior.is_file() or not prior_summary.is_file() or load(prior_summary).get("completed_games")!=160:
        raise ValueError("completed Generation I study required")
    candidates=[*required,*ARENA.glob("*.pgn"),*(ROOT/"research/engine/evidence").rglob("*.pgn"),
                *(ROOT/"research/engine/results").glob("*/games.pgn"),
                *ARENA.glob("quantum-match-*/games.pgn"),
                *ARENA.glob("quantum-four-*/pairs/*/*/games.pgn"),
                *ARENA.glob("qrel-generation2-study*/games/*/*/games.pgn"),*a.exclude_pgn]
    if any(not p.is_file() for p in a.exclude_pgn):
        raise ValueError("explicit exclusion missing")
    paths=sorted({p.resolve() for p in candidates if p.is_file()})
    used,records=exclusions(paths)
    plans=[]
    for p in sorted({prior,*ARENA.glob("qrel-generation2-study*/plan.json")}):
        if p.resolve()==(a.out/"plan.json").resolve():
            continue
        v=load(p)
        for root in v["openings"]:
            used.add(key(chess.Board.from_epd(root)[0]))
        plans.append(identity(p))
    if not used:
        raise ValueError("no historical opening roots identified")
    log(f"Excluded {len(used):,} recorded roots; sampling new cohort")
    roots,book=sampled_roots(a.book,used)
    return dict(inputs=base,openings=roots,tasks=schedule(roots,base["variants"]),
                historical_pgns=records,historical_plans=plans,excluded_roots=len(used),selection=book)


def freeze_forge(a,base):
    # Reuse Forge's fast sampling, training replay exclusions and prior PGNs.
    import run_forge_tournament as forge
    used=set()
    prior=[]
    for p in sorted(ARENA.glob("*/plan.json")):
        if p.resolve()==(a.out/"plan.json").resolve():continue
        d=load(p)
        if not isinstance(d.get("openings"),list):continue
        for root in d["openings"]:
            if isinstance(root,str):
                try:used.add(key(parse_opening_root(root)))
                except ValueError:raise ValueError("Invalid historical opening: "+str(p))
        prior.append(identity(p))
    # The original Forge freeze excludes the full set of training/PGN roots.
    # Re-use those exact checks by passing any sampled overlap to a deterministic
    # replacement draw only via the same Forge freeze helper (see its optional exclusions).
    old=forge.freeze(a,base["forge_inputs"],extra_excluded=used)
    return dict(inputs=base,openings=old["openings"],tasks=schedule(old["openings"],base["variants"]),
                historical_pgns=old["prior_pgns"],historical_plans=prior,
                excluded_roots=old["excluded_roots"],selection=old["book_sampling"],
                note="New separate cohort; original Forge study untouched.")

def validate_plan(plan):
    roots=plan["openings"]
    if len(roots)!=PAIRS or len(set(roots))!=PAIRS:
        raise ValueError("invalid opening cohort")
    if plan["tasks"]!=schedule(roots,plan["inputs"]["variants"]):
        raise ValueError("frozen schedule mismatch")


def task_dir(a,task):
    return a.out/"games"/task["id"]


def job_for(task,attempt,receipt):
    g=receipt["game"]
    return dict(id=task["id"],pgn=str(attempt/"games.pgn"),sha256=receipt["pgn_sha256"],
                game=1,variant=task["variant"],round=task["round"],color=task["color"],
                plies=g["plies"],result=g["result"],points=g["points"],cause=g["cause"],
                accepted_ns=receipt["accepted_ns"])


def scan(a,plan):
    validate_plan(plan)
    done={}
    for task in plan["tasks"]:
        for attempt in sorted(task_dir(a,task).glob("attempt-*")):
            f=attempt/"accepted.json"
            if not f.exists():
                continue
            r=load(f)
            raw=(attempt/"games.pgn").read_bytes()
            game=read_one(raw,task,plan["inputs"]["opponent"])
            if r["task"]!=task or r["pgn_sha256"]!=sha(attempt/"games.pgn") or r["game"]!=game:
                raise ValueError("accepted receipt mismatch "+task["id"])
            if not isinstance(r["accepted_ns"],int) or r["accepted_ns"]<=0:
                raise ValueError("invalid acceptance timestamp")
            if task["id"] in done:
                raise ValueError("duplicate accepted game "+task["id"])
            done[task["id"]]=job_for(task,attempt,r)
    return done


def command(base,task,epd,pgn):
    opponent=base["opponent"]
    white,black=(task["variant"],opponent) if task["color"]=="white" else (opponent,task["variant"])
    cmd=[base["fastchess"]["path"]]
    for name in (white,black):
        p=Path(base["binaries"][name]["path"])
        cmd+=["-engine","cmd="+p.name,"dir="+str(p.parent),"name="+name,
              "option.EvalFile="+base.get("game_nets",{}).get(name,base["net"])["path"]]
    return cmd+["-each","proto=uci","tc="+TC,"option.Threads=1","option.Hash=32",
                "option.SyzygyProbeLimit=0",
                "option.UCI_LimitStrength=false","option.Ponder=false",
                "-openings","file="+str(epd),"format=epd","order=sequential",
                "-srand",str(SEED),"-rounds","1","-games","1","-concurrency","1",
                "-scoreinterval","1","-pgnout","file="+str(pgn)]


def play(a,base,task):
    # Manager and both UCI children inherit the game pool affinity.
    folder=task_dir(a,task)/("attempt-"+stamp())
    folder.mkdir(parents=True,exist_ok=False)
    epd=folder/"opening.epd"
    epd.write_text(task["opening"]+"\n",encoding="utf-8")
    pgn=folder/"games.pgn"
    cmd=command(base,task,epd,pgn)
    wrapper=[sys.executable,str(b.HERE/"affinity_exec.py"),str(base["placement"]["game_mask"]),"--",*cmd]
    dump(folder/"command.json",dict(task=task,command=cmd,wrapper=wrapper))
    started=time.monotonic()
    proc=None
    try:
        log("GAME START "+task["id"])
        with (folder/"fastchess.log").open("x",encoding="utf-8") as f:
            proc=subprocess.Popen(wrapper,cwd=folder,stdout=f,stderr=subprocess.STDOUT)
            try:
                rc=proc.wait(timeout=WATCHDOG)
            except BaseException:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False,timeout=30)
                proc.wait(timeout=30)
                raise
        if rc:
            raise RuntimeError(f"Fastchess exit {rc}")
        game=read_one(pgn.read_bytes(),task,base["opponent"])
        # Acceptance is atomic and individual, not conditional on reverse color.
        receipt=dict(task=task,pgn_sha256=sha(pgn),game=game,accepted_ns=time.time_ns())
        dump(folder/"accepted.json",receipt)
        dump(folder/"attempt-status.json",dict(status="accepted",elapsed_seconds=time.monotonic()-started))
        return job_for(task,folder,receipt)
    except BaseException as exc:
        dump(folder/"attempt-status.json",dict(status="failed",error=repr(exc),
                                              elapsed_seconds=time.monotonic()-started))
        raise


def game_report(done,plan):
    variants=plan["inputs"]["variants"]
    out={}
    complete_pairs={}
    for v in variants:
        games=[j for j in done.values() if j["variant"]==v]
        byroot={}
        for j in games:
            byroot.setdefault(j["round"],[]).append(j)
        pairs={i:sum(g["points"] for g in gs)/2 for i,gs in byroot.items() if len(gs)==2}
        complete_pairs[v]=pairs
        c=Counter(g["points"] for g in games)
        score=sum(g["points"] for g in games)/len(games) if games else None
        out[v]=dict(games=len(games),wins=c[1],draws=c[.5],losses=c[0],score=score,
                    descriptive_elo=elo(score) if score is not None else None,
                    paired_bootstrap=bootstrap(list(pairs.values())),
                    complete_opening_pairs=len(pairs),opening_pair_scores=pairs,
                    time_losses=sum(g["cause"]=="time_forfeit" and g["points"]==0 for g in games))
    common=sorted(set.intersection(*(set(p) for p in complete_pairs.values())))
    differences={v:{w:sum(complete_pairs[v][i]-complete_pairs[w][i] for i in common)/len(common)
                    if common else None for w in variants if w!=v} for v in variants}
    return dict(accepted_games=len(done),planned_games=len(plan["tasks"]),variants=out,
                common_openings=common,common_opening_score_differences=differences,
                note="Screening only; bootstrap uses completed reversed-color pairs, not individual games.")


def snapshot(a,plan,done,ra,session,errors):
    matches=game_report(done,plan)
    dump(a.out/"summary.json",matches)
    known=sorted(done.values(),key=lambda j:(j["accepted_ns"],j["id"]))
    ratings=review.snapshot(ra,known,session)
    # Original review rating fields refer to the opposing player, not necessarily SF.
    if plan["inputs"]["opponent"]!=BASELINE:
        for row in ratings["variants"].values():
            for field in ("rating","accuracy"):
                row["opponent_mean_"+field]=row.pop("stockfish_mean_"+field)
    ratings["opponent"]=plan["inputs"]["opponent"]
    dump(a.out/"combined.json",dict(matches=matches,reviews=ratings,errors=errors))
    log(f"ARENA | {len(done)}/{len(plan['tasks'])} accepted | {ratings['completed_reviews']} reviewed")
    for v,r in matches["variants"].items():
        log(f"{v:16} {r['games']:2}/40 | {r['wins']}/{r['draws']}/{r['losses']} | Elo* {r['descriptive_elo']} | time losses {r['time_losses']}")
    return ratings


def archive(a):
    bundle=a.out.parent/(a.out.name+"-"+stamp()+".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(a.out.rglob("*")):
            if p.is_file() and not p.name.endswith(".tmp") and p.name!="STOP":
                z.write(p,p.relative_to(a.out).as_posix())
    log("Upload: "+str(bundle))


def live_status(a,plan,done,active_g,active_r,completed,errors,start):
    """Lightweight live counters; no engine search, PGN replay or bootstrap."""
    variants={}
    for v in plan["inputs"]["variants"]:
        games=[j for j in done.values() if j["variant"]==v]
        c=Counter(j["points"] for j in games)
        score=sum(j["points"] for j in games)/len(games) if games else None
        variants[v]=dict(games=len(games),wins=c[1],draws=c[.5],losses=c[0],score=score,
                         descriptive_elo=elo(score) if score is not None else None,
                         time_losses=sum(j["cause"]=="time_forfeit" and j["points"]==0 for j in games))
    positions=sum(r.get("positions",0) for r in completed.values())
    qualified=sum(r.get("qualified",0) for r in completed.values())
    nodes=sum(r.get("nodes",0) for r in completed.values())
    fully=sum(bool(r.get("complete")) for r in completed.values())
    state=dict(elapsed_seconds=time.monotonic()-start,accepted_games=len(done),
               planned_games=len(plan["tasks"]),game_workers_busy=len(active_g),
               review_workers_busy=len(active_r),completed_reviews=fully,
               review_backlog=len(done)-fully,checkpointed_positions=positions,
               qualified_positions=qualified,checkpointed_review_nodes=nodes,
               variants=variants,errors=errors,
               note="Review counters from returned/checkpointed summaries, not in-flight node estimates.")
    dump(a.out/"live.json",state)
    log(f"LIVE | {len(done)}/{len(plan['tasks'])} games | {len(active_g)} playing | {len(active_r)} reviewing | {fully} reviewed | {len(done)-fully} backlog | {nodes:,} checkpointed review nodes | {state['elapsed_seconds']:.0f}s")
    for v,r in variants.items():
        rate="--" if r["score"] is None else f"{r['score']:.1%}"
        log(f"  {v:24} {r['games']:2}/40 | W/D/L {r['wins']}/{r['draws']}/{r['losses']} | {rate} | time losses {r['time_losses']}")
    return state


def run(a,plan):
    base=plan["inputs"]
    # One global lock for the whole pipeline. No standalone review coordinator,
    # builds or previous tournament may run concurrently.
    with b.lab_lock(), review.queue_lock(a.out/"reviews"):
        for entry in (*base["binaries"].values(),base["net"],*base.get("game_nets",{}).values(),base["fastchess"]):
            if sha(Path(entry["path"]))!=entry["sha256"]:raise ValueError("asset changed before batch: "+entry["path"])
        mp=a.out/"plan.json"
        if mp.exists():
            if load(mp)!=plan:
                raise ValueError("frozen plan changed")
        else:
            if any(x.name!="reviews" for x in a.out.iterdir()):
                raise ValueError("unplanned nonempty study directory")
            dump(mp,plan)
        ra=SimpleNamespace(study=a.out,out=a.out/"reviews",chess_js=a.chess_js,
                           node=base["node"]["path"],chunk_positions=1000,offline_owned=True)
        session=review.session(ra,plan)
        sp=ra.out/"session.json"
        if sp.exists() and load(sp)!=session:
            raise ValueError("review session changed")
        if not sp.exists():
            if any(ra.out.iterdir()):
                raise ValueError("unplanned review output")
            dump(sp,session)
        done=scan(a,plan)
        # Failed attempts are not replayed without explicit approval.
        pending=[t for t in plan["tasks"] if t["id"] not in done]
        blocked=[t["id"] for t in pending if list(task_dir(a,t).glob("attempt-*"))]
        if blocked and not a.retry_failed_games:
            raise ValueError("inspect prior unsuccessful attempts before --retry-failed-games: "+", ".join(blocked))
        start=time.monotonic()
        deadline=start+a.batch_seconds
        completed={}
        for j in done.values():
            _,_=review.checkpoint(ra.out,j)
            status=ra.out/j['id']/'status.json'
            if status.exists():completed[j['id']]=load(status)
        stop_requested=threading.Event()
        previous_handler=signal.signal(signal.SIGINT,lambda *_:stop_requested.set())
        last_live=0.0
        active_g={}
        active_r={}
        errors={"games":{},"reviews":{}}
        # Separate spawned review processes have their own verified affinity;
        # each starts one stock UCI referee, with original D15/D20 settings.
        try:
            with ThreadPoolExecutor(max_workers=GAME_WORKERS) as gp, ProcessPoolExecutor(
                    max_workers=REVIEW_WORKERS,initializer=pin,initargs=(base["placement"]["review_mask"],)) as rp:
                while True:
                    changed=False
                    for f,t in list(active_g.items()):
                        if not f.done():
                            continue
                        del active_g[f]
                        try:
                            j=f.result()
                            done[j["id"]]=j
                            log("ACCEPT "+j["id"])
                        except Exception as exc:
                            errors["games"][t["id"]]=repr(exc)
                            log("GAME FAILED "+t["id"]+" "+repr(exc))
                        changed=True
                    for f,j in list(active_r.items()):
                        if not f.done():
                            continue
                        del active_r[f]
                        try:
                            completed[j["id"]]=f.result()
                        except Exception as exc:
                            errors["reviews"][j["id"]]=repr(exc)
                            log("REVIEW FAILED "+j["id"]+" "+repr(exc))
                        changed=True
                    admitting=time.monotonic()<deadline and not stop_requested.is_set() and not (a.out/"STOP").exists()
                    if admitting and not errors["games"] and not a.review_only:
                        while pending and len(active_g)<GAME_WORKERS and time.monotonic()<deadline and not stop_requested.is_set() and not (a.out/"STOP").exists():
                            t=pending.pop(0)
                            active_g[gp.submit(play,a,base,t)]=t
                    if admitting and not (ra.out/"STOP").exists():
                        busy={j["id"] for j in active_r.values()}
                        for j in sorted(done.values(),key=lambda j:(j["accepted_ns"],j["id"])):
                            if len(active_r)>=REVIEW_WORKERS or time.monotonic()>=deadline or stop_requested.is_set() or (a.out/"STOP").exists() or (ra.out/"STOP").exists():
                                break
                            if j["id"] in busy or j["id"] in errors["reviews"]:
                                continue
                            if completed.get(j["id"],{}).get("complete"):
                                continue
                            log("REVIEW ASSIGN "+j["id"])
                            active_r[rp.submit(review.worker,ra,session,j,0,deadline)]=j
                    if changed or time.monotonic()-last_live>=10:
                        live_status(a,plan,done,active_g,active_r,completed,errors,start)
                        last_live=time.monotonic()
                    active=list(active_g)+list(active_r)
                    if not active:
                        break
                    wait(active,timeout=.25,return_when=FIRST_COMPLETED)
        finally:
            # Process pools drain before archive. Never trust in-memory success
            # over the immutable receipts after interruption.
            signal.signal(signal.SIGINT,previous_handler)
            durable=scan(a,plan)
            completed={j["id"]:load(ra.out/j["id"]/"status.json") for j in durable.values() if (ra.out/j["id"]/"status.json").exists()}
            live_status(a,plan,durable,{}, {},completed,errors,start)
            snapshot(a,plan,durable,ra,session,errors)
            archive(a)
        if errors["games"] or errors["reviews"]:
            raise RuntimeError("pipeline reported failures; inspect combined.json and logs")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--builds",type=Path,default=b.DEFAULT_BUILD)
    p.add_argument("--book",type=Path,default=ARENA/"UHO_Lichess_4852_v1.epd")
    p.add_argument("--fastchess",type=Path,default=ARENA/"fastchess/fastchess-windows-x86-64/fastchess.exe")
    p.add_argument("--chess-js",type=Path,default=ROOT.parent/"LobbyChess-Review-Source/static/js/chess.min.js")
    p.add_argument("--node",default="node")
    p.add_argument("--out",type=Path)
    p.add_argument("--forge-export",type=Path,help="optional frozen N004 export; new cohort only")
    p.add_argument("--forge-engine",type=Path,default=Path(r"C:\Users\walte\chessprogram\LOBE\research\engine\results\n002-builds\18959cbb45ac9989-20261201T160951701417Z\src\stockfish.exe"))
    p.add_argument("--probe-report",type=Path,default=ARENA/"qrel-generation2-probe.json")
    p.add_argument("--accept-contention",action="store_true")
    p.add_argument("--game-cpus")
    p.add_argument("--review-cpus")
    p.add_argument("--include-control",action="store_true")
    p.add_argument("--exclude-pgn",type=Path,action="append",default=[])
    p.add_argument("--batch-seconds",type=int,default=240)
    p.add_argument("--retry-failed-games",action="store_true")
    p.add_argument("--review-only",action="store_true")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32":
        p.error("Windows Fastchess workflow")
    if not 1<=a.batch_seconds<=3600:
        p.error("batch seconds must be 1..3600")
    if a.out is None:a.out=ARENA/("sani-forge-live-v1" if a.forge_export else "sani-qrel-live-v1")
    a.out=a.out.resolve()
    a.builds=a.builds.resolve(strict=True)
    a.book=a.book.resolve(strict=True)
    a.chess_js=a.chess_js.resolve(strict=True)
    a.probe_report=a.probe_report.resolve()
    for forbidden in (ROOT,a.builds,ARENA/"quantum-four-study-v1",ARENA/"game-reviews",ARENA/"forge-tournament-study-v1",ARENA/"qrel-generation2-study-v1",*( [a.forge_export] if a.forge_export else [] )):
        b.outside(a.out,forbidden)
        if a.out in forbidden.resolve().parents:
            p.error("output cannot contain other study/build/source directory")
    if not a.game_cpus or not a.review_cpus:
        log("Allowed logical CPU indices: "+",".join(str(i) for i in range(64) if available_mask()&(1<<i)))
        p.error("provide disjoint --game-cpus and --review-cpus; at least four logical CPUs each")
    if not a.probe_report.is_file():
        p.error("run probe_resources.py with the same CPU assignments before tournament preview")
    base=input_plan(a)
    mp=a.out/"plan.json"
    if mp.exists():
        plan=load(mp)
    else:
        if a.review_only:
            p.error("--review-only requires a previously frozen study")
        plan=freeze(a,base)
    if plan["inputs"]!=base:
        raise ValueError("frozen inputs changed; do not mix profiles")
    done=scan(a,plan)
    log(f"SANI ARENA | {len(done)}/{len(plan['tasks'])} games accepted | four games + four reviews")
    log("CPU masks: "+str(base["placement"])+"; logical isolation does not establish physical isolation")
    if not a.run:
        log("Preview only. No native engine or match launched.")
        return
    run(a,plan)


if __name__=="__main__":
    main()
