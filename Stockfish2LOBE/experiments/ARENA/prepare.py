#!/usr/bin/env python3
"""ARENA preparation (run once): freeze the enhanced engines, build a fresh opening set, freeze the
tournament specification. Starts no engines.

  py -3 -I -B prepare.py --arena C:/Users/walte/chessprogram/LOBE-Arena

Refuses to overwrite anything. Writes:
  <arena>/frozen-rd002-v1/<NAME>/{stockfish.exe, nn-*.nnue}   verified copies of the RD-002 COMP binaries
  <arena>/arena-openings-v1.epd                                fresh UHO roots, never used by LOBE
  ARENA/arena-spec-v1.json                                     engines, hashes, openings, SPRT parameters
"""
import argparse
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

import chess

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
NET = "nn-1a298aa575a0.nnue"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
SEED = 20261204
OPENINGS = 25000          # pairs available; the SPRT cap uses at most 20,000
ENHANCED = ("DISSENT-G3P", "DISSENT-G3X", "DEFER-G2I", "ANCHOR-G2P")
QUEUE = ("DISSENT-G1", *ENHANCED)  # CONF-A first


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fen4(text):
    return " ".join(text.split()[:4])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arena", type=Path, required=True)
    a = p.parse_args()
    arena = a.arena
    frozen2 = arena / "frozen-rd002-v1"
    epd_out = arena / "arena-openings-v1.epd"
    spec_out = HERE / "arena-spec-v1.json"
    for f in (frozen2, epd_out, spec_out):
        if f.exists():
            sys.exit(f"Refusing: {f} already exists")

    engines = {}
    # 1. S000 and frozen DISSENT Gen1 (CONF-A): already frozen in RD-001/CIA-001.
    freeze1 = EXP / "CIA-001" / "confirmation-freeze.json"
    f1 = json.loads(freeze1.read_text(encoding="utf-8"))
    for name, key in (("S000", "S000"), ("DISSENT-G1", "DISSENT-GEN1")):
        c = f1["candidates"][key]
        exe = arena / "frozen-confirmation-v1" / c["frozen_executable"]
        if sha(exe) != c["sha256"] or sha(exe.parent / NET) != NET_SHA:
            sys.exit("Frozen binary changed: " + name)
        engines[name] = {"exe": str(exe), "sha256": c["sha256"], "patch_sha256": c["patch_sha256"],
                         "source": f"confirmation-freeze.json:{key}"}

    # 2. The four RD-002 enhanced competitive builds (build v1, all gates passed).
    manifest_path = arena / "rd002-build-v1" / "build-manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    if m["status"] != "verified_builds" or m["network_sha256"] != NET_SHA:
        sys.exit("RD-002 build v1 is not verified")
    for name in ENHANCED:
        b = m["builds"][f"{name}-COMP"]
        src = arena / "rd002-build-v1" / b["executable"]
        if sha(src) != b["sha256"] or sha(src.parent / NET) != NET_SHA:
            sys.exit("Build changed since verification: " + name)
        dest = frozen2 / name
        dest.mkdir(parents=True)
        for f in (src, src.parent / NET):
            shutil.copy2(f, dest / f.name)
        if sha(dest / src.name) != b["sha256"]:
            sys.exit("Copy mismatch: " + name)
        engines[name] = {"exe": str(dest / src.name), "sha256": b["sha256"], "patch_sha256": b["patch_sha256"],
                         "source": f"rd002-build-v1:{name}-COMP"}
        print("FROZEN", name, b["sha256"][:16], flush=True)

    # 3. Fresh openings: random UHO lines, excluding every root LOBE has used or reserved.
    book = arena / "UHO_Lichess_4852_v1.epd"
    excl_file = arena / "rd001-offline" / "exclusions-fen4.txt"
    excluded = {x.strip() for x in excl_file.read_text(encoding="utf-8").splitlines() if x.strip()}
    for extra in ("cmra-holdout.epd", "cmra-diagnostic.epd"):
        excluded |= {fen4(x) for x in (arena / extra).read_text(encoding="utf-8").splitlines() if x.strip()}
    with book.open(encoding="utf-8") as f:
        total = sum(1 for _ in f)
    rng = random.Random(SEED)
    order = rng.sample(range(total), OPENINGS * 2)
    wanted = {i: k for k, i in enumerate(order)}
    picked = {}
    with book.open(encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i in wanted:
                picked[wanted[i]] = line.strip()
    seen, chosen = set(), []
    for k in range(len(order)):
        key = fen4(picked[k])
        if key in excluded or key in seen:
            continue
        board = chess.Board(key + " 0 1")
        if not board.is_valid() or board.is_game_over():
            continue
        seen.add(key)
        chosen.append(board.epd())
        if len(chosen) == OPENINGS:
            break
    if len(chosen) != OPENINGS:
        sys.exit("Not enough fresh openings")
    epd_out.write_text("\n".join(chosen) + "\n", encoding="utf-8", newline="\n")

    # 4. Frozen tournament specification.
    spec = {
        "schema": "lobe-arena-spec-v1",
        "date": "2026-12-04",
        "decision_record": "Stockfish2LOBE/evidence/RD-002-enhancement-plan.md §10 (2026-12-04 scope decision)",
        "reference": "S000",
        "queue": list(QUEUE),
        "engines": engines,
        "network_sha256": NET_SHA,
        "openings": {"file": str(epd_out), "sha256": sha(epd_out), "count": OPENINGS, "seed": SEED,
                     "source": str(book), "source_sha256": sha(book), "excluded_roots": len(excluded),
                     "order": "sequential; each opening played twice with colours reversed"},
        "conditions": {"nodes": 100000, "safety_tc": "300+5", "threads": 1, "hash_mb": 32, "maxmoves": 150,
                       "adjudication": "none except the 150-move draw cap", "tablebases": "none"},
        "sprt": {"elo0": 0, "elo1": 5, "alpha": 0.01, "beta": 0.05, "model": "logistic",
                 "statistic": "pentanomial (fastchess default)",
                 "multiplicity": "Bonferroni over the 5 queued hypotheses (0.05 / 5)",
                 "cap_rounds": 20000, "cap_meaning": "40,000 games without a decision = inconclusive"},
        "rules": ["fastchess's SPRT decision is the result of record; ARENA/summarize.py recomputes it independently",
                  "no parameter, binary or opening change after the first game of a candidate",
                  "a failed or inconclusive candidate is archived as tested, not re-run",
                  "SPRT passers proceed to equal-time and higher-budget tests (separate approval)"],
    }
    spec_out.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"openings {OPENINGS} sha {spec['openings']['sha256'][:16]}; spec sha {sha(spec_out)}", flush=True)


if __name__ == "__main__":
    main()
