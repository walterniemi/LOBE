"""Run bounded UCI searches on replayable F001 positions; no Elo inference."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import chess
import chess.engine

def analyse(engine, board, limit, roots=None):
    start = time.perf_counter()
    with engine.analysis(board, limit, game=object(), root_moves=roots) as analysis:
        for _ in analysis:
            pass
        best = analysis.wait().move
        info = analysis.info
    if best is None or best not in board.legal_moves or (roots and best not in roots):
        raise RuntimeError("Missing or illegal bestmove")
    score = info["score"].pov(board.turn)
    return dict(move=best.uci(), cp=score.score(), mate=score.mate(), lowerbound=info.get("lowerbound", False), upperbound=info.get("upperbound", False), depth=info.get("depth"), seldepth=info.get("seldepth"), nodes=info.get("nodes"), nps=info.get("nps"), engine_seconds=info.get("time"), elapsed_seconds=time.perf_counter()-start, pv=[m.uci() for m in info.get("pv", [])])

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
    a = p.parse_args()
    if any(n is not None and n <= 0 for n in (a.limit,a.nodes,a.movetime_ms,a.reference_nodes)):
        p.error("Budgets and limit must be positive")
    exe = a.engine.resolve()
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    with a.positions.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()][:a.limit]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    limit = chess.engine.Limit(nodes=a.nodes) if a.nodes else chess.engine.Limit(time=a.movetime_ms/1000)
    with a.out.open("x", encoding="utf-8") as out, chess.engine.SimpleEngine.popen_uci(str(exe), cwd=str(exe.parent), timeout=120) as engine:
        engine.configure({"Threads": 1, "Hash": 32})
        for row in rows:
            board = chess.Board(row["root_fen"])
            for m in row["history"]:
                board.push_uci(m)
            if board.fen() != row["fen"] or board.is_game_over():
                raise ValueError("Position mismatch or terminal board")
            actual = analyse(engine, board, limit)
            result = dict(position=row, binary_sha256=digest, nodes_budget=a.nodes, movetime_ms=a.movetime_ms, result=actual)
            if a.reference_nodes:
                ref = chess.engine.Limit(nodes=a.reference_nodes)
                result["reference_nodes"] = a.reference_nodes
                result["reference"] = analyse(engine, board, ref)
                result["forced"] = analyse(engine, board, ref, [chess.Move.from_uci(actual["move"])])
            out.write(json.dumps(result) + "\n")
            out.flush()

if __name__ == "__main__":
    main()
