"""Resumable N003 teacher-label calibration, not training or deployment."""
import argparse
from collections import Counter
from contextlib import ExitStack
from itertools import combinations
import json
from pathlib import Path
import sys
from time import perf_counter

import chess
import chess.engine

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "N002"))
from recover import configure, dump
from atlas import replay
from deep_referee import limited_search, WINDOWS_BASELINE_SHA
from benchmark_runner import analyse
from networks import NATIVE, SMALL, file_hash, require_net, static_eval
from smallnet import SmallNet
from learning_yield import learning_summary
from metrics import BUDGETS, TIERS, stable_gap, trajectory, pair_weight, summarize, exact_cp, deep_cp

CAP = 50_000_000


def grade_root(row, small, cheap, deep, args, model):
    board = replay(row)
    if not board.is_valid() or board.parse_uci(row["source_move"]) not in board.legal_moves:
        raise ValueError("Invalid corpus position")
    screen = {str(b): analyse(small, board, chess.engine.Limit(nodes=b), iterations=True)
              for b in BUDGETS}
    screen["200ms"] = analyse(small, board, chess.engine.Limit(time=.2), iterations=True)
    # A cheap free search nominates one extra sibling. No deep result selects cheap targets.
    reference = analyse(cheap, board, chess.engine.Limit(nodes=TIERS[0]), iterations=True)
    candidates = sorted({row["source_move"], reference["move"], *(r["move"] for r in screen.values())})
    tiers = {}
    for tier in TIERS:
        tiers[str(tier)] = {m: analyse(cheap, board, chess.engine.Limit(nodes=tier),
                                        [board.parse_uci(m)], iterations=True) for m in candidates}
    result = dict(root=row, screen=screen, candidate_reference=reference,
                  candidates=candidates, tiers=tiers)
    if row["deep_audit"]:
        ref = limited_search(deep, board, None, 30, CAP)
        forced = {m: limited_search(deep, board, m, 30, CAP)
                  for m in sorted(set(candidates) | {ref["move"]})}
        weights = []
        for a, b in combinations(sorted(forced), 2):
            gap = stable_gap(forced[a], forced[b])
            if gap is not None:
                good, bad = (a,b) if gap > 0 else (b,a)
                weights.append(dict(preferred=good, inferior=bad,
                                    evidence=pair_weight(screen, good, bad, abs(gap))))
        result["deep"] = dict(reference=ref, forced=forced, pair_weights=weights,
                              trajectory=trajectory(screen, ref, forced))
    # Include audit-only reference moves, without retroactively changing cheap targets.
    moves = set(candidates) | set(result.get("deep", {}).get("forced", {}))
    children = {}
    for move in sorted(moves):
        child = board.copy()
        child.push_uci(move)
        terminal = child.is_game_over()
        start = perf_counter()
        static = {"status": "terminal"} if terminal else static_eval(args.small, args.small_net, child)
        eligible = static["status"] == "ok" and not terminal
        bucket = (len(child.piece_map()) - 1) // 4
        if eligible:
            actual_bucket, _, raw = model.features(child)
            if actual_bucket != bucket or raw != static["raw_stm_units"]:
                raise ValueError("Python/native raw parity failed for " + row["id"] + " " + move)
        children[move] = dict(parent_move=move, child_fen=child.fen(),
                              terminal=terminal, material_bucket=bucket,
                              small_static_child_stm=static, static_eligible=eligible,
                              static_elapsed_seconds=perf_counter()-start,
                              cheap_parent_cp={str(t): exact_cp(tiers[str(t)].get(move, {}))
                                               for t in TIERS},
                              deep_parent_cp=deep_cp(result.get("deep", {}).get("forced", {}).get(move, {})))
    result["children"] = children
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("corpus", "out", "full", "small", "full-net", "small-net", "n002-study"):
        p.add_argument("--"+k, type=Path, required=True)
    p.add_argument("--max-new-groups", type=int, default=1)
    p.add_argument("--plan-only", action="store_true")
    p.add_argument("--stop-file", type=Path, help="Graceful stop between roots")
    a = p.parse_args()
    if not 1 <= a.max_new_groups <= 100:
        p.error("Choose 1–100 new groups explicitly")
    roots = a.corpus / "roots.jsonl"
    selection = json.loads((a.corpus / "selection.json").read_text())
    rows = [json.loads(l) for l in roots.read_text().splitlines() if l.strip()]
    if (selection["roots_sha256"] != file_hash(roots) or len(rows) != 100
            or len({r["id"] for r in rows}) != 100 or len({r["game"] for r in rows}) != 100
            or len({" ".join(r["fen"].split()[:4]) for r in rows}) != 100
            or Counter(r["group"] for r in rows) != {g:25 for g in
               ("ordinary","advanced-pawn","quiet-defense","tactical")}
            or Counter(r["group"] for r in rows if r["deep_audit"]) != {g:5 for g in
               ("ordinary","advanced-pawn","quiet-defense","tactical")}):
        p.error("Frozen corpus integrity or quotas failed")
    for row in rows:
        b = replay(row)
        if not b.is_valid() or b.parse_uci(row["source_move"]) not in b.legal_moves:
            p.error("Invalid root")
    require_net(a.full_net, NATIVE)
    require_net(a.small_net, SMALL)
    previous = json.loads((a.n002_study / "manifest.json").read_text())
    if file_hash(a.full) != WINDOWS_BASELINE_SHA or file_hash(a.small) != previous["small_sha256"]:
        p.error("Expected frozen N002 binaries")
    manifest = dict(schema="n003-calibration-v2", roots_sha256=file_hash(roots),
                    selection_sha256=file_hash(a.corpus / "selection.json"),
                    full_sha256=WINDOWS_BASELINE_SHA, small_sha256=previous["small_sha256"],
                    nets=[NATIVE["sha256"], SMALL["sha256"]], budgets=list(BUDGETS),
                    timed_ms=200, tiers=list(TIERS), screen_threads=1, screen_hash=32,
                    cheap_threads=1, cheap_hash=32, deep_threads=4, deep_hash=512,
                    deep_depth=30, deep_cap=CAP)
    mp = a.out / "manifest.json"
    if mp.exists() and json.loads(mp.read_text()) != manifest:
        p.error("Output belongs to another experiment")
    pending = [i for i in range(100) if not (a.out / f"group-{i:03}.json").exists()]
    if not mp.exists() and len(pending) != 100:
        p.error("Existing groups without matching manifest")
    batch = pending[:a.max_new_groups]
    print(json.dumps(dict(remaining=len(pending), batch=[rows[i]["id"] for i in batch],
                          deep_audits=sum(rows[i]["deep_audit"] for i in batch),
                          max_screen_searches_per_root=5, max_cheap_teacher_searches_per_root=22,
                          max_deep_searches_per_audit=9, max_static_children_per_root=8,
                          deep_cap_per_search=CAP, warning="Node limits, not wall-time caps"), indent=2), flush=True)
    if a.plan_only:
        return
    a.out.mkdir(parents=True, exist_ok=True)
    lock = a.out / ".running"
    lock.open("x").close()
    try:
        if mp.exists() and json.loads(mp.read_text()) != manifest:
            raise ValueError("Manifest changed before lock")
        dump(mp, manifest)
        with ExitStack() as stack:
            if batch:
                model = SmallNet(a.small_net.read_bytes())
                small = configure(stack, a.small, a.small_net)
                cheap = configure(stack, a.full, a.full_net)
                deep = configure(stack, a.full, a.full_net, 4, 512) if any(rows[i]["deep_audit"] for i in batch) else None
                for i in batch:
                    if a.stop_file and a.stop_file.exists():
                        print("Stop requested; preserving completed groups and writing report", flush=True)
                        break
                    target = a.out / f"group-{i:03}.json"
                    if target.exists():
                        continue
                    print(f"Calibrating {i+1}/100 {rows[i]['id']}", flush=True)
                    start = perf_counter()
                    record = grade_root(rows[i], small, cheap, deep, a, model)
                    record['group_elapsed_seconds'] = perf_counter() - start
                    dump(target, record)
                    print(f"Saved {target.name}", flush=True)
        groups = []
        for i, row in enumerate(rows):
            f = a.out / f"group-{i:03}.json"
            if f.exists():
                g = json.loads(f.read_text())
                if g["root"] != row or ("deep" in g) != row["deep_audit"] or "children" not in g:
                    raise ValueError("Cached group identity differs")
                groups.append(g)
        report = summarize(groups)
        report["learning"] = learning_summary(groups)
        dump(a.out / "calibration.json", report)
        print(f"Complete {len(groups)}/100", flush=True)
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
