#!/usr/bin/env python3
"""CIA-001: root decision counterfactuals on the convergence-transition cohort.

  cohort     derive the discovery cohort from a CMRA activation audit (no engines)
  plan       print the search and node budget (no engines)
  run        S000 and competitive CMRA searches, then forced-candidate referee
  calibrate  persistent-versus-fresh parity and saturated throughput (smoke only)

Cohort moves were recorded by DIAG binaries; run re-searches the competitive
binaries. Engines persist per worker and are reset before every search.
Engines start only with --run.
"""
import argparse
import json
import random
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "CMRA-QUARTET"))
from activation_audit import Diagnostic  # noqa: E402
from build import ARMS, BASE, NET, NET_SHA, sha  # noqa: E402

LOW, HIGH = 100000, 1000000
REFEREE = (1000000, 5000000)
SEED = 20261204
CONTROL = ARMS[0]
ENGINES = tuple(ARMS)


def classify(low, high):
    """Class of one position from {arm: move} at each budget; None if not selected."""
    a, b = set(low.values()), set(high.values())
    if len(a) > 1 and len(b) > 1:
        return "persistent_disagreement"
    if len(a) == 1 and len(b) > 1:
        return "emerging_disagreement"
    if len(a) == 1 and len(b) == 1 and a != b:
        return "unanimous_reversal"
    return None


def cohort(audit_path):
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit["schema"] != "cmra-activation-v1" or audit["budgets"] != [LOW, HIGH]:
        raise ValueError("Unexpected audit schema or budgets")
    arms = list(ARMS[1:])
    moves = defaultdict(dict)
    for arm in arms:
        for r in audit["arms"][arm]["results"]:
            moves[r["position"], r["budget"]][arm] = r["move"]
    rows = []
    for i, fen in enumerate(audit["cohort"]):
        low, high = moves[i, LOW], moves[i, HIGH]
        if len(low) != len(arms) or len(high) != len(arms):
            raise ValueError(f"Incomplete coverage at position {i}")
        kind = classify(low, high)
        if kind:
            rows.append({"position": i, "fen": fen, "class": kind,
                         "arm_moves": {str(LOW): low, str(HIGH): high}})
    return {"schema": "cia001-cohort-v1", "use": "discovery only; never confirmation",
            "audit_sha256": sha(audit_path),
            "build_manifest_sha256": audit["build_manifest_sha256"],
            "counts": dict(Counter(r["class"] for r in rows)), "positions": rows}


def budget(c):
    """Search counts. Competitive moves are unknown until run, so referee work is a range."""
    n = len(c["positions"])
    lo = sum(len({m for d in r["arm_moves"].values() for m in d.values()})
             for r in c["positions"])
    hi = lo + 2 * n  # S000 can add one new candidate per budget
    stage1 = n * len(ENGINES) * (LOW + HIGH)
    return {"positions": n, "stage1_searches": n * len(ENGINES) * 2,
            "referee_searches_estimate": [lo * len(REFEREE), hi * len(REFEREE)],
            "total_nodes_estimate": [stage1 + lo * sum(REFEREE), stage1 + hi * sum(REFEREE)]}


def parse_info(line):
    """One UCI info line with a score, or None."""
    t = line.split()
    if not t or t[0] != "info" or "score" not in t:
        return None
    pv = t[t.index("pv") + 1:] if "pv" in t else []
    t = t[:t.index("pv")] if "pv" in t else t

    def num(key):
        return int(t[t.index(key) + 1]) if key in t else None

    i = t.index("score")
    kind, value = t[i + 1], int(t[i + 2])
    return {"depth": num("depth"), "seldepth": num("seldepth"), "nodes": num("nodes"),
            "time_ms": num("time"), "cp": value if kind == "cp" else None,
            "mate": value if kind == "mate" else None,
            "bound": next((x for x in ("lowerbound", "upperbound") if x in t), None), "pv": pv}


class Engine(Diagnostic):
    """Reuses the audit's UCI process handling; records full search evidence."""

    def evaluate(self, fen, nodes, forced=None):
        self.send("ucinewgame")
        self.send("setoption name Clear Hash")
        self.send("isready")
        self.until("readyok")
        self.send("position fen " + fen)
        started = time.monotonic()
        self.send(f"go nodes {nodes}" + (f" searchmoves {forced}" if forced else ""))
        lines = self.until("bestmove ")
        wall = time.monotonic() - started
        infos = [x for x in map(parse_info, lines) if x]
        move = lines[-1].split()[1]
        if not infos or chess.Move.from_uci(move) not in chess.Board(fen).legal_moves:
            raise RuntimeError("No score or illegal move: " + str(lines[-4:]))
        if forced and move != forced:
            raise RuntimeError(f"Forced {forced} but engine returned {move}")
        exact = [x for x in infos if not x["bound"]]
        return {"move": move, "requested_nodes": nodes, "requested_depth": None,
                "final": infos[-1], "last_exact": exact[-1] if exact else None,
                "exact_by_depth": {str(x["depth"]): [x["cp"], x["nodes"]]
                                   for x in exact if x["cp"] is not None},
                "wall_seconds": round(wall, 4)}


class Pool:
    """One persistent single-threaded engine per worker thread."""

    def __init__(self, paths, timeout):
        self.paths, self.timeout = paths, timeout
        self.local, self.live, self.guard = threading.local(), set(), threading.Lock()

    def evaluate(self, name, fen, nodes, forced=None):
        if getattr(self.local, "name", None) != name:
            old = getattr(self.local, "engine", None)
            self.local.name = self.local.engine = None
            if old:
                old.close()
                with self.guard:
                    self.live.discard(old)
            engine = Engine(self.paths[name], self.timeout)
            with self.guard:
                self.live.add(engine)
            self.local.name, self.local.engine = name, engine
        return self.local.engine.evaluate(fen, nodes, forced)

    def close(self):
        for engine in list(self.live):
            engine.close()
        self.live.clear()


def engine_paths(c, build):
    manifest_path = build / "build-manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (m["status"] != "verified_builds" or m["source"] != BASE
            or m["network_sha256"] != NET_SHA or sha(manifest_path) != c["build_manifest_sha256"]):
        raise RuntimeError("Build does not match the cohort's audit")
    paths, hashes = {}, {}
    for name in ENGINES:
        asset = m["builds"][name]
        exe = (build / asset["executable"]).resolve()
        if sha(exe) != asset["sha256"] or sha(exe.parent / NET) != NET_SHA:
            raise RuntimeError("Changed binary/network: " + name)
        paths[name], hashes[name] = exe, asset["sha256"]
    return paths, hashes


def load_records(path):
    """Read the checkpoint; drop only a torn final line left by an interruption."""
    if not path.exists():
        return {}
    data = path.read_bytes()
    keep = data.rfind(b"\n") + 1
    if keep != len(data):
        with path.open("r+b") as f:
            f.truncate(keep)
    records = {}
    for line in data[:keep].decode("utf-8").splitlines():
        r = json.loads(line)
        if r["key"] in records:
            raise RuntimeError("Duplicate checkpoint key " + r["key"])
        records[r["key"]] = r
    return records


def stage1_tasks(rows):
    return [{"key": f"s|{e}|{r['position']}|{n}", "stage": "search", "engine": e,
             "position": r["position"], "fen": r["fen"], "nodes": n, "forced": None}
            for e in ENGINES for n in (LOW, HIGH) for r in rows]


def referee_tasks(rows, records):
    tasks = []
    for r in rows:
        moves = sorted({x["move"] for x in records.values()
                        if x["stage"] == "search" and x["position"] == r["position"]})
        tasks += [{"key": f"r|{r['position']}|{u}|{n}", "stage": "referee", "engine": CONTROL,
                   "position": r["position"], "fen": r["fen"], "nodes": n, "forced": u}
                  for u in moves for n in REFEREE]
    random.Random(SEED).shuffle(tasks)
    return sorted(tasks, key=lambda t: t["nodes"])


def execute(label, tasks, records, pool, log, workers, stop, allowance):
    todo = [t for t in tasks if t["key"] not in records]
    print(f"{label}: {len(tasks) - len(todo)}/{len(tasks)} already saved, {len(todo)} to run", flush=True)
    if allowance[0] is not None:
        todo = todo[:allowance[0]]
        allowance[0] -= len(todo)
    total_nodes = sum(t["nodes"] for t in todo)
    started = last = time.monotonic()
    done = done_nodes = 0
    queue, pending = iter(todo), {}
    executor = ThreadPoolExecutor(max_workers=workers)

    def fill():
        while len(pending) < workers and not stop.exists():
            t = next(queue, None)
            if t is None:
                break
            pending[executor.submit(pool.evaluate, t["engine"], t["fen"], t["nodes"], t["forced"])] = t

    def accept(future):
        nonlocal done, done_nodes
        t = pending.pop(future)
        record = {**t, **future.result()}
        log.write(json.dumps(record) + "\n")
        log.flush()
        records[t["key"]] = record
        done += 1
        done_nodes += t["nodes"]

    try:
        fill()
        while pending:
            ready, _ = wait(pending, return_when=FIRST_COMPLETED, timeout=5)
            for future in ready:
                accept(future)
            now = time.monotonic()
            if now - last >= 10 or (done == len(todo)):
                last = now
                eta = (now - started) * (total_nodes - done_nodes) / done_nodes if done_nodes else float("nan")
                print(f"{label} {done}/{len(todo)} | {now - started:.0f}s | ETA {eta:.0f}s", flush=True)
            fill()
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
        for future in list(pending):
            if not future.cancelled() and future.exception() is None:
                accept(future)
    return {"ran": done, "seconds": round(time.monotonic() - started, 2),
            "missing": sum(t["key"] not in records for t in tasks)}


def common_depth_scores(searches):
    """Secondary comparison: each candidate's unbounded cp at the deepest depth all share."""
    shared = set.intersection(*(set(x["exact_by_depth"]) for x in searches.values()))
    if not shared:
        return None
    d = str(max(map(int, shared)))
    return {m: x["exact_by_depth"][d][0] for m, x in searches.items()}


def summarize(rows, records):
    """Regret against the best forced-candidate referee score. Strict qualification:
    every candidate has an unbounded cp score, and candidate and best share a depth."""
    out = defaultdict(lambda: defaultdict(list))
    for r in rows:
        found = {(x["engine"], x["nodes"]): x for x in records.values()
                 if x["stage"] == "search" and x["position"] == r["position"]}
        for ref in REFEREE:
            searches = {x["forced"]: x for x in records.values()
                        if x["stage"] == "referee" and x["position"] == r["position"] and x["nodes"] == ref}
            scores = {m: x["final"] for m, x in searches.items()}
            common = common_depth_scores(searches)
            clean = all(s["cp"] is not None and not s["bound"] for s in scores.values())
            best = max(scores.values(), key=lambda s: s["cp"]) if clean else None
            for (engine, n), x in found.items():
                s, native = scores[x["move"]], scores[found[CONTROL, n]["move"]]
                cell = out[f"{r['class']}|{engine}|search={n}|referee={ref}"]
                cell["positions"].append(1)
                cell["differs_from_s000"].append(x["move"] != found[CONTROL, n]["move"])
                cell["nodes"].append(x["final"]["nodes"])
                cell["depth"].append(x["final"]["depth"])
                if best and s["depth"] == best["depth"]:
                    cell["regret_cp"].append(best["cp"] - s["cp"])
                if common:
                    cell["common_regret_cp"].append(max(common.values()) - common[x["move"]])
                    cell["common_delta_cp"].append(common[x["move"]] - common[found[CONTROL, n]["move"]])
                if x["move"] == found[CONTROL, n]["move"]:
                    cell["delta_vs_s000_cp"].append(0)
                elif all(v["cp"] is not None and not v["bound"] for v in (s, native)) and s["depth"] == native["depth"]:
                    cell["delta_vs_s000_cp"].append(s["cp"] - native["cp"])

    def mean(v):
        return sum(v) / len(v) if v else None

    return {k: {"positions": len(v["positions"]), "differs_from_s000": sum(v["differs_from_s000"]),
                "mean_reported_nodes": mean(v["nodes"]), "mean_depth": mean(v["depth"]),
                "regret_qualified": len(v["regret_cp"]), "mean_regret_cp": mean(v["regret_cp"]),
                "delta_qualified": len(v["delta_vs_s000_cp"]),
                "mean_delta_vs_s000_cp": mean(v["delta_vs_s000_cp"]),
                "common_depth_qualified": len(v["common_regret_cp"]),
                "mean_common_depth_regret_cp": mean(v["common_regret_cp"]),
                "mean_common_depth_delta_vs_s000_cp": mean(v["common_delta_cp"])}
            for k, v in sorted(out.items())}


def run(c, build, out, workers, timeout, limit, max_tasks):
    paths, hashes = engine_paths(c, build)
    rows = c["positions"][:limit]
    identity = {"schema": "cia001-run-v3", "audit_sha256": c["audit_sha256"],
                "engines": hashes, "network_sha256": NET_SHA, "budgets": [LOW, HIGH],
                "referee": list(REFEREE), "seed": SEED, "threads": 1, "hash_mb": 32,
                "workers": workers, "positions": [r["position"] for r in rows]}
    out.mkdir(parents=True, exist_ok=True)
    marker = out / "identity.json"
    if marker.exists():
        if json.loads(marker.read_text()) != identity:
            raise RuntimeError("Resume identity mismatch; use a new output directory")
    else:
        marker.write_text(json.dumps(identity, indent=1))
    lock = out / "RUNNING"
    with lock.open("x"):
        pass
    try:
        records = load_records(out / "records.jsonl")
        pool, stages, allowance = Pool(paths, timeout), {}, [max_tasks]
        with (out / "records.jsonl").open("a", encoding="utf-8", newline="\n") as log:
            try:
                stages["search"] = execute("SEARCH", stage1_tasks(rows), records, pool, log,
                                           workers, out / "STOP", allowance)
                if not stages["search"]["missing"]:
                    stages["referee"] = execute("REFEREE", referee_tasks(rows, records), records,
                                                pool, log, workers, out / "STOP", allowance)
            finally:
                pool.close()
        if "referee" not in stages or stages["referee"]["missing"]:
            print("Incomplete; repeat the same command to resume.", flush=True)
            return
        recorded = {(e, r["position"], int(n)): m for r in rows
                    for n, d in r["arm_moves"].items() for e, m in d.items()}
        mismatch = [k for k, m in recorded.items() if records["s|%s|%s|%s" % k]["move"] != m]
        summary = {"use": "discovery only", "stages": stages,
                   "diag_vs_competitive_moves": {"compared": len(recorded), "mismatches": mismatch},
                   "records": len(records), "cells": summarize(rows, records)}
        (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        referee = [x for x in records.values() if x["stage"] == "referee"]
        print(f"COMPLETE {len(records)} records | DIAG/competitive move mismatches "
              f"{len(mismatch)}/{len(recorded)} | referee finals bounded "
              f"{sum(bool(x['final']['bound']) for x in referee)}/{len(referee)}", flush=True)
    finally:
        lock.unlink()


def signature(x):
    f = x["final"]
    return (x["move"], f["depth"], f["seldepth"], f["nodes"], f["cp"], f["mate"], f["bound"], tuple(f["pv"]))


def calibrate(c, build, out, workers, timeout):
    """Falsify persistent-reset equivalence, then time a saturated pool."""
    paths, _ = engine_paths(c, build)
    rows = c["positions"][:2]
    pool = Pool(paths, timeout)
    mismatches, compared = [], 0
    try:
        for e in ENGINES:
            for r in rows:
                for n in (LOW, HIGH):
                    pool.evaluate(e, rows[0]["fen"], LOW)  # deliberately dirty the state
                    kept = pool.evaluate(e, r["fen"], n)
                    fresh_engine = Engine(paths[e], timeout)
                    try:
                        fresh = fresh_engine.evaluate(r["fen"], n)
                    finally:
                        fresh_engine.close()
                    compared += 1
                    if signature(kept) != signature(fresh):
                        mismatches.append([e, r["position"], n])
            print("PARITY", e, "mismatches so far", len(mismatches), flush=True)
    finally:
        pool.close()
    load = {}
    for nodes, count in ((LOW, workers * 20), (HIGH, workers * 6), (REFEREE[1], workers * 2)):
        pool = Pool(paths, timeout)
        try:
            start = time.monotonic()
            with ThreadPoolExecutor(workers) as x:
                results = list(x.map(lambda i: pool.evaluate(CONTROL, rows[i % 2]["fen"], nodes),
                                     range(count)))
            seconds = time.monotonic() - start
        finally:
            pool.close()
        total = sum(r["final"]["nodes"] for r in results)
        load[str(nodes)] = {"searches": count, "seconds": round(seconds, 2),
                            "reported_nodes": total, "aggregate_nps": round(total / seconds)}
        print("LOAD", nodes, load[str(nodes)], flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration.json").write_text(json.dumps(
        {"workers": workers, "parity_compared": compared, "parity_mismatches": mismatches,
         "load": load}, indent=1))
    print(f"Parity {compared - len(mismatches)}/{compared} identical", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("cohort")
    q.add_argument("--audit", type=Path, required=True)
    q.add_argument("--out", type=Path, required=True)
    q = s.add_parser("plan")
    q.add_argument("--cohort", type=Path, required=True)
    for name in ("run", "calibrate"):
        q = s.add_parser(name)
        q.add_argument("--cohort", type=Path, required=True)
        q.add_argument("--build", type=Path, required=True)
        q.add_argument("--out", type=Path, required=True, help="output directory")
        q.add_argument("--workers", type=int, default=12)
        q.add_argument("--timeout", type=float, default=300)
        q.add_argument("--run", action="store_true", help="actually start engines")
        if name == "run":
            q.add_argument("--limit", type=int, help="first N positions only (smoke test)")
            q.add_argument("--max-tasks", type=int, help="stop after N searches (recovery test)")
    a = p.parse_args()

    if a.cmd == "cohort":
        c = cohort(a.audit)
        with a.out.open("x", encoding="utf-8") as f:
            json.dump(c, f, indent=1)
        print(c["counts"], len(c["positions"]), "positions")
        return
    c = json.loads(a.cohort.read_text(encoding="utf-8"))
    if a.cmd == "plan" or not a.run:
        print(json.dumps(budget(c), indent=2))
        if a.cmd != "plan":
            print("Dry run: no engines started. Add --run to execute.")
        return
    if a.workers < 1:
        p.error("Positive worker count required")
    if a.cmd == "run":
        run(c, a.build.resolve(), a.out, a.workers, a.timeout, a.limit, a.max_tasks)
    else:
        calibrate(c, a.build.resolve(), a.out, a.workers, a.timeout)


if __name__ == "__main__":
    main()
