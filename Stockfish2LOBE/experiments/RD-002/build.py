#!/usr/bin/env python3
"""RD-002 Step A: build and gate the four enhanced models and their twins from pristine S000.

Builds CONTROL plus, for each model, seven twins: COMP, OFF, DIAG, PARENT, PARENT-DIAG, ADMIT, PLACEBO
(29 builds). Every patch is applied with the established isolated Git round-trip (verified_patch.py).
No engine games. Run from PowerShell (gcc's temporary directory must resolve; see RD-002 §10 notes).

Gates (all must pass; a failure stops the run and is recorded, never bypassed):
  header tests in 7 compile modes; zero compiler warnings; perft4 = 197281 with identical splits;
  bench `32 1 100000 default nodes` signatures (every info line and bestmove):
    CONTROL == frozen S000 (RD-001 B1 log)       M-OFF == CONTROL
    M-PARENT == frozen parent (RD-001 B1 log)    M-PARENT-DIAG == M-PARENT      M-DIAG == M-COMP
    M-ADMIT(p=65536) == M-COMP                   M-ADMIT(p=0) == zero target
    M-PLACEBO(rate=0) == zero target             (zero target: CONTROL; DISSENT-G3X: M-PARENT, Amendment A2)
    M-COMP differs from M-PARENT and CONTROL     competitive fingerprints distinct
  counter gates: G3P classified doses are all +1; G2I ord_errors == 0; list_overflow == 0.

The repository may hold these files uncommitted (the Research Director does not commit): provenance is the
SHA-256 of every input, recorded in the manifest, plus a byte copy of each input under <out>/inputs/.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(EXP / "CMRA-QUARTET"))
from verified_patch import init_isolated, apply_verified, verify_after_build, bench_signature  # noqa: E402
from build import BASE, PREFIX, NET, NET_SHA, sha, git, run  # noqa: E402  (CMRA-QUARTET helpers)

FROZEN_B1 = {"S000": "S000", "DISSENT-G3P": "DISSENT-GEN1", "DISSENT-G3X": "DISSENT-GEN2",
             "DEFER-G2I": "DEFER", "ANCHOR-G2P": "ANCHOR"}
MODELS = ("DISSENT-G3P", "DISSENT-G3X", "DEFER-G2I", "ANCHOR-G2P")
TWINS = {"COMP": "", "OFF": "-DLOBE_RD2_OFF", "DIAG": "-DLOBE_RD2_DIAG", "PARENT": "-DLOBE_RD2_PARENT",
         "PARENT-DIAG": "-DLOBE_RD2_PARENT -DLOBE_RD2_DIAG", "ADMIT": "-DLOBE_RD2_ADMIT",
         "PLACEBO": "-DLOBE_RD2_PLACEBO"}
TEST_MODES = ["", "-DLOBE_RD2_OFF", "-DLOBE_RD2_PARENT", "-DLOBE_RD2_PARENT -DLOBE_RD2_DIAG",
              "-DLOBE_RD2_DIAG", "-DLOBE_RD2_ADMIT", "-DLOBE_RD2_PLACEBO"]


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def counters(log):
    rows = [dict(re.findall(r"(\w+)=(\d+)", line)) for line in
            log.read_text(encoding="utf-8", errors="replace").splitlines() if line.startswith("RD2 ")]
    if not rows:
        raise RuntimeError("Missing RD2 counters: " + str(log))
    return {k: sum(int(r[k]) for r in rows) for k in rows[0]}


def same(a, b):
    return a[0] == b[0] and len(a[1]) == len(b[1]) and all(
        r["infos"] == s["infos"] and r["bestmoves"] == s["bestmoves"] for r, s in zip(a[1], b[1]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--net", required=True, type=Path)
    p.add_argument("--b1", required=True, type=Path, help="RD-001 B1-bench directory (frozen signatures)")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--make", default="make")
    p.add_argument("--cxx", default="g++")
    p.add_argument("--arch", default="native")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--timeout", type=int, default=1800)
    a = p.parse_args()
    out, net = a.out.resolve(), a.net.resolve()
    repo = EXP.parents[1]
    if out.exists() or repo == out or repo in out.parents:
        p.error("Use a NEW output directory outside the repository")
    if not net.is_file() or sha(net) != NET_SHA:
        p.error("Exact pinned NNUE network required")
    if "stockfish" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        p.error("Other stockfish processes are running; refusing to build and bench concurrently")

    inputs = [Path(__file__), HERE / "lobe_rd2.h", HERE / "test_rd2.cpp", EXP / "verified_patch.py",
              EXP / "CMRA-QUARTET" / "build.py", *[HERE / m / "engine.patch" for m in MODELS],
              *[a.b1 / f"{FROZEN_B1[k]}.log" for k in FROZEN_B1]]
    out.mkdir(parents=True)
    logs, snap = out / "logs", out / "inputs"
    logs.mkdir()
    snap.mkdir()
    for f in inputs:
        dest = snap / (f.parent.name + "__" + f.name)
        shutil.copy2(f, dest)
    manifest = dict(schema="rd002-build-v1", status="building", source=BASE, network_sha256=NET_SHA,
                    architecture=a.arch, repository_head=git("rev-parse", "HEAD").decode().strip(),
                    inputs={str(f.resolve()): sha(f) for f in inputs}, builds={}, gates={},
                    patch_verification="isolated-content-roundtrip-v1")

    def save():
        (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    save()
    try:
        # 1. Header tests in every compile mode.
        hdr_lf = lf(HERE / "lobe_rd2.h")
        tdir = out / "header-tests"
        tdir.mkdir()
        (tdir / "lobe_rd2.h").write_bytes(hdr_lf)
        (tdir / "test_rd2.cpp").write_bytes(lf(HERE / "test_rd2.cpp"))
        for i, mode in enumerate(TEST_MODES):
            exe = tdir / f"test_{i}.exe"
            run([a.cxx, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", *mode.split(), "-I", str(tdir),
                 str(tdir / "test_rd2.cpp"), "-o", str(exe)], tdir, logs / f"header-test-{i}-compile.log", a.timeout)
            run([str(exe)], tdir, logs / f"header-test-{i}.log", a.timeout)
            if "RD2 TESTS PASSED" not in (logs / f"header-test-{i}.log").read_text():
                raise RuntimeError("Header tests failed in mode " + (mode or "comp"))
        manifest["gates"]["header_tests"] = {"modes": len(TEST_MODES), "passed": True}
        save()

        # 2. Builds.
        archive = git("archive", "--format=zip", BASE, PREFIX)
        specs = [("CONTROL", None, "")] + [(f"{m}-{t}", m, flags) for m in MODELS for t, flags in TWINS.items()]
        perft = None
        for name, model, flags in specs:
            print("Building", name, flush=True)
            work = out / name
            work.mkdir()
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                z.extractall(work)
            src = work / PREFIX / "src"
            init_isolated(work, logs, name, a.timeout)
            verification, patch_hash = {"roundtrip_verified": True, "targets": {}}, None
            if model:
                patch = HERE / model / "engine.patch"
                patch_hash = sha(patch)
                copy = work / "engine.patch"
                copy.write_bytes(lf(patch))
                verification = apply_verified(work, PREFIX, copy, logs, name, a.timeout)
                if (src / "lobe_rd2.h").read_bytes() != hdr_lf:
                    raise RuntimeError("Embedded lobe_rd2.h differs from RD-002/lobe_rd2.h: " + model)
            shutil.copy2(net, src / NET)
            cmd = [a.make, "-j" + str(a.jobs), "build", "ARCH=" + a.arch]
            if flags:
                cmd.append("EXTRACXXFLAGS=" + flags)
            build_log = logs / (name + "-build.log")
            run(cmd, src, build_log, a.timeout)
            warnings = len(re.findall(r"\bwarning:", build_log.read_text(encoding="utf-8", errors="replace")))
            if warnings:
                raise RuntimeError(f"Compiler warnings in {name}: {warnings} (see {build_log})")
            verify_after_build(work, verification)
            exe = src / ("stockfish.exe" if os.name == "nt" else "stockfish")
            if sha(src / NET) != NET_SHA:
                raise RuntimeError("Network changed: " + name)
            plog = logs / (name + "-perft.log")
            run([str(exe), "go", "perft", "4"], src, plog, a.timeout)
            split = sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$", plog.read_text(errors="replace"), re.M))
            if len(split) != 20 or sum(int(n) for _, n in split) != 197281 or (perft is not None and split != perft):
                raise RuntimeError("Perft4 gate failed: " + name)
            perft = split
            manifest["builds"][name] = dict(model=model, flags=flags, executable=str(exe.relative_to(out)),
                                            sha256=sha(exe), patch_sha256=patch_hash, perft4=197281,
                                            command=cmd, warnings=0, source_verification=verification)
            save()

        # 3. Bench signature gates.
        def bench(name, label, env=None):
            exe = out / manifest["builds"][name]["executable"]
            log = logs / f"{label}-bench.log"
            with log.open("wb") as f:
                subprocess.run([str(exe), "bench", "32", "1", "100000", "default", "nodes"], cwd=exe.parent,
                               stdout=f, stderr=subprocess.STDOUT, check=True, timeout=a.timeout,
                               env={**os.environ, **(env or {})})
            return log

        frozen = {k: bench_signature(a.b1 / f"{v}.log") for k, v in FROZEN_B1.items()}
        sig = {"CONTROL": bench_signature(bench("CONTROL", "CONTROL"))}
        gates = manifest["gates"]

        def gate(label, ok):
            gates[label] = bool(ok)
            save()
            print(("PASS " if ok else "FAIL ") + label, flush=True)
            if not ok:
                raise RuntimeError("Gate failed: " + label)

        gate("CONTROL == frozen S000", same(sig["CONTROL"], frozen["S000"]))
        counter_report = {}
        for m in MODELS:
            zero = "PARENT" if m == "DISSENT-G3X" else "CONTROL"
            placebo_env = {"LOBE_RD2_RATE": "0", "LOBE_RD2_RELIEF": "768"}
            runs = {"COMP": ("COMP", None), "OFF": ("OFF", None), "DIAG": ("DIAG", None),
                    "PARENT": ("PARENT", None), "PARENT-DIAG": ("PARENT-DIAG", None),
                    "ADMIT-P1": ("ADMIT", {"LOBE_RD2_P": "65536"}), "ADMIT-P0": ("ADMIT", {"LOBE_RD2_P": "0"}),
                    "ADMIT-HALF": ("ADMIT", {"LOBE_RD2_P": "32768"}), "PLACEBO-R0": ("PLACEBO", placebo_env)}
            logs_m = {k: bench(f"{m}-{twin}", f"{m}-{k}", env) for k, (twin, env) in runs.items()}
            s = {k: bench_signature(v) for k, v in logs_m.items()}
            zero_sig = s["PARENT"] if zero == "PARENT" else sig["CONTROL"]
            gate(f"{m}: OFF == CONTROL", same(s["OFF"], sig["CONTROL"]))
            gate(f"{m}: PARENT == frozen {FROZEN_B1[m]}", same(s["PARENT"], frozen[m]))
            gate(f"{m}: PARENT-DIAG == PARENT", same(s["PARENT-DIAG"], s["PARENT"]))
            gate(f"{m}: DIAG == COMP", same(s["DIAG"], s["COMP"]))
            gate(f"{m}: ADMIT(p=65536) == COMP", same(s["ADMIT-P1"], s["COMP"]))
            gate(f"{m}: ADMIT(p=0) == {zero}", same(s["ADMIT-P0"], zero_sig))
            gate(f"{m}: PLACEBO(rate=0) == {zero}", same(s["PLACEBO-R0"], zero_sig))
            gate(f"{m}: COMP differs from PARENT and CONTROL",
                 not same(s["COMP"], s["PARENT"]) and not same(s["COMP"], sig["CONTROL"]))
            c = {k: counters(logs_m[k]) for k in ("DIAG", "PARENT-DIAG", "ADMIT-HALF")}
            counter_report[m] = c
            gate(f"{m}: list_overflow == 0", all(v.get("list_overflow", 0) == 0 for v in c.values()))
            if m == "DISSENT-G3P":
                d = c["DIAG"]
                gate(f"{m}: every classified dose is +1",
                     d["dose1"] > 0 and d["dose0"] == d["dose2"] == d["doseother"] == 0)
            if m == "DEFER-G2I":
                gate(f"{m}: ord_errors == 0", all(v.get("ord_errors", 0) == 0 for v in c.values()))
        manifest["bench_counters"] = counter_report
        comp = [manifest["builds"][f"{m}-COMP"]["sha256"] for m in MODELS] + [manifest["builds"]["CONTROL"]["sha256"]]
        gate("competitive fingerprints distinct", len(set(comp)) == len(comp))
        manifest["status"] = "verified_builds"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = str(exc)
        raise
    finally:
        save()
    print("RD-002 Step A complete: 29 builds, all gates passed:", out, flush=True)


if __name__ == "__main__":
    main()
