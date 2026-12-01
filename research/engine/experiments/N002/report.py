"""Summarize only qualified D30 comparisons, preserving unknown and recovery reversals."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import median

BUDGETS = ("25000", "50000", "100000", "200000", "200ms")


def supported(group, move):
    ref = group["reference"]
    if ref["target_status"] != "cp":
        return None
    vals = group["siblings"]
    chosen = vals[move]["teacher_parent_cp"]
    target = vals[ref["move"]]["teacher_parent_cp"]
    if chosen is None or target is None:
        return None
    return target - chosen <= 25


def comparison(groups):
    summary = {}
    for key in ("full","small"):
        rows = [[supported(g, g["runs"][key][b]["move"]) for b in BUDGETS] for g in groups]
        by_budget = {}
        for i,b in enumerate(BUDGETS):
            statuses = [r[i] for r in rows]
            by_budget[b] = dict(supported=statuses.count(True), inferior=statuses.count(False),
                                unknown=statuses.count(None),
                                median_nodes=median(g["runs"][key][b]["nodes"] for g in groups),
                                median_elapsed_ms=round(1000*median(g["runs"][key][b]["elapsed_seconds"]
                                                                    for g in groups),1))
        first = Counter()
        reversal = 0
        for row in rows:
            nodes = row[:-1]
            hit = next((i for i,v in enumerate(nodes) if v is True), None)
            if hit is None:
                first["unknown" if None in nodes else "never"] += 1
            else:
                first[BUDGETS[hit]] += 1
                reversal += any(v is False for v in nodes[hit+1:])
        summary[key] = dict(budgets=by_budget, first_observed_supported=dict(first), later_lost=reversal)
    paired = {}
    for budget in BUDGETS:
        count = Counter()
        for g in groups:
            a,b = (supported(g, g["runs"][k][budget]["move"]) for k in ("full","small"))
            label = "unknown" if a is None or b is None else ("both" if a and b else
                    "full_only" if a else "small_only" if b else "neither")
            count[label] += 1
        paired[budget] = dict(count)
    return dict(positions=len(groups), builds=summary, paired=paired)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("study",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    groups=[json.loads((a.study/f"group-{i:02}.json").read_text()) for i in range(40)]
    summary={"all":comparison(groups)}
    for group in sorted({g["root"]["group"] for g in groups}):
        summary[group]=comparison([g for g in groups if g["root"]["group"]==group])
    with a.out.open("x") as f:
        print(json.dumps(summary, indent=2),file=f)


if __name__=="__main__":
    main()
