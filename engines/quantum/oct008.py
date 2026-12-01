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
V2 default --grading primary: force only different QUANTUM/additive choices.
--grading paired: also grade disagreements with actual played/Stockfish choices.
--grading reference: paired plus unrestricted D30 and absolute forced grades.
--audit-played N: preselect N roots for absolute played-move grades in any mode.
--timed: additional cold 200 ms replay with a 1M-node safeguard (not a match).
--node-budget: freeze aggregate admission budget; unknown interrupted searches
reserve their nominal cap, and completed searches charge actual nodes.
No downloads, builds, training or automatic next experiment. Preview is
read-only; --run records bounded, resumable search actions in the Arena.
V1 state is not resumable in V2. Use a separate output directory.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import io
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

SCHEMA = "oct008-v2"
SEED = "OCT-008-frozen-01"
SHORT_NODES = 100_000
DEEP_NODES = 50_000_000
TIMED_SECONDS = .2
TIMED_NODE_CAP = 1_000_000
MARGIN_CP = 25
MAX_DRIFT_CP = 15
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


def read_pgn(raw, qname, sfname):
    if not qname or not sfname or qname == sfname:
        raise ValueError("distinct exact PGN player names required")
    pools = defaultdict(list)
    pairs = defaultdict(list)
    games = []
    seen_games = set()
    with io.StringIO(raw.decode("utf-8-sig", errors="strict")) as f:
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
    # Prioritize overlap for mechanism screening; remaining order frozen.
    selected.sort(key=lambda r: (r["stratum"] != "overlap", rank("run_order", r["id"])))
    return games, {s: len(pools[s]) for s in STRATA}, selected


def make_plan(args, a, raw):
    games, pools, rows = read_pgn(raw, args.quantum_name, args.stockfish_name)
    # Absolute played-move audit is independent of replay decisions.
    audit = sorted(rows, key=lambda r: rank("absolute_audit", r["id"]))[:args.audit_played]
    if args.audit_played > len(rows):
        raise ValueError("audit count exceeds selected roots")
    audit_ids = [r["id"] for r in audit]
    # Upper bound counts distinct moves, not duplicate pair comparisons.
    forced_max = {"primary": 2, "paired": 4, "reference": 5}[args.grading]
    forced_max += 3 if args.timed and args.grading != "primary" else (2 if args.timed else 0)
    # A played-move audit may add a new move only in primary mode.
    absolute_extra = len(audit_ids) if args.grading == "primary" else 0
    max_deep_calls = len(rows)*(forced_max + int(args.grading == "reference")) + absolute_extra
    short_max = len(rows)*3*(SHORT_NODES + (TIMED_NODE_CAP if args.timed else 0))
    nominal_max = short_max + max_deep_calls*DEEP_NODES
    # Default reserves a small aggregate allowance for ordinary UCI overshoot.
    budget = args.node_budget if args.node_budget is not None else (nominal_max*101+99)//100
    source_paths = [Path(__file__).resolve(), R/"forensics/deep_referee.py",
                    R/"forensics/referee_convergence.py", R/"forensics/grade_search_metrics.py",
                    R/"benchmarks/benchmark_runner.py",
                    ROOT/"engines/quantum/engine.json",
                    R/"patches/E020-E-qimo.patch", R/"patches/E020-D-additive.patch"]
    return dict(schema=SCHEMA, seed=SEED, source_pin=PIN,
                pgn_sha256=sha(raw), assets=a,
                audit_ids=audit_ids, max_deep_calls=max_deep_calls,
                nominal_max_nodes=nominal_max,
                sources={str(p.relative_to(ROOT)): file_sha(p) for p in source_paths},
                environment=dict(python=sys.version, chess=chess.__version__,
                                 platform=platform.platform()),
                games=games, pool_counts=pools, roots=rows,
                parameters=dict(short_nodes=SHORT_NODES, deep_nodes=DEEP_NODES,
                                depths=list(DEPTHS), short_hash=32, deep_hash=512,
                                threads=1, margin_cp=MARGIN_CP, max_drift_cp=MAX_DRIFT_CP,
                                per_stratum=PER_STRATUM, grading=args.grading,
                                timed=args.timed, timed_seconds=TIMED_SECONDS,
                                timed_node_cap=TIMED_NODE_CAP, node_budget=budget),
                limitations=[
                    "Caller-certified actual PGN origin, fresh opening separation and build parity.",
                    "Same opening/game roots are correlated; this is a mechanism pilot, not Elo.",
                    "Only legal non-evasion QUANTUM turns sampled; strata are pre-move feature proxies.",
                    "Cold 100K or 200ms replays are not equivalent to actual timed warm decisions.",
                    "Timed mode has a 1M-node safeguard; report cap hits separately.",
                    "Node budget is an admission limit, not a hard engine-side cap; overshoot is charged.",
                    "Interrupted costs are unknown; their nominal cap is reserved for admission.",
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


def canonical_hash(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False).encode("utf-8"))


def arm_order(row, prefix):
    order = list(ARMS)
    k = int(rank(prefix, "order", row["id"])[:8], 16) % len(order)
    order = order[k:] + order[:k]
    if int(rank(prefix, "reverse", row["id"])[-1], 16) % 2:
        order.reverse()
    return order


def choices(done, prefix):
    return {arm: done[prefix+":"+arm]["move"] for arm in ARMS}


def next_task(row, state, plan):
    """Return (phase, key, engine arm, forced move, nominal nodes).

    All cheap choices are collected across the frozen cohort before any
    D30 calls. All primary comparisons precede secondary/absolute grading.
    Within phases, the manifest order prioritizes overlap roots.
    """
    done = state["results"]
    p = plan["parameters"]
    for phase, prefix, cap in ((0, "short", SHORT_NODES),
                               (1, "timed", TIMED_NODE_CAP)):
        if prefix == "timed" and not p["timed"]:
            continue
        for arm in arm_order(row, prefix):
            key = prefix+":"+arm
            if key not in done:
                return phase, key, arm, None, cap

    def forced(phase, moves):
        for move in sorted(set(moves), key=lambda m: rank("forced", row["id"], m)):
            key = "forced:"+move
            if key not in done:
                return phase, key, "stockfish", move, DEEP_NODES
        return None

    short = choices(done, "short")
    timed = choices(done, "timed") if p["timed"] else None
    primary = set()
    for c in [short]+([timed] if timed else []):
        if c["quantum"] != c["additive"]:
            primary.update((c["quantum"], c["additive"]))
    task = forced(2, primary)
    if task:
        return task

    if p["grading"] != "primary":
        secondary = set()
        for c in [short]+([timed] if timed else []):
            for a, b in ((row["played"], c["stockfish"]),
                         (c["quantum"], c["stockfish"]),
                         (c["additive"], c["stockfish"])):
                if a != b:
                    secondary.update((a,b))
        task = forced(3, secondary)
        if task:
            return task

    if row["id"] in plan["audit_ids"]:
        task = forced(4, [row["played"]])
        if task:
            return task

    if p["grading"] == "reference":
        if "free" not in done:
            return 5, "free", "stockfish", None, DEEP_NODES
        absolute = {row["played"], done["free"]["move"], *short.values()}
        if timed:
            absolute.update(timed.values())
        return forced(6, absolute)
    return None


def fresh_state(row, plan_hash):
    return dict(schema=SCHEMA, plan_sha256=plan_hash, root=row, results={}, attempts=[])


def validate_report(report, board, task):
    phase, key, arm, move, cap = task
    if not isinstance(report, dict):
        raise ValueError("malformed search report")
    n = report.get("nodes")
    if type(n) is not int or n < 0:
        raise ValueError("missing actual node accounting")
    selected = report.get("move")
    if not isinstance(selected, str) or board.parse_uci(selected) not in board.legal_moves:
        raise ValueError("illegal recorded choice")
    if move is not None and selected != move:
        raise ValueError("forced search returned wrong move")
    lines = report.get("uci_lines")
    if not isinstance(lines, list):
        raise ValueError("missing search trajectory")
    for event in lines:
        pv = event.get("pv")
        if not isinstance(pv,list) or not pv or board.parse_uci(pv[0]) not in board.legal_moves:
            raise ValueError("invalid PV first move")
        if move is not None and pv[0] != move:
            raise ValueError("forced PV mismatch")
    if key == "free" or key.startswith("forced:"):
        ck = report.get("checkpoints")
        if not isinstance(ck, dict) or set(ck) != {str(d) for d in DEPTHS}:
            raise ValueError("missing deep checkpoints")
        if report.get("target_status") != ck["30"].get("status"):
            raise ValueError("deep checkpoint status mismatch")
    # Also rejects NaN or infinities in any serialized field.
    canonical_hash(report)


def validate_state(row, state, plan, plan_hash):
    """Reconstruct the local task history; do not trust arbitrary cached keys."""
    if (state.get("schema") != SCHEMA or state.get("root") != row
            or state.get("plan_sha256") != plan_hash
            or not isinstance(state.get("results"), dict)
            or not isinstance(state.get("attempts"), list)):
        raise ValueError("cached root/plan identity mismatch")
    board = replay(row)
    if (not board.is_valid() or row["played"] not in {m.uci() for m in board.legal_moves}
            or frame(board) != (row["stratum"],row["feature_moves"])):
        raise ValueError("frozen root/frame mismatch")
    checked = fresh_state(row, plan_hash)
    for index, attempt in enumerate(state["attempts"]):
        task = next_task(row, checked, plan)
        if task is None:
            raise ValueError("cached attempt after final task")
        phase,key,arm,move,cap = task
        if any(attempt.get(k) != v for k,v in
               dict(phase=phase,key=key,arm=arm,forced_move=move,nominal_nodes=cap).items()):
            raise ValueError("cached attempt task mismatch")
        status = attempt.get("status")
        if status == "complete":
            report = state["results"].get(key)
            validate_report(report,board,task)
            if (type(attempt.get("nodes")) is not int or attempt["nodes"] != report["nodes"]
                    or attempt.get("report_sha256") != canonical_hash(report)):
                raise ValueError("cached report accounting/digest mismatch")
            checked["results"][key] = report
        elif status == "pending":
            if index != len(state["attempts"])-1:
                raise ValueError("pending attempt is not last")
        elif status != "abandoned":
            raise ValueError("unknown attempt status")
    if checked["results"] != state["results"]:
        raise ValueError("cached result without matching completed attempt")
    return board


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


def absolute(done, move):
    if move is None:
        return None
    report = done.get("forced:"+move)
    if report is None:
        return dict(move=move, status="not_graded", d30=None)
    ck = report["checkpoints"]["30"]
    return dict(move=move, status=ck["status"], d30=cp(report,move,30),
                mate=(ck.get("report") or {}).get("mate"),
                checkpoints={str(d):cp(report,move,d) for d in DEPTHS})


def compare(state, a, b, requested=True):
    if a is None or b is None:
        return dict(status="awaiting_choices", same_move=None, gaps=[None]*3, d30=None,
                    all_checkpoints=False, stable_25cp=False, converged=False, gap_range_cp=None)
    if a == b:
        # Zero by decision identity, NOT an absolute CP qualification.
        return dict(status="identical", same_move=True, gaps=[0]*3, d30=0,
                    all_checkpoints=False, stable_25cp=False, converged=False, gap_range_cp=None)
    r = state["results"]
    left,right = r.get("forced:"+a),r.get("forced:"+b)
    gaps = []
    for d in DEPTHS:
        x,y = cp(left,a,d),cp(right,b,d)
        gaps.append(None if x is None or y is None else x-y)
    complete = all(v is not None for v in gaps)
    direction = complete and (min(gaps)>0 or max(gaps)<0)
    status = ("qualified" if gaps[-1] is not None else
              "unresolved" if left is not None and right is not None else
              "pending" if requested else "not_requested")
    return dict(status=status, same_move=False, gaps=gaps, d30=gaps[-1],
                all_checkpoints=complete,
                stable_25cp=complete and (min(gaps)>=MARGIN_CP or max(gaps)<=-MARGIN_CP),
                converged=bool(direction and max(abs(gaps[1]-gaps[0]),
                                                abs(gaps[2]-gaps[1]))<=MAX_DRIFT_CP),
                gap_range_cp=max(gaps)-min(gaps) if complete else None,
                left_d30=absolute(r,a),right_d30=absolute(r,b))


def resource_flags(reports,prefix):
    if prefix == "short":
        return dict(matched=all(abs(r["nodes"]-SHORT_NODES)<=SHORT_NODES*.01
                                for r in reports), kind="nodes_within_1pct")
    return dict(matched=all(r["nodes"]<TIMED_NODE_CAP for r in reports),
                kind="timed_safeguard_not_reached",
                safeguard_hits=sum(r["nodes"]>=TIMED_NODE_CAP for r in reports))


def row_result(row, state, plan):
    r = state["results"]
    p = plan["parameters"]
    result = dict(id=row["id"],game=row["game"],opening=row["opening"],stratum=row["stratum"],
                  played=row["played"], played_grade=absolute(r,row["played"]),
                  complete=next_task(row,state,plan) is None, choices={}, costs={}, resources={})
    for prefix in ("short","timed"):
        if prefix=="timed" and not p["timed"]:
            continue
        c = {arm:r.get(prefix+":"+arm,{}).get("move") for arm in ARMS}
        result["choices"][prefix]=c
        suffix = "" if prefix=="short" else "_timed"
        for name,a,b in (("interaction",c["quantum"],c["additive"]),
                         ("actual_vs_sf",row["played"],c["stockfish"]),
                         ("quantum_vs_sf",c["quantum"],c["stockfish"]),
                         ("additive_vs_sf",c["additive"],c["stockfish"])):
            result[name+suffix]=compare(state,a,b,name=="interaction" or p["grading"]!="primary")
        result["costs"][prefix]={arm:{k:r[prefix+":"+arm].get(k)
                                      for k in ("nodes","elapsed_seconds","engine_seconds","depth","nps")}
                                 for arm in ARMS if prefix+":"+arm in r}
        for name,arms in (("interaction",("quantum","additive")),
                          ("quantum_vs_sf",("quantum","stockfish")),
                          ("additive_vs_sf",("additive","stockfish"))):
            reports=[r.get(prefix+":"+arm) for arm in arms]
            result["resources"][name+suffix]=resource_flags(reports,prefix) if all(reports) else None
    if p["grading"]=="reference":
        ref=r.get("free",{}).get("move")
        result["reference_choice"]=ref
        result["reference_status"]=r.get("free",{}).get("target_status")
        result["reference_vs_played"]=compare(state,ref,row["played"])
        # F004 absolute reference-relative loss additionally requires free CP.
        result["reference_loss_cp"]=(result["reference_vs_played"]["d30"]
                                     if cp(r.get("free"),ref,30) is not None else None)
    return result


def stats(rows, metric):
    comps=[r[metric] for r in rows]
    v=[c["d30"] for c in comps if c["d30"] is not None]
    changed=[c for c in comps if c["same_move"] is False]
    qualified=[c["d30"] for c in changed if c["d30"] is not None]
    decided=sum(c["same_move"] is not None for c in comps)
    by_game,by_opening=defaultdict(list),defaultdict(list)
    matched=[]
    for row in rows:
        value=row[metric]["d30"]
        if value is not None:
            by_game[row["game"]].append(value)
            by_opening[row["opening"]].append(value)
            flag=row["resources"].get(metric)
            if flag and flag["matched"]:
                matched.append(value)
    def balanced(groups):
        return statistics.mean(statistics.mean(g) for g in groups.values()) if groups else None
    return dict(roots=len(comps),status_counts=dict(Counter(c["status"] for c in comps)),
                choice_pairs_observed=decided, same_move=sum(c["same_move"] is True for c in comps),
                changed=len(changed), changed_qualified=len(qualified),
                change_frequency=len(changed)/decided if decided else None,
                changed_coverage=len(qualified)/len(changed) if changed else None,
                numeric_coverage=len(v)/len(comps) if comps else None,
                positive=sum(x>0 for x in v),negative=sum(x<0 for x in v),zero=sum(x==0 for x in v),
                stable_positive=sum(c["stable_25cp"] and c["d30"]>0 for c in comps),
                stable_negative=sum(c["stable_25cp"] and c["d30"]<0 for c in comps),
                converged=sum(c["converged"] for c in comps),
                harm_75cp=sum(x<=-75 for x in v),
                mean_signed_available_cp=statistics.mean(v) if v else None,
                mean_signed_full_cohort_cp=statistics.mean(v) if v and len(v)==len(comps) else None,
                mean_changed_qualified_cp=statistics.mean(qualified) if qualified else None,
                median_signed_cp=statistics.median(v) if v else None,
                variance_cp2=statistics.pvariance(v) if len(v)>1 else None,
                game_balanced_available_cp=balanced(by_game), games_with_numeric=len(by_game),
                opening_balanced_available_cp=balanced(by_opening), openings_with_numeric=len(by_opening),
                resource_matched_numeric=len(matched),
                resource_matched_mean_cp=statistics.mean(matched) if matched else None)


def accounting(states):
    counts=Counter()
    nodes=reserved=0
    for state in states:
        for a in state["attempts"]:
            kind="deep" if a["key"]=="free" or a["key"].startswith("forced:") else (
                "timed" if a["key"].startswith("timed:") else "short")
            status=a["status"]
            counts[kind+"_attempted"]+=1
            counts[kind+"_"+status]+=1
            if status=="complete":
                nodes+=a["nodes"]
                counts[kind+"_nodes"]+=a["nodes"]
                if a["nodes"]>a["nominal_nodes"]:
                    counts["overshoot_nodes"]+=a["nodes"]-a["nominal_nodes"]
                if kind=="deep":
                    target=state["results"][a["key"]]["target_status"]
                    counts["deep_target_"+target]+=1
            else:
                reserved+=a["nominal_nodes"]
    return dict(counts=counts, actual_recorded_nodes=nodes,
                unknown_cost_nominal_reserve=reserved, admission_charge=nodes+reserved)


def read_states(plan,folder):
    plan_hash=canonical_hash(plan)
    states=[]
    for row in plan["roots"]:
        path=folder/(row["id"]+".json")
        state=load(path) if path.exists() else fresh_state(row,plan_hash)
        validate_state(row,state,plan,plan_hash)
        states.append(state)
    return states


def schedule(plan, states):
    tasks=[]
    for i,(row,state) in enumerate(zip(plan["roots"],states)):
        task=next_task(row,state,plan)
        if task is not None:
            tasks.append((task[0],i,task))
    return min(tasks,default=None)


def summary(plan, states):
    rows=[row_result(row,state,plan) for row,state in zip(plan["roots"],states)]
    metrics=["interaction","actual_vs_sf","quantum_vs_sf","additive_vs_sf"]
    if plan["parameters"]["timed"]:
        metrics += [m+"_timed" for m in metrics]
    if plan["parameters"]["grading"]=="reference":
        metrics.append("reference_vs_played")
    cost=accounting(states)
    budget=plan["parameters"]["node_budget"]
    counts=dict(cost["counts"])
    # Explicit zeros help distinguish no expenditure from absent reporting.
    for kind in ("short","timed","deep"):
        for suffix in ("attempted","complete","abandoned","pending","nodes"):
            counts.setdefault(kind+"_"+suffix,0)
    cost["counts"]=counts
    return dict(planned=len(rows),completed=sum(r["complete"] for r in rows),
                hypothesis_exercised=any(r["stratum"]=="overlap" and
                                         r["choices"]["short"]["quantum"] is not None and
                                         r["choices"]["short"]["additive"] is not None for r in rows),
                root_overlap_available=plan["pool_counts"]["overlap"],
                **cost,node_budget=budget,remaining_admission_nodes=max(0,budget-cost["admission_charge"]),
                admission_budget_exceeded=cost["admission_charge"]>budget,
                metrics={m:stats(rows,m) for m in metrics},
                strata={s:{m:stats([r for r in rows if r["stratum"]==s],m) for m in metrics}
                        for s in STRATA},rows=rows,
                note="Descriptive. Available-case means exclude ungraded/unresolved outcomes; not Elo.")


def run(args,plan,raw):
    folder=args.out
    results=R/"results"
    results.mkdir(parents=True,exist_ok=True)
    shared=ARENA/"runs"
    shared.mkdir(parents=True,exist_ok=True)
    if list(results.glob("*.lock")):
        raise ValueError("another local research lock is present")
    # Common Arena lock across OCTET worktrees. Older direct runners only
    # inspect it, so operator coordination is still necessary.
    lock=shared/".active.lock"
    with lock.open("x",encoding="utf-8") as f:
        f.write("oct008-v2 "+str(folder)+"\n")
    status={"status":"error","accepted_plan":False}
    states=None
    try:
        folder.mkdir(parents=True,exist_ok=True)
        manifest=folder/"plan.json"
        pgn=folder/"games.pgn"
        if manifest.exists():
            if load(manifest)!=plan or not pgn.is_file() or file_sha(pgn)!=plan["pgn_sha256"]:
                raise ValueError("frozen plan/PGN changed; use a new output folder")
        else:
            if any(folder.iterdir()):
                raise ValueError("nonempty output without frozen plan")
            with pgn.open("xb") as f:
                f.write(raw)
            dump(manifest,plan)
        status["accepted_plan"]=True
        states=read_states(plan,folder)
        # Unknown prior cost is never silently dropped; explicit retries keep
        # the nominal reserve in accounting and may exhaust the frozen budget.
        if any(a["status"]=="pending" for st in states for a in st["attempts"]):
            if not args.retry_interrupted:
                raise ValueError("interrupted search: explicit --retry-interrupted required")
            for row,state in zip(plan["roots"],states):
                pending=[a for a in state["attempts"] if a["status"]=="pending"]
                for attempt in pending:
                    attempt["status"]="abandoned"
                if pending:
                    dump(folder/(row["id"]+".json"),state)
        started=time.monotonic()
        completed_this_call=0
        stop="batch_limit"
        with ExitStack() as stack:
            engines={}
            for i in range(args.max_searches):
                item=schedule(plan,states)
                if item is None:
                    stop="complete"
                    break
                if i and time.monotonic()-started>=240:
                    stop="soft_deadline"
                    break
                _,idx,task=item
                phase,key,arm,move,cap=task
                row,state=plan["roots"][idx],states[idx]
                charge=accounting(states)["admission_charge"]
                if charge+cap>plan["parameters"]["node_budget"]:
                    stop="budget_blocked"
                    break
                path=folder/(row["id"]+".json")
                board=replay(row)
                deep=phase>=2
                ek=(arm,deep)
                if ek not in engines:
                    # Recheck before process startup; keep external assets immutable.
                    for name in (arm,"net","small_net"):
                        if file_sha(Path(plan["assets"][name]["path"]))!=plan["assets"][name]["sha256"]:
                            raise ValueError("asset changed during run: "+name)
                    engines[ek]=engine(stack,plan["assets"],arm,deep)
                attempt=dict(phase=phase,key=key,arm=arm,forced_move=move,
                             status="pending",nominal_nodes=cap)
                state["attempts"].append(attempt)
                dump(path,state)
                print(row["id"][:12],row["stratum"],key,flush=True)
                e=engines[ek]
                if deep:
                    report=limited_search(e,board,move,30,DEEP_NODES)
                else:
                    limit=(chess.engine.Limit(time=TIMED_SECONDS,nodes=TIMED_NODE_CAP)
                           if phase==1 else chess.engine.Limit(nodes=SHORT_NODES))
                    report=analyse(e,board,limit,iterations=True)
                validate_report(report,board,task)
                state["results"][key]=report
                attempt.update(status="complete",nodes=report["nodes"],
                               report_sha256=canonical_hash(report))
                dump(path,state)
                completed_this_call+=1
            if schedule(plan,states) is None:
                stop="complete"
        status.update(status=stop,searches_completed_this_call=completed_this_call)
    except BaseException as exc:
        status.update(status="error",error_type=type(exc).__name__,error=str(exc))
        raise
    finally:
        try:
            if status["accepted_plan"]:
                # Rebuild summary from durable records, not possibly unflushed memory.
                try:
                    durable=read_states(plan,folder)
                    result=summary(plan,durable)
                    dump(folder/"summary.json",result)
                    print(json.dumps({k:v for k,v in result.items()
                                      if k not in ("rows","strata")},indent=2),flush=True)
                    status["summary_current"]=True
                except Exception as exc:
                    status.update(summary_current=False,summary_error=str(exc))
                stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                bundle=folder.parent/("oct008-v2-"+stamp+".zip")
                with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                    z.writestr("run-status.json",json.dumps(status,allow_nan=False))
                    paths=[folder/"plan.json",folder/"games.pgn",
                           *(folder/(row["id"]+".json") for row in plan["roots"])]
                    if status.get("summary_current"):
                        paths.append(folder/"summary.json")
                    for path in paths:
                        if path.is_file():
                            z.write(path,path.name)
                print("Upload:",bundle,flush=True)
        finally:
            lock.unlink()


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pgn",required=True,type=Path)
    p.add_argument("--assets",required=True,type=Path)
    p.add_argument("--quantum-name",default="QUANTUM")
    p.add_argument("--stockfish-name",default="Stockfish19")
    p.add_argument("--out",type=Path,default=ARENA/"oct008-study-v2")
    p.add_argument("--grading",choices=("primary","paired","reference"),default="primary")
    p.add_argument("--audit-played",type=int,default=0)
    p.add_argument("--timed",action="store_true",help="additional 200ms cold replay with node safeguard")
    p.add_argument("--node-budget",type=int,help="frozen cumulative nominal admission budget")
    p.add_argument("--max-searches",type=int,choices=range(1,5),default=4)
    p.add_argument("--retry-interrupted",action="store_true")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    a.out=a.out.resolve()
    if a.out==ROOT or ROOT in a.out.parents:
        p.error("output must be outside the source checkout")
    if a.audit_played<0 or (a.node_budget is not None and a.node_budget<=0):
        p.error("nonnegative audit count and positive node budget required")
    if a.retry_interrupted and not a.run:
        p.error("--retry-interrupted requires --run")
    raw=a.pgn.read_bytes()
    plan=make_plan(a,assets(a.assets.resolve()),raw)
    print(json.dumps(dict(schema=SCHEMA,games=len(plan["games"]),pools=plan["pool_counts"],
                          selected=Counter(r["stratum"] for r in plan["roots"]),
                          roots=len(plan["roots"]),grading=a.grading,timed=a.timed,
                          maximum_deep_calls=plan["max_deep_calls"],
                          nominal_max_nodes=plan["nominal_max_nodes"],
                          node_budget=plan["parameters"]["node_budget"],
                          max_searches_this_invocation=a.max_searches,output=str(a.out)),indent=2),flush=True)
    if not a.run:
        print("Preview only. No files written or searches launched.")
        return
    run(a,plan,raw)


if __name__=="__main__":
    main()
