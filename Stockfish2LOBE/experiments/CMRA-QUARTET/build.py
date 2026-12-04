#!/usr/bin/env python3
"""Build and verify the CMRA-QUARTET engines from the identical pristine source."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

BASE = "99cbdc174bba11581872255d325dc29d6fdb663b"
PREFIX = "Stockfish2LOBE/engine"
NET = "nn-1a298aa575a0.nnue"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
ARMS = ("CONTROL", "LOBE-13-CREDIT", "LOBE-14-MIRROR", "LOBE-15-REBOUND", "LOBE-16-ANCHOR")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from verified_patch import init_isolated, apply_verified, verify_after_build, search_gate, bench_signature

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for data in iter(lambda: f.read(1024*1024), b""):
            h.update(data)
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])

def run(cmd, cwd, log, timeout):
    with log.open("wb") as f:
        subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                       check=True, timeout=timeout)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--make", default="make")
    p.add_argument("--arch", default="native")
    p.add_argument("--cxx", default="g++")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--timeout", type=int, default=1800)
    a = p.parse_args()
    out, net = a.out.resolve(), a.net.resolve()
    if out.exists() or REPO == out or REPO in out.parents:
        p.error("Use a NEW output directory outside the repository")
    if not net.is_file() or sha(net) != NET_SHA:
        p.error("Exact pinned NNUE network required")
    if min(a.jobs, a.timeout) <= 0:
        p.error("jobs and timeout must be positive")
    # Refuse uncommitted changes to this runner or the patches.
    head = git("rev-parse", "HEAD").decode().strip()
    for path in [Path(__file__), HERE / "lobe_cmra.h", HERE / "test_policy.cpp", HERE.parent / "verified_patch.py", *[HERE / x / "engine.patch" for x in ARMS[1:]]]:
        rel = path.resolve().relative_to(REPO).as_posix()
        if path.read_bytes().replace(b"\r\n", b"\n") != git("show", head + ":" + rel):
            raise RuntimeError("Uncommitted experiment file: " + rel)
    archive = git("archive", "--format=zip", BASE, PREFIX)
    out.mkdir(parents=True)
    logs = out / "logs"
    logs.mkdir()
    manifest = dict(schema="cmra-quartet-build-v1", status="building", source=BASE,
                    experiment_commit=head, network_sha256=NET_SHA, architecture=a.arch,
                    builds={}, patch_verification="isolated-content-roundtrip-v1")
    def save():
        (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    save()
    perft = None
    try:
        test_exe = out / ("test_policy.exe" if os.name == "nt" else "test_policy")
        run([a.cxx, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
             str(HERE/"test_policy.cpp"), "-o", str(test_exe)],
            out, logs/"policy-compile.log", a.timeout)
        run([str(test_exe)], out, logs/"policy-test.log", a.timeout)
        manifest["policy_test_sha256"] = sha(logs/"policy-test.log")
        specs = [(arm, arm, "") for arm in ARMS]
        specs += [(arm+"-DIAG", arm, "-DLOBE_CMRA_DIAG") for arm in ARMS[1:]]
        specs += [(arm+"-OFF", arm, "-DLOBE_CMRA_OFF") for arm in ARMS[1:]]
        for arm, policy, flags in specs:
            print("Building", arm, flush=True)
            work = out / arm
            work.mkdir()
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                z.extractall(work)
            src = work / PREFIX / "src"
            init_isolated(work, logs, arm, a.timeout)
            patch_hash = None
            source_verification = {"roundtrip_verified": True, "targets": {}}
            if arm != "CONTROL":
                patch = HERE / policy / "engine.patch"
                patch_hash = sha(patch)
                patch_copy = work / "engine.patch"
                patch_copy.write_bytes(patch.read_bytes().replace(b"\r\n", b"\n"))
                source_verification = apply_verified(work, PREFIX, patch_copy, logs, arm, a.timeout)
            shutil.copy2(net, src / NET)
            cmd = [a.make, "-j" + str(a.jobs), "build", "ARCH=" + a.arch]
            if flags:
                cmd.append("EXTRACXXFLAGS=" + flags)
            run(cmd, src, logs / (arm + "-build.log"), a.timeout)
            verify_after_build(work, source_verification)
            exe = src / ("stockfish.exe" if os.name == "nt" else "stockfish")
            if sha(src / NET) != NET_SHA:
                raise RuntimeError("Network changed: " + arm)
            log = logs / (arm + "-perft.log")
            run([str(exe), "go", "perft", "4"], src, log, a.timeout)
            raw = log.read_text(errors="replace")
            split = sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$", raw, re.M))
            if len(split) != 20 or sum(int(n) for _, n in split) != 197281:
                raise RuntimeError("Perft4 failed: " + arm)
            if perft is None:
                perft = split
            elif split != perft:
                raise RuntimeError("Perft4 split differs: " + arm)
            manifest["builds"][arm] = dict(executable=str(exe.relative_to(out)),
                sha256=sha(exe), patch_sha256=patch_hash, perft4=197281, command=cmd,
                source_verification=source_verification)
            save()
        manifest["search_gates"] = search_gate(out, manifest, logs, ARMS, run, a.timeout)
        # Match OFF to pristine S000; match DIAG to the corresponding racing binary.
        # Use fixed-node signatures including all recorded score/depth/node/PV lines.
        signatures = {}
        gates = {}
        for arm, policy, flags in specs:
            log = logs/(arm+"-direct-N100K.log")
            exe = out/manifest["builds"][arm]["executable"]
            if not log.exists():
                run([str(exe), "bench", "32", "1", "100000", "default", "nodes"],
                    exe.parent, log, a.timeout)
            signatures[arm] = bench_signature(log)
            if arm.endswith("-OFF"):
                if signatures[arm] != signatures["CONTROL"]:
                    raise RuntimeError("Disabled policy parity failure: "+arm)
                gates[arm] = {"parity": True}
            if arm.endswith("-DIAG"):
                if signatures[arm] != signatures[policy]:
                    raise RuntimeError("Diagnostic instrumentation parity failure: "+arm)
                rows = [dict(re.findall(r"(\\w+)=(\\d+)", line)) for line in
                        log.read_text(errors="replace").splitlines() if line.startswith("CMRA ")]
                if not rows or any("applied" not in row for row in rows):
                    raise RuntimeError("Missing intervention counters: "+arm)
                gates[arm] = {"parity": True, "bench_applied": sum(int(r["applied"]) for r in rows),
                              "bench_positions_activated": sum(int(r["applied"])>0 for r in rows)}
        if len({manifest["builds"][x]["sha256"] for x in ARMS}) != len(ARMS):
            raise RuntimeError("Competitive executable fingerprints are not distinct")
        manifest["diagnostic_gates"] = gates
        manifest["diagnostics"] = {arm: manifest["builds"].pop(arm)
                                   for arm, _, flags in specs if flags}
        manifest["status"] = "verified_builds"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = str(exc)
        raise
    finally:
        save()
    print("Five competitive builds, eight diagnostic/disabled twins and parity gates passed:", out, flush=True)

if __name__ == "__main__":
    main()
