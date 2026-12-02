"""F004 depth-controlled referee for replayable positions and selected UCI moves."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys

import chess
import chess.engine

from referee_convergence import (MAJOR_CP, MAX_DRIFT_CP, MEANINGFUL_CP, checkpoint_depths,
                                 checkpoints, comparisons)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from benchmark_runner import analyse, open_engine, replay


MAX_DEPTH = 30
PIN = "edb0d9db6731067ec50ce619ff372b463bc4dd5d"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
WINDOWS_BASELINE_SHA = "5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"


def checksum(path):
    hasher = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def limited_search(engine, board, candidate, depth, node_cap):
    if not 1 <= depth <= MAX_DEPTH or node_cap <= 0:
        raise ValueError("Depth must be 1–30 and the node cap must be positive")
    roots = None if candidate is None else [board.parse_uci(candidate)]
    result = analyse(engine, board, chess.engine.Limit(depth=depth, nodes=node_cap),
                     roots, iterations=True)
    if candidate and any(line["pv"][0] != candidate for line in result["uci_lines"]):
        raise ValueError("Unexpected PV in a forced-root search")
    result.update(checkpoints(result, depth, node_cap))
    return result


def read_positions(raw, candidates):
    rows = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        pid = row["id"]
        if pid in rows:
            raise ValueError(f"Duplicate corpus position ID: {pid}")
        rows[pid] = row
    selected = {}
    for pid, uci in candidates:
        if pid not in rows:
            raise ValueError(f"Unknown position: {pid}")
        if pid not in selected:
            board = replay(rows[pid])
            if not board.is_valid():
                raise ValueError(f"Invalid board: {pid}")
            selected[pid] = (rows[pid], board, [])
        _, board, moves = selected[pid]
        if chess.Move.from_uci(uci) not in board.legal_moves:
            raise ValueError(f"Illegal move: {pid} {uci}")
        if uci not in moves:
            moves.append(uci)
    return selected


def grade_position(engine, board, candidates, depth, node_cap):
    reference = limited_search(engine, board, None, depth, node_cap)
    ref_move = reference["move"]
    moves = list(dict.fromkeys([*candidates, ref_move]))
    grades = {move: limited_search(engine, board, move, depth, node_cap) for move in moves}
    comparison = comparisons(moves, grades, depth)
    loss = {}
    target = str(depth)
    for move in candidates:
        scores = (reference, grades[ref_move], grades[move])
        if all(score["target_status"] == "cp" for score in scores):
            preferred_cp = grades[ref_move]["checkpoints"][target]["report"]["cp"]
            candidate_cp = grades[move]["checkpoints"][target]["report"]["cp"]
            loss[move] = preferred_cp - candidate_cp
        else:
            loss[move] = None
    return dict(reference=reference, forced=grades, comparisons=comparison, reference_loss_cp=loss)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--referee", type=Path, required=True)
    p.add_argument("--expected-engine-sha256", default=WINDOWS_BASELINE_SHA,
                   help="Previously verified frozen A hash (defaults to the archived Windows build)")
    p.add_argument("--nnue", required=True, type=Path, help="Stockfish 19 nn-1a298aa575a0.nnue")
    p.add_argument("--positions", type=Path, required=True, help="Full-history F003 corpus JSONL")
    p.add_argument("--candidate", nargs=2, action="append", required=True, metavar=("POSITION_ID", "UCI"))
    p.add_argument("--depth", type=int, default=MAX_DEPTH)
    p.add_argument("--max-nodes", type=int, default=50_000_000, help="Per independent search")
    p.add_argument("--hash-mib", type=int, default=512)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.depth <= MAX_DEPTH or min(a.hash_mib, a.max_nodes) <= 0:
        p.error("Depth must be 1–30. Hash size and node cap must be positive.")
    exe, net = a.referee.resolve(strict=True), a.nnue.resolve(strict=True)
    exe_sha, net_sha = checksum(exe), checksum(net)
    if exe_sha != a.expected_engine_sha256.lower() or net_sha != NET_SHA:
        p.error("Frozen baseline or NNUE SHA-256 mismatch")
    raw = a.positions.read_bytes()
    positions = read_positions(raw, a.candidate)
    config = dict(source_pin=PIN, referee_sha256=exe_sha, nnue_sha256=net_sha, threads=1,
                  hash_mib=a.hash_mib, requested_depth=a.depth, max_nodes=a.max_nodes,
                  multipv=1, ponder=False, syzygy_probe_limit=0,
                  checkpoint_depths=checkpoint_depths(a.depth),
                  max_drift_cp=MAX_DRIFT_CP, meaningful_cp=MEANINGFUL_CP, major_cp=MAJOR_CP)
    config_bytes = json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
    config_hash = hashlib.sha256(config_bytes).hexdigest()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        engine = open_engine(stack, exe)
        if engine.id.get("name") != "Stockfish 19":
            p.error("Expected frozen Stockfish 19")
        engine.configure({"EvalFile": str(net), "Hash": a.hash_mib, "SyzygyProbeLimit": 0})
        engine.ping()
        out = stack.enter_context(a.out.open("x", encoding="utf-8"))
        def emit(record):
            out.write(json.dumps(record, allow_nan=False) + "\n")
            out.flush()
        emit(dict(type="manifest", schema="f004-depth-v1", config=config, config_sha256=config_hash,
                  corpus_sha256=hashlib.sha256(raw).hexdigest(), engine_id=engine.id,
                  candidates={pid: v[2] for pid, v in positions.items()}))
        searches = 0
        for pid, (row, board, moves) in positions.items():
            graded = grade_position(engine, board, moves, a.depth, a.max_nodes)
            emit(dict(type="position_grade", position=row, **graded))
            searches += 1 + len(graded["forced"])
            print(f"{pid}: free {graded['reference']['move']}, {len(graded['forced'])} forced", flush=True)
        emit(dict(type="summary", positions=len(positions), searches=searches))


if __name__ == "__main__":
    main()
