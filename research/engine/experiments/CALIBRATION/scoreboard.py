#!/usr/bin/env python3
"""Live scoreboard for a LOBE-20 CALIBRATION arena folder.

Reads only accepted game receipts (the games the official summary counts), never the runner's state, and
refreshes whenever --every-games new games have been accepted. It writes <out>/scoreboard.md and prints the
same text. Run it in its own window; it cannot slow or alter the games.

  py -3 -u scoreboard.py --out C:/Users/walte/chessprogram/LOBE-Arena/lobe20-quintet-100k-v1 --every-games 10 --until-idle
"""
import argparse
import json
import math
import re
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

REFERENCE = "CONTROL"
LABEL = {"CONTROL": "S020"}


def elo(p):
    return 400 * math.log10(p / (1 - p)) if 0 < p < 1 else None


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def points(r, arm):
    if r["result"] == "1/2-1/2":
        return 0.5
    return float((r["result"] == "1-0") == (r["white"] == arm))


class Games:
    """Accepted games, read once each (receipts and their immutable attempts never change)."""

    def __init__(self, out):
        self.out, self.rows = out, {}

    def count(self):
        return sum(1 for _ in (self.out / "games").glob("*/accepted.json"))

    def refresh(self):
        for p in (self.out / "games").glob("*/accepted.json"):
            gid = p.parent.name
            if gid in self.rows:
                continue
            try:
                r = json.loads(p.read_text(encoding="utf8"))
                attempt = p.parent / r["attempt"]
                engines = {}
                for line in (attempt / "moves.jsonl").read_text(encoding="utf8").splitlines():
                    m = json.loads(line)
                    e = engines.setdefault(m["engine"], {"moves": 0, "nodes": 0, "depth": 0, "tnodes": 0, "secs": 0.0})
                    e["moves"] += 1
                    e["nodes"] += m["nodes"] or 0
                    e["depth"] += m["depth"] or 0
                    if m.get("engine_seconds"):
                        e["tnodes"] += m["nodes"] or 0
                        e["secs"] += m["engine_seconds"]
                term = re.search(r'\[Termination "([^"]+)"\]', (attempt / "games.pgn").read_text(encoding="utf8"))
            except (OSError, ValueError, KeyError):
                continue  # not readable yet; picked up on the next refresh
            self.rows[gid] = {"r": r, "engines": engines, "termination": term.group(1) if term else "?",
                              "finished": p.stat().st_mtime}
        return list(self.rows.values())


def engine_line(games, name):
    tot = {"moves": 0, "nodes": 0, "depth": 0, "tnodes": 0, "secs": 0.0}
    for g in games:
        for k, v in g["engines"].get(name, {}).items():
            tot[k] += v
    if not tot["moves"]:
        return None
    return {"knps": tot["tnodes"] / tot["secs"] / 1000 if tot["secs"] else None,
            "depth": tot["depth"] / tot["moves"], "moves": tot["moves"]}


def analyse(games, arm):
    rs = [g["r"] for g in games]
    pts = [points(r, arm) for r in rs]
    res = {"games": len(rs), "w": pts.count(1.0), "d": pts.count(0.5), "l": pts.count(0.0),
           "score": sum(pts) / len(pts)}
    for colour in ("white", "black"):
        p = [points(r, arm) for r in rs if r["color"] == colour]
        res[colour] = f"{p.count(1.0)}/{p.count(0.5)}/{p.count(0.0)}"
    by_opening = {}
    for r in rs:
        by_opening.setdefault(r["opening"], []).append(r)
    pairs = [sum(points(r, arm) for r in g) / 2 for g in by_opening.values()
             if len(g) == 2 and {r["color"] for r in g} == {"white", "black"}]
    res["pairs"] = len(pairs)
    res["penta"] = [sum(1 for x in pairs if abs(x - k / 4) < 1e-9) for k in range(5)]
    if len(pairs) >= 2:
        m = sum(pairs) / len(pairs)
        sd = math.sqrt(sum((x - m) ** 2 for x in pairs) / (len(pairs) - 1))
        se = sd / math.sqrt(len(pairs))
        res["elo"], res["ci"] = elo(m), None
        if se > 0:  # identical pair results give no spread: no interval yet
            lo, hi = elo(m - 1.96 * se), elo(m + 1.96 * se)
            if None not in (lo, hi):
                res["ci"] = (hi - lo) / 2
            res["los"] = phi((m - 0.5) / se)
    res["arm"], res["ref"] = engine_line(games, arm), engine_line(games, REFERENCE)
    res["endings"] = Counter(g["termination"] for g in games)
    res["plies"] = sum(r["plies"] for r in rs) / len(rs)
    return res


def active_hours(times, gap=300):
    times = sorted(times)
    return sum(min(b - a, gap) for a, b in zip(times, times[1:])) / 3600


def f(v, spec=".1f"):
    return "-" if v is None else format(v, spec)


def render(out, plan, games, status):
    arms = list(dict.fromkeys(t["arm"] for t in plan["tasks"]))
    per_arm = sum(1 for t in plan["tasks"] if t["arm"] == arms[0])
    total = len(plan["tasks"])
    budget = f"{plan['nodes']:,} nodes per move" if plan.get("mode") == "nodes" else f"{plan.get('ms')} ms per move"
    lines = [f"# LOBE-20 CALIBRATION scoreboard - {datetime.now():%Y-%m-%d %H:%M:%S}", "",
             f"Status **{status}** · {len(games):,} of {total:,} games accepted · each arm versus S020, {budget}, "
             f"{plan['workers']} workers · screen of {per_arm // 2} opening pairs per arm.", "",
             "| Arm | Games | W/D/L | Score | Elo ± 95% | LOS | Pairs | Pentanomial [LL,LD,DD/WL,WD,WW] "
             "| kNPS arm / S020 | Depth arm / S020 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    detail = []
    for arm in arms:
        mine = [g for g in games if g["r"]["arm"] == arm]
        if not mine:
            lines.append(f"| {arm} | 0 / {per_arm} |" + " - |" * 8)
            continue
        a = analyse(mine, arm)
        if a.get("elo") is None:
            e = "-"
        elif a["ci"] is None:
            e = f"{a['elo']:+.1f} (too few pairs)"
        else:
            e = f"{a['elo']:+.1f} ± {a['ci']:.1f}"
        los = f"{100 * a['los']:.1f}%" if a.get("los") is not None else "-"
        c, s = a["arm"], a["ref"]
        lines.append(f"| {arm} | {a['games']} / {per_arm} | {a['w']}/{a['d']}/{a['l']} | {100 * a['score']:.2f}% | {e} | "
                     f"{los} | {a['pairs']} | {a['penta']} | {f(c and c['knps'], '.0f')} / {f(s and s['knps'], '.0f')} | "
                     f"{f(c and c['depth'], '.2f')} / {f(s and s['depth'], '.2f')} |")
        detail.append(f"- **{arm}**: as White {a['white']} · as Black {a['black']} · mean length {a['plies']:.0f} plies"
                      f" · endings: " + ", ".join(f"{k} {v}" for k, v in a["endings"].most_common()))
    hours = active_hours([g["finished"] for g in games])
    rate = (len(games) - 1) / hours if hours > 0 and len(games) > 1 else None
    pace = f"Pace {f(rate, '.0f')} games/hour"
    if rate and len(games) < total:
        pace += f" · about {(total - len(games)) / rate:.1f} h to finish"
    lines += ["", pace, "", *detail, "",
              "Live view of accepted games only. Elo, interval and LOS use complete opening pairs (normal "
              "approximation); the official result is summary.json (paired bootstrap) at the end. No early stopping: "
              "interim numbers swing widely and decide nothing.",
              "Game end: checkmate, stalemate, insufficient material, actual threefold repetition, 50-move rule, "
              "or a draw at the 300-ply cap."]
    return "\n".join(lines) + "\n"


def close_prompt():
    try:
        input("Press Enter to close.")
    except EOFError:
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, required=True, help="arena output folder (the one holding plan.json)")
    p.add_argument("--every-games", type=int, default=0, help="refresh after this many newly accepted games")
    p.add_argument("--until-idle", action="store_true",
                   help="with --every-games: stop once the arena has not been running for --idle-seconds")
    p.add_argument("--idle-seconds", type=int, default=90)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    out = a.out.resolve()
    lock = out / "RUNNING"
    started = last_seen = time.time()
    seen = False

    def idle():  # tolerates the short gap between the pilot and the full run
        nonlocal seen, last_seen
        if lock.exists():
            seen, last_seen = True, time.time()
            return False
        if not seen and time.time() - started < 180:  # startup grace
            return False
        return time.time() - last_seen >= a.idle_seconds

    while not (out / "plan.json").exists():
        if a.until_idle and idle():
            print(f"No plan.json in {out}; nothing to show.")
            close_prompt()
            return
        print(f"Waiting for the arena to start in {out} ...", flush=True)
        time.sleep(5)
    plan = json.loads((out / "plan.json").read_text(encoding="utf8"))
    store = Games(out)
    while True:
        games = store.refresh()
        status = ("running" if lock.exists() else "finished" if len(games) == len(plan["tasks"])
                  else "stopping" if (out / "STOP").exists() else "paused")
        text = render(out, plan, games, status)
        tmp = out / "scoreboard.md.tmp"
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(out / "scoreboard.md")
        if a.every_games:
            print("\033[2J\033[H", end="")
        print(text, flush=True)
        if not a.every_games:
            return
        if a.until_idle and idle():
            print("The arena is not running; final scoreboard above.")
            close_prompt()
            return
        last = len(games)
        while store.count() - last < a.every_games and not (a.until_idle and idle()):
            time.sleep(3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
