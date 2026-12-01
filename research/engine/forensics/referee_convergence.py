"""Compare forced-root depth checkpoints from one F004 referee run."""
from itertools import combinations

from grade_search_metrics import compare


CHECKPOINTS = (26, 28, 30)
MAX_DRIFT_CP = 15
MEANINGFUL_CP = 25
MAJOR_CP = 75


def checkpoint_depths(target):
    return sorted({depth for depth in CHECKPOINTS if depth <= target} | {target})


def checkpoints(result, target, node_cap):
    """Keep the last scored report at each nominal depth, including its own flags."""
    lines = result["uci_lines"]
    if any(line["depth"] is None or not 1 <= line["depth"] <= target for line in lines):
        raise ValueError("Referee emitted a scored line outside the requested depth range")
    last = {line["depth"]: line for line in lines}
    achieved = max(last, default=0)
    hit_cap = result["nodes"] is not None and result["nodes"] >= node_cap
    values = {}
    for depth in checkpoint_depths(target):
        line = last.get(depth)
        if line is None:
            status = "missing"
        elif line["pv"][0] != result["move"]:
            status = "different_bestmove"
        elif line["lowerbound"] or line["upperbound"]:
            status = "bounded"
        elif result["nodes"] is None:
            status = "missing_nodes"
        elif hit_cap and depth == achieved:
            # UCI may reprint a previous score when a node stop interrupts the last iteration.
            status = "node_cap_unconfirmed"
        elif line["mate"] is not None:
            status = "mate"
        elif line["cp"] is not None:
            status = "cp"
        else:
            status = "missing_score"
        values[str(depth)] = {"status": status, "report": line}
    return dict(achieved_depth=achieved, node_cap_reached=hit_cap, checkpoints=values,
                target_status=values[str(target)]["status"])


def compare_pair(first, second, grades, target):
    """Report first minus second, measured from the original side to move."""
    samples = []
    for depth, a in grades[first]["checkpoints"].items():
        b = grades[second]["checkpoints"][depth]
        statuses = [a["status"], b["status"]]
        low = high = delta = None
        if all(status in ("bounded", "cp") for status in statuses):
            result = compare(second, first, dict(b["report"], score_reported=True),
                             dict(a["report"], score_reported=True))
            low, high, delta = result["lower_cp"], result["upper_cp"], result["delta_cp"]
        samples.append(dict(depth=int(depth), statuses=statuses, lower_cp=low, upper_cp=high,
                            delta_cp=delta))
    gaps = [sample["delta_cp"] for sample in samples]
    enough = tuple(sample["depth"] for sample in samples) == CHECKPOINTS and None not in gaps
    drifts = [abs(b-a) for a, b in zip(gaps, gaps[1:])] if enough else None
    direction = (all(g > 0 for g in gaps) or all(g < 0 for g in gaps)) if enough else None
    stable = (direction and max(drifts) <= MAX_DRIFT_CP) if enough else None
    final = next(s["delta_cp"] for s in samples if s["depth"] == target)
    return dict(first=first, second=second, by_depth=samples, gap_changes_cp=drifts,
                same_preference=direction, stable_preference=stable,
                meaningful_at_target=None if final is None else abs(final) >= MEANINGFUL_CP,
                major_at_target=None if final is None else abs(final) >= MAJOR_CP)


def comparisons(moves, grades, target):
    return [compare_pair(first, second, grades, target) for first, second in combinations(moves, 2)]
