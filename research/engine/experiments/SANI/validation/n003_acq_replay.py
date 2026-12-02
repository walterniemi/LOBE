"""Read-only N003 acquisition replay: fixed tiers, simple escalation, ACQ.

No engine starts, training, acceptance or live study mutation. The policy sees
a tier report only after selecting its action and charging its actual cost.
D30 evidence is used solely by the final report. Existing N003 is development.
"""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import archive_groups,board_key,sha,sha_bytes,save
from drafts.evidence import Identity
from drafts.acquisition import Action,Target,Result,plan,reconcile,audit_qualification_rate
from drafts.adapters import TIERS,acquisition_targets,exact_cp,provisional_target

POLICIES=("fixed-50k","fixed-200k","fixed-1m","simple","adaptive")


def prepare(manifest,groups):
    """Deterministically deduplicate distinct static-compatible child boards.

    Exclude audit-only candidates, terminal/in-check children and exact
    transpositions. Normalized board keys omit clocks/history; this conservative
    development dedup does not establish opening-family independence.
    """
    config_sha=sha_bytes(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode())
    public={}
    vault={}
    audit={}
    seen=set()
    counts=Counter()
    for g in sorted(groups,key=lambda x:x["root"]["id"]):
        r=g["root"]
        identity=Identity(r["id"],r["game"],"development",manifest["roots_sha256"],
                          manifest["full_sha256"],manifest["nets"][0],config_sha)
        for move,c in sorted(g["children"].items()):
            counts["children"]+=1
            if c["static_eligible"] is not True:
                counts["static_ineligible"]+=1
                continue
            if move not in g["candidates"]:
                counts["audit_only"]+=1
                continue
            key=board_key(c["child_fen"])
            if key in seen:
                counts["duplicate_board"]+=1
                continue
            seen.add(key)
            target=sha_bytes(key.encode())
            # Static evaluation is available before requesting any teacher tier.
            public[target]=dict(target_key=target,identity=identity,static_eligible=True,
                                root_id=r["id"],move=move,
                                static_parent_cp=-c["small_static_child_stm"]["raw_cp"])
            reports={str(t):g["tiers"][str(t)][move] for t in TIERS}
            for report in reports.values():
                if (report["move"]!=move or type(report["nodes"]) is not int
                        or report["nodes"]<0):
                    raise ValueError("Invalid archived forced search")
            vault[target]=reports
            d=g.get("deep",{}).get("forced",{}).get(move,{}).get("checkpoints",{}).get("30",{})
            # Missing checkpoint reports are JSON null, not CP evidence.
            v=(d.get("report") or {}).get("cp")
            audit[target]=v if d.get("status")=="cp" and type(v) is int else None
            counts["distinct_targets"]+=1
    return public,vault,audit,dict(counts)


def proxy(record,reports):
    """Frozen, deliberately simple development utility; no future information.

    More weight to unresolved/large static-to-searched discrepancies. This
    is an illustrative acquisition proxy, not calibrated training utility.
    """
    values=[exact_cp(reports[str(t)]) for t in TIERS if str(t) in reports]
    known=[v for v in values if v is not None]
    if not known:
        return 1.
    return 1.+min(2.,abs(known[-1]-record["static_parent_cp"])/100.)


def run_policy(public,vault,policy,budget,*,lineage_cap=2,seed=20261201):
    if policy not in POLICIES or type(budget) is not int or budget<0:
        raise ValueError("Invalid policy or budget")
    stage_list={"fixed-50k":(50000,),"fixed-200k":(200000,),
                "fixed-1m":(1000000,),"simple":TIERS,"adaptive":TIERS}[policy]
    history={k:{} for k in public}
    labels={}
    rounds=[]
    spent=0
    # Precommit cumulative caps so the early tier cannot exhaust every node.
    # Unspent reservations carry forward; simple/adaptive use the same caps.
    cumulative_caps=(budget,) if policy.startswith("fixed") else (budget//5,3*budget//5,budget)
    for stage_index,tier in enumerate(stage_list):
        stage_cap=cumulative_caps[stage_index]
        if spent>=stage_cap:
            continue
        targets=[]
        for key,record in public.items():
            if key in labels:
                continue
            past=history[key]
            if policy.startswith("fixed"):
                targets.append(Target(record["identity"],key,"cp",False,
                                      (Action(str(tier),"search",tier,1.),)))
            else:
                if set(past)!={str(t) for t in TIERS[:stage_index]}:
                    continue  # missing prior tier; not eligible to escalate
                obs=dict(record,reports=past)
                utility=proxy(record,past) if policy=="adaptive" else 1.
                targets.extend(acquisition_targets([obs],next_tier=tier,utility=utility))
        remaining=stage_cap-spent
        p=plan(targets,budget=remaining,price=0.,utility_kind="illustrative_label_proxy",
               lineage_cap=lineage_cap,seed=seed+stage_index)
        actions=[]
        results=[]
        skipped=[]
        for s in p.selections:
            # No lookahead at actual cost. Refuse an unaffordable nominal cap;
            # any UCI node overshoot in a completed action remains charged.
            if s.action.node_cap>stage_cap-spent:
                skipped.append(s.target_key)
                continue
            key=s.target_key
            report=vault[key][str(tier)]  # reveal only after selecting/paying
            actual=report["nodes"]
            spent+=actual
            history[key][str(tier)]=report
            value=(exact_cp(report) if policy.startswith("fixed")
                   else provisional_target(history[key],drift_cp=25))
            if value is not None:
                labels[key]=value
            results.append(Result(key,s.action.name,actual,
                                  "provisional" if value is not None else "unresolved"))
            actions.append(dict(target_key=key,tier=tier,nominal_nodes=s.action.node_cap,
                                actual_nodes=actual,source=s.source,
                                audit_inclusion_probability=s.audit_inclusion_probability,
                                provisional=value))
        rounds.append(dict(tier=tier,cumulative_nominal_cap=stage_cap,eligible_targets=len(targets),
                           plan=[asdict(s) for s in p.selections],
                           actions=actions,unexecuted=skipped,
                           accounting=reconcile(p,results),
                           audit_rate=audit_qualification_rate(p,results)))
    return dict(policy=policy,budget=budget,cumulative_nominal_caps=cumulative_caps,teacher_nodes=spent,
                budget_exceeded=spent>budget,distinct_provisional=len(labels),
                no_provisional=len(public)-len(labels),labels=labels,rounds=rounds)


def evaluate(runs,audit,shared_nodes,deep_nodes):
    # This is the ONLY function that consumes deep teacher evidence.
    common=set(k for k,v in audit.items() if v is not None)
    for r in runs:
        common.intersection_update(r["labels"])
    for r in runs:
        labels=r["labels"]
        errors=[abs(v-audit[k]) for k,v in labels.items() if audit[k] is not None]
        total=shared_nodes+r["teacher_nodes"]
        r.update(audited_targets=sum(v is not None for v in audit.values()),
                 audited_matched=len(errors),audited_mae_cp=mean(errors) if errors else None,
                 common_audited_n=len(common),
                 common_audited_mae_cp=mean(abs(labels[k]-audit[k]) for k in sorted(common)) if common else None,
                 acquisition_nodes_with_shared=total,
                 provisional_per_million_acquisition_nodes=len(labels)*1e6/total if total else None,
                 historical_deep_audit_nodes=deep_nodes,
                 qualified_production_labels=None)
    return runs


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--teacher-budget",type=int,required=True,help="Same forced-search nominal allocation per policy")
    p.add_argument("--lineage-cap",type=int,default=2)
    a=p.parse_args()
    if a.teacher_budget<0 or a.lineage_cap<1:
        p.error("Invalid budget/lineage cap")
    manifest,roots,groups=archive_groups(a.archive)
    if not groups:
        p.error("No completed groups")
    public,vault,audit,counts=prepare(manifest,groups)
    screen=sum(r["nodes"] for g in groups for r in g["screen"].values())
    discovery=sum(g["candidate_reference"]["nodes"] for g in groups)
    deep=sum(g["deep"]["reference"]["nodes"]+
             sum(r["nodes"] for r in g["deep"]["forced"].values()) for g in groups if "deep" in g)
    runs=[run_policy(public,vault,policy,a.teacher_budget,lineage_cap=a.lineage_cap)
          for policy in POLICIES]
    evaluate(runs,audit,screen+discovery,deep)
    result=dict(schema="sani-acq-replay-v1",archive_sha256=sha(a.archive),
                manifest=manifest,completed_roots=len(groups),counts=counts,
                screen_nodes=screen,candidate_discovery_nodes=discovery,
                static_seconds=sum(c["static_elapsed_seconds"] for g in groups for c in g["children"].values()),
                historical_deep_audit_nodes=deep,lineage_cap_per_round=a.lineage_cap,
                teacher_budget_per_policy=a.teacher_budget,runs=runs,
                limitations=["Development-only offline counterfactual replay; not calibrated.",
                  "Fixed tiers use direct exact CP; escalation requires two exact scores within 25cp.",
                  "Adaptive arm changes target priority, not search implementation. Simple/adaptive cumulative nominal caps 20/60/100%; unused nodes carry forward.",
                  "Same forced-search cap, shared historical screening costs; overshoot charged.",
                  "No new engine nodes; no accepted production labels; no audit sampling in this replay."])
    if a.out.exists():
        p.error("Output exists; use a new report path")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    save(a.out,result)
    for r in runs:
        print(r["policy"],"provisional",r["distinct_provisional"],"nodes",r["teacher_nodes"],
              "audited MAE",r["audited_mae_cp"],"overshoot",r["budget_exceeded"],flush=True)
    print("Saved",a.out)


if __name__=="__main__":
    main()
