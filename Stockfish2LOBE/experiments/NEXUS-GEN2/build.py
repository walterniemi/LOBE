#!/usr/bin/env python3
"""Build and verify the NEXUS-GEN2 engines from the identical pristine source."""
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
ARMS = ("CONTROL", "LOBE-09-RESERVE", "LOBE-10-CONTEXT", "LOBE-11-DISSENT", "LOBE-12-FUSION")
VERIFY = "FUSION-VERIFY"
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from verified_patch import init_isolated, apply_verified, verify_after_build, search_gate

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
    for path in [Path(__file__), HERE.parent / "verified_patch.py", *[HERE / x / "engine.patch" for x in ARMS[1:]]]:
        rel = path.resolve().relative_to(REPO).as_posix()
        if path.read_bytes().replace(b"\r\n", b"\n") != git("show", head + ":" + rel):
            raise RuntimeError("Uncommitted experiment file: " + rel)
    archive = git("archive", "--format=zip", BASE, PREFIX)
    out.mkdir(parents=True)
    logs = out / "logs"
    logs.mkdir()
    manifest = dict(schema="nexus-gen2-build-v1", status="building", source=BASE,
                    experiment_commit=head, network_sha256=NET_SHA, architecture=a.arch,
                    builds={}, patch_verification="isolated-content-roundtrip-v1")
    def save():
        (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    save()
    perft = None
    try:
        for arm in (*ARMS, VERIFY):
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
                patch = HERE / ("LOBE-12-FUSION" if arm == VERIFY else arm) / "engine.patch"
                patch_hash = sha(patch)
                patch_copy = work / "engine.patch"
                patch_copy.write_bytes(patch.read_bytes().replace(b"\r\n", b"\n"))
                source_verification = apply_verified(work, PREFIX, patch_copy, logs, arm, a.timeout)
            shutil.copy2(net, src / NET)
            cmd = [a.make, "-j" + str(a.jobs), "build", "ARCH=" + a.arch]
            if arm in ("LOBE-12-FUSION", VERIFY):
                flags = "-DLOBE_FLA_T=1" + (" -DLOBE_FLA_VERIFY" if arm == VERIFY else "")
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
        # FUSION must match control at fixed depth and nodes. Verify every fused
        # checkpoint in a separately compiled executable; never race that binary.
        gates = {}
        for label, args in {"D13": ["32","1","13","default","depth"],
                            "N100K": ["32","1","100000","default","nodes"]}.items():
            control = None
            for arm in ("CONTROL", "LOBE-12-FUSION", VERIFY):
                exe = out / manifest["builds"][arm]["executable"]
                log = logs / (arm + "-" + label + "-gate.log")
                print("Parity", arm, label, flush=True)
                run([str(exe), "bench", *args], exe.parent, log, a.timeout)
                raw = log.read_text(encoding="utf-8", errors="replace")
                if "LOBE_FLA_MISMATCH" in raw:
                    raise RuntimeError("FUSION mismatch: " + str(log))
                totals = re.findall(r"^Nodes searched\s*:\s*(\d+)\s*$", raw, re.M)
                positions = re.findall(r"^Position:\s+\d+/\d+\s+\(.+\)\s*$", raw, re.M)
                moves = re.findall(r"^bestmove\s+.+$", raw, re.M)
                infos = [re.sub(r"\b(?:time|nps|hashfull)\s+\d+\s*", "", line).strip()
                         for line in raw.splitlines() if line.startswith("info depth ") and " score " in line]
                if len(totals) != 1 or not positions or len(moves) != len(positions) or not infos:
                    raise RuntimeError("Incomplete parity evidence: " + str(log))
                signature = (totals, positions, moves, infos)
                if control is None:
                    control = signature
                elif signature != control:
                    raise RuntimeError("FUSION search parity failed: " + str(log))
                row = {"nodes": int(totals[0]), "positions": len(positions), "log_sha256": sha(log)}
                if arm == VERIFY:
                    counts = [tuple(map(int, x)) for x in re.findall(
                        r"^LOBE_FLA_TILE kind=(\d+) length=(\d+) attempted=(\d+) fused=(\d+) checkpoints=(\d+)\s*$", raw, re.M)]
                    if not counts or not sum(x[3] for x in counts):
                        raise RuntimeError("No verified fusion activation: " + str(log))
                    if any(k != 2 or n != 2 or f > a or c != f*4 for k,n,a,f,c in counts):
                        raise RuntimeError("Invalid fusion audit: " + str(log))
                    row["verified_checkpoints"] = sum(x[4] for x in counts)
                gates[arm + "-" + label] = row
            manifest["fusion_gates"] = gates
            save()
        manifest["fusion_verification"] = manifest["builds"].pop(VERIFY)
        manifest["search_gates"] = search_gate(out, manifest, logs, ARMS[:-1], run, a.timeout)
        manifest["status"] = "verified_builds"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = str(exc)
        raise
    finally:
        save()
    print("All five competitive builds, verification build and perft splits passed:", out, flush=True)

if __name__ == "__main__":
    main()
