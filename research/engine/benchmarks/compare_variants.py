"""Bounded serial E020 comparison; reuses F002/F004 scoring and replay."""
import argparse
from contextlib import ExitStack
import hashlib
from itertools import islice
import json
from pathlib import Path

import chess.engine
from benchmark_runner import analyse, grade_moves, loss_cp, open_engine, replay


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", required=True, type=Path)
    p.add_argument("--candidate", action="append", required=True, metavar="NAME=EXE")
    p.add_argument("--positions", type=Path, default=Path(__file__).resolve().parents[1] / "experiments/E010/discovery.jsonl")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--reference-nodes", type=int, default=0, help="0 skips offline referee")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.limit <= 0 or a.reference_nodes < 0:
        p.error("Invalid limit or reference budget")
    paths = {"baseline": a.baseline.resolve()}
    for spec in a.candidate:
        name, sep, path = spec.partition("=")
        if not sep or not name.strip() or not path or name in paths:
            p.error("Candidate must be a unique NAME=EXE")
        paths[name] = Path(path).resolve()
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}
    if len(set(hashes.values())) != len(hashes):
        p.error("Use distinct binaries")
    corpus_hash = hashlib.sha256(a.positions.read_bytes()).hexdigest()
    variants = tuple(paths)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        engines = {name: open_engine(stack, path) for name, path in paths.items()}
        referee = open_engine(stack, paths["baseline"]) if a.reference_nodes else None
        inputs = stack.enter_context(a.positions.open(encoding="utf-8"))
        out = stack.enter_context(a.out.open("x", encoding="utf-8"))
        rows = (json.loads(line) for line in inputs if line.strip())
        for index, row in enumerate(islice(rows, a.limit)):
            board = replay(row)
            k = index % len(variants)
            order = variants[k:] + variants[:k]
            runs = []
            for budget, names, limit in (
                ("100k", order, chess.engine.Limit(nodes=100_000)),
                ("200ms-1", order, chess.engine.Limit(time=0.2)),
                ("200ms-2", reversed(order), chess.engine.Limit(time=0.2)),
            ):
                for name in names:
                    result = analyse(engines[name], board, limit, iterations=True)
                    runs.append(dict(variant=name, budget=budget, result=result))
            record = dict(position=row, hashes=hashes, corpus_sha256=corpus_hash, runs=runs)
            if referee is not None:
                reference, scores = grade_moves(referee, board, a.reference_nodes,
                                                [run["result"]["move"] for run in runs])
                for run in runs:
                    run["reference_loss_cp"] = loss_cp(scores[reference["move"]], scores[run["result"]["move"]])
                record.update(reference=reference, forced=scores, reference_nodes=a.reference_nodes,
                              reference_sha256=hashes["baseline"])
            out.write(json.dumps(record) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
