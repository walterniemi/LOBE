"""Map static SF19 evaluations to fresh shallow searches and a frozen D30 referee."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import statistics
import sys

import chess
import chess.syzygy

from networks import PROFILES, file_hash, require_net, static_eval

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "forensics"))
from deep_referee import PIN, WINDOWS_BASELINE_SHA, limited_search, open_engine, replay

DEPTHS = (4, 8, 12, 16, 20)


def positions(raw, ids, limit, moves):
    rows = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["id"] in rows:
            raise ValueError(f"Duplicate position ID: {row['id']}")
        rows[row["id"]] = row
    selection = ids or list(rows)[:limit]
    if not selection or len(set(selection)) != len(selection):
        raise ValueError("Select one or more distinct position IDs")
    if moves and (len(selection) != 1 or len(moves) != len(set(moves))):
        raise ValueError("Candidate moves require one root and distinct UCI moves")
    cases = []
    for pid in selection:
        row = rows[pid]
        board = replay(row)
        if not board.root().is_valid() or not board.is_valid() or not all(board.move_stack):
            raise ValueError(f"Invalid starting board, history or final board: {pid}")
        tags = row.get("tags", [row.get("group", "unclassified")])
        if not isinstance(tags, list) or not all(isinstance(tag, str) and tag for tag in tags):
            raise ValueError(f"Expected string tags: {pid}")
        for uci in [None, *moves]:
            child = board.copy()
            if uci:
                move = chess.Move.from_uci(uci)
                if move not in child.legal_moves:
                    raise ValueError(f"Illegal candidate {uci} at {pid}")
                child.push(move)
            cases.append((row, list(dict.fromkeys(tags)), uci, child))
    return cases


def search(engine, board, depth, cap):
    result = limited_search(engine, board, None, depth, cap)
    # Keep the actual checkpoint reports, each including its own bounds, PV and counters.
    return {k: result[k] for k in ("move", "nodes", "elapsed_seconds", "achieved_depth",
                                    "node_cap_reached", "target_status", "checkpoints")}


def exact_cp(search_result, depth):
    checkpoint = search_result["checkpoints"][str(depth)]
    if checkpoint["status"] == "cp":
        return checkpoint["report"]["cp"]
    return None


def discrepancies(static, shallow, ref):
    target = exact_cp(ref, 30)
    scores = {key: static.get(key) for key in ("raw_cp", "adjusted_cp")}
    scores.update({f"d{d}": exact_cp(shallow[str(d)], d) for d in DEPTHS})
    return {key: None if target is None or value is None else target - value
            for key, value in scores.items()}


def describe(values):
    if not values:
        return {"n": 0}
    absolute = sorted(map(abs, values))
    return dict(n=len(values), mean_signed_cp=statistics.mean(values), mae_cp=statistics.mean(absolute),
                median_abs_cp=statistics.median(absolute), max_abs_cp=absolute[-1])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("engine", "nnue", "referee", "ref-net", "positions", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--profile", choices=PROFILES, default="native")
    p.add_argument("--referee-sha256", default=WINDOWS_BASELINE_SHA)
    choose = p.add_mutually_exclusive_group()
    choose.add_argument("--id", action="append", help="Select a corpus ID; repeat for more roots")
    choose.add_argument("--limit", type=int, default=1, help="Take the first N corpus roots")
    p.add_argument("--after", action="append", default=[], metavar="UCI",
                   help="Also evaluate this legal child of the single selected root")
    p.add_argument("--max-nodes", type=int, default=50_000_000, help="Per search")
    p.add_argument("--syzygy", type=Path, help="Optional local WDL files for a separate outcome label")
    a = p.parse_args()
    if min(a.max_nodes, a.limit) < 1:
        p.error("Node cap and corpus limit must be positive")
    profile = PROFILES[a.profile]
    require_net(a.nnue, profile)
    require_net(a.ref_net, PROFILES["native"])
    referee_sha = file_hash(a.referee)
    if referee_sha != a.referee_sha256.lower():
        p.error("Frozen referee SHA-256 mismatch")
    raw = a.positions.read_bytes()
    cases = positions(raw, a.id, a.limit, a.after)
    counts, bucket_sizes, measurements = Counter(), Counter(), defaultdict(lambda: defaultdict(list))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        out = stack.enter_context(a.out.open("x", encoding="utf-8"))
        def emit(row):
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()
        student = open_engine(stack, a.engine.resolve())
        referee = open_engine(stack, a.referee.resolve())
        if referee.id.get("name") != "Stockfish 19":
            raise ValueError("Expected a frozen Stockfish 19 referee")
        for proc, net, threads, size in [(student, a.nnue, 1, 32), (referee, a.ref_net, 4, 512)]:
            proc.configure({"EvalFile": str(net.resolve()), "Threads": threads, "Hash": size,
                            "SyzygyProbeLimit": 0, "UCI_LimitStrength": False})
            proc.ping()
        tables = stack.enter_context(chess.syzygy.open_tablebase(a.syzygy)) if a.syzygy else None
        emit(dict(type="manifest", schema="n001-v1", pov="side_to_move_at_evaluated_board",
                  corpus_sha256=hashlib.sha256(raw).hexdigest(), selected=[[r["id"], m] for r, _, m, _ in cases],
                  student=dict(profile=a.profile, id=student.id, binary_sha256=file_hash(a.engine),
                               net_sha256=profile["sha256"], threads=1, hash_mib=32, depths=DEPTHS),
                  referee=dict(source_pin=PIN, id=referee.id, binary_sha256=referee_sha,
                               net_sha256=PROFILES["native"]["sha256"], threads=4, hash_mib=512,
                               depth=30, checkpoints=[26, 28, 30]), max_nodes_per_search=a.max_nodes))
        for row, tags, move, board in cases:
            record = dict(type="position", source=row, after=move, fen=board.fen(), tags=tags,
                          turn="white" if board.turn else "black")
            outcome = board.outcome()
            if outcome:
                emit(dict(record, terminal=outcome.result(), termination=outcome.termination.name))
                counts["terminal"] += 1
                continue
            static = static_eval(a.engine, a.nnue, board)
            shallow = {str(d): search(student, board, d, a.max_nodes) for d in DEPTHS}
            ref = search(referee, board, 30, a.max_nodes)
            errors = discrepancies(static, shallow, ref)
            turn_sign = -1 if move else 1
            v30 = exact_cp(ref, 30)
            original_pov = {k: turn_sign * v if v is not None else None for k, v in
                            (("raw_cp", static.get("raw_cp")), ("adjusted_cp", static.get("adjusted_cp")),
                             ("referee_cp", v30))}
            wdl = None
            if tables and not board.castling_rights and len(board.piece_map()) <= 7:
                wdl = tables.get_wdl(board)
            emit(dict(record, static=static, shallow=shallow, referee=ref, discrepancy_cp=errors,
                      original_mover_pov=original_pov, syzygy_wdl_after_zeroing=wdl))
            counts["reference_" + ref["target_status"]] += 1
            counts["static_" + static["status"]] += 1
            for group in ["all", *("tag:" + tag for tag in tags)]:
                bucket_sizes[group] += 1
                for key, value in errors.items():
                    if value is not None:
                        measurements[group][key].append(value)
        metrics = ["raw_cp", "adjusted_cp", *(f"d{d}" for d in DEPTHS)]
        emit(dict(type="summary", total=len(cases), counts=counts,
                  groups={g: dict(positions=n, discrepancies={key: describe(measurements[g][key])
                                                            for key in metrics})
                          for g, n in bucket_sizes.items()}))


if __name__ == "__main__":
    main()
