"""QUANTUM: paired 10+0.1 matches against SF19, then OCT-008 forensics.

No manually created PGN needed. Existing validated binaries and NNUE required.
Preview is read-only. --run admits one opening pair OR one OCT-008 batch.
Repeat the same command to resume. No automatic builds/downloads/other jobs.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform
import subprocess
import sys
import threading
import zipfile

import chess
import chess.pgn

import oct008 as oct

ROOT, R, ARENA = oct.ROOT, oct.R, oct.ARENA
sys.path.insert(0, str(R/"experiments/E020"))
from run_magnitude import select_book, exclusions, key, BOOK_SHA

QNAME, SFNAME = "QUANTUM", "Stockfish19"
SEED = 20261208


def log(s):
    print(s, flush=True)


def read_pair(raw, opening):
    games = []
    with io.StringIO(raw.decode("utf-8-sig")) as stream:
        while (g := chess.pgn.read_game(stream)) is not None:
            if g.errors:
                raise ValueError("PGN parse error")
            h = g.headers
            if {h.get("White"),h.get("Black")} != {QNAME,SFNAME}:
                raise ValueError("wrong players")
            if h.get("Result") not in ("1-0","0-1","1/2-1/2"):
                raise ValueError("unscored/incomplete game")
            if not oct.tc_ok(h.get("TimeControl")):
                raise ValueError("unexpected TimeControl")
            if h.get("Termination","").lower() != "normal":
                raise ValueError("abnormal termination; inspect raw PGN and log")
            board=g.board()
            if not board.is_valid() or key(board)!=key(chess.Board.from_epd(opening)[0]):
                raise ValueError("wrong opening")
            n=0
            for m in g.mainline_moves():
                if m not in board.legal_moves or board.is_game_over():
                    raise ValueError("illegal continuation")
                board.push(m)
                n+=1
            if n==0 or board.result(claim_draw=True)!=h["Result"]:
                raise ValueError("no board-supported result; no adjudicated score accepted")
            points={"1-0":1,"0-1":0,"1/2-1/2":.5}[h["Result"]]
            if h["Black"]==QNAME:
                points=1-points
            games.append(dict(white=h["White"]==QNAME,fen=g.board().fen(),
                              points=points,plies=n))
    if len(games)!=2 or sorted(g["white"] for g in games)!=[False,True] or games[0]["fen"]!=games[1]["fen"]:
        raise ValueError("expected exactly one reversed-color pair")
    return games


def verified(path, expected=None):
    p=path.resolve(strict=True)
    if not p.is_file():
        raise ValueError("not a file: "+str(p))
    h=oct.file_sha(p)
    if expected is not None and h!=expected:
        raise ValueError("asset hash mismatch: "+str(p))
    return dict(path=str(p),sha256=h)


def input_plan(args):
    a=oct.assets(args.assets.resolve())
    book=verified(args.book,BOOK_SHA)
    fast=verified(args.fastchess)
    # The fastchess build must be the known local version used for prior LOBE tests.
    return dict(schema="quantum-match-v1",assets=a,book=book,fastchess=fast,
                pairs=args.pairs,seed=SEED,tc="10+0.1",threads=1,hash_mib=32,
                concurrency=2,grade_mode=args.grading,node_budget=args.node_budget,
                audit_played=args.audit_played,timed=args.timed,
                sources={str(p.relative_to(ROOT)):oct.file_sha(p) for p in
                         (Path(__file__).resolve(),Path(oct.__file__).resolve(),
                          R/"experiments/E020/run_magnitude.py")},
                environment=dict(python=sys.version,chess=chess.__version__,
                                 platform=platform.platform()))


def freeze(args,base):
    required=[R/"evidence/E001-control.pgn",ARENA/"E020-Magnitude-vs-SF19.pgn"]
    if any(not p.is_file() for p in required):
        raise ValueError("required historical PGNs missing: "+str(required))
    # Exclude known exact roots from all explicitly identified match archives.
    old={p.resolve() for p in [*required,*ARENA.glob("*.pgn"),
                                *(R/"evidence").rglob("*.pgn"),
                                *(R/"results").glob("*/games.pgn"),
                                *ARENA.glob("quantum-match-*/games.pgn"),
                                *args.exclude_pgn] if p.is_file()}
    if any(not p.is_file() for p in args.exclude_pgn):
        raise ValueError("explicit exclusion PGN missing")
    used,records=exclusions(sorted(old))
    if not used:
        raise ValueError("no recorded opening exclusions")
    openings,n=select_book(Path(base["book"]["path"]),used,args.pairs,SEED)
    return dict(inputs=base,openings=openings,prior_pgns=records,eligible_roots=n,
                excluded_roots=len(used),
                limitation="Known exact-root exclusion only; opening-family independence not established.")


def match_args(base,opening_file,pgn):
    a=base["assets"]
    cmd=[base["fastchess"]["path"]]
    for arm,name in (("quantum",QNAME),("stockfish",SFNAME)):
        p=Path(a[arm]["path"])
        cmd += ["-engine","cmd="+p.name,"dir="+str(p.parent),"name="+name]
    cmd += ["-each","proto=uci","tc=10+0.1","option.Threads=1","option.Hash=32",
            "option.EvalFile="+a["net"]["path"],"option.EvalFileSmall="+a["small_net"]["path"],
            "option.SyzygyProbeLimit=0","option.UCI_LimitStrength=false",
            "-openings","file="+str(opening_file),"format=epd","order=sequential",
            "-srand",str(SEED),"-rounds","1","-games","2","-repeat",
            "-concurrency","2","-scoreinterval","1","-pgnout","file="+str(pgn)]
    return cmd


def play_pair(folder,base,opening):
    # Each attempt has its own immutable evidence directory. No silent retry.
    folder.mkdir()
    epd=folder/"opening.epd"
    epd.write_text(opening+"\n",encoding="utf-8")
    pgn=folder/"games.pgn"
    cmd=match_args(base,epd,pgn)
    oct.dump(folder/"command.json",dict(command=cmd))
    log("MATCH: QUANTUM vs Stockfish | 10+0.1 | reversed colors | 2 games")
    expired=threading.Event()
    process=None
    def stop():
        expired.set()
        if process is not None and process.poll() is None:
            if sys.platform=="win32":
                subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            else:
                process.kill()
    with (folder/"fastchess.log").open("x",encoding="utf-8") as f:
        process=subprocess.Popen(cmd,cwd=ARENA,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 text=True,encoding="utf-8",errors="replace")
        timer=threading.Timer(300,stop)
        timer.start()
        try:
            for line in process.stdout:
                print(line,end="",flush=True)
                f.write(line)
                f.flush()
            rc=process.wait()
        except BaseException:
            stop()
            process.wait()
            raise
        finally:
            timer.cancel()
    if expired.is_set() or rc:
        raise RuntimeError(f"match failed or timed out: {rc}, cap={expired.is_set()}")
    raw=pgn.read_bytes()
    games=read_pair(raw,opening)
    oct.dump(folder/"accepted.json",dict(pgn_sha256=oct.sha(raw),games=games))
    return games


def scan(folder,plan):
    done={}
    for i,opening in enumerate(plan["openings"],1):
        for p in sorted(folder.glob(f"pair-{i:02d}-*")):
            accepted=p/"accepted.json"
            if not accepted.is_file():
                continue
            raw=(p/"games.pgn").read_bytes()
            data=json.loads(accepted.read_text(encoding="utf-8"))
            games=read_pair(raw,opening)
            if data!=dict(pgn_sha256=oct.sha(raw),games=games) or i in done:
                raise ValueError("duplicate or inconsistent accepted pair")
            done[i]=(p,games)
    return done


def progress(done,total):
    counts=Counter(g["points"] for _,games in done.values() for g in games)
    n=sum(counts.values())
    points=counts[1]+counts[.5]/2
    log(f"QUANTUM W/D/L {counts[1]}/{counts[.5]}/{counts[0]} | "
        f"pairs {len(done)}/{total} | score "+(f"{100*points/n:.1f}%" if n else "n/a"))
    return dict(pairs=len(done),games=n,wins=counts[1],draws=counts[.5],
                losses=counts[0],points=points,score=points/n if n else None)


def archive(folder,attempt,status):
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    bundle=folder.parent/("quantum-match-"+stamp+".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("run-status.json",json.dumps(status,allow_nan=False))
        for p in [folder/"match-plan.json",folder/"match-summary.json",folder/"games.pgn"]:
            if p.is_file():
                z.write(p,p.name)
        # All successful pairs plus the current failed/pending attempt.
        for d in sorted(folder.glob("pair-*")):
            if d==attempt or (d/"accepted.json").is_file():
                for p in sorted(d.iterdir()):
                    if p.is_file():
                        z.write(p,str(p.relative_to(folder)))
    log("Upload: "+str(bundle))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets",type=Path,required=True,help="existing OCT-008 asset manifest")
    p.add_argument("--book",type=Path,default=ARENA/"UHO_Lichess_4852_v1.epd")
    p.add_argument("--fastchess",type=Path,default=ARENA/"fastchess/fastchess-windows-x86-64/fastchess.exe")
    p.add_argument("--out",type=Path,default=ARENA/"quantum-match-v1")
    p.add_argument("--pairs",type=int,choices=range(1,21),default=5)
    p.add_argument("--exclude-pgn",type=Path,action="append",default=[])
    p.add_argument("--grading",choices=("primary","paired","reference"),default="paired")
    p.add_argument("--node-budget",type=int,default=500_000_000)
    p.add_argument("--audit-played",type=int,default=0)
    p.add_argument("--timed",action="store_true")
    p.add_argument("--max-searches",type=int,choices=range(1,5),default=4)
    p.add_argument("--retry-pair",action="store_true",help="explicit retry after failed pair; preserve old evidence")
    p.add_argument("--retry-interrupted",action="store_true",help="pass to OCT-008 for explicit deep retry")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32":
        p.error("this launcher targets the local Windows Fastchess workflow")
    if a.node_budget<=0 or a.audit_played<0:
        p.error("invalid budget or audit count")
    a.out=a.out.resolve()
    if a.out==ROOT or ROOT in a.out.parents:
        p.error("output must be outside checkout")
    base=input_plan(a)
    mp=a.out/"match-plan.json"
    plan=json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else freeze(a,base)
    if plan["inputs"]!=base:
        raise ValueError("frozen match settings changed; choose new --out")
    done=scan(a.out,plan)
    log(f"QUANTUM | {2*a.pairs} games | 10+0.1 | D30 admission budget {a.node_budget:,}")
    log(f"Opening roots excluded: {plan['excluded_roots']} (known exact roots)")
    progress(done,a.pairs)
    log("Next: "+("OCT-008 forensic batch" if len(done)==a.pairs else "one reversed-color opening pair"))
    if not a.run:
        log("Preview only: no writes or searches.")
        return
    if any((R/"results").glob("*.lock")):
        raise ValueError("another local research lock exists")
    shared=ARENA/"runs"
    shared.mkdir(parents=True,exist_ok=True)
    lock=shared/".active.lock"
    with lock.open("x",encoding="utf-8") as f:
        f.write("QUANTUM match "+str(a.out)+"\n")
    status={"status":"error"}
    attempt=None
    forensic=False
    try:
        a.out.mkdir(parents=True,exist_ok=True)
        if mp.exists():
            if json.loads(mp.read_text(encoding="utf-8"))!=plan:
                raise ValueError("plan changed before lock")
        else:
            if any(a.out.iterdir()):
                raise ValueError("nonempty unplanned output")
            oct.dump(mp,plan)
        done=scan(a.out,plan)
        if len(done)<a.pairs:
            i=next(i for i in range(1,a.pairs+1) if i not in done)
            if list(a.out.glob(f"pair-{i:02d}-*")) and not a.retry_pair:
                raise ValueError("prior incomplete pair; inspect logs before --retry-pair")
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            attempt=a.out/f"pair-{i:02d}-{stamp}"
            play_pair(attempt,base,plan["openings"][i-1])
            done=scan(a.out,plan)
            oct.dump(a.out/"match-summary.json",progress(done,a.pairs))
            status["status"]="pair_complete"
        else:
            forensic=True
            status["status"]="matches_complete"
        if len(done)==a.pairs:
            # Full frozen cohort assembled only once all pairs accepted.
            raw=b"\n\n".join((done[i][0]/"games.pgn").read_bytes().rstrip()
                             for i in sorted(done))+b"\n"
            target=a.out/"games.pgn"
            if target.exists():
                if target.read_bytes()!=raw:
                    raise ValueError("combined PGN mismatch")
            else:
                with target.open("xb") as f:
                    f.write(raw)
            oct.read_pgn(raw,QNAME,SFNAME)
            log("All paired games accepted. Combined games.pgn ready.")
    except BaseException as exc:
        status.update(status="error",error_type=type(exc).__name__,error=str(exc))
        raise
    finally:
        try:
            archive(a.out,attempt,status)
        finally:
            lock.unlink()
    if forensic:
        # Child acquires the same shared lock independently.
        cmd=[sys.executable,"-u",str(Path(oct.__file__).resolve()),
             "--pgn",str(a.out/"games.pgn"),"--assets",str(a.assets.resolve()),
             "--out",str(a.out/"forensics"),"--grading",a.grading,
             "--node-budget",str(a.node_budget),"--audit-played",str(a.audit_played),
             "--max-searches",str(a.max_searches),"--run"]
        if a.timed:
            cmd.append("--timed")
        if a.retry_interrupted:
            cmd.append("--retry-interrupted")
        subprocess.run(cmd,check=True)
    else:
        log("Repeat identical command for next bounded batch; no other job launched.")


if __name__=="__main__":
    main()
