"""Pure accounting for N003-C. No engine imports or production acceptance."""
from collections import Counter
from itertools import combinations

ALT_BUDGETS=(10000,25000,50000)
TIERS=(50000,200000)
MARGIN=25


def interval(report, move):
    cp=report.get("cp")
    lo,hi=report.get("lowerbound"),report.get("upperbound")
    pv=report.get("pv") or []
    if (report.get("move")!=move or not pv or pv[0]!=move
            or report.get("score_reported") is not True or type(cp) is not int
            or report.get("mate") is not None or (lo and hi)):
        return None
    return (None if hi else cp,None if lo else cp)


def direction(a,b):
    if a is None or b is None:
        return 0,None
    if a[0] is not None and b[1] is not None and a[0]-b[1]>=MARGIN:
        return 1,a[0]-b[1]
    if b[0] is not None and a[1] is not None and b[0]-a[1]>=MARGIN:
        return -1,b[0]-a[1]
    return 0,None


def stable_pair(grades,a,b):
    ds=[direction(interval(grades[str(t)][a],a),interval(grades[str(t)][b],b)) for t in TIERS]
    if not ds[0][0] or ds[0][0]!=ds[1][0]:
        return None
    return dict(preferred=a if ds[0][0]>0 else b,inferior=b if ds[0][0]>0 else a,
                min_gap_cp=min(g for _,g in ds),status="provisional_two_tier")


def nodes(report):
    n=report.get("nodes")
    if type(n) is not int or n<0:
        raise ValueError("Missing or invalid actual UCI nodes")
    return n


def root_metrics(g,budget=None):
    base=set(g["baseline_candidates"])
    alt=None if budget is None else g["alternatives"][str(budget)]
    extra=set() if alt is None else {alt["move"]}
    if extra & base:
        raise ValueError("Restricted search returned an excluded move")
    selected=base|extra
    eligible=sorted(m for m in selected if g["children"][m]["static_candidate"])
    pairs=[]
    for a,b in combinations(eligible,2):
        p=stable_pair(g["grades"],a,b)
        if p:
            p["new"]=bool({a,b}&extra)
            p["child_pair_key"]=sorted((g["children"][a]["board_key"],g["children"][b]["board_key"]))
            pairs.append(p)
    screen=sum(nodes(r) for r in g["screen"].values())+nodes(g["reference"])
    grading=sum(nodes(g["grades"][str(t)][m]) for t in TIERS for m in eligible)
    discovery=0 if alt is None else nodes(alt)
    return dict(candidates=len(selected),eligible_children=len(eligible),possible_pairs=len(eligible)*(len(eligible)-1)//2,
                stable_pairs=pairs,new_stable_pairs=sum(p["new"] for p in pairs),
                new_eligible_children=len(set(eligible)&extra),screen_nodes=screen,
                restricted_nodes=discovery,grading_nodes=grading,total_nodes=screen+discovery+grading,
                eligible_child_keys=[g["children"][m]["board_key"] for m in eligible])


def summarize(groups):
    arms={}
    for arm,b in [("baseline",None),*((str(t),t) for t in ALT_BUDGETS)]:
        rows=[root_metrics(g,b) for g in groups]
        pairs=[p for r in rows for p in r["stable_pairs"]]
        unique={tuple(p["child_pair_key"]) for p in pairs}
        unique_new={tuple(p["child_pair_key"]) for p in pairs if p["new"]}
        total=sum(r["total_nodes"] for r in rows)
        added=sum(r["restricted_nodes"] for r in rows)+sum(r["grading_nodes"]-root_metrics(g)["grading_nodes"] for r,g in zip(rows,groups))
        arms[arm]=dict(roots=len(rows),singletons=sum(r["eligible_children"]<2 for r in rows),
                       roots_with_stable_pair=sum(bool(r["stable_pairs"]) for r in rows),
                       candidate_occurrences=sum(r["candidates"] for r in rows),
                       distinct_child_boards=len({k for r in rows for k in r["eligible_child_keys"]}),
                       possible_pair_occurrences=sum(r["possible_pairs"] for r in rows),
                       provisional_pair_occurrences=len(pairs),distinct_provisional_board_pairs=len(unique),
                       new_provisional_pair_occurrences=sum(r["new_stable_pairs"] for r in rows),
                       distinct_new_board_pairs=len(unique_new),
                       new_eligible_child_occurrences=sum(r["new_eligible_children"] for r in rows),
                       screen_nodes=sum(r["screen_nodes"] for r in rows),
                       restricted_nodes=sum(r["restricted_nodes"] for r in rows),
                       grading_nodes=sum(r["grading_nodes"] for r in rows),
                       standalone_total_nodes=total,incremental_nodes=added,
                       provisional_pairs_per_million_nodes=len(unique)*1e6/total if total else None,
                       new_pairs_per_million_incremental_nodes=len(unique_new)*1e6/added if added else None)
    executed=sum(sum(nodes(r) for r in g["screen"].values())+nodes(g["reference"])+
                 sum(nodes(r) for r in g["alternatives"].values() if r is not None)+
                 sum(nodes(r) for grades in g["grades"].values() for r in grades.values()) for g in groups)
    return dict(roots=len(groups),arms=arms,actual_experiment_search_nodes=executed,
                qualified_production_pairs=None,
                limitation="Two-tier same-direction interval separation is provisional, not deep referee truth. Arms share the same roots and cached grading; standalone costs are counterfactual, not additive.")
