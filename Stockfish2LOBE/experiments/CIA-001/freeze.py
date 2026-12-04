#!/usr/bin/env python3
"""Freeze confirmation candidates: verify, copy and record original binaries. No engines, no builds."""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "CMRA-QUARTET"))
from build import BASE, NET, NET_SHA, sha  # noqa: E402

C = "cmra-quartet-build-v1"
SOURCES = {  # frozen name: (build directory, relative to --root; manifest build key)
    "S000": (f"LOBE/{C}", "CONTROL"),
    "DISSENT-GEN2": (f"LOBE/{C}/nexus-gen2-build-v1", "LOBE-11-DISSENT"),
    "DISSENT-GEN1": (f"LOBE/{C}/nexus-quartet-build-v2", "LOBE-11-DISSENT"),
    "CONTEXT-GEN2": (f"LOBE/{C}/nexus-gen2-build-v1", "LOBE-10-CONTEXT"),
    "ANCHOR": (f"LOBE/{C}", "LOBE-16-ANCHOR"),
    "DEFER": ("LOBE-Arena/rae-quartet-build-v4", "LOBE-02-DEFER"),
    "SENTINEL": (f"LOBE/{C}/final-quartet-build-v1", "LOBE-15-SENTINEL"),
    "PRISM": (f"LOBE/{C}/final-quartet-build-v1", "LOBE-16-PRISM"),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True, help="the chessprogram directory")
    p.add_argument("--dest", type=Path, required=True, help="new directory for frozen copies")
    p.add_argument("--manifest", type=Path, required=True, help="new freeze record")
    a = p.parse_args()
    if a.dest.exists() or a.manifest.exists():
        p.error("Destination and manifest must be new")
    entries = {}
    for name, (directory, key) in SOURCES.items():
        build = a.root / directory
        mp = build / "build-manifest.json"
        m = json.loads(mp.read_text(encoding="utf-8"))
        asset = m["builds"][key]
        exe = build / asset["executable"]
        if (m["status"] != "verified_builds" or m["source"] != BASE or m["network_sha256"] != NET_SHA
                or sha(exe) != asset["sha256"] or sha(exe.parent / NET) != NET_SHA):
            raise RuntimeError("Verification failed: " + name)
        target = a.dest / name
        target.mkdir(parents=True)
        for f in (exe, exe.parent / NET):
            shutil.copy2(f, target / f.name)
        if sha(target / exe.name) != asset["sha256"] or sha(target / NET) != NET_SHA:
            raise RuntimeError("Copy mismatch: " + name)
        entries[name] = {"build_directory": directory, "build_key": key, "sha256": asset["sha256"],
                         "patch_sha256": asset["patch_sha256"],
                         "experiment_commit": m["experiment_commit"], "build_manifest_sha256": sha(mp),
                         "frozen_executable": f"{name}/{exe.name}"}
        print("FROZEN", name, asset["sha256"][:16])
    a.manifest.write_text(json.dumps({"schema": "confirmation-freeze-v1", "source": BASE,
                                      "network_sha256": NET_SHA, "candidates": entries}, indent=1),
                          encoding="utf-8")


if __name__ == "__main__":
    main()
