#!/usr/bin/env python3
"""RD-001 Phase A: reproducible evidence ledger for the six recent 100K-node tournaments.

Reads only existing evidence (games.pgn headers, stored summaries, build manifests, cohort files).
Starts no engines. Standard library only. Run from anywhere:

    py -3 -I ledger.py --root C:/Users/walte/chessprogram --out C:/Users/walte/chessprogram/LOBE-Arena/rd001-offline

Checks (fail loudly): per-arm W/D/L, pentanomial, score and Elo rebuilt from PGN headers must equal the
stored summary exactly. Stored bootstrap intervals are compared with an independent pair bootstrap and must
agree within one pair-score quantum (0.0125); the runners' own resampling order is not reproduced.
"""
import argparse
import hashlib
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

LN10 = math.log(10)
QUANTUM = 0.0125  # one quarter-point pair score / 20 pairs; a safe tolerance for percentile bootstraps

# Tournament registry. Branch labels follow the handover; experiment_commit comes from each build manifest.
T = [
    dict(id="RAE", branch="Stockfish2LOBE / research/rae-exchange", dir="LOBE-Arena/rae-quartet-100k-v2",
         summary="summary.json", build="LOBE-Arena/rae-quartet-build-v4/build-manifest.json", runner="fastchess",
         arms={"LOBE-01-REDUCE": "REDUCE", "LOBE-02-DEFER": "DEFER", "LOBE-03-END": "END", "LOBE-04-MCV": "MCV"}),
    dict(id="SCP", branch="Stockfish2LOBE", dir="LOBE/cmra-quartet-build-v1/scp-quartet-100k-v2",
         summary="manifest.json", build=None, runner="python-chess+MultiPV2 probe harness",
         arms={"LOBE-05-CONVERGE": "CONVERGE", "LOBE-06-EXPLORE": "EXPLORE", "LOBE-07-PRESERVE": "PRESERVE",
               "LOBE-08-PRESSURE": "PRESSURE"}),
    dict(id="NEXUS-G1", branch="research/nexus-quartet", dir="LOBE/cmra-quartet-build-v1/nexus-quartet-100k-v2",
         summary="summary.json", build="LOBE/cmra-quartet-build-v1/nexus-quartet-build-v2/build-manifest.json",
         runner="fastchess", arms={"LOBE-09-RESERVE": "RESERVE-G1", "LOBE-10-CONTEXT": "CONTEXT-G1",
                                   "LOBE-11-DISSENT": "DISSENT-G1", "LOBE-12-FUSION": "FUSION-G1"}),
    dict(id="NEXUS-G2", branch="research/nexus-gen2", dir="LOBE/cmra-quartet-build-v1/nexus-gen2-100k-v2",
         summary="summary.json", build="LOBE/cmra-quartet-build-v1/nexus-gen2-build-v1/build-manifest.json",
         runner="fastchess", arms={"LOBE-09-RESERVE": "RESERVE-G2", "LOBE-10-CONTEXT": "CONTEXT-G2",
                                   "LOBE-11-DISSENT": "DISSENT-G2", "LOBE-12-FUSION": "FUSION-G2"}),
    dict(id="CMRA", branch="research/cmra-gate-fix", dir="LOBE/cmra-quartet-100k-v1", summary="summary.json",
         build="LOBE/cmra-quartet-build-v1/build-manifest.json", runner="python-chess",
         arms={"LOBE-13-CREDIT": "CREDIT", "LOBE-14-MIRROR": "MIRROR", "LOBE-15-REBOUND": "REBOUND",
               "LOBE-16-ANCHOR": "ANCHOR"}),
    dict(id="FINAL", branch="research/final-quartet", dir="LOBE/cmra-quartet-build-v1/final-quartet-100k-v1",
         summary="summary.json", build="LOBE/cmra-quartet-build-v1/final-quartet-build-v1/build-manifest.json",
         runner="python-chess", arms={"LOBE-13-TRINITY": "TRINITY", "LOBE-14-GRADIENT": "GRADIENT",
                                      "LOBE-15-SENTINEL": "SENTINEL", "LOBE-16-PRISM": "PRISM"}),
]
CONTROLS = {"Stockfish19", "CONTROL"}

# Measurement status established in exploration (identical games to control, or one shared measurement).
INERT = {"MCV", "FUSION-G1", "FUSION-G2"}               # behaviourally identical to control at fixed nodes
SCP_SHARED = {"CONVERGE", "EXPLORE", "PRESERVE"}        # move-for-move identical games; one harness measurement

# Post-hoc families (labelled as such in every output). Each arm is listed under the hypothesis it tests.
FAMILIES = {
    "contextual-history (trust continuation history more than native statScore)":
        ["DISSENT-G1", "DISSENT-G2", "GRADIENT", "MIRROR", "CONTEXT-G1", "CONTEXT-G2", "PRISM", "SENTINEL"],
    "depth relief / extra investment": ["DISSENT-G1", "DISSENT-G2", "GRADIENT", "ANCHOR", "END",
                                        "RESERVE-G1", "RESERVE-G2", "SENTINEL", "REBOUND"],
    "depth suppression": ["REDUCE", "MIRROR"],
    "routine-exchange ordering/reduction (RAE)": ["REDUCE", "DEFER", "END"],
    "history-magnitude reshaping": ["CREDIT"],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def elo(s):
    return -400 * math.log10(1 / s - 1) if 0 < s < 1 else (math.inf if s >= 1 else -math.inf)


RESULTS = ("1-0", "0-1", "1/2-1/2", "*")


def headers(pgn_text):
    """Yield (tag dict, SAN move tuple) per game; comments, variations and NAGs are stripped."""
    for block in re.split(r"\n(?=\[Event )", pgn_text):
        tags = dict(re.findall(r'^\[(\w+) "(.*)"\]$', block, re.M))
        if not tags:
            continue
        body = re.sub(r"^\[.*\]$", "", block, flags=re.M)
        body = re.sub(r"\{[^}]*\}", " ", body)
        body = re.sub(r"\([^)]*\)", " ", body)
        moves = []
        for tok in body.split():
            tok = re.sub(r"^\d+\.+", "", tok)
            if tok and tok not in RESULTS and not tok.startswith("$"):
                moves.append(tok)
        yield tags, tuple(moves)


POINTS = {"1-0": (1.0, 0.0), "0-1": (0.0, 1.0), "1/2-1/2": (0.5, 0.5)}


def rebuild(tdir, arms):
    """Per arm versus the control only: {fen4: {colour: arm points}} and {(fen4, colour): SAN moves}."""
    pairs = {a: defaultdict(dict) for a in arms}
    moves = {a: {} for a in arms}
    other = defaultdict(int)
    text = (tdir / "games.pgn").read_text(encoding="utf-8", errors="replace")
    for g, sans in headers(text):
        w, b, res, fen = g.get("White"), g.get("Black"), g.get("Result"), g.get("FEN", "")
        key = " ".join(fen.split()[:4])
        if res not in POINTS:
            raise ValueError(f"Unscored game in {tdir}: {g}")
        pw, pb = POINTS[res]
        if w in arms and b in CONTROLS:
            arm, colour, pts = w, "white", pw
        elif b in arms and w in CONTROLS:
            arm, colour, pts = b, "black", pb
        else:
            other[f"{w} vs {b}"] += 1
            continue
        if colour in pairs[arm][key]:
            raise ValueError(f"Duplicate {colour} game {arm} {key}")
        pairs[arm][key][colour] = pts
        moves[arm][key, colour] = sans
    return pairs, moves, dict(other)


def mirrored_pairs(arm_moves):
    """Pairs whose two games are move-identical: the arm played exactly like the control in both."""
    keys = {k for k, _ in arm_moves}
    full = [k for k in keys if (k, "white") in arm_moves and (k, "black") in arm_moves]
    return sum(arm_moves[k, "white"] == arm_moves[k, "black"] for k in full), len(full)


def stats(pair_map):
    games = [p for slot in pair_map.values() for p in slot.values()]
    complete = [slot["white"] + slot["black"] for slot in pair_map.values() if len(slot) == 2]
    x = [c / 2 for c in complete]  # pair score in {0,.25,.5,.75,1}
    n = len(x)
    s = sum(x) / n
    var = sum((v - s) ** 2 for v in x) / (n - 1)
    se_s = math.sqrt(var / n)
    slope = 400 / (LN10 * s * (1 - s))
    penta = [sum(1 for v in x if abs(v - k / 4) < 1e-9) for k in range(5)]
    return dict(games=len(games), wins=games.count(1.0), draws=games.count(0.5), losses=games.count(0.0),
                score=sum(games) / len(games), complete_pairs=n, pair_scores=x, paired_score=s,
                elo=elo(s), pentanomial=penta, se_score=se_s, se_elo=se_s * slope,
                z=(s - 0.5) / se_s if se_s > 0 else None)


def sign_flip_p(x):
    """Exact two-sided sign-flip p for mean pair score = 0.5, via integer DP over quarter-point deviations."""
    d = [round((v - 0.5) * 4) for v in x]
    obs = abs(sum(d))
    dist = {0: 1}
    for v in d:
        nxt = defaultdict(int)
        for total, count in dist.items():
            nxt[total + v] += count
            nxt[total - v] += count
        dist = nxt
    tail = sum(c for t, c in dist.items() if abs(t) >= obs)
    return tail / 2 ** len(d)


def bootstrap(x, seed=20261203, draws=4000):
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(x, k=len(x))) / len(x) for _ in range(draws))
    return [means[int(0.025 * draws)], means[int(0.975 * draws) - 1]]


def norm_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def chi2_sf(x, k):
    """Upper tail of chi-square via the regularized lower incomplete gamma series."""
    a, t = k / 2, x / 2
    term = total = 1 / a
    for n in range(1, 2000):
        term *= t / (a + n)
        total += term
        if term < total * 1e-15:
            break
    lower = total * math.exp(-t + a * math.log(t) - math.lgamma(a))
    return max(0.0, 1 - lower)


def expected_max_normal(k, grid=20000):
    """E[max of k iid N(0,1)] by numerical integration."""
    lo, hi = -8.0, 8.0
    h = (hi - lo) / grid
    total = 0.0
    for i in range(grid + 1):
        z = lo + i * h
        cdf = 1 - norm_sf(z)
        pdf = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
        w = 0.5 if i in (0, grid) else 1.0
        total += w * z * k * pdf * cdf ** (k - 1)
    return total * h


def stored_rows(tdir, summary_name, arm_codes):
    s = json.loads((tdir / summary_name).read_text(encoding="utf-8"))
    if "leaderboard" in s:
        lb = s["leaderboard"]
        rows = {r["engine"]: r for r in lb} if isinstance(lb, list) else lb
    else:  # SCP manifest: "<arm> vs CONTROL"
        rows = {k.split(" vs ")[0]: v for k, v in s["summary"].items() if k.endswith(" vs CONTROL")}
    return {a: rows[a] for a in arm_codes}


def identity(root, t):
    out = {}
    if t["build"]:
        m = json.loads((root / t["build"]).read_text(encoding="utf-8"))
        for code in list(t["arms"]) + ["CONTROL"]:
            b = m["builds"][code]
            out[code] = dict(exe_sha256=b["sha256"], patch_sha256=b.get("patch_sha256"),
                             experiment_commit=m.get("experiment_commit"),
                             build_manifest_sha256=sha256(root / t["build"]))
    else:
        m = json.loads((root / t["dir"] / "manifest.json").read_text(encoding="utf-8"))
        for code, b in m["build"]["builds"].items():
            out[code] = dict(exe_sha256=b.get("sha256"), patch_sha256=b.get("patch_sha256"),
                             experiment_commit=m["build"].get("experiment_commit"))
        out["_policy_hashes"] = m.get("policy_hashes")
    return out


FEN4 = re.compile(r"((?:[rnbqkpRNBQKP1-8]+/){7}[rnbqkpRNBQKP1-8]+ [wb] (?:[KQkq]+|-) (?:[a-h][36]|-))")


def exclusions(root):
    """Every FEN root found in plan/cohort/manifest JSON and EPD files (except the UHO source book)."""
    found, sources = set(), {}
    bases = [root / "LOBE-Arena", root / "LOBE" / "cmra-quartet-build-v1", root / "LOBE" / "cmra-quartet-100k-v1",
             root / "LOBE" / "Stockfish2LOBE" / "experiments" / "CIA-001"]
    for base in bases:
        for p in base.rglob("*"):
            if not p.is_file() or "frozen-confirmation" in p.parts:
                continue
            name = p.name.lower()
            wanted = name.endswith(".epd") or (name.endswith(".json") and (
                name in ("plan.json", "manifest.json", "cohort.json") or name.startswith("cohort")
                or "cohort" in name))
            if not wanted or name.startswith("uho_") or p.stat().st_size > 20_000_000:
                continue
            hits = set(FEN4.findall(p.read_text(encoding="utf-8", errors="replace")))
            if hits:
                sources[str(p.relative_to(root))] = len(hits)
                found |= hits
    return sorted(found), sources


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True, help="the chessprogram directory")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    root, out = a.root, a.out
    out.mkdir(parents=True, exist_ok=True)

    ledger, problems, excluded_games, scp_shared_identical = [], [], {}, None
    for t in T:
        tdir = root / t["dir"]
        pairs, moves, other = rebuild(tdir, t["arms"])
        stored = stored_rows(tdir, t["summary"], t["arms"])
        ident = identity(root, t)
        if t["id"] == "SCP":  # the three shared arms must have played identical games, game for game
            codes = [c for c, n in t["arms"].items() if n in SCP_SHARED]
            ref = moves[codes[0]]
            same = all(moves[c] == ref for c in codes[1:])
            scp_shared_identical = dict(arms=[t["arms"][c] for c in codes], games=len(ref), identical=same)
            if not same:
                problems.append("SCP shared arms are not move-identical")
        for code, name in t["arms"].items():
            r = stats(pairs[code])
            st = stored[code]
            mirrored, full = mirrored_pairs(moves[code])
            if (name in INERT) != (mirrored == full):
                problems.append(f"{t['id']} {name}: inert label disagrees with mirrored pairs {mirrored}/{full}")
            for key in ("wins", "draws", "losses", "pentanomial"):
                if st[key] != r[key]:
                    problems.append(f"{t['id']} {name} {key}: stored {st[key]} rebuilt {r[key]}")
            if abs(st["score"] - r["score"]) > 1e-9 or abs(st["elo"] - elo(st["score"])) > 1e-6:
                problems.append(f"{t['id']} {name} score/elo mismatch")
            ci_mine = bootstrap(r["pair_scores"])
            ci_stored = st.get("paired_score_ci95")
            if ci_stored and r["se_score"] > 0 and any(abs(u - v) > QUANTUM + 1e-9 for u, v in zip(ci_mine, ci_stored)):
                problems.append(f"{t['id']} {name} CI stored {ci_stored} vs independent {ci_mine}")
            status = ("inert (identical games to control)" if name in INERT else
                      "shared SCP harness measurement" if name in SCP_SHARED else
                      "harness measurement" if name == "PRESSURE" else "active")
            ledger.append(dict(
                tournament=t["id"], branch=t["branch"], runner=t["runner"], arm=name, code=code, status=status,
                **{k: r[k] for k in ("games", "wins", "draws", "losses", "score", "complete_pairs", "pentanomial")},
                mirrored_pairs=[mirrored, full],
                elo=r["elo"], se_elo=r["se_elo"], z=r["z"],
                p_normal=2 * norm_sf(abs(r["z"])) if r["z"] is not None else 1.0,
                p_sign_flip=sign_flip_p(r["pair_scores"]),
                stored_ci_score=ci_stored, independent_ci_score=ci_mine, pair_scores=r["pair_scores"],
                identity=ident.get(code), control_identity=ident.get("CONTROL")))
        if other:  # SCP's arm-vs-MATCH games are expected; anything else is reported
            excluded_games[t["id"]] = other

    rows = ledger
    distinct = [r for r in rows if r["status"] == "active" or r["status"] == "harness measurement"
                or r["arm"] == "CONVERGE"]  # SCP shared measurement counted once
    zs = [r["z"] for r in distinct]
    k = len(distinct)
    elos = [r["elo"] for r in distinct]
    mean_elo = sum(elos) / k
    sd_elo = math.sqrt(sum((e - mean_elo) ** 2 for e in elos) / (k - 1))
    mean_se = sum(r["se_elo"] for r in distinct) / k
    chi2 = sum(z * z for z in zs)
    emax = expected_max_normal(k)
    zmax = max(abs(z) for z in zs)
    p_any = 1 - (1 - 2 * norm_sf(zmax)) ** k
    dispersion = dict(distinct_comparisons=k, mean_elo=mean_elo, sd_elo=sd_elo, mean_se_elo=mean_se,
                      sum_z2=chi2, chi2_df=k, chi2_upper_p=chi2_sf(chi2, k),
                      expected_max_z_null=emax, expected_max_elo_null=emax * mean_se,
                      observed_max_abs_z=zmax, p_at_least_one_null_this_large=p_any,
                      positive=sum(e > 0 for e in elos), negative=sum(e < 0 for e in elos))

    shrink = {}
    for r in distinct:
        se = r["se_elo"]
        shrink[f"{r['tournament']}:{r['arm']}"] = {
            f"tau={tau}": dict(posterior_mean=r["elo"] * tau ** 2 / (tau ** 2 + se ** 2),
                               posterior_sd=math.sqrt(tau ** 2 * se ** 2 / (tau ** 2 + se ** 2)))
            for tau in (2, 5, 10)}

    by_arm = {r["arm"]: r for r in rows}
    fams = {}
    for fam, members in FAMILIES.items():
        m = [by_arm[x] for x in members if x in by_arm and by_arm[x]["se_elo"] > 0]
        w = [1 / r["se_elo"] ** 2 for r in m]
        pooled = sum(wi * r["elo"] for wi, r in zip(w, m)) / sum(w)
        se = math.sqrt(1 / sum(w))
        q = sum(wi * (r["elo"] - pooled) ** 2 for wi, r in zip(w, m))
        fams[fam] = dict(label="POST HOC; assumes independence (arms within a tournament share openings)",
                         members=[f"{r['tournament']}:{r['arm']}" for r in m],
                         pooled_elo=pooled, se_elo=se, z=pooled / se, p_normal=2 * norm_sf(abs(pooled / se)),
                         cochran_q=q, q_df=len(m) - 1, q_upper_p=chi2_sf(q, len(m) - 1) if len(m) > 1 else None)

    d1, d2 = by_arm["DISSENT-G1"], by_arm["DISSENT-G2"]
    pooled_x = d1["pair_scores"] + d2["pair_scores"]
    ps = stats({i: {"white": v, "black": v} for i, v in enumerate(pooled_x)})  # pair-level only
    p_flip = sign_flip_p(pooled_x)
    dissent = dict(label="POST HOC pooling of two different engines (Gen2 designed after Gen1's result)",
                   pairs=len(pooled_x), wins=d1["wins"] + d2["wins"], draws=d1["draws"] + d2["draws"],
                   losses=d1["losses"] + d2["losses"], paired_score=ps["paired_score"], elo=ps["elo"],
                   se_elo=ps["se_elo"], z=ps["z"], p_sign_flip=p_flip,
                   bonferroni_4=min(1, 4 * p_flip), bonferroni_19=min(1, k * p_flip), bonferroni_24=min(1, 24 * p_flip))

    roots, sources = exclusions(root)
    (out / "exclusions-fen4.txt").write_text("\n".join(roots) + "\n", encoding="utf-8")

    result = dict(schema="rd001-ledger-v1", use="descriptive re-analysis of existing evidence; no engines",
                  problems=problems, excluded_non_control_games=excluded_games,
                  scp_shared_identical=scp_shared_identical, ledger=ledger,
                  dispersion=dispersion, shrinkage=shrink,
                  families=fams, dissent_pooled=dissent,
                  exclusions=dict(count=len(roots), sha256=sha256(out / "exclusions-fen4.txt"), sources=sources))
    (out / "ledger.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

    lines = ["| Tournament | Arm | Status | Mirrored pairs | W-D-L | Pentanomial | Elo | SE | z | p (sign-flip) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        z = f"{r['z']:+.2f}" if r["z"] is not None else "-"
        lines.append(f"| {r['tournament']} | {r['arm']} | {r['status']} | {r['mirrored_pairs'][0]}/{r['mirrored_pairs'][1]} "
                     f"| {r['wins']}-{r['draws']}-{r['losses']} | {r['pentanomial']} | {r['elo'] + 0.0:+.2f} "
                     f"| {r['se_elo']:.1f} | {z} | {r['p_sign_flip']:.3f} |")
    (out / "ledger.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines))
    print("\nDISPERSION", json.dumps(dispersion, indent=1))
    print("\nFAMILIES (post hoc)")
    for fam, f in fams.items():
        print(f"  {fam}: {f['pooled_elo']:+.1f} ± {f['se_elo']:.1f} (z {f['z']:+.2f}, p {f['p_normal']:.3f}; "
              f"Q {f['cochran_q']:.1f}/{f['q_df']} p {f['q_upper_p']})")
    print("\nDISSENT POOLED", json.dumps(dissent, indent=1))
    print("\nSHRINKAGE DISSENT-G2", shrink["NEXUS-G2:DISSENT-G2"])
    print(f"\nEXCLUSIONS {len(roots)} roots from {len(sources)} files")
    print("\nPROBLEMS", problems if problems else "none")
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
