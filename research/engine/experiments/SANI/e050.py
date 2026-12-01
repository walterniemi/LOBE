"""E050: matched-node root opportunity pilot, separate from N003 calibration.

100K free vs 25K pilot + 75K cold restart vs 25K pilot + 2 x 37.5K
forced comparison. The two-stage arms pay for the shared discovery search.
Only intervene when a previously leading, now displaced sibling is observable.
"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path

from common import (archive_groups, exact, jsonl, lock_results, require_assets,
                    save, sha, stable_preference, board_key)
import chess
import chess.engine
from benchmark_runner import analyse, replay
from recover import configure

PILOT=25000
TOTAL=100000
PROBE=37500
MARGIN=25


def nominate(pilot):
    leader=pilot["move"]
    for line in reversed(pilot.get("uci_lines",[])):
        pv=line.get("pv",[])
        # scored_line lacks score_reported; reject bounded/mate records.
        if (pv and pv[0]!=leader and not line.get("lowerbound")
                and not line.get("upperbound") and line.get("mate") is None
                and isinstance(line.get("cp"),int)):
            return pv[0]
    return None


def choose(leader, challenger, forced):
    a,b=exact(forced[leader]),exact(forced[challenger])
    if a is None or b is None:
        return leader,"unresolved"
    return (challenger,"switch") if b-a>=MARGIN else (leader,"retain")


def run_root(row, engine, teacher=None, audit=None, index=0):
    board=replay(row)
    def search(n,m=None):
        roots=None if m is None else [board.parse_uci(m)]
        return analyse(engine,board,chess.engine.Limit(nodes=n),roots,iterations=True)
    # Alternating baseline order mitigates systematic thermal/order effects.
    baseline=search(TOTAL) if index%2==0 else None
    pilot=search(PILOT)
    challenger=nominate(pilot)
    restart=None
    forced={}
    if index%2==0:
        restart=search(TOTAL-PILOT)
    if challenger is not None:
        for m in ([pilot["move"],challenger] if index%2==0 else [challenger,pilot["move"]]):
            forced[m]=search(PROBE,m)
        choice,status=choose(pilot["move"],challenger,forced)
    if restart is None:
        restart=search(TOTAL-PILOT)
    if baseline is None:
        baseline=search(TOTAL)
    if challenger is None:
        choice,status=restart["move"],"no_opportunity"
    def resources(parts):
        return dict(nodes=sum(r["nodes"] for r in parts),
                    elapsed_seconds=sum(r["elapsed_seconds"] for r in parts))
    arms=dict(free=dict(move=baseline["move"],**resources([baseline])),
              restart=dict(move=restart["move"],**resources([pilot,restart])),
              opportunity=dict(move=choice,**resources([pilot,*forced.values()] if forced else [pilot,restart])))
    result=dict(position=row,baseline=baseline,pilot=pilot,restart=restart,
                challenger=challenger,forced=forced,status=status,
                opportunity_reuses_restart=not forced,arms=arms)
    moves={r["move"] for r in arms.values()}
    if audit is not None:
        # Archived audit is compatible only for the exact root/history.
        deep=audit["deep"]
        if audit["root"]!=row:
            raise ValueError("Audit identity mismatch")
        def grade(m):
            d=deep["forced"].get(m,{}).get("checkpoints",{}).get("30",{})
            return d.get("report",{}).get("cp") if d.get("status")=="cp" else None
        ref=deep["reference"]
        ref_cp=grade(ref["move"]) if ref["target_status"]=="cp" else None
        result["archived_audit"]={name:None if ref_cp is None or grade(a["move"]) is None
                                  else ref_cp-grade(a["move"]) for name,a in arms.items()}
    if teacher is not None:
        reference=analyse(teacher,board,chess.engine.Limit(nodes=1000000),iterations=True)
        grades={}
        for m in sorted(moves|{reference["move"]}):
            grades[m]={str(n):analyse(teacher,board,chess.engine.Limit(nodes=n),
                                      [board.parse_uci(m)],iterations=True)
                       for n in (200000,1000000)}
        result["provisional_teacher"]=dict(reference=reference,forced=grades,
             comparisons={f"{a}_vs_{b}":0 if arms[a]["move"]==arms[b]["move"] else
                    stable_preference(grades[arms[a]["move"]],grades[arms[b]["move"]])
                    for a,b in (("opportunity","free"),("opportunity","restart"),("restart","free"))},
             nodes=reference["nodes"]+sum(r["nodes"] for g in grades.values() for r in g.values()))
    return result


def summarize(records):
    from collections import Counter
    from statistics import mean
    result=dict(roots=len(records),opportunities=sum(bool(r["forced"]) for r in records),
                statuses=dict(Counter(r["status"] for r in records)),arms={},comparisons={})
    for name in ("free","restart","opportunity"):
        arr=[r["arms"][name] for r in records]
        result["arms"][name]=dict(total_nodes=sum(r["nodes"] for r in arr),
                                  mean_seconds=mean(r["elapsed_seconds"] for r in arr) if arr else None)
    result["teacher_nodes"]=sum(r.get("provisional_teacher",{}).get("nodes",0) for r in records)
    for a,b in (("opportunity","free"),("opportunity","restart"),("restart","free")):
        counts=Counter()
        for r in records:
            if r["arms"][a]["move"]==r["arms"][b]["move"]:
                counts["same_move"]+=1
                continue
            gap=r.get("provisional_teacher",{}).get("comparisons",{}).get(f"{a}_vs_{b}")
            counts["unknown" if gap is None else "better" if gap>0 else "worse"]+=1
        result["comparisons"][f"{a}_vs_{b}"]=dict(counts)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True,help="N003 ZIP for frozen asset identity and optional development roots")
    p.add_argument("--roots",type=Path,help="Separate frozen full-history JSONL; if omitted use observed N003 roots for development only")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run",action="store_true",help="Explicitly start searches")
    p.add_argument("--grade",action="store_true",help="Add independent provisional 200K/1M teacher comparisons")
    p.add_argument("--max-new",type=int,choices=range(1,9),default=4)
    for k in ("full","full-net","small","small-net"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    source,all_roots,groups=archive_groups(a.archive)
    rows=jsonl(a.roots) if a.roots else [g["root"] for g in groups]
    if not rows or len({r["id"] for r in rows})!=len(rows) or len({r["game"] for r in rows})!=len(rows):
        p.error("Need distinct recorded games/roots")
    if len({board_key(r["fen"]) for r in rows})!=len(rows):
        p.error("Duplicate root board")
    if a.roots and ({r["game"] for r in rows}&{r["game"] for r in all_roots}
                    or {board_key(r["fen"]) for r in rows}&{board_key(r["fen"]) for r in all_roots}):
        p.error("Separate roots overlap N003")
    for r in rows:
        replay(r)
    meta=dict(schema="e050-opportunity-v1",source_sha256=sha(a.archive),
              corpus=rows,small_sha256=source["small_sha256"],grade=a.grade,
              budgets=dict(total=TOTAL,pilot=PILOT,forced_each=PROBE),margin_cp=MARGIN,
              cohort="separate-unconfirmed" if a.roots else "observed-development",
              note="Cold restart and independent forced searches, no native policy or wall-time guarantee.")
    print(json.dumps({k:v for k,v in meta.items() if k!="corpus"},indent=2),flush=True)
    print("Roots:",len(rows),"; max new:",a.max_new)
    if not a.run:
        return
    if any(getattr(a,k) is None for k in ("full","full_net","small","small_net")):
        p.error("--run requires all four frozen asset paths")
    require_assets(a.full,a.full_net,a.small,a.small_net,source["small_sha256"])
    a.out.mkdir(parents=True,exist_ok=True)
    lock=lock_results()
    try:
        mp=a.out/"manifest.json"
        if mp.exists() and json.loads(mp.read_text())!=meta:
            raise ValueError("Different frozen opportunity experiment")
        if not mp.exists() and list(a.out.glob("root-*.json")):
            raise ValueError("Existing records without manifest")
        save(mp,meta)
        audits={g["root"]["id"]:g for g in groups if "deep" in g} if not a.roots else {}
        todo=[(i,r) for i,r in enumerate(rows) if not (a.out/f"root-{i:03}.json").exists()]
        with ExitStack() as stack:
            if todo:
                e=configure(stack,a.small,a.small_net)
                teacher=configure(stack,a.full,a.full_net) if a.grade else None
                for i,r in todo[:a.max_new]:
                    save(a.out/f"root-{i:03}.json",run_root(r,e,teacher,audits.get(r["id"]),i))
                    print("Saved",r["id"],flush=True)
        records=[]
        for i,row in enumerate(rows):
            f=a.out/f"root-{i:03}.json"
            if f.exists():
                r=json.loads(f.read_text())
                if r["position"]!=row:
                    raise ValueError("Cached root identity mismatch")
                records.append(r)
        report=summarize(records)
        save(a.out/"summary.json",report)
        print(json.dumps(report,indent=2),flush=True)
    finally:
        lock.rmdir()


if __name__=="__main__":
    main()
