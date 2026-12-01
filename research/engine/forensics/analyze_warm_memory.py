"""Offline E025 validation, latency report and matched depth-30 comparisons."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics

CONDITIONS = ("A-cold", "A-warm", "F-cold", "F-warm")
PAIRS = (("A-cold", "A-warm"), ("F-cold", "F-warm"),
         ("A-cold", "F-cold"), ("A-warm", "F-warm"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_jsonl(raw):
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def validate_screen(raw):
    rows = read_jsonl(raw)
    m = rows[0]
    if (m["type"] != "manifest" or m["schema"] != "e025-v1" or
            tuple(m["conditions"]) != CONDITIONS or m["threads"] != 1 or m["hash_mib"] != 32):
        raise ValueError("Invalid E025 manifest")
    games, replies = m["games"], m["replies"]
    if (games <= 0 or games % 2 or replies < 2 or len(set(m["selected"])) != games or
            len(m["selected"]) != games or m["planned_searches"] != 4*games*(replies+1)):
        raise ValueError("Invalid workload")
    gates, runs = rows[1:1+games], rows[1+games:-1]
    if rows[-1] != dict(type="summary", gate_searches=4*games, timed_searches=4*games*replies):
        raise ValueError("Incomplete E025 screen")
    if len(runs) != games*replies or [r["game"] for r in gates] != m["selected"]:
        raise ValueError("Incomplete gate/reply grid")
    for gate in gates:
        if (gate["type"] != "gate" or gate["passed"] != {"A": True, "F": True}
                or set(gate["results"]) != set(CONDITIONS)):
            raise ValueError("Failed or incomplete gate")
    ids, game_ids = set(), set()
    for i, game in enumerate(m["selected"]):
        previous = None
        for j, run in enumerate(runs[i*replies:(i+1)*replies], 1):
            pos = run["position"]
            if (run["type"] != "reply" or run["game"] != game or
                    pos["source_position_id"] != game or pos["reply"] != j or
                    pos["id"] in ids or pos["source_ply"] != len(pos["history"]) or
                    set(run["results"]) != set(CONDITIONS) or
                    len(run["order"]) != 4 or set(run["order"]) != set(CONDITIONS)):
                raise ValueError("Invalid reply record")
            if j == 1:
                if pos != gates[i]["position"] or pos["game_sha256"] in game_ids:
                    raise ValueError("Gate/sequence mismatch or duplicate game")
                game_ids.add(pos["game_sha256"])
            elif (pos["root_fen"] != previous["root_fen"] or
                  pos["game_sha256"] != previous["game_sha256"] or
                  pos["history"][:-2] != previous["history"]):
                raise ValueError("Nonconsecutive or divergent game history")
            for result in run["results"].values():
                seconds = result.get("elapsed_seconds")
                if (not result.get("move") or seconds is None or
                        not math.isfinite(seconds) or seconds < 0):
                    raise ValueError("Invalid timed search")
            ids.add(pos["id"])
            previous = pos
    return m, runs


def corpus_bytes(runs):
    return "".join(json.dumps(r["position"], sort_keys=True, ensure_ascii=True) + "\n"
                   for r in runs).encode("utf-8")


def load_deep(paths, corpus_sha, positions, nnue_sha):
    grades, config_hash = {}, None
    for path in paths:
        rows = read_jsonl(Path(path).read_bytes())
        m = rows[0]
        c = m["config"]
        actual = digest(json.dumps(c, sort_keys=True, separators=(",", ":")).encode())
        if (m["type"] != "manifest" or m["schema"] != "f004-depth-v1" or
                m["corpus_sha256"] != corpus_sha or actual != m["config_sha256"] or
                c["requested_depth"] != 30 or c["nnue_sha256"] != nnue_sha or
                c["threads"] != 1 or c["max_nodes"] != 50_000_000 or c["hash_mib"] != 512 or
                c["multipv"] != 1 or c["ponder"] or c["syzygy_probe_limit"] != 0):
            raise ValueError("Incompatible depth-30 grade archive")
        if config_hash is not None and config_hash != actual:
            raise ValueError("Do not mix referee configurations")
        config_hash = actual
        if rows[-1]["type"] != "summary" or rows[-1]["positions"] != len(rows)-2:
            raise ValueError("Incomplete referee archive")
        for row in rows[1:-1]:
            pid = row["position"]["id"]
            if row["type"] != "position_grade" or row["position"] != positions.get(pid):
                raise ValueError("Referee position mismatch")
            for move, result in row["forced"].items():
                key = pid, move
                if key in grades or result["move"] != move:
                    raise ValueError("Duplicate or mismatched forced grade")
                grades[key] = result
    return grades, config_hash


def score_at(result, depth):
    if not result:
        return None
    item = result.get("checkpoints", {}).get(str(depth), {})
    r = item.get("report") or {}
    if (item.get("status") != "cp" or r.get("lowerbound") or r.get("upperbound") or
            r.get("mate") is not None or r.get("depth") != depth):
        return None
    return r.get("cp")


def compare(pid, first, second, grades):
    """Second minus first. Require three directionally consistent qualified checkpoints."""
    if first == second:
        return dict(verdict="same_move", delta_cp=0, gaps_cp=[0, 0, 0], direction=None)
    a, b = grades.get((pid, first)), grades.get((pid, second))
    gaps = []
    for depth in (26, 28, 30):
        x, y = score_at(a, depth), score_at(b, depth)
        gaps.append(y-x if x is not None and y is not None else None)
    if None in gaps:
        verdict = "unresolved"
    elif all(g >= 25 for g in gaps):
        verdict = "second_better"
    elif all(g <= -25 for g in gaps):
        verdict = "first_better"
    elif all(abs(g) < 25 for g in gaps):
        verdict = "small_difference"
    else:
        verdict = "unresolved"
    direction = (1 if all(g is not None and g > 0 for g in gaps) else
                 -1 if all(g is not None and g < 0 for g in gaps) else None)
    return dict(verdict=verdict, delta_cp=gaps[-1], gaps_cp=gaps, direction=direction)


def latency(results, budget_ms):
    times = sorted(r["elapsed_seconds"] * 1000 for r in results)
    nodes = [r["nodes"] for r in results if r.get("nodes") is not None]
    return dict(n=len(times), median_ms=statistics.median(times),
                p95_ms=times[math.ceil(0.95*len(times))-1],
                over_budget=sum(t > budget_ms for t in times),
                over_budget_plus_20ms=sum(t > budget_ms+20 for t in times),
                median_nodes=statistics.median(nodes) if nodes else None)


def summarize_pairs(rows):
    counts = Counter(r["verdict"] for r in rows)
    # Only report signed CP deltas from available target-depth scores; retain missingness.
    values = [r["delta_cp"] for r in rows if r["delta_cp"] is not None]
    return dict(n=len(rows), counts=dict(counts), target_cp_n=len(values),
                median_target_cp_delta=statistics.median(values) if values else None)


def summarize(m, runs, grades):
    comparisons, plans, interactions = [], [], []
    for run in runs:
        pos, results = run["position"], run["results"]
        pid = pos["id"]
        choices = sorted({r["move"] for r in results.values()})
        if len(choices) > 1:
            plans.append(dict(position_id=pid, moves=choices))
        current = {}
        for a, b in PAIRS:
            row = dict(position_id=pid, game=run["game"], reply=pos["reply"],
                       pair=f"{b} vs {a}", first=results[a]["move"], second=results[b]["move"],
                       **compare(pid, results[a]["move"], results[b]["move"], grades))
            comparisons.append(row)
            current[a, b] = row["delta_cp"]
        aw = current["A-cold", "A-warm"]
        fw = current["F-cold", "F-warm"]
        interactions.append(dict(position_id=pid, game=run["game"],
                                 delta_cp=fw-aw if aw is not None and fw is not None else None))
    groups = defaultdict(list)
    for row in comparisons:
        groups[row["pair"]].append(row)
    return dict(latency={name: latency([r["results"][name] for r in runs], m["movetime_ms"])
                         for name in CONDITIONS},
                pairs={k: summarize_pairs(v) for k, v in groups.items()},
                by_reply={str(i): {k: summarize_pairs([r for r in v if r["reply"] == i])
                                   for k, v in groups.items()} for i in range(1, m["replies"]+1)},
                by_game={g: {k: summarize_pairs([r for r in v if r["game"] == g])
                             for k, v in groups.items()} for g in m["selected"]},
                comparisons=comparisons, interactions=interactions, candidate_plan=plans)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--screen", type=Path, required=True)
    p.add_argument("--deep-grades", type=Path, action="append", default=[])
    p.add_argument("--positions-out", type=Path, help="Export exact replayable referee corpus")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    raw = a.screen.read_bytes()
    manifest, runs = validate_screen(raw)
    corpus = corpus_bytes(runs)
    positions = {r["position"]["id"]: r["position"] for r in runs}
    grades, config_hash = load_deep(a.deep_grades, digest(corpus), positions, manifest["hashes"]["nnue"])
    report = summarize(manifest, runs, grades)
    report.update(screen_sha256=digest(raw), referee_corpus_sha256=digest(corpus),
                  referee_config_sha256=config_hash,
                  grade_sha256=[digest(p.read_bytes()) for p in a.deep_grades],
                  note="Exploratory; correlated replies within games; no Elo inference. "
                       "25 cp directional threshold at D26/28/30 is provisional.")
    if a.out.exists() or (a.positions_out and a.positions_out.exists()):
        p.error("Choose new output paths")
    if a.positions_out:
        a.positions_out.parent.mkdir(parents=True, exist_ok=True)
        with a.positions_out.open("xb") as f:
            f.write(corpus)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(latency=report["latency"], pairs=report["pairs"],
                          differing_positions=len(report["candidate_plan"]),
                          forced_candidates=sum(len(r["moves"]) for r in report["candidate_plan"])), indent=2))


if __name__ == "__main__":
    main()
