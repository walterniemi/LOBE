#!/usr/bin/env python3
"""Detailed ARENA scoreboard from each run's games.pgn. Read-only on match files; starts no engines.

  py -3 -I -B scoreboard.py                 # once
  py -3 -I -B scoreboard.py --watch 60      # refresh every 60 s (Ctrl+C stops only the scoreboard)

fastchess's SPRT decision remains the result of record. Writes <arena>/<root>/scoreboard.md.

kNPS: nodes divided by search time, using the engine-reported nps of each logged line when the PGN has
it. Older PGNs without nps use only moves reporting >= the node limit; "cov" is the share of moves used.
Depth and seldepth belong to the line fastchess logged, which can precede the end of the search.
"""
import argparse
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "RD-001"))
from ledger import POINTS, headers, stats  # noqa: E402

MOVE = re.compile(r"\{[+-]?[\dM.+-]+/(\d+) ([\d.]+)s,([^}]*)\}")
FIELD = re.compile(r"(\w+)=(-?[\d.]+)(m?s)?")
PHASES = (("moves 1-20", 1, 20), ("moves 21-40", 21, 40), ("moves 41+", 41, 10 ** 6))


def read_games(pgn, cand, ref):
    """Finished, de-duplicated candidate-versus-reference games."""
    games, seen, conflicts, replays = [], {}, 0, 0
    text = pgn.read_text(encoding="utf-8", errors="replace")
    for block in re.split(r"\n(?=\[Event )", text):
        parsed = next(headers(block), None)
        if not parsed:
            continue
        tags, sans = parsed
        result = tags.get("Result")
        if result not in POINTS or not block.rstrip().endswith(result):
            continue  # unfinished, or still being written
        if {tags.get("White"), tags.get("Black")} != {cand, ref}:
            continue
        colour = "white" if tags["White"] == cand else "black"
        fen = tags.get("FEN", "")
        key = (" ".join(fen.split()[:4]), colour)
        if key in seen:
            replays += 1
            conflicts += seen[key] != (sans, result)
            continue
        seen[key] = (sans, result)
        fields = fen.split()
        white_first = len(fields) < 2 or fields[1] == "w"
        body = re.sub(r"^\[.*\]$", "", block, flags=re.M)
        body = " ".join(body.split())
        moves = []
        for ply, m in enumerate(MOVE.finditer(body)):
            white = (ply % 2 == 0) == white_first
            engine = tags["White"] if white else tags["Black"]
            number = (ply + (0 if white_first else 1)) // 2 + 1
            extra = {k: float(v) / (1000 if unit == "ms" else 1) for k, v, unit in FIELD.findall(m[3])}
            if "n" in extra:
                moves.append({"engine": engine, "number": number, "depth": int(m[1]), "seconds": float(m[2]),
                              "nodes": int(extra["n"]), "sd": extra.get("sd"), "nps": extra.get("nps"),
                              "hashfull": extra.get("hashfull"), "left": extra.get("tl")})
        reason = re.findall(r",\s*([^,{}]+)\}\s*(?:1-0|0-1|1/2-1/2)\s*$", block.rstrip().replace("\n", " "))
        games.append({"opening": key[0], "colour": colour,
                      "points": POINTS[result][0 if colour == "white" else 1],
                      "plies": len(sans), "moves": moves, "tags": tags,
                      "ending": reason[-1].strip() if reason else "unstated",
                      "termination": tags.get("Termination", "unstated")})
    return games, replays, conflicts


def wdl(games):
    c = Counter(g["points"] for g in games)
    return f"{c[1.0]}/{c[0.5]}/{c[0.0]}"


def engine_stats(games, name, limit, low=1, high=10 ** 6):
    moves = [m for g in games for m in g["moves"] if m["engine"] == name and low <= m["number"] <= high]
    if not moves:
        return None
    timed = [(m["nodes"], m["nodes"] / m["nps"]) for m in moves if m["nps"]]
    if not timed:
        timed = [(m["nodes"], m["seconds"]) for m in moves if m["nodes"] >= limit]
    seconds = sum(t for _, t in timed)
    depths = sorted(m["depth"] for m in moves)

    def mean(key):
        v = [m[key] for m in moves if m[key] is not None]
        return sum(v) / len(v) if v else None

    left = [m["left"] for m in moves if m["left"] is not None]
    return {"moves": len(moves), "knps": sum(n for n, _ in timed) / seconds / 1000 if seconds else None,
            "coverage": len(timed) / len(moves), "depth": mean("depth"),
            "median_depth": depths[len(depths) // 2], "seldepth": mean("sd"), "hashfull": mean("hashfull"),
            "min_left": min(left) if left else None, "nodes": mean("nodes"), "ms": 1000 * mean("seconds")}


def active_hours(games, gap=120):
    """Wall time covered by games, excluding pauses longer than gap seconds."""
    spans = []
    for g in games:
        try:
            spans.append(tuple(datetime.strptime(g["tags"][k], "%Y-%m-%dT%H:%M:%S %z").timestamp()
                               for k in ("GameStartTime", "GameEndTime")))
        except (KeyError, ValueError):
            pass
    total, start, end = 0.0, None, None
    for a, b in sorted(spans):
        if start is None or a > end + gap:
            total += 0 if start is None else end - start
            start, end = a, b
        else:
            end = max(end, b)
    return (total + (end - start if start is not None else 0)) / 3600


def analyse(games, spec, cand):
    ref, limit, sp = spec["reference"], spec["conditions"]["nodes"], spec["sprt"]
    pairs = defaultdict(dict)
    for g in games:
        pairs[g["opening"]][g["colour"]] = g["points"]
    complete = {k: v for k, v in pairs.items() if len(v) == 2}
    r = {"games": len(games), "wdl": wdl(games), "score": sum(g["points"] for g in games) / len(games),
         "white": wdl([g for g in games if g["colour"] == "white"]),
         "black": wdl([g for g in games if g["colour"] == "black"]),
         "draw_ratio": sum(g["points"] == 0.5 for g in games) / len(games),
         "plies": sum(g["plies"] for g in games) / len(games),
         "endings": Counter(g["ending"] for g in games),
         "terminations": Counter(g["termination"] for g in games),
         "cand": engine_stats(games, cand, limit), "ref": engine_stats(games, ref, limit),
         "phases": [(label, engine_stats(games, cand, limit, lo, hi), engine_stats(games, ref, limit, lo, hi))
                    for label, lo, hi in PHASES],
         "hours": active_hours(games), "pairs": len(complete)}
    if len(complete) >= 2:
        s = stats(complete)
        x = s["pair_scores"]
        n, mean = len(x), s["paired_score"]
        var = sum((v - mean) ** 2 for v in x) / n
        s0, s1 = (1 / (1 + 10 ** (-sp[k] / 400)) for k in ("elo0", "elo1"))
        upper = math.log((1 - sp["beta"]) / sp["alpha"])
        lower = math.log(sp["beta"] / (1 - sp["alpha"]))
        llr = (s1 - s0) * (2 * sum(x) - n * (s0 + s1)) / (2 * var) if var > 0 else 0.0
        se = s["se_elo"]
        r.update(elo=s["elo"], ci=1.96 * se, penta=s["pentanomial"], llr=llr, bounds=(lower, upper),
                 los=0.5 * (1 + math.erf(s["elo"] / se / math.sqrt(2))) if se > 0 else None,
                 nelo=(mean - 0.5) / math.sqrt(2 * var) * 800 / math.log(10) if var > 0 else None)
    return r


def f(value, spec=".1f"):
    return "-" if value is None else format(value, spec)


def render(results, spec, root):
    ref, cap = spec["reference"], 2 * spec["sprt"]["cap_rounds"]
    out = [f"# ARENA scoreboard ({root}) - {datetime.now():%Y-%m-%d %H:%M:%S}", "",
           f"Candidate versus {ref}, {spec['conditions']['nodes']:,} nodes per move. "
           "W/D/L and Elo are the candidate's.", "",
           "| Candidate | Status | Games | W/D/L | Score | Elo ± 95% | LOS | LLR [bounds] | "
           "kNPS cand / S000 | Depth cand / S000 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for cand, status, r in results:
        if not r:
            out.append(f"| {cand} | {status} |" + " - |" * 8)
            continue
        c, s = r["cand"], r["ref"]
        elo = f"{r['elo']:+.1f} ± {r['ci']:.1f}" if "elo" in r else "-"
        llr = f"{r['llr']:+.2f} [{r['bounds'][0]:.2f}, {r['bounds'][1]:.2f}]" if "llr" in r else "-"
        los = f"{100 * r['los']:.1f}%" if r.get("los") is not None else "-"
        out.append(f"| {cand} | {status} | {r['games']:,} | {r['wdl']} | {100 * r['score']:.2f}% | {elo} | "
                   f"{los} | {llr} | {f(c and c['knps'], '.0f')} / {f(s and s['knps'], '.0f')} | "
                   f"{f(c and c['depth'], '.2f')} / {f(s and s['depth'], '.2f')} |")
    for cand, status, r in results:
        if not r:
            continue
        rate = r["games"] / r["hours"] if r["hours"] > 0 else None
        out += ["", f"## {cand} ({status})", "",
                f"- As White W/D/L {r['white']} · as Black {r['black']}",
                f"- Draw ratio {100 * r['draw_ratio']:.1f}% · mean length {r['plies']:.0f} plies",
                f"- Complete pairs {r['pairs']:,} · pentanomial [LL, LD, DD/WL, WD, WW] {r.get('penta', '-')} "
                f"· normalized Elo {f(r.get('nelo'), '+.1f')}",
                f"- Pace {f(rate, '.0f')} games/hour over {r['hours']:.2f} active hours"
                + (f" · {(cap - r['games']) / rate:.1f} h to the {cap:,}-game cap" if rate and status != "finished" else ""),
                "", "| Engine | Moves | kNPS (cov) | Mean depth | Median depth | Seldepth | Logged nodes/move "
                "| ms/move | Hash full | Lowest clock |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for name, e in ((cand, r["cand"]), (ref, r["ref"])):
            if e:
                out.append(f"| {name} | {e['moves']:,} | {f(e['knps'], '.0f')} ({100 * e['coverage']:.0f}%) | "
                           f"{e['depth']:.2f} | {e['median_depth']} | {f(e['seldepth'], '.2f')} | {e['nodes']:,.0f} | "
                           f"{e['ms']:.0f} | {f(None if e['hashfull'] is None else e['hashfull'] / 10, '.1f')}% | "
                           f"{f(e['min_left'], '.0f')} s |")
        out += ["", "| Phase | Depth cand / S000 | Seldepth cand / S000 | kNPS cand / S000 |", "|---|---|---|---|"]
        for label, c, s in r["phases"]:
            if c and s:
                out.append(f"| {label} | {c['depth']:.2f} / {s['depth']:.2f} | "
                           f"{f(c['seldepth'], '.2f')} / {f(s['seldepth'], '.2f')} | "
                           f"{f(c['knps'], '.0f')} / {f(s['knps'], '.0f')} |")
        out += ["", "Endings: " + ", ".join(f"{k} {v}" for k, v in r["endings"].most_common()),
                "", "PGN termination tags: " + ", ".join(f"{k} {v}" for k, v in r["terminations"].most_common())]
        odd = {k: v for k, v in r["terminations"].items() if k not in ("normal", "adjudication")}
        if odd:
            out += ["", f"**Check these terminations (time, crash or illegal move): {odd}**"]
        if r["conflicts"]:
            out += ["", f"**PGN integrity: {r['conflicts']} conflicting replayed games.**"]
    out += ["", "LLR is the normal approximation recomputed here; fastchess decides. Elo, LOS and LLR "
            "from an unfinished SPRT are interim and swing widely early on."]
    return "\n".join(out) + "\n"


def close_prompt():
    """Keep a scoreboard window open at the end; harmless when there is no console input."""
    try:
        input("Press Enter to close.")
    except EOFError:
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arena", type=Path, default=Path("C:/Users/walte/chessprogram/LOBE-Arena"))
    p.add_argument("--root", default="arena-v1", help="run folder, e.g. arena-v1-smoke")
    p.add_argument("--spec", type=Path, default=HERE / "arena-spec-v1.json")
    p.add_argument("--watch", type=int, help="refresh interval in seconds")
    p.add_argument("--while", dest="lock", type=Path, help="stop watching once this file disappears")
    p.add_argument("--every-games", type=int, default=0,
                   help="refresh whenever this many new games have finished (all matches together)")
    p.add_argument("--until-idle", action="store_true",
                   help="with --every-games: stop once no match under the run folder is running")
    p.add_argument("--max-pairs", type=int, default=0,
                   help="screen rule: count only each match's first N openings (frozen order), as the result does")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    base = a.arena / a.root
    if not base.is_dir():
        p.error(f"No such run folder: {base}")
    index = None
    if a.max_pairs > 0:
        lines = Path(spec["openings"]["file"]).read_text(encoding="utf-8").splitlines()
        index = {" ".join(x.split()[:4]): i for i, x in enumerate(lines) if x.strip()}

    def finished_games():  # cheap poll: count completed result tags without parsing
        total = 0
        for cand in spec["queue"]:
            f = base / cand / "games.pgn"
            if f.exists():
                total += f.read_bytes().count(b"\n[Result ")
        return total

    seen_running = False

    def any_running():  # "idle" only counts once a match has been seen running (startup grace)
        nonlocal seen_running
        running = any((base / cand / "RUNNING").exists() for cand in spec["queue"])
        seen_running = seen_running or running
        return running or not seen_running

    while True:
        last_count = finished_games()
        results = []
        for cand in spec["queue"]:
            d = base / cand
            if not (d / "games.pgn").exists():
                results.append((cand, "not started", None))
                continue
            games, replays, conflicts = read_games(d / "games.pgn", cand, spec["reference"])
            if index is not None:  # the screen's first N openings only (games in flight past N are ignored)
                games = [g for g in games if index.get(g["opening"], a.max_pairs) < a.max_pairs]
            status ="finished" if (d / "DONE").exists() else "running" if (d / "RUNNING").exists() else "paused"
            r = analyse(games, spec, cand) if games else None
            if r:
                r["conflicts"] = conflicts
            results.append((cand, status, r))
        text = render(results, spec, a.root)
        if index is not None:
            text = text.replace("\n", f"\n\nScreen rule: each match's first {a.max_pairs} opening pairs "
                                      f"({2 * a.max_pairs} games).\n", 1)
        temp = base / "scoreboard.md.tmp"
        temp.write_text(text, encoding="utf-8")
        temp.replace(base / "scoreboard.md")
        if a.watch or a.every_games:
            print("\033[2J\033[H", end="")
        print(text, flush=True)
        if a.every_games:
            if a.until_idle and not any_running():
                print("No match is running; final scoreboard above.")
                close_prompt()
                return
            while finished_games() - last_count < a.every_games and not (a.until_idle and not any_running()):
                time.sleep(3)
            continue
        if not a.watch:
            return
        if a.lock and not a.lock.exists():
            print("Match session ended; final scoreboard above.")
            close_prompt()
            return
        waited = 0
        while waited < max(5, a.watch) and not (a.lock and not a.lock.exists()):
            time.sleep(2)
            waited += 2


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
