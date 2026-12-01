"""N003 v2: trainable yields, common-cohort comparisons and descriptive confidence."""
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean
from metrics import TIERS, exact_cp, deep_cp, stable_gap, pair_weight


def ratio(count, nodes):
    return 1e6 * count / nodes if nodes else None


def pv_prefix(a, b):
    x, y = a.get("pv", []), b.get("pv", [])
    n = 0
    for u, v in zip(x, y):
        if u != v:
            break
        n += 1
    return n if x and y else None


def bin_of(value, edges):
    if value is None:
        return "unknown"
    for edge in edges:
        if value <= edge:
            return "le_" + str(edge)
    return "gt_" + str(edges[-1])


def confidence(groups):
    # Every eligible observed child/pair gets a row, including missing cheap/deep evidence.
    # PV agreement is full reported UCI prefix length, not just the forced root.
    values, pairs = [], []
    for g in groups:
        pid = g["root"]["id"]
        for t0, t1 in zip(TIERS, TIERS[1:]):
            a, b = (g["tiers"][str(t)] for t in (t0, t1))
            deep = g.get("deep", {}).get("forced", {})
            for move, child in g["children"].items():
                if not child["static_eligible"]:
                    continue
                x, y = exact_cp(a.get(move, {})), exact_cp(b.get(move, {}))
                truth = deep_cp(deep.get(move, {}))
                drift = abs(x-y) if x is not None and y is not None else None
                values.append(dict(root=pid, move=move, tiers=[t0,t1], bucket=child["material_bucket"],
                    audit="deep" in g, drift_cp=drift,
                    pv_prefix=pv_prefix(a.get(move, {}), b.get(move, {})),
                    early_error_cp=abs(x-truth) if x is not None and truth is not None else None,
                    late_error_cp=abs(y-truth) if y is not None and truth is not None else None))
            eligible = sorted(m for m,c in g["children"].items() if c["static_eligible"])
            for left,right in combinations(eligible,2):
                x,y,z,w = (exact_cp(d.get(m,{})) for d,m in
                           ((a,left),(a,right),(b,left),(b,right)))
                early = None if x is None or y is None else x-y
                late = None if z is None or w is None else z-w
                agreement = ("unknown" if early is None or late is None else "tie" if not early or not late
                             else "agree" if (early>0)==(late>0) else "reverse")
                truth = stable_gap(deep.get(left,{}),deep.get(right,{}))
                pairs.append(dict(root=pid,moves=[left,right],tiers=[t0,t1],audit="deep" in g,
                    early_gap_cp=early,late_gap_cp=late,agreement=agreement,deep_gap_cp=truth,
                    late_correct=None if truth is None or late in (None,0) else (late>0)==(truth>0)))
    # Exploratory strata, not acceptance cutoffs. Unresolved evidence is visible.
    value_bins, pair_bins = {}, {}
    for t0,t1 in zip(TIERS,TIERS[1:]):
        name=f"{t0}-{t1}"
        v=defaultdict(list)
        p=defaultdict(list)
        for r in values:
            if r["audit"] and r["tiers"]==[t0,t1]:
                for k in ("drift_cp","pv_prefix","bucket"):
                    label = (bin_of(r[k], [10,25,50,100]) if k=="drift_cp" else
                             bin_of(r[k],[1,2,4,8]) if k=="pv_prefix" else str(r[k]))
                    v[k+":"+label].append(r)
        for r in pairs:
            if r["audit"] and r["tiers"]==[t0,t1]:
                gap=r["late_gap_cp"]
                for label in ("agreement:"+r["agreement"],
                              "separation:"+bin_of(None if gap is None else abs(gap),[25,50,100])):
                    p[label].append(r)
        value_bins[name]={k:dict(n=len(rs),common_n=sum(r["early_error_cp"] is not None and
                        r["late_error_cp"] is not None for r in rs),
                        early_mae=mean(both0) if (both0:=[r["early_error_cp"] for r in rs
                          if r["early_error_cp"] is not None and r["late_error_cp"] is not None]) else None,
                        late_mae=mean(both1) if (both1:=[r["late_error_cp"] for r in rs
                          if r["early_error_cp"] is not None and r["late_error_cp"] is not None]) else None)
                          for k,rs in v.items()}
        pair_bins[name]={k:dict(n=len(rs),correct=sum(r["late_correct"] is True for r in rs),
                         incorrect=sum(r["late_correct"] is False for r in rs),
                         unknown=sum(r["late_correct"] is None for r in rs)) for k,rs in p.items()}
    return dict(value_rows=values,pair_rows=pairs,audit_value_bins=value_bins,audit_pair_bins=pair_bins)


def learning_summary(groups):
    screen = sum(r["nodes"] for g in groups for r in g["screen"].values())
    discovery = sum(g["candidate_reference"]["nodes"] for g in groups)
    forced = {str(t):sum(r["nodes"] for g in groups for r in g["tiers"][str(t)].values())
              for t in TIERS}
    deep_nodes=sum(g["deep"]["reference"]["nodes"]+sum(r["nodes"] for r in g["deep"]["forced"].values())
                   for g in groups if "deep" in g)
    total=screen+discovery+sum(forced.values())+deep_nodes
    tiers={}
    common_values=[]
    common_pairs=[]
    qualified_values=qualified_pairs=0
    for g in groups:
        cs=g["children"]
        deep=g.get("deep",{}).get("forced",{})
        eligible=sorted(m for m,c in cs.items() if c["static_eligible"])
        for m in eligible:
            truth=deep_cp(deep.get(m,{}))
            scores=[exact_cp(g["tiers"][str(t)].get(m,{})) for t in TIERS]
            if truth is not None:
                qualified_values+=1
                if all(s is not None for s in scores):
                    common_values.append([abs(s-truth) for s in scores])
        for a,b in combinations(eligible,2):
            gap=stable_gap(deep.get(a,{}),deep.get(b,{}))
            if gap is None:
                continue
            qualified_pairs+=1
            gaps=[]
            for t in TIERS:
                x,y=(exact_cp(g["tiers"][str(t)].get(m,{})) for m in (a,b))
                gaps.append(None if x is None or y is None else x-y)
            if all(s is not None for s in gaps):
                common_pairs.append([None if s==0 else (s>0)==(gap>0) for s in gaps])
    for i,t in enumerate(TIERS):
        raw=trainable=provisional_pairs=audited_correct_pairs=0
        buckets=Counter()
        for g in groups:
            cheap=g["tiers"][str(t)]
            eligible=[]
            for m,r in cheap.items():
                cp=exact_cp(r)
                if cp is not None:
                    raw+=1
                    if g["children"][m]["static_eligible"]:
                        trainable+=1
                        buckets[g["children"][m]["material_bucket"]]+=1
                        eligible.append(m)
            for a,b in combinations(eligible,2):
                gap=exact_cp(cheap[a])-exact_cp(cheap[b])
                if not gap:
                    continue
                provisional_pairs+=1
                deep=g.get("deep",{}).get("forced",{})
                truth=stable_gap(deep.get(a,{}),deep.get(b,{}))
                if truth is not None and (gap>0)==(truth>0):
                    audited_correct_pairs+=1
        n=forced[str(t)]
        # Isolated-tier hypothetical cost excludes other calibration tiers and deep audit.
        isolated=screen+discovery+n
        tiers[str(t)]=dict(raw_labels=raw,static_compatible_labels=trainable,
            provisional_nontied_pairs=provisional_pairs,audited_correct_pairs=audited_correct_pairs,
            raw_per_million_forced_nodes=ratio(raw,n),trainable_per_million_forced_nodes=ratio(trainable,n),
            trainable_per_million_isolated_tier_nodes=ratio(trainable,isolated),
            audited_correct_pairs_per_million_total_calibration_nodes=ratio(audited_correct_pairs,total),
            child_buckets={str(b):buckets[b] for b in range(8)},
            common_audited_value_n=len(common_values),
            common_audited_value_mae=mean(r[i] for r in common_values) if common_values else None,
            common_audited_pair_n=len(common_pairs),
            common_correct=sum(r[i] is True for r in common_pairs),
            common_incorrect=sum(r[i] is False for r in common_pairs),
            common_tied=sum(r[i] is None for r in common_pairs))
    return dict(tiers=tiers,screen_nodes=screen,discovery_nodes=discovery,forced_nodes=forced,
        deep_nodes=deep_nodes,total_search_nodes=total,
        static_elapsed_seconds=sum(c["static_elapsed_seconds"] for g in groups for c in g["children"].values()),
        group_elapsed_seconds=sum(g.get("group_elapsed_seconds",0) for g in groups),
        deep_trainable_values=qualified_values,deep_stable_trainable_pairs=qualified_pairs,
        deep_values_per_million_total_nodes=ratio(qualified_values,total),
        deep_pairs_per_million_total_nodes=ratio(qualified_pairs,total),
        accepted_production_labels=None,
        note="Static-compatible cheap labels are provisional. No calibrated acceptance policy yet. Static evaluation cost measured in elapsed seconds, not invented search nodes.",
        confidence=confidence(groups))
