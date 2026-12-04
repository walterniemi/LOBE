#!/usr/bin/env python3
"""RD-001 Phase B: small falsification probes on the frozen confirmation binaries (discovery only).

  verify   sha256 of every frozen exe + NNUE against CIA-001/confirmation-freeze.json; refuse if other engines run
  bench    B1: `bench 32 1 100000 default nodes` signature per binary, compared with S000 (build-gate method)
  depth    B2: S000 vs DEFER at fixed depths on positions; nodes-to-depth and best-move agreement
  diverge  B3: 100K-node root move of every frozen candidate vs S000 on positions

Positions: the CMRA diagnostic positions that are NOT in the CIA-001 124 cohort. Never cmra-holdout.epd.
Engines start only with --run. Reuses cia001.Engine (UCI handling; ucinewgame + Clear Hash before every
search) and parse_info, and verified_patch.bench_signature. Every engine is closed at the end.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP / "CIA-001"))
sys.path.insert(0, str(EXP / "CMRA-QUARTET"))
sys.path.insert(0, str(EXP))
sys.dont_write_bytecode = True
import chess  # noqa: E402
from cia001 import Engine, parse_info  # noqa: E402
from verified_patch import bench_signature  # noqa: E402

NET = "nn-1a298aa575a0.nnue"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
S000_BENCH = 4902906


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def others_running():
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.lower()
    return [line.split(",")[0].strip('"') for line in out.splitlines() if line.startswith('"stockfish')]


def frozen(freeze_path, frozen_dir):
    """{name: exe path}, after verifying every exe and NNUE hash."""
    f = json.loads(freeze_path.read_text(encoding="utf-8"))
    if f["network_sha256"] != NET_SHA:
        raise RuntimeError("Unexpected network in freeze record")
    paths = {}
    for name, c in f["candidates"].items():
        exe = (frozen_dir / c["frozen_executable"]).resolve()
        if sha256(exe) != c["sha256"] or sha256(exe.parent / NET) != NET_SHA:
            raise RuntimeError("Frozen binary or network changed: " + name)
        paths[name] = exe
    return paths, sha256(freeze_path)


def positions(diag_epd, cohort_json):
    excluded = {r["position"] for r in json.loads(cohort_json.read_text(encoding="utf-8"))["positions"]}
    lines = [x.strip() for x in diag_epd.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = []
    for i, epd in enumerate(lines):
        if i in excluded:
            continue
        board = chess.Board(" ".join(epd.split()[:4]) + " 0 1")
        rows.append({"position": i, "fen": board.fen()})
    return rows


class Probe(Engine):
    def depth_search(self, fen, depth):
        self.send("ucinewgame")
        self.send("setoption name Clear Hash")
        self.send("isready")
        self.until("readyok")
        self.send("position fen " + fen)
        started = time.monotonic()
        self.send(f"go depth {depth}")
        lines = self.until("bestmove ")
        infos = [x for x in map(parse_info, lines) if x]
        move = lines[-1].split()[1]
        if not infos or chess.Move.from_uci(move) not in chess.Board(fen).legal_moves:
            raise RuntimeError("No score or illegal move")
        return {"move": move, "requested_depth": depth, "final": infos[-1],
                "wall_seconds": round(time.monotonic() - started, 4)}


class Pool:
    """One persistent engine of a single binary per worker thread; all closed by close()."""

    def __init__(self, exe, timeout):
        self.exe, self.timeout = exe, timeout
        self.local, self.live, self.guard = threading.local(), [], threading.Lock()

    def engine(self):
        e = getattr(self.local, "engine", None)
        if e is None:
            e = self.local.engine = Probe(self.exe, self.timeout)
            with self.guard:
                self.live.append(e)
        return e

    def close(self):
        for e in self.live:
            e.close()


def run_tasks(tasks, paths, search, workers, timeout, log_path):
    """Run tasks binary by binary (at most `workers` engine processes alive); resumable checkpoint."""
    done = {}
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["key"]] = r
    print(f"{len(done)} saved, {sum(t['key'] not in done for t in tasks)} to run", flush=True)
    lock = threading.Lock()
    started = time.monotonic()
    with log_path.open("a", encoding="utf-8", newline="\n") as log:
        for name in sorted({t["engine"] for t in tasks}):
            todo = [t for t in tasks if t["engine"] == name and t["key"] not in done]
            if not todo:
                continue
            pool = Pool(paths[name], timeout)

            def one(t):
                r = {**t, **search(pool.engine(), t)}
                with lock:
                    log.write(json.dumps(r) + "\n")
                    log.flush()
                    done[t["key"]] = r

            try:
                with ThreadPoolExecutor(workers) as ex:
                    list(ex.map(one, todo))
            finally:
                pool.close()
            print(f"  {name} done; {len(done)}/{len(tasks)} {time.monotonic() - started:.0f}s", flush=True)
    return done


def guard_and_identity(a, out, extra):
    running = others_running()
    if running:
        raise SystemExit(f"Refusing: {len(running)} stockfish processes already running")
    paths, freeze_sha = frozen(a.freeze, a.frozen_dir)
    out.mkdir(parents=True, exist_ok=True)
    identity = {"freeze_sha256": freeze_sha, "frozen_dir": str(a.frozen_dir), "threads": 1, "hash_mb": 32,
                "use": "RD-001 discovery probe; not confirmation", **extra}
    marker = out / "identity.json"
    if marker.exists() and json.loads(marker.read_text()) != identity:
        raise SystemExit("Identity mismatch; use a new output directory")
    marker.write_text(json.dumps(identity, indent=1))
    return paths


def cmd_bench(a):
    out = a.out / "B1-bench"
    paths = guard_and_identity(a, out, {"test": "B1", "command": "bench 32 1 100000 default nodes"})

    def one(name):
        log = out / f"{name}.log"
        with log.open("w", encoding="utf-8") as f:
            subprocess.run([str(paths[name]), "bench", "32", "1", "100000", "default", "nodes"],
                           cwd=paths[name].parent, stdout=f, stderr=subprocess.STDOUT, timeout=900, check=True)
        return name, bench_signature(log)

    with ThreadPoolExecutor(min(a.workers, len(paths))) as ex:
        sig = dict(ex.map(one, paths))
    base_nodes, base_rows = sig["S000"]
    report = {}
    for name, (nodes, rows) in sig.items():
        diff = sum(r["infos"] != b["infos"] for r, b in zip(rows, base_rows))
        bm = sum(r["bestmoves"] != b["bestmoves"] for r, b in zip(rows, base_rows))
        report[name] = {"nodes": nodes, "positions": len(rows), "different_positions": diff,
                        "bestmove_ponder_differences": bm, "identical_to_S000": diff == 0 and nodes == base_nodes}
        print(f"{name:14} nodes {nodes} differing positions {diff}/{len(rows)} bestmove diffs {bm}", flush=True)
    ok = base_nodes == S000_BENCH
    report["_checks"] = {"S000_matches_build_gate_4902906": ok}
    (out / "report.json").write_text(json.dumps(report, indent=1))
    if not ok:
        raise SystemExit("S000 bench signature differs from the build gate")


def cmd_depth(a):
    rows = positions(a.positions, a.cohort)
    depths = [int(x) for x in a.depths.split(",")]
    out = a.out / "B2-defer-depth"
    paths = guard_and_identity(a, out, {"test": "B2", "engines": ["S000", "DEFER"], "depths": depths,
                                        "positions": [r["position"] for r in rows]})
    tasks = [{"key": f"{e}|{r['position']}|{d}", "engine": e, "position": r["position"], "fen": r["fen"], "depth": d}
             for d in depths for r in rows for e in ("S000", "DEFER")]
    done = run_tasks(tasks, paths, lambda eng, t: eng.depth_search(t["fen"], t["depth"]),
                     a.workers, a.timeout, out / "records.jsonl")
    summary = {}
    for d in depths:
        s = [done[f"S000|{r['position']}|{d}"] for r in rows]
        x = [done[f"DEFER|{r['position']}|{d}"] for r in rows]
        ratios = sorted(xi["final"]["nodes"] / si["final"]["nodes"] for si, xi in zip(s, x))
        summary[str(d)] = {
            "positions": len(rows),
            "S000_total_nodes": sum(v["final"]["nodes"] for v in s),
            "DEFER_total_nodes": sum(v["final"]["nodes"] for v in x),
            "total_ratio": sum(v["final"]["nodes"] for v in x) / sum(v["final"]["nodes"] for v in s),
            "median_ratio": ratios[len(ratios) // 2],
            "geomean_ratio": math.exp(sum(map(math.log, ratios)) / len(ratios)),
            "positions_fewer_nodes": sum(r < 1 for r in ratios),
            "same_bestmove": sum(si["move"] == xi["move"] for si, xi in zip(s, x)),
            "identical_search": sum(si["final"]["nodes"] == xi["final"]["nodes"] and si["move"] == xi["move"]
                                    for si, xi in zip(s, x))}
        print(d, json.dumps(summary[str(d)]), flush=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))


def cmd_diverge(a):
    rows = positions(a.positions, a.cohort)
    names = sorted(a.engines.split(",")) if a.engines else sorted(paths_names(a))
    out = a.out / ("B3-divergence-100k" if a.nodes == 100000 and not a.engines else f"B3-divergence-{a.nodes}")
    paths = guard_and_identity(a, out, {"test": "B3", "engines": names, "nodes": a.nodes,
                                        "positions": [r["position"] for r in rows]})
    paths = {k: v for k, v in paths.items() if k in names}
    tasks = [{"key": f"{e}|{r['position']}", "engine": e, "position": r["position"], "fen": r["fen"]}
             for e in sorted(paths) for r in rows]
    done = run_tasks(tasks, paths, lambda eng, t: eng.evaluate(t["fen"], a.nodes),
                     a.workers, a.timeout, out / "records.jsonl")
    if "S000" not in paths:  # control run (e.g. S000 at another budget): compare offline with B3's records
        return
    base = {r["position"]: done[f"S000|{r['position']}"] for r in rows}
    summary = {}
    for e in sorted(paths):
        recs = [done[f"{e}|{r['position']}"] for r in rows]
        summary[e] = {
            "positions": len(rows),
            "differs_from_S000": sum(x["move"] != base[x["position"]]["move"] for x in recs),
            "identical_search_to_S000": sum(x["move"] == base[x["position"]]["move"]
                                            and x["final"]["pv"] == base[x["position"]]["final"]["pv"]
                                            and x["final"]["depth"] == base[x["position"]]["final"]["depth"]
                                            for x in recs),
            "mean_depth": sum(x["final"]["depth"] for x in recs) / len(recs),
            "mean_seldepth": sum(x["final"]["seldepth"] for x in recs) / len(recs),
            "mean_reported_nodes": sum(x["final"]["nodes"] for x in recs) / len(recs)}
        print(f"{e:14} {json.dumps(summary[e])}", flush=True)
    names = sorted(paths)
    agreement = {f"{u}~{v}": sum(done[f"{u}|{r['position']}"]["move"] == done[f"{v}|{r['position']}"]["move"]
                                 for r in rows) for i, u in enumerate(names) for v in names[i + 1:]}
    (out / "summary.json").write_text(json.dumps({"per_engine": summary, "pairwise_same_move": agreement}, indent=1))


def paths_names(a):
    return json.loads(a.freeze.read_text(encoding="utf-8"))["candidates"].keys()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["verify", "bench", "depth", "diverge"])
    p.add_argument("--freeze", type=Path, default=EXP / "CIA-001" / "confirmation-freeze.json")
    p.add_argument("--frozen-dir", type=Path, required=True)
    p.add_argument("--positions", type=Path, help="cmra-diagnostic.epd")
    p.add_argument("--cohort", type=Path, default=EXP / "CIA-001" / "cohort-124.json")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--timeout", type=float, default=600)
    p.add_argument("--depths", default="12,16")
    p.add_argument("--nodes", type=int, default=100000)
    p.add_argument("--engines", help="comma-separated subset of frozen names (diverge only)")
    p.add_argument("--run", action="store_true", help="actually start engines")
    a = p.parse_args()
    if a.cmd == "verify" or not a.run:
        paths, fsha = frozen(a.freeze, a.frozen_dir)
        print("verified", len(paths), "frozen binaries; freeze sha256", fsha[:16])
        print("other stockfish processes:", others_running() or "none")
        if a.positions:
            print("positions", len(positions(a.positions, a.cohort)))
        if a.cmd != "verify":
            print("Dry run: add --run to start engines.")
        return
    {"bench": cmd_bench, "depth": cmd_depth, "diverge": cmd_diverge}[a.cmd](a)


if __name__ == "__main__":
    main()
