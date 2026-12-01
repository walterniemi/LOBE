"""Screen two frozen builds, then grade and save each complete sibling group atomically."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys

import chess
import chess.engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "N001"))
from atlas import exact_cp, replay, search
from deep_referee import limited_search, open_engine
from benchmark_runner import analyse
from networks import NATIVE, SMALL, file_hash, require_net, static_eval

BUDGETS = (25000, 50000, 100000, 200000, "200ms")


def dump(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def configure(stack, exe, net, threads=1, hash_mib=32):
    engine = open_engine(stack, exe.resolve())
    engine.configure({"EvalFile": str(net.resolve()), "Threads": threads, "Hash": hash_mib,
                      "UCI_LimitStrength": False, "SyzygyProbeLimit": 0})
    engine.ping()
    return engine


def screen(board, engines, offset, row):
    runs = {k: {} for k in engines}
    choices = {row["source_move"]}
    for bi, budget in enumerate(BUDGETS):
        limit = chess.engine.Limit(time=.2) if budget == "200ms" else chess.engine.Limit(nodes=budget)
        names = list(engines)
        if (offset + bi) % 2:
            names.reverse()
        for name in names:
            hit = analyse(engines[name], board, limit)
            choices.add(hit["move"])
            runs[name][str(budget)] = hit
    # Add a plausible sibling even when both builds agree with the recorded move.
    if len(choices) == 1:
        alternatives = [m for m in board.legal_moves if m.uci() not in choices]
        hit = analyse(engines["full"], board, chess.engine.Limit(nodes=100000), alternatives)
        choices.add(hit["move"])
    return dict(runs=runs, candidates=sorted(choices))


def compact(result):
    return {k: result[k] for k in ("move", "nodes", "elapsed_seconds", "checkpoints",
                                    "achieved_depth", "target_status", "node_cap_reached")}


def grade(board, row, screen_row, teacher, args):
    free = search(teacher, board, 30, args.cap)
    siblings = {}
    for move in sorted(set(screen_row["candidates"]) | {free["move"]}):
        child = board.copy()
        child.push_uci(move)
        forced = compact(limited_search(teacher, board, move, 30, args.cap))
        terminal = child.is_game_over()
        siblings[move] = dict(child_fen=child.fen(), terminal=terminal,
                              teacher=forced, teacher_parent_cp=exact_cp(forced, 30),
                              full_static_child_stm={"status":"terminal"} if terminal else static_eval(args.full, args.full_net, child),
                              small_static_child_stm={"status":"terminal"} if terminal else static_eval(args.small, args.small_net, child))
    return dict(root=row, reference=free, siblings=siblings, **screen_row)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("full", "small", "full-net", "small-net", "roots", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--full-sha256", required=True)
    p.add_argument("--cap", type=int, default=50000000)
    p.add_argument("--screen-only", action="store_true")
    p.add_argument("--max-new-groups", type=int, default=40, help="Bound new teacher groups per invocation")
    a = p.parse_args()
    require_net(a.full_net, NATIVE)
    require_net(a.small_net, SMALL)
    if min(a.cap, a.max_new_groups) < 1 or file_hash(a.full) != a.full_sha256:
        p.error("Invalid node cap or frozen referee binary")
    rows = [json.loads(l) for l in a.roots.read_text().splitlines() if l.strip()]
    if len(rows) != 40 or len({r["game"] for r in rows}) != 40:
        p.error("Expected 40 distinct recorded games")
    for r in rows:
        replay(r)
    manifest = dict(schema="n002-v1", roots_sha256=file_hash(a.roots), full_sha256=a.full_sha256,
                    small_sha256=file_hash(a.small), nets=[NATIVE["sha256"], SMALL["sha256"]],
                    budgets=list(BUDGETS), threads=1, hash_mib=32, referee_threads=4,
                    referee_hash_mib=512, max_depth=30, node_cap=a.cap, tolerance_cp=25)
    a.out.mkdir(exist_ok=True, parents=True)
    lock = a.out / ".running"
    with lock.open("x"):
        pass
    try:
        path = a.out / "manifest.json"
        if path.exists() and json.loads(path.read_text()) != manifest:
            raise ValueError("Output belongs to a different experiment")
        dump(path, manifest)
        with ExitStack() as stack:
            engines = {"full": configure(stack, a.full, a.full_net),
                       "small": configure(stack, a.small, a.small_net)}
            for i, row in enumerate(rows):
                target = a.out / f"screen-{i:02}.json"
                if not target.exists():
                    dump(target, screen(replay(row), engines, i, row))
                    print(f"Screened {i+1}/40 {row['id']}", flush=True)
        if a.screen_only:
            return
        with ExitStack() as stack:
            teacher = configure(stack, a.full, a.full_net, 4, 512)
            new_groups = 0
            for i, row in enumerate(rows):
                target = a.out / f"group-{i:02}.json"
                if not target.exists():
                    screened = json.loads((a.out / f"screen-{i:02}.json").read_text())
                    dump(target, grade(replay(row), row, screened, teacher, a))
                    print(f"Graded {i+1}/40 {row['id']}", flush=True)
                    new_groups += 1
                    if new_groups >= a.max_new_groups:
                        break
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
