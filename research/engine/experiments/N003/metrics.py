"""Pure N003 calibration and sampled-trajectory metrics; no engine dependencies."""
from itertools import combinations
from statistics import mean

BUDGETS = (25000, 50000, 100000, 200000)
TIERS = (50000, 200000, 1000000)
CHECKPOINTS = ("26", "28", "30")
GAP_CP = 25


def exact_cp(report):
    """Last bestmove-aligned unbounded CP report, not ground truth."""
    if (not report.get("score_reported") or report.get("lowerbound")
            or report.get("upperbound") or report.get("mate") is not None):
        return None
    return report.get("cp")


def deep_cp(report, depth="30"):
    checkpoint = report.get("checkpoints", {}).get(str(depth), {})
    if checkpoint.get("status") != "cp":
        return None
    return checkpoint.get("report", {}).get("cp")


def stable_gap(a, b, minimum=GAP_CP):
    gaps = []
    for depth in CHECKPOINTS:
        x, y = deep_cp(a, depth), deep_cp(b, depth)
        if x is None or y is None:
            return None
        gaps.append(x - y)
    return gaps[-1] if min(gaps) >= minimum or max(gaps) <= -minimum else None


def trajectory(runs, reference, forced, tolerance=GAP_CP):
    """Equal-weight sampled regret; missing labels never count as zero."""
    ref = deep_cp(forced.get(reference.get("move"), {})) if deep_cp(reference) is not None else None
    samples = []
    for budget in BUDGETS:
        move = runs.get(str(budget), {}).get("move")
        cp = deep_cp(forced.get(move, {}))
        signed = None if ref is None or cp is None else ref - cp
        samples.append(dict(budget=budget, move=move, signed_cp=signed,
                            regret_cp=None if signed is None else max(0, signed),
                            supported=None if signed is None else signed <= tolerance))
    flags = [s["supported"] for s in samples]
    first = next((i for i, flag in enumerate(flags) if flag is True), None)
    sustained = next((i for i in range(len(flags)) if all(x is True for x in flags[i:])), None)
    return dict(samples=samples, qualified=sum(x is not None for x in flags),
                cumulative_regret_cp=mean(s["regret_cp"] for s in samples)
                if all(x is not None for x in flags) else None,
                first_sampled_supported=None if first is None else BUDGETS[first],
                sustained_sampled_supported=None if sustained is None else BUDGETS[sustained],
                first_status=("observed" if first is not None else
                              "unknown" if None in flags else "right_censored"),
                later_known_loss=first is not None and False in flags[first+1:])


def pair_weight(runs, preferred, inferior, qualified_gap):
    """Max sampled budget at which the inferior sibling was actually selected.

    A burden proxy, NOT measured incremental cost or uninterrupted duration.
    Unknown evidence yields None. A known unselected inferior has zero burden.
    """
    if qualified_gap is None or qualified_gap < GAP_CP or preferred == inferior:
        return None
    moves = [runs.get(str(b), {}).get("move") for b in BUDGETS]
    if any(not m for m in moves):
        return None
    cost = max((b for b, m in zip(BUDGETS, moves) if m == inferior), default=0)
    from math import log2
    return dict(cost_nodes_proxy=cost, gap_cp=qualified_gap,
                weight=1 + log2(1 + cost / 25000) * min(1, qualified_gap / 100))


def summarize(groups):
    """Tier-wise calibration on the SAME audited candidate identities."""
    out = {"roots": len(groups), "deep_roots": sum("deep" in g for g in groups),
           "screen_nodes": sum(r["nodes"] for g in groups for r in g["screen"].values()),
           "candidate_reference_nodes": sum(g["candidate_reference"]["nodes"] for g in groups),
           "deep_nodes": sum(g["deep"]["reference"]["nodes"] +
                             sum(r["nodes"] for r in g["deep"]["forced"].values())
                             for g in groups if "deep" in g),
           "tiers": {}}
    for tier in TIERS:
        n = eligible = audit_values = missing_values = reliable = correct = wrong = undecided = 0
        errors = []
        for g in groups:
            cheap = g["tiers"][str(tier)]
            n += sum(r["nodes"] for r in cheap.values())
            eligible += sum(exact_cp(r) is not None for r in cheap.values())
            if "deep" not in g:
                continue
            deep = g["deep"]["forced"]
            for move, grade in deep.items():
                target = deep_cp(grade)
                if target is None:
                    continue
                audit_values += 1
                estimate = exact_cp(cheap.get(move, {}))
                if estimate is None:
                    missing_values += 1
                else:
                    errors.append(abs(estimate - target))
            for a, b in combinations(sorted(deep), 2):
                gap = stable_gap(deep[a], deep[b])
                if gap is None:
                    continue
                reliable += 1
                x, y = exact_cp(cheap.get(a, {})), exact_cp(cheap.get(b, {}))
                if x is None or y is None or x == y:
                    undecided += 1
                elif (x > y) == (gap > 0):
                    correct += 1
                else:
                    wrong += 1
        out["tiers"][str(tier)] = dict(nodes=n, unbounded_cp_labels=eligible,
            labels_per_million_forced_nodes=eligible * 1e6 / n if n else None,
            audited_d30_values=audit_values, missing_cheap_values=missing_values,
            matched_mae_cp=mean(errors) if errors else None, matched_value_count=len(errors),
            stable_deep_pairs=reliable, correct_direction=correct, incorrect_direction=wrong,
            undecided=undecided)
    return out
