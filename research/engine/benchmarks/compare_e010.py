"""Run the three E010 builds serially on the discovery corpus, with a shared referee."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path

import chess.engine

from benchmark_runner import analyse, grade_moves, loss_cp, open_engine, replay


def main():
    p = argparse.ArgumentParser(description=__doc__)
    variants = ("baseline", "additive", "interaction")
    for name in variants:
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--positions", type=Path, default=Path(__file__).resolve().parents[1]
                   / "experiments/E010/discovery.jsonl")
    p.add_argument("--reference-nodes", type=int, default=2_000_000)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.reference_nodes <= 0:
        p.error("Reference nodes must be positive")
    paths = {name: getattr(a, name).resolve() for name in variants}
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}
    if len(set(hashes.values())) != len(variants):
        p.error("Three distinct builds are required")
    rows = [json.loads(line) for line in a.positions.read_text().splitlines() if line.strip()]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        engines = {name: open_engine(stack, path) for name, path in paths.items()}
        referee = open_engine(stack, paths["baseline"])
        out = stack.enter_context(a.out.open("x", encoding="utf-8"))
        for i, row in enumerate(rows):
            board = replay(row)
            order = variants[i % 3:] + variants[:i % 3]
            runs = []
            for budget, names, limit in (
                ("100k", order, chess.engine.Limit(nodes=100_000)),
                ("200ms-1", order, chess.engine.Limit(time=0.2)),
                ("200ms-2", reversed(order), chess.engine.Limit(time=0.2)),
            ):
                for name in names:
                    result = analyse(engines[name], board, limit, iterations=True)
                    runs.append(dict(variant=name, budget=budget, result=result))
            reference, scores = grade_moves(referee, board, a.reference_nodes,
                                            [run["result"]["move"] for run in runs])
            for run in runs:
                run["reference_loss_cp"] = loss_cp(scores[reference["move"]], scores[run["result"]["move"]])
            out.write(json.dumps(dict(position=row, hashes=hashes, runs=runs, reference=reference,
                                      reference_nodes=a.reference_nodes, forced=scores)) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
