"""Run short UCI searches on replayable positions and optionally grade their choices."""
import argparse
from contextlib import ExitStack
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import time

import chess
import chess.engine


def scored_line(info, turn):
    score = info["score"].pov(turn)
    return dict(cp=score.score(), mate=score.mate(),
                lowerbound=bool(info.get("lowerbound")), upperbound=bool(info.get("upperbound")),
                depth=info.get("depth"), seldepth=info.get("seldepth"), nodes=info.get("nodes"),
                nps=info.get("nps"), engine_seconds=info.get("time"),
                pv=[move.uci() for move in info["pv"]])


def analyse(engine, board, limit, roots=None, *, iterations=False, trace=False, game_token=None):
    start = time.perf_counter()
    latest_by_move = {}
    lines, events, counters = [], [], {}
    # Cold remains the default; E025 explicitly supplies a per-game token.
    token = object() if game_token is None else game_token
    with engine.analysis(board, limit, game=token, root_moves=roots) as analysis:
        for info in analysis:
            for key in ("nodes", "time", "nps"):
                if key in info:
                    counters[key] = info[key]
            if trace and info.get("string", "").startswith("LOBE_TRACE "):
                events.append(info["string"])
            if "score" in info and info.get("pv") and info.get("multipv", 1) == 1:
                line = scored_line(info, board.turn)
                latest_by_move[info["pv"][0]] = line
                if iterations:
                    lines.append(line)
        best = analysis.wait().move
    if best is None or best not in board.legal_moves or (roots and best not in roots):
        raise RuntimeError("Missing or illegal bestmove")
    # A stopped search may return a different move from the last emitted PV.
    # Keep bounds tied to the individual UCI event that supplied the move's score.
    line = latest_by_move.get(best)
    result = dict(move=best.uci(), cp=None, mate=None, lowerbound=False, upperbound=False,
                  depth=None, seldepth=None, pv=[], score_reported=line is not None)
    if line:
        result.update(line)
        result["score_nodes"] = line["nodes"]
    result.update(nodes=counters.get("nodes"), engine_seconds=counters.get("time"),
                  nps=counters.get("nps"), elapsed_seconds=time.perf_counter() - start)
    if iterations:
        result["uci_lines"] = lines
    if trace:
        result["trace"] = events
    return result


def grade_moves(engine, board, nodes, selected):
    """Give every distinct choice the same independent forced-root search."""
    limit = chess.engine.Limit(nodes=nodes)
    reference = analyse(engine, board, limit)
    unique = sorted(set(selected) | {reference["move"]})
    forced = {uci: analyse(engine, board, limit, [chess.Move.from_uci(uci)]) for uci in unique}
    return reference, forced


def loss_cp(reference_forced, chosen_forced):
    if all(s["cp"] is not None and not s["lowerbound"] and not s["upperbound"]
           for s in (reference_forced, chosen_forced)):
        return reference_forced["cp"] - chosen_forced["cp"]
    return None


def replay(row):
    board = chess.Board(row["root_fen"])
    for move in row["history"]:
        board.push_uci(move)
    if board.fen() != row["fen"] or board.is_game_over():
        raise ValueError("Position mismatch or terminal board")
    return board


def open_engine(stack, exe, env=None):
    engine = stack.enter_context(chess.engine.SimpleEngine.popen_uci(
        str(exe), cwd=str(exe.parent), env=env, timeout=120))
    engine.configure({"Threads": 1, "Hash": 32})
    return engine


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", required=True, type=Path)
    p.add_argument("--positions", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--limit", type=int, default=10)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--nodes", type=int)
    g.add_argument("--movetime-ms", type=int)
    p.add_argument("--reference-nodes", type=int)
    p.add_argument("--reference-engine", type=Path, help="Frozen referee executable")
    p.add_argument("--iterations", action="store_true", help="Save shallow scored UCI lines")
    p.add_argument("--trace-line", nargs=2, metavar=("ROOT", "REPLY"),
                   help="Record F003 diagnostic events for this UCI move pair")
    a = p.parse_args()
    if any(n is not None and n <= 0 for n in (a.limit, a.nodes, a.movetime_ms, a.reference_nodes)):
        p.error("Budgets and limit must be positive")
    if a.reference_engine and not a.reference_nodes:
        p.error("--reference-engine requires --reference-nodes")
    exe = a.engine.resolve()
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    ref_exe = (a.reference_engine or a.engine).resolve()
    env = os.environ.copy()
    if a.trace_line:
        env.update(zip(("LOBE_TRACE_PARENT", "LOBE_TRACE_REPLY"), a.trace_line))
    limit = chess.engine.Limit(nodes=a.nodes) if a.nodes else chess.engine.Limit(time=a.movetime_ms/1000)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        engine = open_engine(stack, exe, env)
        if a.reference_nodes:
            ref_engine = open_engine(stack, ref_exe)
            ref_hash = digest if ref_exe == exe else hashlib.sha256(ref_exe.read_bytes()).hexdigest()
        with a.positions.open(encoding="utf-8") as inputs, a.out.open("x", encoding="utf-8") as out:
            rows = (json.loads(line) for line in inputs if line.strip())
            for row in islice(rows, a.limit):
                board = replay(row)
                if a.trace_line:
                    check = board.copy(stack=False)
                    for move in a.trace_line:
                        check.push_uci(move)
                actual = analyse(engine, board, limit, iterations=a.iterations, trace=bool(a.trace_line))
                result = dict(position=row, binary_sha256=digest, nodes_budget=a.nodes,
                              movetime_ms=a.movetime_ms, result=actual)
                if a.reference_nodes:
                    result.update(reference_nodes=a.reference_nodes, reference_sha256=ref_hash,
                                  reference_explicit=a.reference_engine is not None)
                    reference, scores = grade_moves(ref_engine, board, a.reference_nodes, [actual["move"]])
                    chosen = scores[actual["move"]]
                    target = scores[reference["move"]]
                    result.update(reference=reference, forced=chosen, reference_forced=target,
                                  reference_loss_cp=loss_cp(target, chosen))
                out.write(json.dumps(result) + "\n")
                out.flush()


if __name__ == "__main__":
    main()
