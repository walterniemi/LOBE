"""M448 ablation: four native arms, StockfishC and archived QREL-FLOW, 80 games each.

Explicit --run only. Never launches another research experiment automatically.
Immutable single-game receipts; source/assets/openings/CPU masks frozen.
"""
if __name__=="__main__":
    print("M448 ABLATION | loading tournament and review modules...",flush=True)

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, wait, FIRST_COMPLETED
import io
import hashlib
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

import chess
import chess.pgn
import build_m448 as b
from affinity_exec import available_mask,pin

sys.path.insert(0,str(b.ROOT/"research/engine/game_review"))
import review_queue as review
# The old runner is used only for pure PGN parsing and statistics helpers.
from run_four import result_chunks, key, exclusions, parse_opening_root, BOOK_SHA, elo, bootstrap, heartbeat, stamp
from build_m448 import BASELINE, ARENA, ROOT, sha, dump, load, log

SCHEMA="m448-ablation-individual-v4"
TC="300+5"  # generous safety clock; fixed nodes is the competitive limit
NODES=100000
PLY_CAP=300
PAIRS=40
SEED=20261218
SCORES={"1-0":1.0,"0-1":0.0,"1/2-1/2":.5}
SELF_PLAY="StockfishC"
QUANTUM="QREL-FLOW"
QUANTUM_SHA="6be61cdb1ff3121a06b9d74bc5548de920bf612a088133206e8f1e71974ba21e"
QUANTUM_EVIDENCE_SHA="b7bceddd68a34f3662df22a88c5b86dea3525225a218bd0fe9f3c3a59964fd68"
QUANTUM_TREE="a4d736fd8d227dca320f813b6b8b6c4fb3242e40"
DESCENDANTS=(*b.VARIANTS,SELF_PLAY,QUANTUM)
GAME_WORKERS=6
REVIEW_WORKERS=4
WATCHDOG=600
SAMPLE_LINES=4096


def termination_cause(plies,natural,claim,marker,term,comment):
    if not 0<plies<=PLY_CAP:
        raise ValueError("empty game or ply cap exceeded")
    if natural!="*" and natural!=marker:
        raise ValueError("reported result contradicts terminal board")
    if term in ("time forfeit","timeout","time loss","time") or re.search(
            r"loses on time|time forfeit|time loss|flag fell|time expired",comment.lower()):
        raise ValueError("safety-clock forfeit invalidates fixed-node game")
    if term=="normal" and claim==marker:
        return "board_supported"
    if (term in ("normal","adjudication") and plies==PLY_CAP
            and marker=="1/2-1/2" and natural=="*"):
        return "board_supported" if claim==marker else "ply_cap_draw"
    raise ValueError("unqualified termination or premature adjudication")

def read_one(raw,task):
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
        if term not in ("normal","adjudication","time forfeit","timeout","time loss","time"):
            raise ValueError("unrecognized/abnormal termination: "+repr(term))
        b=g.board()
        if b.chess960 or not b.is_valid() or key(b)!=opening:
            raise ValueError("wrong opening")
        initial=b.fen()
        plies=0
        sequence=[]
        for m in g.mainline_moves():
            if m not in b.legal_moves or b.is_game_over():
                raise ValueError("illegal game continuation")
            sequence.append(m.uci())
            b.push(m)
            plies+=1
        if not plies or ("PlyCount" in h and int(h["PlyCount"])!=plies):
            raise ValueError("empty game or incorrect ply count")
        natural=b.result(claim_draw=False)
        claim=b.result(claim_draw=True)
        cause=termination_cause(plies,natural,claim,marker,term,g.end().comment)
        white=h["White"]==v
        points=SCORES[marker] if white else 1-SCORES[marker]
        games.append(dict(variant=v,white=white,fen=initial,result=marker,
                          points=points,plies=plies,termination=term,cause=cause,
                          duration=h.get("GameDuration"),final_comment=g.end().comment,
                          move_sequence_sha256=hashlib.sha256(" ".join(sequence).encode()).hexdigest()))
    if len(games)!=1 or games[0]["white"]!=(task["color"]=="white"):
        raise ValueError("expected one completed game with scheduled color")
    return games[0]



def mask_of(spec,minimum):
    ids=[int(x.strip()) for x in spec.split(",")]
    if len(ids)<minimum or len(set(ids))!=len(ids) or min(ids)<0 or max(ids)>=64:
        raise ValueError(f"specify at least {minimum} distinct logical CPU indices, 0..63")
    return sum(1<<i for i in ids)


def placement(a):
    if not a.game_cpus or not a.review_cpus:
        raise ValueError("explicit --game-cpus and --review-cpus required; choose separate physical cores where possible")
    g,r=mask_of(a.game_cpus,GAME_WORKERS),mask_of(a.review_cpus,REVIEW_WORKERS)
    if g&r or (g|r)&~available_mask():
        raise ValueError("CPU assignments overlap or are outside allowed affinity")
    return dict(game_mask=g,review_mask=r,allowed_mask=available_mask(),
                game_workers=GAME_WORKERS,review_workers=REVIEW_WORKERS,physical_isolation_verified=False)


def source_paths():
    reviewdir=ROOT/"research/engine/game_review"
    return [Path(__file__).resolve(),b.HERE/"affinity_exec.py",b.HERE/"build_m448.py",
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
    with heartbeat("Verifying five native builds and source identities"):
        bp,binmap=b.verify_builds(a.builds)
        head=b.git(ROOT,"rev-parse","HEAD").decode().strip()
        if any(b.patch_identity(v,head)[1]!=bp["patches"][v["id"]] for v in b.CONFIG["variants"]):
            raise ValueError("native patch does not match validated build")
    # Alias only; two separate UCI processes, exactly the same native executable.
    binmap[SELF_PLAY]=dict(binmap[BASELINE])
    # Use the exact archived discovery/confirmation binary, not a new rebuild.
    qdir=ARENA/"qrel-generation2-build"/QUANTUM
    qexe=(qdir/"stockfish/src/stockfish.exe").resolve(strict=True)
    qevidence=(qdir/"validated.json").resolve(strict=True)
    qdata=load(qevidence)
    if (sha(qexe)!=QUANTUM_SHA or sha(qevidence)!=QUANTUM_EVIDENCE_SHA
            or qdata["binary_sha256"]!=QUANTUM_SHA or qdata["staged_tree"]!=QUANTUM_TREE
            or qdata["id"]!=QUANTUM or qdata["plan"]["upstream"]!=b.PIN
            or qdata["plan"]["net_sha256"]!=b.NET_SHA):
        raise ValueError("archived QREL-FLOW binary/build evidence mismatch")
    binmap[QUANTUM]=dict(path=str(qexe),sha256=QUANTUM_SHA,
                         evidence_sha256=QUANTUM_EVIDENCE_SHA,staged_tree=QUANTUM_TREE)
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
    return dict(schema=SCHEMA,source_commit=head,upstream=b.PIN,
                build_folder=str(a.builds),build_plan_sha256=sha(a.builds/"build-plan.json"),
                binaries=binmap,net=identity(bp["net"],b.NET_SHA),
                book=identity(a.book,BOOK_SHA),fastchess=identity(a.fastchess),
                chess_js=chessjs,opening_book_js=bookjs,node=node,
                sources={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths()},
                variants=list(DESCENDANTS),
                opponent=BASELINE,seed=SEED,pairs_per_variant=PAIRS,
                time_control=TC,game_nodes=NODES,game_ply_cap=PLY_CAP,cap_policy="draw; separate sensitivity analysis",
                self_play=dict(alias=SELF_PLAY,binary=BASELINE),
                quantum_reference=dict(id=QUANTUM,source="qrel-generation2-study-v1",
                    discovery_plan_sha256="6f19e494ac0f27c176875e2347c4622550640b6f6ae04e69db9c62fd34b09b62",
                    discovery_summary_sha256="61d55c50ceda5803087a681bcd27a13ece905f1ad9e3e69d656a5bc42ac32511",
                    discovery_wdl=[13,19,8],confirmation_wdl=[19,24,23],
                    prior_time_control="10+0.1",note="archived binary, separate build provenance"),
                game_threads=1,game_hash_mib=32,
                review_depth=15,great_depth=20,review_multipv=2,review_hash_mib=16,
                review_threads=1,review_node_cap=None,placement=cpu,resource_probe=identity(a.probe_report),
                measured_throughput_ratio=ratio,accept_contention=a.accept_contention,
                environment=dict(python=sys.version,chess=chess.__version__,platform=platform.platform()),
                review_origin_commit="9abf22f525d973d25ebbcded34964c425494b386")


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
    required=[ROOT/"research/engine/evidence/E001-control.pgn",ARENA/"E020-Magnitude-vs-SF19.pgn"]
    if any(not p.is_file() for p in required):
        raise ValueError("required historical E001/Magnitude PGNs missing")
    # Generation I is required and all its frozen roots are excluded.
    prior=ARENA/"quantum-four-study-v1/plan.json"
    prior_summary=ARENA/"quantum-four-study-v1/summary.json"
    if not prior.is_file() or not prior_summary.is_file() or load(prior_summary).get("completed_games")!=160:
        raise ValueError("completed Generation I study required")
    gen2=ARENA/"qrel-generation2-study-v1/plan.json"
    gen2_summary=gen2.parent/"summary.json"
    if not gen2.is_file() or not gen2_summary.is_file() or load(gen2_summary).get("accepted_games")!=160:
        raise ValueError("completed Generation II discovery study required")
    candidates=[*required,*ARENA.glob("*.pgn"),*(ROOT/"research/engine/evidence").rglob("*.pgn"),
                *(ROOT/"research/engine/results").glob("*/games.pgn"),
                *ARENA.glob("quantum-match-*/games.pgn"),
                *ARENA.glob("quantum-four-*/pairs/*/*/games.pgn"),
                *ARENA.glob("qrel-generation2-study*/games/*/*/games.pgn"),
                *ARENA.glob("qrel-flow-confirmation*/games/*/*/games.pgn"),
                *ARENA.glob("flow-generation3-study*/games/*/*/games.pgn"),
                *ARENA.glob("flow-generation4-study*/games/*/*/games.pgn"),
                *ARENA.glob("flow-generation5-study*/games/*/*/games.pgn"),*ARENA.glob("m448-ablation-study*/games/*/*/games.pgn"),*a.exclude_pgn]
    if any(not p.is_file() for p in a.exclude_pgn):
        raise ValueError("explicit exclusion missing")
    # Include E048 and other historical runs in the independent LOBE checkout.
    sibling_results=ROOT.parent/"LOBE/research/engine/results"
    candidates += list(sibling_results.glob("*/games.pgn"))
    candidates += list(ARENA.glob("*/games/*/*/games.pgn"))
    paths=sorted({p.resolve() for p in candidates if p.is_file()})
    used,records=exclusions(paths)
    plans=[]
    for p in sorted({prior,gen2,*ARENA.glob("qrel-generation2-study*/plan.json"),*ARENA.glob("qrel-flow-confirmation*/plan.json"),*ARENA.glob("flow-generation3-study*/plan.json"),*ARENA.glob("flow-generation4-study*/plan.json"),*ARENA.glob("flow-generation5-study*/plan.json"),*ARENA.glob("m448-ablation-study*/plan.json")}):
        if p.resolve()==(a.out/"plan.json").resolve():
            continue
        v=load(p)
        for root in v["openings"]:
            used.add(key(chess.Board.from_epd(root)[0]))
        plans.append(identity(p))
    # Include other frozen local cohorts and the E048 intensity-sweep plan.
    known={p["path"] for p in plans}
    extra=[*ARENA.glob("*/plan.json"),*sibling_results.glob("*-fixed-match-frozen/plan.json"),
           *(ROOT/"research/engine/results").glob("*-fixed-match-frozen/plan.json")]
    for p in sorted(set(extra)):
        if p.resolve()==(a.out/"plan.json").resolve() or str(p.resolve()) in known:
            continue
        v=load(p)
        roots=v.get("openings",[])
        if not isinstance(roots,list) or not roots or not all(isinstance(x,str) for x in roots):
            continue
        for root in roots:
            used.add(key(chess.Board.from_epd(root)[0]))
        plans.append(identity(p))
    if not used:
        raise ValueError("no historical opening roots identified")
    log(f"Excluded {len(used):,} recorded roots; sampling new cohort")
    roots,book=sampled_roots(a.book,used)
    return dict(inputs=base,openings=roots,tasks=schedule(roots,base["variants"]),
                historical_pgns=records,historical_plans=plans,excluded_roots=len(used),selection=book)


def validate_plan(plan):
    roots=plan["openings"]
    if plan["inputs"]["schema"]!=SCHEMA or plan["inputs"]["variants"]!=list(DESCENDANTS):
        raise ValueError("wrong frozen discovery profile")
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
                move_sequence_sha256=g["move_sequence_sha256"],accepted_ns=receipt["accepted_ns"])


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
            game=read_one(raw,task)
            if r["task"]!=task or r["pgn_sha256"]!=sha(attempt/"games.pgn") or r["game"]!=game:
                raise ValueError("accepted receipt mismatch "+task["id"])
            if not isinstance(r["accepted_ns"],int) or r["accepted_ns"]<=0:
                raise ValueError("invalid acceptance timestamp")
            if task["id"] in done:
                raise ValueError("duplicate accepted game "+task["id"])
            done[task["id"]]=job_for(task,attempt,r)
    return done


def command(base,task,epd,pgn):
    white,black=(task["variant"],BASELINE) if task["color"]=="white" else (BASELINE,task["variant"])
    cmd=[base["fastchess"]["path"]]
    for name in (white,black):
        p=Path(base["binaries"][name]["path"])
        cmd+=["-engine","cmd="+p.name,"dir="+str(p.parent),"name="+name]
    return cmd+["-each","proto=uci","nodes="+str(NODES),"tc="+TC,"option.Threads=1","option.Hash=32",
                "option.EvalFile="+base["net"]["path"],"option.SyzygyProbeLimit=0",
                "option.UCI_LimitStrength=false","option.Ponder=false",
                "-openings","file="+str(epd),"format=epd","order=sequential",
                "-srand",str(SEED),"-rounds","1","-games","1","-concurrency","1",
                "-maxmoves",str(PLY_CAP//2),"-scoreinterval","1","-pgnout","nodes=true","file="+str(pgn)]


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
        game=read_one(pgn.read_bytes(),task)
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
                    natural_draws=sum(g["cause"]=="board_supported" and g["result"]=="1/2-1/2" for g in games),
                    ply_cap_draws=sum(g["cause"]=="ply_cap_draw" for g in games),
                    mean_plies=sum(g["plies"] for g in games)/len(games) if games else None,
                    white_score=(sum(g["points"] for g in games if g["color"]=="white")/sum(g["color"]=="white" for g in games)) if any(g["color"]=="white" for g in games) else None,
                    black_score=(sum(g["points"] for g in games if g["color"]=="black")/sum(g["color"]=="black" for g in games)) if any(g["color"]=="black" for g in games) else None,
                    time_losses=sum(g["cause"]=="time_forfeit" and g["points"]==0 for g in games))
    common=sorted(set.intersection(*(set(p) for p in complete_pairs.values())))
    differences={v:{w:sum(complete_pairs[v][i]-complete_pairs[w][i] for i in common)/len(common)
                    if common else None for w in variants if w!=v} for v in variants}
    # Resample whole shared opening pairs for each contrast. No Elo conversion
    # of signed differences. Interaction is on game-score scale, not causal LMR.
    def contrast(vals):
        if not vals:
            return None
        rng=random.Random(SEED)
        n=len(vals)
        boot=sorted(sum(rng.choices(vals,k=n))/n for _ in range(10000))
        return dict(mean=sum(vals)/n,score_95=[boot[249],boot[9749]],pairs=n)
    o,p,t,m=("M448-ORIGINAL","M448-SEVENTH","M448-ATTACK","M384-REFERENCE")
    s=complete_pairs
    contrasts={
        "original_minus_stockfish":contrast([s[o][i]-.5 for i in common]),
        "original_minus_m384":contrast([s[o][i]-s[m][i] for i in common]),
        "seventh_minus_stockfish":contrast([s[p][i]-.5 for i in common]),
        "attack_minus_stockfish":contrast([s[t][i]-.5 for i in common]),
        "original_minus_seventh":contrast([s[o][i]-s[p][i] for i in common]),
        "original_minus_attack":contrast([s[o][i]-s[t][i] for i in common]),
        "factorial_interaction":contrast([s[o][i]-s[p][i]-s[t][i]+.5 for i in common])}
    # Secondary: matched self-play difference and cap-free complete blocks.
    # Cap-free conditioning is outcome-dependent; descriptive sensitivity only.
    control=complete_pairs[SELF_PLAY]
    for v in variants:
        if v!=SELF_PLAY:
            contrasts[v+"_minus_stockfishC"]=contrast([s[v][i]-control[i] for i in common])
    contrasts["original_minus_qrel_flow"]=contrast([s[o][i]-s[QUANTUM][i] for i in common])
    cap_roots={g["round"] for g in done.values() if g["cause"]=="ply_cap_draw"}
    uncapped=[i for i in common if i not in cap_roots]
    cap_sensitivity={v:contrast([s[v][i]-control[i] for i in uncapped])
                     for v in variants if v!=SELF_PLAY}
    controls={}
    for g in done.values():
        if g["variant"]==SELF_PLAY:
            controls.setdefault(g["round"],[]).append(g)
    cpairs=[gs for gs in controls.values() if len(gs)==2]
    control_repeat=dict(completed_pairs=len(cpairs),
                        identical_move_sequences=sum(gs[0]["move_sequence_sha256"]==gs[1]["move_sequence_sha256"] for gs in cpairs),
                        identical_board_results=sum(gs[0]["result"]==gs[1]["result"] for gs in cpairs),
                        complementary_role_scores=sum(gs[0]["points"]+gs[1]["points"]==1 for gs in cpairs))
    return dict(accepted_games=len(done),planned_games=len(plan["tasks"]),variants=out,
                common_openings=common,common_opening_score_differences=differences,
                planned_contrasts=contrasts,stockfishC_repeatability=control_repeat,
                cap_free_common_openings=uncapped,cap_free_sensitivity=cap_sensitivity,
                note="80-game/arm fixed-node screening; capped draws are included in primary scores, cap-free sensitivity is descriptive and selection-conditioned. Paired intervals not simultaneous inference. No strength promotion.")



def snapshot(a,plan,done,ra,session,errors):
    matches=game_report(done,plan)
    dump(a.out/"summary.json",matches)
    known=sorted(done.values(),key=lambda j:(j["accepted_ns"],j["id"]))
    # The imported review reporter assumes 40 games/variant; retain its
    # data but suppress that obsolete console denominator.
    say=review.ag.say
    try:
        review.ag.say=lambda *args,**kwargs: None
        ratings=review.snapshot(ra,known,session)
    finally:
        review.ag.say=say
    dump(a.out/"combined.json",dict(matches=matches,reviews=ratings,errors=errors))
    log(f"M448 ABLATION | {len(done)}/{len(plan['tasks'])} accepted | {ratings['completed_reviews']} reviewed")
    for v,r in matches["variants"].items():
        log(f"{v:16} {r['games']:2}/{PAIRS*2} | {r['wins']}/{r['draws']}/{r['losses']} | Elo* {r['descriptive_elo']} | cap draws {r['ply_cap_draws']}")
    return ratings


def archive(a):
    bundle=a.out.parent/(a.out.name+"-"+stamp()+".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(a.out.rglob("*")):
            if p.is_file() and not p.name.endswith(".tmp") and p.name!="STOP":
                z.write(p,p.relative_to(a.out).as_posix())
    log("Upload: "+str(bundle))


def take_games(pending,busy,slots):
    """Select at most one game per idle candidate, respecting its queue order."""
    selected=[]
    occupied=set(busy)
    for t in pending:
        if len(selected)>=slots:
            break
        if t["variant"] not in occupied:
            selected.append(t)
            occupied.add(t["variant"])
    return selected


def init_reviewer(mask):
    pin(mask)
    # Suppress per-position logs only, not exceptions or persisted evidence.
    review.ag.say=lambda *args,**kwargs: None


def live_score(done,plan):
    for v in DESCENDANTS:
        gs=[j for j in done.values() if j["variant"]==v]
        c=Counter(j["points"] for j in gs)
        rate=sum(j["points"] for j in gs)/len(gs) if gs else None
        e=elo(rate) if rate is not None else None
        est=f"{e:+.1f}" if e is not None else "n/a"
        log(f"  {v:12} {len(gs):3}/{PAIRS*2} | W/D/L {c[1]}/{c[.5]}/{c[0]} | Elo* {est}")


def run(a,plan):
    base=plan["inputs"]
    # One global lock for the whole pipeline. No standalone review coordinator,
    # builds or previous tournament may run concurrently.
    with b.lab_lock(), review.queue_lock(a.out/"reviews"):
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
        pending=[t for t in plan["tasks"] if t["id"] not in done and (not a.pilot or t["round"]==1)]
        blocked=[t["id"] for t in pending if list(task_dir(a,t).glob("attempt-*"))]
        if blocked and not a.retry_failed_games and not a.review_only:
            raise ValueError("inspect prior unsuccessful attempts before --retry-failed-games: "+", ".join(blocked))
        deadline=time.monotonic()+a.batch_seconds
        active_g={}
        active_r={}
        errors={"games":{},"reviews":{}}
        # Separate spawned review processes have their own verified affinity;
        # each starts one stock UCI referee, with original D15/D20 settings.
        try:
            with ThreadPoolExecutor(max_workers=GAME_WORKERS) as gp, ProcessPoolExecutor(
                    max_workers=REVIEW_WORKERS,initializer=init_reviewer,initargs=(base["placement"]["review_mask"],)) as rp:
                while True:
                    changed=False
                    for f,t in list(active_g.items()):
                        if not f.done():
                            continue
                        del active_g[f]
                        try:
                            j=f.result()
                            done[j["id"]]=j
                            outcome={1:"WIN",.5:"DRAW",0:"LOSS"}[j["points"]]
                            log(f"GAME END {j['id']} | {outcome} | {j['result']} | {j['plies']} plies | {len(done)}/{len(plan['tasks'])}")
                            live_score(done,plan)
                        except Exception as exc:
                            errors["games"][t["id"]]=repr(exc)
                            log("GAME FAILED "+t["id"]+" "+repr(exc))
                        changed=True
                    for f,j in list(active_r.items()):
                        if not f.done():
                            continue
                        del active_r[f]
                        try:
                            result=f.result()
                            if result["complete"]:
                                log("REVIEW DONE "+j["id"])
                        except Exception as exc:
                            errors["reviews"][j["id"]]=repr(exc)
                            log("REVIEW FAILED "+j["id"]+" "+repr(exc))
                        changed=True
                    admitting=time.monotonic()<deadline and not (a.out/"STOP").exists()
                    if admitting and not errors["games"] and not a.review_only:
                        # Each candidate owns one independent game slot. A slow
                        # candidate does not block other candidates' opening queues.
                        busy={t["variant"] for t in active_g.values()}
                        for t in take_games(pending,busy,GAME_WORKERS-len(active_g)):
                            if time.monotonic()>=deadline or (a.out/"STOP").exists():
                                break
                            pending.remove(t)
                            active_g[gp.submit(play,a,base,t)]=t
                    if not a.review_only and (len(done)==len(plan["tasks"]) or (a.out/"STOP").exists()
                            or (errors["games"] and not active_g)):
                        if not (ra.out/"STOP").exists():
                            (ra.out/"STOP").touch()
                            log("COMPETITIVE STOP | checkpointing current reviews, no backlog drain")
                    if admitting and not (ra.out/"STOP").exists():
                        busy={j["id"] for j in active_r.values()}
                        for j in sorted(done.values(),key=lambda j:(j["accepted_ns"],j["id"])):
                            if len(active_r)>=REVIEW_WORKERS or time.monotonic()>=deadline:
                                break
                            if j["id"] in busy or j["id"] in errors["reviews"]:
                                continue
                            if review.checkpoint(ra.out,j)[1]:
                                continue
                            log("REVIEW ASSIGN "+j["id"])
                            active_r[rp.submit(review.worker,ra,session,j,0,deadline)]=j
                    if changed:
                        # Avoid rebuilding the expensive bootstrap/report on every
                        # polling tick. Final snapshot always comes from receipts.
                        log(f"PIPELINE | {len(active_g)} games | {len(active_r)} reviews | {len(done)} accepted")
                    active=list(active_g)+list(active_r)
                    if not active:
                        break
                    wait(active,timeout=.25,return_when=FIRST_COMPLETED)
        finally:
            # Process pools drain before archive. Never trust in-memory success
            # over the immutable receipts after interruption.
            durable=scan(a,plan)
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
    p.add_argument("--out",type=Path,default=ARENA/"m448-ablation-study-v4")
    p.add_argument("--probe-report",type=Path,default=ARENA/"m448-ablation-probe-v3.json")
    p.add_argument("--accept-contention",action="store_true")
    p.add_argument("--game-cpus")
    p.add_argument("--review-cpus")
    p.add_argument("--exclude-pgn",type=Path,action="append",default=[])
    p.add_argument("--batch-seconds",type=int,default=1800)
    p.add_argument("--retry-failed-games",action="store_true")
    p.add_argument("--review-only",action="store_true")
    p.add_argument("--pilot",action="store_true",help="Only first reversed-color opening block (12 games); same frozen full study")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32":
        p.error("Windows Fastchess workflow")
    if not 1<=a.batch_seconds<=3600:
        p.error("batch seconds must be 1..3600")
    a.out=a.out.resolve()
    a.builds=a.builds.resolve(strict=True)
    a.book=a.book.resolve(strict=True)
    a.chess_js=a.chess_js.resolve(strict=True)
    a.probe_report=a.probe_report.resolve()
    for forbidden in (ROOT,a.builds,ARENA/"quantum-four-study-v1",ARENA/"qrel-generation2-study-v1",ARENA/"qrel-flow-confirmation-v1",ARENA/"flow-generation3-study-v1",ARENA/"flow-generation4-study-v1",ARENA/"game-reviews"):
        b.outside(a.out,forbidden)
        if a.out in forbidden.resolve().parents:
            p.error("output cannot contain other study/build/source directory")
    if not a.game_cpus or not a.review_cpus:
        log("Allowed logical CPU indices: "+",".join(str(i) for i in range(64) if available_mask()&(1<<i)))
        p.error("provide disjoint --game-cpus and --review-cpus; at least six game CPUs and four review CPUs")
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
    log(f"M448 ABLATION | {len(done)}/{len(plan['tasks'])} games accepted | six games + four reviews")
    log("CPU masks: "+str(base["placement"])+"; logical isolation does not establish physical isolation")
    log(f"StockfishC = {base['binaries'][SELF_PLAY]['sha256']} (same as {BASELINE}); {PLY_CAP}-ply cap")
    log(f"Archived {QUANTUM} = {base['binaries'][QUANTUM]['sha256']}")
    if not a.run:
        log("Preview only. No native engine or match launched.")
        return
    run(a,plan)


if __name__=="__main__":
    main()
