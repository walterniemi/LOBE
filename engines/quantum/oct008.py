"""OCT-008: QUANTUM interaction experiment on ACTUAL short-match positions.

Stockfish is the only opponent/referee. Supply completed QUANTUM vs Stockfish
PGN games from 10+0.1 (at least one reversed-color opening pair). No tournament
is launched here. Compare +256 and zero interaction with equal individual
weights 256/256; all short replays are independent cold 100K-node diagnostics,
not the actual timed game. Preserve the actual QUANTUM move separately.

Python 3.10+, existing python-chess and locally built/validated binaries.
Run from the isolated OCTET checkout, with no other engine jobs:
  py -3 engines/quantum/oct008.py --pgn games.pgn --assets assets.json
  py -3 engines/quantum/oct008.py --pgn games.pgn --assets assets.json --run

assets.json (paths relative to this JSON's location):
  {
    "stockfish": {"path": "...", "sha256": "..."},
    "quantum": {"path": "...", "sha256": "..."},
    "additive": {"path": "...", "sha256": "..."},
    "net": {"path": "...", "sha256": "..."},
    "small_net": {"path": "...", "sha256": "..."}
  }
Stockfish binary and large net must match the frozen Windows F004 identities.
QUANTUM = QIMO (+256 interaction); additive = QIMO-D (0 interaction).
Candidate build identities, actual PGN producer and matched compiler/options
must be certified by the operator; a binary digest alone cannot prove this.
No downloads, builds, training or automatic next experiment. Preview is
read-only; --run records bounded, resumable search actions in the Arena.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import statistics
import sys
import time
import zipfile

import chess
import chess.engine
import chess.pgn

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "research/engine"
ARENA = ROOT.parent / "LOBE-Arena"
sys.path.insert(0, str(R / "forensics"))
from deep_referee import limited_search, WINDOWS_BASELINE_SHA, NET_SHA, PIN
from benchmark_runner import analyse, replay

SCHEMA = "oct008-v1"
SEED = "OCT-008-frozen-01"
SHORT_NODES = 100_000
DEEP_NODES = 50_000_000
DEPTHS = (26, 28, 30)
ARMS = ("stockfish", "quantum", "additive")
STRATA = ("overlap", "separate", "promotion_only", "attack_only", "neither")
# 2 roots per stratum maximum, no replacement for absent strata.
PER_STRATUM = 2
MAX_GAMES = 40
MAX_PLIES = 600


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rank(*parts):
    return sha(("\0".join((SEED, *map(str, parts)))).encode())


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, value):
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
    tmp.replace(path)


def assets(path):
    source = load(path)
    keys = {*ARMS, "net", "small_net"}
    if set(source) != keys:
        raise ValueError("assets must name stockfish, quantum, additive, net, small_net")
    out = {}
    for key in sorted(keys):
        row = source[key]
        if set(row) != {"path", "sha256"} or not re.fullmatch("[0-9a-f]{64}", row["sha256"]):
            raise ValueError("invalid asset identity: " + key)
        p = (path.parent / row["path"]).resolve(strict=True)
        if not p.is_file() or file_sha(p) != row["sha256"]:
            raise ValueError("asset SHA-256 mismatch: " + key)
        out[key] = {"path": str(p), "sha256": row["sha256"]}
    if out["stockfish"]["sha256"] != WINDOWS_BASELINE_SHA or out["net"]["sha256"] != NET_SHA:
        raise ValueError("frozen Windows F004 Stockfish and large NNUE required")
    if len({out[k]["sha256"] for k in ARMS}) != len(ARMS):
        raise ValueError("duplicate binaries cannot be different experimental arms")
    return out


def features(board, move):
    """Exact board-level proxy for the two E020 quiet normal pawn predicates.

    Does not claim the move actually entered a native quiet move-picker stage.
    In-check roots are excluded from the mechanism cohort.
    """
    if (board.piece_type_at(move.from_square) != chess.PAWN
            or move.promotion is not None or board.is_capture(move)):
        return None
    enemy = not board.turn
    pawns = board.pieces_mask(chess.PAWN, enemy)
    major = board.pieces_mask(chess.ROOK, enemy) | board.pieces_mask(chess.QUEEN, enemy)
    attacks_from = chess.BB_PAWN_ATTACKS[board.turn][move.from_square]
    attacks_to = chess.BB_PAWN_ATTACKS[board.turn][move.to_square]
    seventh = chess.square_rank(move.to_square) == (6 if board.turn else 1)
    return (int(seventh and not (attacks_from & pawns)), int(bool(attacks_to & major)))


def frame(board):
    by_move = {}
    for move in board.legal_moves:
        f = features(board, move)
        if f is not None:
            by_move[move.uci()] = "".join(map(str, f))
    flags = set(by_move.values())
    if "11" in flags:
        stratum = "overlap"
    elif "10" in flags and "01" in flags:
        stratum = "separate"
    elif "10" in flags:
        stratum = "promotion_only"
    elif "01" in flags:
        stratum = "attack_only"
    else:
        stratum = "neither"
    return stratum, by_move


def tc_ok(text):
    if not text or not re.fullmatch(r"\d+(?:\.\d+)?\+\d+(?:\.\d+)?", text):
        return False
    base, inc = map(float, text.split("+"))
    return base == 10 and inc == .1


def read_pgn(path, qname, sfname):
    if not qname or not sfname or qname == sfname:
        raise ValueError("distinct exact PGN player names required")
    pools = defaultdict(list)
    pairs = defaultdict(list)
    games = []
    seen_games = set()
    with path.open(encoding="utf-8-sig", errors="strict") as f:
        while (game := chess.pgn.read_game(f)) is not None:
            if len(games) >= MAX_GAMES:
                raise ValueError("maximum 40 games per frozen cohort")
            if game.errors:
                raise ValueError("PGN parse error")
            h = game.headers
            if {h.get("White"), h.get("Black")} != {qname, sfname}:
                raise ValueError("only the named QUANTUM versus Stockfish games are allowed")
            if h.get("Result") not in ("1-0", "0-1", "1/2-1/2"):
                raise ValueError("completed scored PGN games only")
            if not tc_ok(h.get("TimeControl")):
                raise ValueError("PGN TimeControl must explicitly be 10+0.1")
            b = game.board()
            if b.chess960 or not b.is_valid() or b.is_game_over(claim_draw=True):
                raise ValueError("standard nonterminal valid starting board required")
            start = b.fen()
            qwhite = h["White"] == qname
            moves = list(game.mainline_moves())
            if not moves or len(moves) > MAX_PLIES:
                raise ValueError("empty or overlong game")
            ucis = [m.uci() for m in moves]
            gid = rank("game", start, qwhite, *ucis)
            if gid in seen_games:
                raise ValueError("duplicate game")
            seen_games.add(gid)
            # Full start FEN, not just its piece placement, defines a pair.
            pairs[start].append(qwhite)
            games.append(dict(game=gid, opening=start, quantum_white=qwhite,
                              result=h["Result"], headers=dict(h), plies=len(moves)))
            history = []
            for ply, move in enumerate(moves):
                if not b.is_valid() or b.is_game_over() or move not in b.legal_moves:
                    raise ValueError("illegal recorded game continuation")
                # Sample only QUANTUM turns, excluding evasion roots. Membership
                # depends on pre-move features, never on D30 grades or outcomes.
                if b.turn == qwhite and not b.is_check():
                    stratum, flags = frame(b)
                    pools[stratum].append(dict(
                        id=rank("root", gid, ply), game=gid, opening=start,
                        quantum_white=qwhite, ply=ply, root_fen=start,
                        history=list(history), fen=b.fen(), played=move.uci(),
                        stratum=stratum, feature_moves=flags,
                    ))
                b.push(move)
                history.append(move.uci())
            actual = b.outcome(claim_draw=False)
            if actual is not None and actual.result() != h["Result"]:
                raise ValueError("PGN result contradicts terminal board")
    if not games or any(sorted(v) != [False, True] for v in pairs.values()):
        raise ValueError("each opening must have exactly one game per QUANTUM color")
    # At most two roots per stratum; favor different games, then hash-ranked
    # roots. Dedup normalized board across all strata before grading.
    selected, used_boards = [], set()
    for stratum in STRATA:
        pool = sorted(pools[stratum], key=lambda r: rank("select", r["id"]))
        chosen, games_used = [], set()
        for unique_games in (True, False):
            for row in pool:
                key = " ".join(row["fen"].split()[:4])
                if key in used_boards or (unique_games and row["game"] in games_used):
                    continue
                chosen.append(row)
                games_used.add(row["game"])
                used_boards.add(key)
                if len(chosen) == PER_STRATUM:
                    break
            if len(chosen) == PER_STRATUM:
                break
        selected.extend(chosen)
    if not selected:
        raise ValueError("no eligible QUANTUM game roots")
    # Rotate strata by hash rather than completing all overlap roots first.
    selected.sort(key=lambda r: rank("run_order", r["id"]))
    return games, {s: len(pools[s]) for s in STRATA}, selected


def make_plan(args, a):
    games, pools, rows = read_pgn(args.pgn, args.quantum_name, args.stockfish_name)
    source_paths = [Path(__file__).resolve(), R/"forensics/deep_referee.py",
                    R/"forensics/referee_convergence.py", R/"forensics/grade_search_metrics.py",
                    R/"benchmarks/benchmark_runner.py",
                    ROOT/"engines/quantum/engine.json",
                    R/"patches/E020-E-qimo.patch", R/"patches/E020-D-additive.patch"]
    return dict(schema=SCHEMA, seed=SEED, source_pin=PIN,
                pgn_sha256=file_sha(args.pgn), assets=a,
                sources={str(p.relative_to(ROOT)): file_sha(p) for p in source_paths},
                environment=dict(python=sys.version, chess=chess.__version__,
                                 platform=platform.platform()),
                games=games, pool_counts=pools, roots=rows,
                parameters=dict(short_nodes=SHORT_NODES, deep_nodes=DEEP_NODES,
                                depths=list(DEPTHS), short_hash=32, deep_hash=512,
                                threads=1, margin_cp=25, per_stratum=PER_STRATUM),
                limitations=[
                    "Caller-certified actual PGN origin, fresh opening separation and build parity.",
                    "Same opening/game roots are correlated; this is a mechanism pilot, not Elo.",
                    "Only legal non-evasion QUANTUM turns sampled; strata are pre-move feature proxies.",
                    "Cold 100K replays are not equivalent to actual timed warm decisions.",
                    "Missing/bounded/mate scores stay unresolved for numeric comparison.",
                    "D30 is a finite Stockfish estimate, not proven optimal play.",
                ])


def engine(stack, a, arm, deep=False):
    p = Path(a[arm]["path"])
    e = stack.enter_context(chess.engine.SimpleEngine.popen_uci(
        str(p), cwd=str(p.parent), timeout=120))
    if arm == "stockfish" and e.id.get("name") != "Stockfish 19":
        raise ValueError("unexpected stock referee identity")
    options = dict(Threads=1, Hash=512 if deep else 32,
                   EvalFile=a["net"]["path"], EvalFileSmall=a["small_net"]["path"],
                   SyzygyProbeLimit=0, UCI_LimitStrength=False)
    missing = set(options) - set(e.options)
    if missing:
        raise ValueError("required UCI options unavailable: " + repr(sorted(missing)))
    # MultiPV, Ponder and Chess960 are python-chess-managed options. analyse()
    # uses its ordinary single-PV, no-ponder, standard-board protocol.
    e.configure(options)
    e.ping()
    return e


def get_tasks(row, state):
    done = state["results"]
    # Short arm execution order counterbalanced by frozen root ID.
    order = list(ARMS)
    k = int(rank("order", row["id"])[:8], 16) % 3
    order = order[k:] + order[:k]
    if int(rank("reverse", row["id"])[-1], 16) % 2:
        order.reverse()
    for arm in order:
        key = "short:" + arm
        if key not in done:
            return key, arm, None
    if "free" not in done:
        return "free", "stockfish", None
    candidates = {row["played"], done["free"]["move"],
                  *(done["short:" + arm]["move"] for arm in ARMS)}
    for move in sorted(candidates, key=lambda m: rank("forced", row["id"], m)):
        key = "forced:" + move
        if key not in done:
            return key, "stockfish", move
    return None


def cp(report, move, depth):
    if not report or report.get("move") != move:
        return None
    ck = report.get("checkpoints", {}).get(str(depth), {})
    v = ck.get("report") or {}
    if (ck.get("status") != "cp" or type(v.get("cp")) is not int
            or v.get("depth") != depth or (v.get("pv") or [None])[0] != move
            or v.get("mate") is not None or v.get("lowerbound") or v.get("upperbound")):
        return None
    return v["cp"]


def compare(state, a, b):
    # Same legal decision is zero by identity, not a qualified absolute CP.
    if a == b:
        return dict(same_move=True, gaps=[0, 0, 0], d30=0,
                    all_checkpoints=False, stable_25cp=False)
    r = state["results"]
    gaps = []
    for d in DEPTHS:
        x, y = cp(r.get("forced:"+a), a, d), cp(r.get("forced:"+b), b, d)
        gaps.append(None if x is None or y is None else x-y)
    complete = all(v is not None for v in gaps)
    return dict(same_move=False, gaps=gaps, d30=gaps[-1],
                all_checkpoints=complete,
                stable_25cp=complete and (min(gaps)>=25 or max(gaps)<=-25))


def row_result(row, state):
    if get_tasks(row, state) is not None:
        return None
    r = state["results"]
    q, a, sf = (r["short:"+arm]["move"] for arm in ("quantum", "additive", "stockfish"))
    return dict(id=row["id"], game=row["game"], opening=row["opening"], stratum=row["stratum"],
                played=row["played"], choices=dict(quantum=q, additive=a, stockfish=sf,
                                                    deep=r["free"]["move"]),
                actual_vs_sf=compare(state, row["played"], sf),
                interaction=compare(state, q, a),
                quantum_vs_sf=compare(state, q, sf),
                additive_vs_sf=compare(state, a, sf),
                short_costs={arm: {k:r["short:"+arm].get(k)
                                   for k in ("nodes","elapsed_seconds","depth","nps")}
                             for arm in ARMS})


def stats(rows, metric):
    comps = [r[metric] for r in rows]
    v = [c["d30"] for c in comps if c["d30"] is not None]
    changed_qualified = [c["d30"] for c in comps
                         if not c["same_move"] and c["d30"] is not None]
    return dict(roots=len(comps), same_move=sum(c["same_move"] for c in comps),
                changed_qualified=len(changed_qualified),
                unresolved=sum(c["d30"] is None for c in comps),
                positive=sum(x>0 for x in v), negative=sum(x<0 for x in v),
                zero=sum(x==0 for x in v),
                stable_positive=sum(c["stable_25cp"] and c["d30"]>0 for c in comps),
                stable_negative=sum(c["stable_25cp"] and c["d30"]<0 for c in comps),
                harm_75cp=sum(x<=-75 for x in v),
                mean_signed_cp=statistics.mean(v) if v else None,
                median_signed_cp=statistics.median(v) if v else None,
                variance_cp2=statistics.pvariance(v) if len(v)>1 else None)


def summary(plan, folder):
    rows, nodes, abandoned, pending = [], 0, 0, 0
    for row in plan["roots"]:
        p = folder / (row["id"]+".json")
        if not p.exists():
            continue
        state = load(p)
        if state["root"] != row:
            raise ValueError("saved root mismatch")
        for attempt in state["attempts"]:
            if attempt["status"] == "complete":
                nodes += attempt["nodes"]
            elif attempt["status"] == "abandoned":
                abandoned += 1
            elif attempt["status"] == "pending":
                pending += 1
        rr = row_result(row, state)
        if rr is not None:
            rows.append(rr)
    metrics = ("actual_vs_sf", "interaction", "quantum_vs_sf", "additive_vs_sf")
    return dict(planned=len(plan["roots"]), completed=len(rows),
                actual_recorded_nodes=nodes, abandoned_unknown_cost=abandoned,
                pending_unknown_cost=pending,
                metrics={m:stats(rows,m) for m in metrics},
                strata={s:{m:stats([r for r in rows if r["stratum"]==s],m)
                           for m in metrics} for s in STRATA},
                rows=rows, note="Descriptive, not independent samples or Elo. Unknown interrupted costs not included.")


def run(args, plan):
    folder = args.out
    folder.mkdir(parents=True, exist_ok=True)
    # Existing global locks are best-effort; external jobs and other
    # worktrees still require operator coordination.
    results = R/"results"
    results.mkdir(parents=True, exist_ok=True)
    if list(results.glob("*.lock")) or (ARENA/"runs/.active.lock").exists():
        raise ValueError("another local research lock is present")
    lock = results/"oct008.lock"
    lock.mkdir()
    status = {}
    try:
        manifest = folder/"plan.json"
        if manifest.exists():
            if load(manifest) != plan:
                raise ValueError("frozen plan changed; use a new output folder")
        else:
            if any(folder.glob("*.json")):
                raise ValueError("existing records without frozen plan")
            dump(manifest, plan)
        pending = []
        for row in plan["roots"]:
            path = folder/(row["id"]+".json")
            state = load(path) if path.exists() else dict(root=row, results={}, attempts=[])
            if state["root"] != row:
                raise ValueError("cached root mismatch")
            if get_tasks(row,state) is not None:
                pending.append((row,path,state))
        if not pending:
            print("All frozen roots completed.")
        else:
            # One root per invocation, and at most four search actions by default.
            row,path,state = pending[0]
            prior = [a for a in state["attempts"] if a["status"]=="pending"]
            if prior:
                if not args.retry_interrupted:
                    raise ValueError("interrupted search has unknown cost; explicit --retry-interrupted required")
                for a in prior:
                    a["status"]="abandoned"
                dump(path,state)
            board = replay(row)
            if not board.is_valid() or row["played"] not in {m.uci() for m in board.legal_moves}:
                raise ValueError("root or played move mismatch")
            if frame(board) != (row["stratum"],row["feature_moves"]):
                raise ValueError("frozen feature frame mismatch")
            started = time.monotonic()
            with ExitStack() as stack:
                engines = {}
                for i in range(args.max_searches):
                    task = get_tasks(row,state)
                    if task is None or (i and time.monotonic()-started >= 240):
                        break
                    key,arm,move=task
                    deep=not key.startswith("short:")
                    ek=(arm,deep)
                    if ek not in engines:
                        engines[ek]=engine(stack,plan["assets"],arm,deep)
                    attempt=dict(key=key,status="pending",
                                 nominal_nodes=DEEP_NODES if deep else SHORT_NODES)
                    state["attempts"].append(attempt)
                    dump(path,state)  # interrupted work stays visible
                    print(row["id"][:12],row["stratum"],key,flush=True)
                    e=engines[ek]
                    report=(limited_search(e,board,move,30,DEEP_NODES) if deep
                            else analyse(e,board,chess.engine.Limit(nodes=SHORT_NODES),iterations=True))
                    n=report.get("nodes")
                    if type(n) is not int or n<0:
                        raise ValueError("missing actual node accounting")
                    state["results"][key]=report
                    attempt.update(status="complete",nodes=n)
                    dump(path,state)
        result=summary(plan,folder)
        dump(folder/"summary.json",result)
        print(json.dumps({k:v for k,v in result.items() if k not in ("rows","strata")},indent=2),flush=True)
        status["status"]="ok"
    except BaseException as exc:
        status.update(status="error",error_type=type(exc).__name__,error=str(exc))
        raise
    finally:
        try:
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            bundle=folder.parent/("oct008-"+stamp+".zip")
            with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("run-status.json",json.dumps(status,allow_nan=False))
                # Archive only this plan and its own root records; no unrelated files.
                for p in [folder/"plan.json",folder/"summary.json",
                          *(folder/(row["id"]+".json") for row in plan["roots"])]:
                    if p.is_file():
                        z.write(p,p.name)
            print("Upload:",bundle,flush=True)
        finally:
            lock.rmdir()


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pgn",required=True,type=Path)
    p.add_argument("--assets",required=True,type=Path)
    p.add_argument("--quantum-name",default="QUANTUM")
    p.add_argument("--stockfish-name",default="Stockfish19")
    p.add_argument("--out",type=Path,default=ARENA/"oct008-study-v1")
    p.add_argument("--max-searches",type=int,choices=range(1,5),default=4)
    p.add_argument("--retry-interrupted",action="store_true")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    a.out=a.out.resolve()
    if a.out==ROOT or ROOT in a.out.parents:
        p.error("output must be outside the source checkout")
    if a.retry_interrupted and not a.run:
        p.error("--retry-interrupted requires --run")
    plan=make_plan(a,assets(a.assets.resolve()))
    print(json.dumps(dict(schema=SCHEMA,games=len(plan["games"]),
                          pools=plan["pool_counts"],
                          selected=Counter(r["stratum"] for r in plan["roots"]),
                          roots=len(plan["roots"]),
                          maximum_nominal_nodes_per_root=300_300_000,
                          max_searches_this_invocation=a.max_searches,
                          output=str(a.out)),indent=2),flush=True)
    if not a.run:
        print("Preview only. No files written or searches launched.")
        return
    run(a,plan)


if __name__=="__main__":
    main()
