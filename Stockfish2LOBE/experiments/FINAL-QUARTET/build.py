#!/usr/bin/env python3
"""Build and verify the FINAL-QUARTET engines from the identical pristine source."""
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
ARMS = ("CONTROL", "LOBE-13-TRINITY", "LOBE-14-GRADIENT", "LOBE-15-SENTINEL", "LOBE-16-PRISM")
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
    p.add_argument("--audit", action="store_true", help="Diagnostic binaries; not for Elo or NPS races")
    p.add_argument("--ablation", action="store_true", help="Build TRINITY masks 0 through 6 alongside full quartet")
    a = p.parse_args()
    arms = ARMS + (tuple(f"TRINITY-MASK-{m}" for m in range(7)) if a.ablation else ())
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
    manifest = dict(schema="final-quartet-build-v1", status="building", source=BASE,
                    experiment_commit=head, network_sha256=NET_SHA, architecture=a.arch,
                    builds={}, patch_verification="isolated-content-roundtrip-v1", audit=a.audit, ablation=a.ablation)
    def save():
        (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    save()
    perft = None
    try:
        for arm in arms:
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
                patch = HERE / ("LOBE-13-TRINITY" if arm.startswith("TRINITY-MASK-") else arm) / "engine.patch"
                patch_hash = sha(patch)
                patch_copy = work / "engine.patch"
                patch_copy.write_bytes(patch.read_bytes().replace(b"\r\n", b"\n"))
                source_verification = apply_verified(work, PREFIX, patch_copy, logs, arm, a.timeout)
            shutil.copy2(net, src / NET)
            cmd = [a.make, "-j" + str(a.jobs), "build", "ARCH=" + a.arch]
            flags = []
            if a.audit and arm != "CONTROL":
                flags.append("-DLOBE_FINAL_AUDIT")
            if arm.startswith("TRINITY-MASK-"):
                flags.append("-DLOBE_TRINITY_MASK=" + arm.rsplit("-",1)[1])
            if flags:
                cmd.append("EXTRACXXFLAGS=" + " ".join(flags))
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
        manifest["search_gates"] = search_gate(out, manifest, logs, arms, run, a.timeout)
        if a.ablation and not manifest["search_gates"]["TRINITY-MASK-0"]["identical"]:
            raise RuntimeError("TRINITY mask zero must match pristine control")
        if a.audit:
            manifest["audit_logs"] = {}
            for arm in arms[1:]:
                raw = (logs / (arm + "-direct-N100K.log")).read_text(errors="replace")
                manifest["audit_logs"][arm] = [line for line in raw.splitlines()
                                               if line.startswith("LOBE_FINAL_AUDIT ")]
            if any(not lines for arm, lines in manifest["audit_logs"].items()
                   if arm != "TRINITY-MASK-0"):
                raise RuntimeError("Missing diagnostic counter output")
        manifest["status"] = "verified_builds"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = str(exc)
        raise
    finally:
        save()
    print("All requested builds and perft splits passed:", out, flush=True)

if __name__ == "__main__":
    main()
