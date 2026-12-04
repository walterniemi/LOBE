#!/usr/bin/env python3
"""ARENA leaderboard: one line per queued candidate from each run's summary.json (no engines).

  py -3 -I -B report.py --arena C:/Users/walte/chessprogram/LOBE-Arena --spec arena-spec-v1.json
"""
import argparse
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arena", type=Path, required=True)
    p.add_argument("--spec", type=Path, required=True)
    a = p.parse_args()
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    lines = ["| Candidate | Status | Games | Pentanomial | Elo ± 95% | fastchess | Independent check |",
             "|---|---|---|---|---|---|---|"]
    for c in spec["queue"]:
        d = a.arena / "arena-v1" / c
        s = json.loads((d / "summary.json").read_text()) if (d / "summary.json").exists() else None
        status = "finished" if (d / "DONE").exists() else "in progress" if s else "not started"
        if s:
            lines.append(f"| {c} | {status} | {s['games']} | {s['pentanomial']} | {s['elo']:+.1f} ± "
                         f"{1.96 * s['elo_se']:.1f} | {s['fastchess'].get('accepted') or '-'} | {s['independent_decision']} |")
        else:
            lines.append(f"| {c} | {status} | - | - | - | - | - |")
    text = "\n".join(lines) + "\n"
    (a.arena / "arena-v1").mkdir(exist_ok=True)
    (a.arena / "arena-v1" / "leaderboard.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
