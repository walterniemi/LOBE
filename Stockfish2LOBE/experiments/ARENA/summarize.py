#!/usr/bin/env python3
"""Independent check of one ARENA run: rebuild the result from the PGN and compare it with fastchess.

  py -3 -I -B summarize.py --run <run dir> --spec arena-spec-v1.json --candidate NAME

Reuses RD-001's verified PGN/pentanomial code (RD-001/ledger.py). The SPRT log-likelihood ratio is
recomputed with the normal (GSPRT) approximation on pair scores and logistic Elo bounds; fastchess's own
decision remains the result of record (arena-spec-v1.json). Writes <run>/summary.json.
"""
import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "RD-001"))
from ledger import POINTS, elo, headers, stats  # noqa: E402


def expected_score(e):
    return 1 / (1 + 10 ** (-e / 400))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--max-pairs", type=int, default=0,
                   help="screen rule: use only the first N openings of the frozen order (0 = all)")
    p.add_argument("--check", action="store_true",
                   help="only report whether the first --max-pairs pairs are complete (exit 0 yes, 3 no)")
    a = p.parse_args()
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    ref, cand = spec["reference"], a.candidate
    index = None
    if a.max_pairs > 0:  # opening -> position in the frozen sequential order
        lines = Path(spec["openings"]["file"]).read_text(encoding="utf-8").splitlines()
        index = {" ".join(x.split()[:4]): i for i, x in enumerate(lines) if x.strip()}
    pgn = a.run / "games.pgn"
    pairs, games, other, replayed = defaultdict(dict), 0, 0, 0
    played = {}  # (opening, colour) -> (moves, result): fixed-node replays after a resume are identical
    for tags, moves in headers(pgn.read_text(encoding="utf-8", errors="replace")):
        w, b, res = tags.get("White"), tags.get("Black"), tags.get("Result")
        if res not in POINTS:
            continue  # unfinished game at an interruption; fastchess replays it on resume
        key = " ".join(tags.get("FEN", "").split()[:4])
        if index is not None and index.get(key, a.max_pairs) >= a.max_pairs:
            continue  # beyond the screen's first N openings: excluded by the pre-declared rule
        if w == cand and b == ref:
            colour, pts = "white", POINTS[res][0]
        elif b == cand and w == ref:
            colour, pts = "black", POINTS[res][1]
        else:
            other += 1
            continue
        if (key, colour) in played:
            if played[key, colour] != (moves, res):
                raise SystemExit(f"Conflicting {colour} games for opening {key}: PGN integrity problem")
            replayed += 1  # identical replay of a game finished after the last autosave
            continue
        played[key, colour] = (moves, res)
        pairs[key][colour] = pts
        games += 1
    complete = {k: v for k, v in pairs.items() if len(v) == 2}
    if a.check:
        print(f"{cand}: {len(complete)} of the first {a.max_pairs} pairs complete")
        sys.exit(0 if a.max_pairs > 0 and len(complete) >= a.max_pairs else 3)
    if len(complete) < 2:  # the pentanomial variance needs at least two pairs
        print(f"{cand}: {games} games, {len(complete)} complete pairs - too few to summarize yet")
        return
    s = stats(complete)
    sp = spec["sprt"]
    s0, s1 = expected_score(sp["elo0"]), expected_score(sp["elo1"])
    x = s["pair_scores"]
    n = len(x)
    var = sum((v - s["paired_score"]) ** 2 for v in x) / n if n > 1 else 0
    llr = (s1 - s0) * (2 * sum(x) - n * (s0 + s1)) / (2 * var) if var > 0 else 0.0
    upper, lower = math.log((1 - sp["beta"]) / sp["alpha"]), math.log(sp["beta"] / (1 - sp["alpha"]))
    decision = "H1 accepted (pass)" if llr >= upper else "H0 accepted (fail)" if llr <= lower else "continue"

    fastchess = {}
    log = a.run / "fastchess.out"
    if log.exists():
        text = log.read_text(encoding="utf-8", errors="replace")
        llrs = re.findall(r"LLR:\s*([-+]?\d+(?:\.\d+)?)", text)
        acc = re.findall(r"(H[01]) was accepted", text)
        fastchess = {"llr": float(llrs[-1]) if llrs else None, "accepted": acc[-1] if acc else None}

    summary = {
        "candidate": cand, "reference": ref, "max_pairs": a.max_pairs or None, "games": games, "complete_pairs": n,
        "incomplete_pairs": len(pairs) - n, "unrelated_games": other, "identical_replays_dropped": replayed,
        "wins": s["wins"], "draws": s["draws"], "losses": s["losses"],
        "pentanomial": s["pentanomial"], "score": s["paired_score"], "elo": s["elo"],
        "elo_se": s["se_elo"], "elo_ci95": [s["elo"] - 1.96 * s["se_elo"], s["elo"] + 1.96 * s["se_elo"]],
        "independent_llr": llr, "llr_bounds": [lower, upper], "independent_decision": decision,
        "fastchess": fastchess, "spec_sprt": sp,
    }
    (a.run / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"{cand} vs {ref}: {games} games, {n} pairs, W-D-L {s['wins']}-{s['draws']}-{s['losses']}, "
          f"penta {s['pentanomial']}, Elo {s['elo']:+.1f} ± {1.96 * s['se_elo']:.1f}, "
          f"LLR {llr:+.2f} [{lower:.2f}, {upper:.2f}] -> {decision}; fastchess {fastchess or 'n/a'}")


if __name__ == "__main__":
    main()
