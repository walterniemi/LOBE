#!/usr/bin/env python3
"""Frozen family-level decision gates. Numerical gains and risk penalties are separate."""
import argparse
import json
from pathlib import Path
import random
import statistics
import zipfile
from h4b5_protocol import SELECTORS,PROTOCOL,sha,require,REFEREE_ORIGINAL,REFEREE_PILOT,canonical,gap,eligible

N=48
DEPTHS=("26","28","30")

def comparison(a,b):
    gaps=[b[d]-a[d] if a[d] is not None and b[d] is not None else None for d in DEPTHS]
    final=gaps[-1];ok=None not in gaps and max(gaps)-min(gaps)<=15
    if not ok:v="unresolved"
    elif final>=75:v="major_improvement"
    elif final>=25:v="improvement"
    elif final<=-75:v="major_regression"
    elif final<=-25:v="regression"
    else:v="no_material_difference"
    return dict(verdict=v,observed_cp=final,qualified_cp=final if ok else None,
                risk_cp=final if ok else -75,gaps_cp=gaps)

def ci(xs,seed=19086):
    if not xs:return None
    r=random.Random(seed);n=len(xs)
    vals=sorted(sum(r.choices(xs,k=n))/n for _ in range(10000))
    return [vals[249],vals[9749]]

def stats(rows):
    require(len(rows)==N,"Family denominator")
    q=[x["qualified_cp"] for x in rows if x["qualified_cp"] is not None]
    obs=[x["observed_cp"] for x in rows if x["observed_cp"] is not None]
    risk=[x["risk_cp"] for x in rows];s=sum(risk)
    active=[x for x in rows if x["intervened"]];changed=[x for x in rows if x["changed"]]
    imp=sum(x["verdict"] in ("improvement","major_improvement") for x in rows)
    reg=sum(x["verdict"] in ("regression","major_regression") for x in rows)
    major=sum(x["verdict"]=="major_regression" for x in rows)
    unresolved=sum(x["verdict"]=="unresolved" for x in rows)
    def subgroup(rr):
        n=len(rr);o=[x["observed_cp"] for x in rr if x["observed_cp"] is not None]
        q=[x["qualified_cp"] for x in rr if x["qualified_cp"] is not None]
        return dict(count=n,observed_count=len(o),qualified_count=len(q),
                    observed_mean_all=sum(o)/n if n and len(o)==n else None,
                    observed_mean_available=statistics.mean(o) if o else None,
                    qualified_mean=statistics.mean(q) if q else None,
                    risk_mean=sum(x["risk_cp"] for x in rr)/n if n else None)
    def total_cost(rr):
        return {k:sum(x["cost"][k] for x in rr) for k in rr[0]["cost"]} if rr and "cost" in rr[0] else {}
    checks=dict(qualified_gain_over_all=sum(q)>=96,risk_gain=s>=96,improvements=imp>=3,
                regressions=reg<=1,major_regressions=major==0,ratio=reg==0 or imp>=2*reg)
    return dict(families=N,interventions=len(active),changed=len(changed),improvements=imp,regressions=reg,
        major_regressions=major,unresolved=unresolved,qualified_count=len(q),observed_numeric_count=len(obs),
        observed_mean_all=sum(obs)/N if len(obs)==N else None,
        observed_mean_available=statistics.mean(obs) if obs else None,qualified_sum_over_all=sum(q)/N,
        qualified_mean=statistics.mean(q) if q else None,risk_mean=s/N,
        per_intervention=subgroup(active),per_changed_decision=subgroup(changed),selection_prefix_cost=total_cost(rows),
        risk_bootstrap_95=ci(risk),risk_leave_one_out=[min((s-x)/(N-1) for x in risk),max((s-x)/(N-1) for x in risk)],
        checks=checks,utility_pass=all(checks.values()))

def summarize(a,grades):
    roots=a["roots"];picks={p["id"]:p for p in a["picks"]};acts=a["actions"];baseline=a["baseline"]
    tasks={(canonical(t["row"]),t["move"]):t["id"] for t in a["queue"]["tasks"]}
    outputs={s:[] for s in SELECTORS};paired=[]
    for row in roots:
        pid=row["id"];p=picks[pid];b=baseline[pid]["best"];identity=canonical({k:row[k] for k in ("root_fen","history","fen")})
        moves={};evaluations={}
        for s in SELECTORS:
            n=p[s];move=b if n is None else acts[pid,n,"C100"]["best"];moves[s]=move
            # Only changed positions need a baseline grade. Same move is exact zero.
            if move==b:d=dict(verdict="unchanged",observed_cp=0,qualified_cp=0,risk_cp=0,gaps_cp=[0,0,0])
            else:d=comparison(grades[tasks[identity,b]],grades[tasks[identity,move]])
            d.update(id=pid,family=row["family"],selector=s,ordinal=n,intervened=n is not None,changed=move!=b,
                     baseline=b,move=move,gap=None if n is None else gap(a["trials"][pid][n-1]),cost=p["costs"][s])
            outputs[s].append(d);evaluations[s]=d
        pair=dict(id=pid,match=p["match"],distinct_matched=p["match"]=="source_band" and p["GAP"]!=p["RANDOM"],
                  gap_intervenes=p["GAP"] is not None,memorygap_abstains=p["GAP"] is not None and p["MemoryGap"] is None)
        for s in ("RANDOM","MemoryGap"):
            if moves[s]==moves["GAP"]:d=dict(verdict="unchanged",observed_cp=0,qualified_cp=0,risk_cp=0,gaps_cp=[0,0,0])
            else:d=comparison(grades[tasks[identity,moves[s]]],grades[tasks[identity,moves["GAP"]]])
            pair[s]=dict(d,risk_difference=evaluations["GAP"]["risk_cp"]-evaluations[s]["risk_cp"])
        paired.append(pair)
    summary={s:stats(rows) for s,rows in outputs.items()}
    def pair_stats(s,rows):
        ds=[x[s]["risk_difference"] for x in rows]
        obs=[x[s]["observed_cp"] for x in rows if x[s]["observed_cp"] is not None]
        return dict(families=len(rows),observed_count=len(obs),observed_mean_available=statistics.mean(obs) if obs else None,risk_advantage=statistics.mean(ds) if ds else None,
                    bootstrap_95=ci(ds),material_favor_gap=sum(x[s]["verdict"] in ("improvement","major_improvement") for x in rows),
                    direct_unresolved=sum(x[s]["verdict"]=="unresolved" for x in rows))
    compare_random=pair_stats("RANDOM",paired);matched=pair_stats("RANDOM",[p for p in paired if p["distinct_matched"]])
    selection_pass=compare_random["risk_advantage"]>=1 and compare_random["material_favor_gap"]>=2
    return dict(summary=summary,paired_random=compare_random,distinct_matched_random=matched,
        paired_memorygap=pair_stats("MemoryGap",paired),memorygap_abstentions=sum(x["memorygap_abstains"] for x in paired),
        selection_pass=selection_pass,decision="advance_GAP_to_confirmatory_validation" if summary["GAP"]["utility_pass"] and selection_pass
        else "utility_only_selection_unproven" if summary["GAP"]["utility_pass"] else "do_not_advance_GAP",
        outcomes=outputs,paired=paired)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("results","corpus","pilot","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--referee",type=Path,help="Required if there are changed moves")
    a=p.parse_args()
    from audit_h4b5 import audit
    from run_h4b5_referee import verify_grades
    x=audit(a.results,a.corpus,a.pilot)
    require(not a.out.exists(),"New evaluation directory required")
    if x["queue"]["tasks"]:
        require(a.referee is not None,"Complete referee grading required")
        grades,ref=verify_grades(a.referee,a.results,x["queue"])
    else:grades={};ref=None
    report=summarize(x,grades)
    report.update(schema="h4b5-evaluation-v1",source_results_sha256=sha(a.results.read_bytes()),referee=ref,
                  protocol=PROTOCOL,grading_complete=True,computational_economics="not tested at equal CPU time")
    # Unselected eligible opportunities retain continuous margin and features but no invented outcome label.
    opportunities=[dict(id=pid,ordinal=t["event"]["ordinal"],gap=gap(t),features=t,
        selected_by=[s for s in SELECTORS if p[s]==t["event"]["ordinal"]])
        for p in x["picks"] for pid in [p["id"]] for t in x["trials"][pid] if eligible(t)]
    report["opportunity_count"]=len(opportunities)
    discovery=x["manifest"]["discovery"];keys=discovery[0]["discovery_cost"]
    report["full_discovery_cost"]={k:sum(d["discovery_cost"][k] for d in discovery) for k in keys}
    report["diagnostic_wall_time_s"]=dict(baseline=sum(d["baseline_elapsed_s"] for d in discovery),discovery=sum(d["discovery_elapsed_s"] for d in discovery),actions=sum(t["elapsed_s"] for t in x["manifest"]["actions"]))
    a.out.mkdir(parents=True)
    (a.out/"report.json").write_bytes(canonical(report))
    (a.out/"opportunities.jsonl").write_bytes(b"".join(canonical(t)+b"\n" for t in opportunities))
    print(json.dumps({k:v for k,v in report.items() if k not in ("outcomes","paired","protocol")},indent=2))
if __name__=="__main__":main()
