#!/usr/bin/env python3
"""Build isolated economic RFC candidates, enforce parity, then run interleaved benches."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
PIN = "99cbdc174bba11581872255d325dc29d6fdb663b"
PREFIX = "Stockfish2LOBE/engine"
NET = "nn-1a298aa575a0.nnue"
II = "5d1f9e81436012399c8b08b9fa299bb2d5a57967"
FLAGS = {"S000": "", "OFF": "", "II_LIVE": "-DLOBE_RFC_LIVE"}
CANDIDATES = ("E0", "E4", "E8", "MEMO")
THRESHOLDS = {"E0": 0, "E4": 4, "E8": 8, "MEMO": 4}
for name in CANDIDATES:
    flags = f"-DLOBE_RFC_LIVE -DLOBE_RFC_ECON -DLOBE_RFC_BYPASS={THRESHOLDS[name]}"
    if name == "MEMO":
        flags += " -DLOBE_RFC_MEMO"
    FLAGS[name] = flags
    FLAGS["VERIFY_" + name] = flags + " -DLOBE_RFC_VERIFY"
TIMED = ("OFF", "II_LIVE") + CANDIDATES

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])

def run(cmd, cwd, log, timeout):
    start = time.perf_counter()
    with log.open("wb") as fp:
        proc = subprocess.run(cmd, cwd=cwd, stdout=fp, stderr=subprocess.STDOUT,
                              timeout=timeout, check=False)
    if proc.returncode:
        raise RuntimeError(f"Command failed ({proc.returncode}): {log}")
    return (time.perf_counter() - start) * 1000

def unpack(rev, directory):
    data = git("archive", "--format=zip", rev, PREFIX)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            p = Path(info.filename)
            if p.is_absolute() or ".." in p.parts:
                raise RuntimeError("Unsafe archive path")
            z.extract(info, directory)
            mode = (info.external_attr >> 16) & 0o777
            if os.name != "nt" and mode:
                (directory / p).chmod(mode)

def signature(log):
    text = log.read_text(encoding="utf-8", errors="replace")
    if "LOBE_RFC_MISMATCH" in text:
        raise RuntimeError(f"RFC mismatch: {log}")
    def number(label):
        values = re.findall(r"^" + label + r"\s*:\s*(\d+)\s*$", text, re.M)
        if len(values) != 1:
            raise RuntimeError(f"Expected one {label}: {log}")
        return int(values[0])
    nodes = number("Nodes searched")
    elapsed = number(r"Total time \(ms\)")
    nps = number("Nodes/second")
    positions = re.findall(r"^Position:\s+\d+/\d+\s+\(.+\)\s*$", text, re.M)
    moves = re.findall(r"^bestmove\s+.+$", text, re.M)
    # Retain scores, bounds, depth, seldepth, nodes, hashfull and PV; remove timing fields.
    infos = [re.sub(r"\b(?:time|nps)\s+\d+\s*", "", line).strip()
             for line in text.splitlines() if line.startswith("info depth ") and " score " in line]
    if not positions or len(moves) != len(positions) or not infos:
        raise RuntimeError(f"Incomplete per-position UCI evidence: {log}")
    return {"nodes": nodes, "ms": elapsed, "nps": nps,
            "positions": positions, "bestmoves": moves, "infos": infos}

def compare(a, b, label):
    for key in ("nodes", "positions", "bestmoves", "infos"):
        if a[key] != b[key]:
            raise RuntimeError(f"Parity failure {label}: {key}; inspect raw logs")

def audit(log):
    text = log.read_text(encoding="utf-8", errors="replace")
    summaries = re.findall(r"^LOBE_RFC_VERIFY (.+)$", text, re.M)
    totals = {}
    for row in summaries:
        for k, v in re.findall(r"(\w+)=(\d+)", row):
            totals[k] = totals.get(k, 0) + int(v)
    if not totals.get("checked") or totals["checked"] != sum(totals.get(x, 0) for x in ("zero","delta","rebuild","fallback","bypass")):
        raise RuntimeError(f"Missing or incomplete coordinate verification: {log}")
    if totals.get("fallback"):
        raise RuntimeError(f"Unexpected fallback: {log}")
    active = {}
    for count, freq in re.findall(r"^LOBE_RFC_ACTIVE (\d+) (\d+)$", text, re.M):
        active[int(count)] = active.get(int(count), 0) + int(freq)
    if sum(active.values()) != totals["checked"] or sum(k*v for k,v in active.items()) != totals["original_vectors"]:
        raise RuntimeError(f"Histogram conservation failure: {log}")
    if not 0 <= totals.get("retained",0) <= totals.get("bypass",0):
        raise RuntimeError(f"Retained count invalid: {log}")
    if totals["applied_vectors"] > totals["original_vectors"]:
        raise RuntimeError(f"Applied vectors exceed original: {log}")
    return totals, active

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net", required=True, type=Path, help="Existing original nn-1a298aa575a0.nnue")
    p.add_argument("--out", required=True, type=Path, help="New directory outside the repository")
    p.add_argument("--make", default="make", help="make or mingw32-make executable")
    p.add_argument("--arch", default="native")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--hash", type=int, default=32)
    p.add_argument("--reps", type=int, default=6, help="Timing repetitions per candidate and workload; 1..20 (6 balances rotation)")
    p.add_argument("--timeout", type=int, default=1800, help="Per subprocess seconds")
    a = p.parse_args()
    if not 1 <= a.reps <= 20 or a.jobs < 1 or a.hash < 1 or a.timeout < 1:
        p.error("invalid run bounds")
    net, out = a.net.resolve(), a.out.resolve()
    if not net.is_file() or not sha(net).startswith("1a298aa575a0"):
        p.error("NNUE file missing or SHA-256 prefix does not match pinned asset")
    if out == ROOT or ROOT in out.parents or out.exists():
        p.error("--out must be a new directory outside LOBE")
    head = git("rev-parse", "HEAD").decode().strip()
    # Run only a committed candidate; uncommitted source is intentionally excluded.
    git("cat-file", "-e", head + ":" + PREFIX + "/src/nnue/lobe_rfc_econ.h")
    out.mkdir(parents=True)
    logs = out / "logs"
    logs.mkdir()
    meta = {"status":"started", "source":head, "baseline":PIN, "increment_ii":II, "net_sha256":sha(net),
            "flags":FLAGS, "arch":a.arch, "jobs":a.jobs, "hash_mib":a.hash,
            "threads":1, "reps":a.reps, "builds":{}, "gates":{}, "timing":[]}
    def save():
        (logs / "manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    save()
    binaries = {}
    try:
        for name, flags in FLAGS.items():
            d = out / name
            d.mkdir()
            revision = PIN if name == "S000" else II if name == "II_LIVE" else head
            unpack(revision, d)
            src = d / PREFIX / "src"
            shutil.copy2(net, src / NET)
            command = [a.make, f"-j{a.jobs}", "build", f"ARCH={a.arch}", f"EXTRACXXFLAGS={flags}"]
            print("Building", name, flush=True)
            run(command, src, logs / f"{name}-build.log", a.timeout)
            if sha(src / NET) != meta["net_sha256"]:
                raise RuntimeError("NNUE changed during build")
            exe = src / ("stockfish.exe" if os.name == "nt" else "stockfish")
            if not exe.is_file():
                raise RuntimeError(f"Missing executable {exe}")
            binaries[name] = exe
            meta["builds"][name] = {"sha256":sha(exe), "command":command, "revision":revision}
            save()
        workloads = {"D13":[str(a.hash),"1","13","default","depth"],
                     "N100K":[str(a.hash),"1","100000","default","nodes"]}
        # Perft start position is separate; bench perft prints no normal bestmove.
        for name, exe in binaries.items():
            log = logs / f"{name}-perft.log"
            run([str(exe), "go", "perft", "4"], exe.parent, log, a.timeout)
            if not re.search(r"Nodes searched:\s*197281\b", log.read_text(errors="replace")):
                raise RuntimeError(f"Perft4 failed: {log}")
        for workload, args in workloads.items():
            control = None
            for name, exe in binaries.items():
                print("Parity", workload, name, flush=True)
                log = logs / f"{name}-{workload}-gate.log"
                run([str(exe),"bench",*args], exe.parent, log, a.timeout)
                result = signature(log)
                if control is None:
                    control = result
                else:
                    compare(control, result, f"{name} {workload}")
                meta["gates"][f"{name}-{workload}"] = {
                    k:result[k] for k in ("nodes","ms","nps")}
                if name.startswith("VERIFY"):
                    totals, hist = audit(log)
                    candidate = name[len("VERIFY_"):]
                    threshold = THRESHOLDS[candidate]
                    if totals.get("bypass",0) != sum(v for k,v in hist.items() if k <= threshold):
                        raise RuntimeError(f"Bypass conservation failed: {log}")
                    if totals.get("bypass_vectors",0) != sum(k*v for k,v in hist.items() if k <= threshold):
                        raise RuntimeError(f"Bypass vector conservation failed: {log}")
                    if candidate == "MEMO" and totals.get("delta"):
                        raise RuntimeError(f"MEMO performed a delta: {log}")
                    meta["gates"][f"{name}-{workload}"]["audit"] = totals
                    meta["gates"][f"{name}-{workload}"]["active_histogram"] = hist
                save()
        # All workloads must pass before timing. Compare each timing run to its own S000 gate.
        for workload, args in workloads.items():
            control = signature(logs / f"S000-{workload}-gate.log")
            order = list(TIMED)
            for rep in range(a.reps):
                shift = rep % len(order)
                for name in order[shift:]+order[:shift]:
                    exe = binaries[name]
                    log = logs / f"{name}-{workload}-timing-{rep+1:02}.log"
                    host_ms = run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                    result = signature(log)
                    compare(control,result,f"timing {name} {workload} {rep+1}")
                    meta["timing"].append({"workload":workload,"rep":rep+1,"build":name,
                                          "host_ms":host_ms,**{k:result[k] for k in ("nodes","ms","nps")}})
                    save()
        meta["summary"] = {}
        for work in workloads:
            rows = [x for x in meta["timing"] if x["workload"] == work]
            med = {n:statistics.median(x["nps"] for x in rows if x["build"]==n)
                   for n in TIMED}
            paired = {n:[] for n in TIMED if n != "OFF"}
            for rep in range(1,a.reps+1):
                group = {x["build"]:x["nps"] for x in rows if x["rep"]==rep}
                for n in paired:
                    paired[n].append(100*(group[n]/group["OFF"]-1))
            meta["summary"][work] = {"median_nps":med,
                "percent_vs_off":{n:100*(med[n]/med["OFF"]-1) for n in paired},
                "paired_percent_vs_off":paired,
                "median_paired_percent_vs_off":{n:statistics.median(v) for n,v in paired.items()}}
        meta["status"] = "completed"
        print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"] = "failed"
        meta["error"] = str(e)
        raise
    finally:
        save()
        archive = shutil.make_archive(str(out / "S016-RFC-econ-results"),"zip",logs)
        print("Evidence archive:",archive,flush=True)

if __name__ == "__main__":
    main()
