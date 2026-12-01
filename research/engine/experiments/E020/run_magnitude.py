"""Bounded paired competitive screen. Standard UCI state retention in BOTH engines."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import subprocess
import sys
import threading
import zipfile

ROOT = Path(__file__).resolve().parents[4]
R = ROOT / "research" / "engine"
ARENA = ROOT.parent / "LOBE-Arena"
RESULTS = R / "results"
A_SHA = "5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
F_SHA = "0c6b013d0f257ad25a4060a861a17186e86208adebe82e4282040a6bf5585b99"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
BOOK_SHA = "7a7f6470615a69c6cf23d565417701d38732876f480af90d67b42abade35644a"
CANDIDATE, OPPONENT = "LOBE-Magnitude", "Stockfish19"
ROUNDS = 20
SEED = 20261202

def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(path, value):
    with path.open("x", encoding="utf8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")

def key(board):
    return " ".join(board.fen(en_passant="legal").split()[:4])

def exclusions(paths):
    import chess
    import chess.pgn
    used, records = set(), []
    for path in paths:
        n = 0
        with path.open(encoding="utf-8-sig", errors="strict") as f:
            while (headers := chess.pgn.read_headers(f)) is not None:
                if headers.get("FEN"):
                    board = chess.Board(headers["FEN"])
                    if not board.is_valid():
                        raise ValueError(f"Invalid recorded opening in {path}")
                    used.add(key(board))
                    n += 1
        records.append(dict(path=str(path), sha256=digest(path), fen_games=n))
    return used, records

def parse_opening_root(line):
    """Read the four common FEN/EPD position fields; ignore book metadata.

    Both match launchers emit canonical four-field EPD roots, with fresh
    halfmove/fullmove counters. Source FEN clocks and EPD operations are not
    part of the opening identity and must not be parsed as EPD opcodes.
    """
    import chess
    fields = line.split()
    if len(fields) < 4:
        raise ValueError("Opening must contain four position fields")
    board = chess.Board(" ".join(fields[:4]) + " 0 1")
    if not board.is_valid():
        raise ValueError("Invalid standard chess opening")
    return board


def select_book(path, excluded, rounds, seed):
    import chess
    pool = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            board = parse_opening_root(line)
        except ValueError as exc:
            raise ValueError(f"Invalid opening in {path}:{lineno}: {exc}") from exc
        if board.is_game_over(claim_draw=True):
            continue
        k = key(board)
        if k not in excluded:
            pool.setdefault(k, board.epd(en_passant="legal"))
    if len(pool) < rounds:
        raise ValueError("Insufficient unused opening roots")
    # Deterministic selection, fixed before any game results.
    chosen = random.Random(seed).sample(sorted(pool), rounds)
    return [pool[k] for k in chosen], len(pool)

def paired_interval(report, seed):
    # Descriptive nonparametric bootstrap resampling whole opening pairs.
    scores = [r["points"]/2 for r in report["rounds"]]
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(scores,k=len(scores)))/len(scores) for _ in range(10000))
    low, high = means[249], means[9749]
    def elo(s):
        return 400*math.log10(s/(1-s)) if 0<s<1 else None
    return dict(method="paired percentile bootstrap; exploratory",replicates=10000,
                score_interval=[low,high],elo_interval=[elo(low),elo(high)])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--60", dest="long", action="store_true",
                   help="Explicitly authorize bounded 60+0.6 follow-up, after completed 10s screen")
    args = p.parse_args()
    import chess
    sys.path.insert(0, str(R/"forensics"))
    from paired_statistics import summarize, legal_replay
    tc = "60+0.6" if args.long else "10+0.1"
    seed = SEED + int(args.long)
    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.long and not any(
        json.loads(p.read_text(encoding="utf8")).get("time_control_requested") == "10+0.1"
        for p in RESULTS.glob("magnitude-*/report.json")
    ):
        p.error("Complete the bounded 10s screen first; --60 is explicit approval, not automatic advancement")
    if any((RESULTS/x).exists() for x in ("e025-auto.lock","referee.lock")):
        p.error("Another research workload is active")
    lock = RESULTS/"magnitude.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        p.error("Magnitude lock exists; confirm no active run before removing it")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run = RESULTS / ("magnitude-"+stamp)
    bundle = run.with_suffix(".zip")
    process = None
    try:
        run.mkdir()
        print(f"Results directory: {run}", flush=True)
        a, f = ARENA/"stockfish-e000.exe", ARENA/"lobe-magnitude.exe"
        nnue = R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        book = ARENA/"UHO_Lichess_4852_v1.epd"
        fast = ARENA/"fastchess"/"fastchess-windows-x86-64"/"fastchess.exe"
        inputs = {str(x): digest(x) for x in (a,f,nnue,book,fast)}
        for path, expected in ((a,A_SHA),(f,F_SHA),(nnue,NET_SHA),(book,BOOK_SHA)):
            if inputs[str(path)] != expected:
                raise ValueError(f"Frozen input hash mismatch: {path}")
        # Scan archived PGNs rather than assuming a different seed ensures independence.
        required = [R/"evidence"/"E001-control.pgn", ARENA/"E020-Magnitude-vs-SF19.pgn"]
        for path in required:
            if not path.is_file():
                raise ValueError(f"Required prior match archive missing: {path}")
        old = sorted({p.resolve() for p in
            [*required,*ARENA.glob("*.pgn"),*(R/"evidence").rglob("*.pgn"),
             *RESULTS.glob("magnitude-*/games.pgn"), *RESULTS.glob("e018-match-*/games.pgn")] if p.is_file()})
        used, records = exclusions(old)
        if not used:
            raise ValueError("No prior opening roots identified")
        for path in required:
            if not any(r["path"]==str(path.resolve()) and r["fen_games"]>0 for r in records):
                raise ValueError(f"No FEN records in required prior match: {path}")
        openings, pool = select_book(book,used,ROUNDS,seed)
        selected = run/"openings.epd"
        selected.write_text("\n".join(openings)+"\n",encoding="utf8")
        pgn = run/"games.pgn"
        cmd = [str(fast),
               "-engine","cmd=lobe-magnitude.exe","name="+CANDIDATE,"dir=.",
               "-engine","cmd=stockfish-e000.exe","name="+OPPONENT,"dir=.",
               "-each","proto=uci","tc="+tc,"option.Threads=1","option.Hash=32",
               "option.EvalFile="+str(nnue),"option.SyzygyProbeLimit=0",
               "option.UCI_LimitStrength=false",
               "-openings","file="+str(selected),"format=epd","order=sequential",
               "-srand",str(seed),"-rounds",str(ROUNDS),"-games","2","-repeat",
               "-concurrency","4","-recover","-scoreinterval","10","-ratinginterval","10",
               "-pgnout","file="+str(pgn)]
        manifest = dict(schema="magnitude-screen-v1",time_control=tc,rounds=ROUNDS,
                        games=ROUNDS*2,seed=seed,threads=1,hash_mib=32,concurrency=4,
                        state_policy="standard UCI both engines",hashes=inputs,
                        prior_pgns=records,excluded_unique_roots=len(used),eligible_roots=pool,
                        selected_sha256=digest(selected),command=cmd,platform=platform.platform(),
                        python=sys.version,chess_version=chess.__version__,
                        note="Unused recorded exact roots only; opening-family independence not established.")
        write_json(run/"manifest.json",manifest)
        print(f"Running {ROUNDS*2} games at {tc}; {len(used)} previous roots excluded.",flush=True)
        # Fastchess writes PGN and console live. Keep bounded wall cap; taskkill tree on Windows.
        expired = threading.Event()
        def stop():
            expired.set()
            if process and process.poll() is None:
                if sys.platform=="win32":
                    subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                else:
                    process.kill()
        with (run/"fastchess.log").open("x",encoding="utf8") as log:
            process = subprocess.Popen(cmd,cwd=ARENA,stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT,text=True,encoding="utf8",errors="replace")
            timer = threading.Timer(3600 if args.long else 1200,stop)
            timer.start()
            try:
                for line in process.stdout:
                    print(line,end="",flush=True)
                    log.write(line);log.flush()
                rc = process.wait()
            except BaseException:
                stop();process.wait();raise
            finally:
                timer.cancel()
        if expired.is_set() or rc:
            raise RuntimeError(f"Fastchess did not complete normally: return={rc}, cap={expired.is_set()}")
        report = summarize(pgn,CANDIDATE,OPPONENT,ROUNDS*2)
        legal_replay(pgn,ROUNDS*2)
        report["legal_replay"] = True
        observed = [key(chess.Board(r["fen"])) for r in report["rounds"]]
        planned = [key(chess.Board.from_epd(line)[0]) for line in openings]
        if Counter(observed)!=Counter(planned) or len(set(observed))!=ROUNDS or set(observed)&used:
            raise ValueError("Observed opening roots do not match unused selected book")
        report.update(time_control_requested=tc,paired_bootstrap=paired_interval(report,seed),
                      status="complete",note="Exploratory fixed sample; no SPRT or proven Elo claim.")
        write_json(run/"report.json",report)
        print(json.dumps({k:v for k,v in report.items() if k!="rounds"},indent=2),flush=True)
    except BaseException as exc:
        if run.is_dir():
            write_json(run/"error.json",dict(type=type(exc).__name__,message=str(exc)))
        raise
    finally:
        try:
            if run.is_dir():
                with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                    for path in sorted(run.iterdir()):
                        if path.is_file():
                            z.write(path,path.name)
                print(f"Upload: {bundle}",flush=True)
        finally:
            lock.rmdir()

if __name__=="__main__":
    main()
