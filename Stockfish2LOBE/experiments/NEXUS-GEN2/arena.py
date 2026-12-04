#!/usr/bin/env python3
"""Gen2 adapter for the exact previously raced NEXUS Arena runner.

Keep the Gen1 runner unchanged at the repository root. Pin its bytes, change
only experiment namespaces, and use the identical scheduling/reporting logic.
"""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
GEN1 = REPO / "run_nexus_v2.py"
PIN = "3bd9a548b85d2718ddc7a3aee105b4b0e8b1edc0e41b65c34c5ca24cb9078ce2"

def main():
    raw = GEN1.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise RuntimeError("Gen1 Arena runner hash mismatch; retain the original run_nexus_v2.py")
    source = raw.decode("utf-8")
    for old, new in (
        ("nexus-quartet-build-v1", "nexus-gen2-build-v1"),
        ("nexus-quartet-arena-v2", "nexus-gen2-arena-v1"),
        ("nexus-quartet-cohort-v1.json", "nexus-gen2-cohort-v1.json"),
        ("nexus-quartet-", "nexus-gen2-"),
        ("NEXUS-QUARTET", "NEXUS-GEN2"),
        ("Path(__file__).resolve().parent.parent/'LOBE-Arena'", "Path(__file__).resolve().parents[4]/'LOBE-Arena'"),
    ):
        if old not in source:
            raise RuntimeError("Missing pinned runner anchor: " + old)
        source = source.replace(old, new)
    # __file__ points to this adapter for provenance. Its source pins the Gen1 hash.
    exec(compile(source, str(GEN1), "exec"), {"__name__": "__main__", "__file__": str(HERE)})

if __name__ == "__main__":
    main()
