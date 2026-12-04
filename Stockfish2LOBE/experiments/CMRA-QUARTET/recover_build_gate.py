#!/usr/bin/env python3
"""Recover the failed CMRA counter-parser gate without changing native binaries."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from build import ARMS, BASE, NET, NET_SHA, REPO, HERE, sha, git, run, verify_after_build, search_gate, bench_signature

ORIGINAL = "a475d335351782323eb9200552ad7c229e0f7304"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--timeout", type=int, default=1800)
    a = p.parse_args()
    out = a.build.resolve()
    mp = out / "build-manifest.json"
    logs = out / "logs"
    m = json.loads(mp.read_text(encoding="utf8"))
    if (m.get("schema") != "cmra-quartet-build-v1"
        or m.get("status") != "failed"
        or m.get("error") != "Missing intervention counters: LOBE-13-CREDIT-DIAG"
        or m.get("experiment_commit") != ORIGINAL
        or m.get("source") != BASE or m.get("network_sha256") != NET_SHA
        or m.get("patch_verification") != "isolated-content-roundtrip-v1"):
        raise RuntimeError("Not the expected failed build; no manifest changed")
    specs = [(arm, arm, "") for arm in ARMS]
    specs += [(arm+"-DIAG", arm, "-DLOBE_CMRA_DIAG") for arm in ARMS[1:]]
    specs += [(arm+"-OFF", arm, "-DLOBE_CMRA_OFF") for arm in ARMS[1:]]
    if set(m["builds"]) != {x[0] for x in specs}:
        raise RuntimeError("Incomplete build set")
    if sha(logs/"policy-test.log") != m["policy_test_sha256"]:
        raise RuntimeError("Policy test log changed")
    # Reverify the exact binaries, network, patch sources, and perft logs.
    perft = None
    for arm, policy, flag in specs:
        row = m["builds"][arm]
        exe = (out/row["executable"]).resolve(strict=True)
        if out not in exe.parents or sha(exe) != row["sha256"] or sha(exe.parent/NET) != NET_SHA:
            raise RuntimeError("Asset identity mismatch: "+arm)
        proof = row["source_verification"]
        if proof.get("roundtrip_verified") is not True or (arm == "CONTROL") != (not proof["targets"]):
            raise RuntimeError("Missing source verification: "+arm)
        verify_after_build(out/arm, proof)
        if arm != "CONTROL":
            patch = out/arm/"engine.patch"
            rel = (HERE/policy/"engine.patch").relative_to(REPO).as_posix()
            if patch.read_bytes() != git("show", ORIGINAL+":"+rel):
                raise RuntimeError("Patch differs from original committed source: "+arm)
            if flag and "EXTRACXXFLAGS="+flag not in row["command"]:
                raise RuntimeError("Diagnostic flag missing: "+arm)
        if row.get("perft4") != 197281:
            raise RuntimeError("Perft manifest mismatch: "+arm)
        # Run perft again rather than trusting the previous log alone.
        log = logs/(arm+"-recovery-perft.log")
        run([str(exe),"go","perft","4"], exe.parent, log, a.timeout)
        split = sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$", log.read_text(errors="replace"), re.M))
        if len(split) != 20 or sum(int(n) for _,n in split) != 197281 or (perft is not None and split != perft):
            raise RuntimeError("Perft parity failure: "+arm)
        perft = split
        print("IDENTITY + PERFT VERIFIED",arm,flush=True)
    # Repeat all fixed-node gates from existing binaries. Do not reuse stale logs.
    signatures, gates = {}, {}
    for arm,policy,flag in specs:
        exe = out/m["builds"][arm]["executable"]
        log = logs/(arm+"-recovery-N100K.log")
        run([str(exe),"bench","32","1","100000","default","nodes"],exe.parent,log,a.timeout)
        signatures[arm] = bench_signature(log)
        if arm.endswith("-OFF"):
            if signatures[arm] != signatures["CONTROL"]:
                raise RuntimeError("Disabled policy parity failure: "+arm)
            gates[arm] = {"parity":True,"log_sha256":sha(log)}
        if arm.endswith("-DIAG"):
            if signatures[arm] != signatures[policy]:
                raise RuntimeError("Diagnostic instrumentation parity failure: "+arm)
            rows = [dict(re.findall(r"(\w+)=(\d+)",line)) for line in log.read_text(errors="replace").splitlines() if line.startswith("CMRA ")]
            if not rows or any("applied" not in row for row in rows):
                raise RuntimeError("Missing intervention counters: "+arm)
            gates[arm] = {"parity":True,"bench_applied":sum(int(r["applied"]) for r in rows),
                          "bench_positions_activated":sum(int(r["applied"])>0 for r in rows),
                          "reports":len(rows),"log_sha256":sha(log)}
            print(arm,gates[arm],flush=True)
        elif arm.endswith("-OFF"):
            print(arm,"disabled parity passed",flush=True)
        else:
            print(arm,"bench complete",flush=True)
    if len({m["builds"][x]["sha256"] for x in ARMS}) != len(ARMS):
        raise RuntimeError("Competitive executable fingerprints are not distinct")
    # Preserve the original direct gate report and verify that fresh signatures match it.
    for arm in ARMS:
        old = logs/(arm+"-direct-N100K.log")
        if sha(old) != m["search_gates"][arm]["log_sha256"] or bench_signature(old) != signatures[arm]:
            raise RuntimeError("Original/fresh competitive signature mismatch: "+arm)
    backup = out/"build-manifest.failed-counter-parser.json"
    if backup.exists():
        raise RuntimeError("Recovery backup already exists; inspect before retry")
    backup.write_bytes(mp.read_bytes())
    m["diagnostic_gates"] = gates
    m["diagnostics"] = {arm:m["builds"].pop(arm) for arm,_,flag in specs if flag}
    m["recovery"] = {"original_failed_manifest_sha256":sha(backup),"gate_commit":git("rev-parse","HEAD").decode().strip(),
                     "gate_script_sha256":sha(Path(__file__)),"reason":"counter regex repair; all parity gates repeated"}
    m.pop("error")
    m["status"] = "verified_builds"
    tmp = mp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(m,indent=2),encoding="utf8")
    tmp.replace(mp)
    print("ALL GATES PASSED. Existing binaries verified; no recompilation.",flush=True)

if __name__ == "__main__":
    main()
