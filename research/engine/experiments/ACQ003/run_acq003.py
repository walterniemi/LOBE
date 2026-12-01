"""ACQ-003: prospective fixed depth-24 screening and exploration."""
import argparse
from contextlib import ExitStack
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
from time import perf_counter
import zipfile

from depth_policy import select,execute,summarize,ARMS,PRIMARY,SEED,A_SHA,B_SHA,THRESHOLD,board_key,nodes
from protocol import ARCHIVE_SHA
from run_acq002a import digest,dump,FULL_SHA,NET_SHA

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/"results"
ARENA=ROOT.parent/"LOBE-Arena"


def run_root(row,index,cheap,deep,audit):
    import chess
    import chess.engine
    from recover import replay,analyse
    from deep_referee import limited_search
    b=replay(row)
    if not b.is_valid() or b.fen()!=row["fen"] or b.is_game_over():
        raise ValueError("Invalid frozen root "+row["id"])
    legal={m.uci():m for m in b.legal_moves}
    def small(cap,allowed=None):
        r=analyse(cheap,b,chess.engine.Limit(nodes=cap),allowed,iterations=True)
        nodes(r)
        if r["move"] not in legal or (allowed is not None and legal[r["move"]] not in allowed):
            raise ValueError("Illegal or excluded bestmove")
        if allowed is not None and any(legal.get(l["pv"][0]) not in allowed for l in r["uci_lines"]):
            raise ValueError("Restricted PV mismatch")
        return r
    free=small(50000)
    discovery={"free":free}; moves=[free["move"]]
    rest=[legal[m] for m in sorted(set(legal)-set(moves))]
    if rest:
        alt=small(10000,rest); discovery["restricted"]=alt; moves.append(alt["move"])
    children={}
    for m in moves:
        child=b.copy(stack=True); child.push(legal[m])
        children[m]=dict(fen=child.fen(),board_key=board_key({"fen":child.fen()}),
                         terminal=child.is_game_over(),in_check=child.is_check())
    g=dict(root=row,moves=moves,discovery=discovery,children=children,cheap={},arms={},execution_order=[])
    if len(moves)!=2: return g
    g["cheap"]={m:small(1000000,[legal[m]]) for m in moves}
    order=list(PRIMARY)
    order=order[index%3:]+order[:index%3]
    if index%2: order.reverse()
    for arm in order:
        def search(m,cap):
            print(row["id"],arm,m,cap,flush=True)
            r=limited_search(deep,b,m,30,cap)
            if r["move"]!=m or any(l["pv"][0]!=m for l in r["uci_lines"]):
                raise ValueError("Forced-root mismatch")
            return r
        g["arms"][arm]=execute(arm,moves,g["cheap"],search)
        g["execution_order"].append(arm)
        if arm in ("hard_first","depth_select"):
            audit_arm="hard_audit" if arm=="hard_first" else "depth_audit"
            def audit_search(m,cap):
                print(row["id"],audit_arm,m,cap,flush=True)
                r=limited_search(deep,b,m,30,cap)
                if r["move"]!=m or any(l["pv"][0]!=m for l in r["uci_lines"]):
                    raise ValueError("Forced audit root mismatch")
                return r
            g["arms"][audit_arm]=execute(audit_arm,moves,g["cheap"],audit_search,
                                           audit=audit,hard_result=g["arms"][arm])
            g["execution_order"].append(audit_arm)
    return g


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,default=ARENA/"runs"/"n003c-20261201T213744223335Z.zip")
    p.add_argument("--prior",type=Path,default=ARENA/"runs"/"acq002a-20261201T222242633156Z.zip")
    p.add_argument("--prior-b",type=Path,default=ARENA/"runs"/"acq002b-20261201T223439437721Z.zip")
    p.add_argument("--run",action="store_true")
    p.add_argument("--roots",type=int,choices=range(1,13),default=12)
    p.add_argument("--full",type=Path,default=ARENA/"stockfish-e000.exe")
    p.add_argument("--full-net",type=Path,default=ENGINE/"upstream/stockfish/src/nn-1a298aa575a0.nnue")
    p.add_argument("--stop-file",type=Path)
    a=p.parse_args()
    prior,rows,audits=select(a.archive,a.prior,a.prior_b)
    if prior["full_sha256"]!=FULL_SHA or prior["nets"][0]!=NET_SHA: raise ValueError("Frozen engine identity mismatch")
    study=RESULTS/"acq003-study-v1"
    mp=study/"plan.json"
    plan=dict(schema="acq003-v1",seed=SEED,c_archive_sha256=ARCHIVE_SHA,a_archive_sha256=A_SHA,b_archive_sha256=B_SHA,
              roots=rows,audit_roots=audits,audit_design="three hash-ranked roots of twelve, preassigned before searches; all deferred moves restored on those roots",
              audit_inclusion_probability=0.25,arms=list(ARMS),full_sha256=FULL_SHA,net_sha256=NET_SHA,
              depth_threshold=THRESHOLD,long_cap=30000000,cheap_cap=1000000,discovery_caps=[50000,10000],
              depths=[26,28,30],margin_cp=25,cheap_threads=1,cheap_hash_mib=32,deep_threads=4,deep_hash_mib=512,
              source_sha256={str(f.relative_to(ENGINE)):digest(f) for f in
                (HERE/"depth_policy.py",HERE/"run_acq003.py",HERE.parent/"ACQ002B"/"policy.py",HERE.parent/"ACQ002A"/"protocol.py",HERE.parent/"ACQ002A"/"run_acq002a.py")})
    if mp.exists() and json.loads(mp.read_text(encoding="utf-8"))!=plan: raise ValueError("Frozen plan changed")
    if not mp.exists() and list(study.glob("root-*.json")): raise ValueError("Records without plan")
    for r in rows: print(r["id"],r["source_pool_id"],"audit assigned" if r["id"] in audits else "",flush=True)
    print("Completed:",len(list(study.glob("root-*.json"))),"new allowance:",a.roots,flush=True)
    print("Nominal max per complete root 182,060,000; all 12 <=2,184,720,000; actual overshoot charged.",flush=True)
    if not a.run:
        print("Preview only; no writes or engine searches.",flush=True); return
    if digest(a.full)!=FULL_SHA or digest(a.full_net)!=NET_SHA: raise ValueError("Frozen binary/network required")
    RESULTS.mkdir(parents=True,exist_ok=True)
    for n in ("acq003.lock","acq002b.lock","acq002a.lock","n003d.lock","n003c.lock","n003.lock","n002.lock","e018.lock",
              "e025-auto.lock","magnitude.lock","referee.lock","sani-sidecar.lock"):
        if (RESULTS/n).exists(): p.error("Research lock present: "+n)
    if (ARENA/"runs"/".active.lock").exists(): p.error("Dedicated runner active")
    lock=RESULTS/"acq003.lock"; lock.mkdir()
    status={}
    try:
        sys.path.insert(0,str(HERE.parent/"N002"))
        from recover import configure
        study.mkdir(parents=True,exist_ok=True)
        if mp.exists() and json.loads(mp.read_text(encoding="utf-8"))!=plan: raise ValueError("Plan changed before lock")
        if not mp.exists(): dump(mp,plan)
        pending=[]
        for i,row in enumerate(rows):
            f=study/f"root-{i:02}.json"
            if f.exists():
                g=json.loads(f.read_text(encoding="utf-8"))
                if g["root"]!=row: raise ValueError("Cached root mismatch")
                summarize([g])
            else: pending.append((i,row))
        if len(list(study.glob("root-*.json")))!=len(rows)-len(pending): raise ValueError("Unexpected cache filename")
        with ExitStack() as stack:
            if pending:
                cheap=configure(stack,a.full,a.full_net,1,32)
                deep=configure(stack,a.full,a.full_net,4,512)
                for i,row in pending[:a.roots]:
                    if a.stop_file and a.stop_file.exists(): break
                    start=perf_counter()
                    g=run_root(row,i,cheap,deep,row["id"] in audits)
                    g["elapsed_seconds"]=perf_counter()-start
                    summarize([g]); dump(study/f"root-{i:02}.json",g)
                    print("Saved",row["id"],g["elapsed_seconds"],flush=True)
        groups=[json.loads(f.read_text(encoding="utf-8")) for f in sorted(study.glob("root-*.json"))]
        report=summarize(groups); dump(study/"summary.json",report)
        print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2),flush=True)
        status.update(status="ok",completed_roots=len(groups))
    except BaseException as e:
        status.update(status="error",error_type=type(e).__name__,error=str(e)); raise
    finally:
        try:
            out=ARENA/"runs"; out.mkdir(parents=True,exist_ok=True)
            dst=out/("acq003-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".zip")
            with zipfile.ZipFile(dst,"x",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("run-status.json",json.dumps(status,indent=2))
                for f in sorted(study.glob("*.json")): z.write(f,study.name+"/"+f.name)
            print("Upload:",dst,flush=True)
        finally: lock.rmdir()


if __name__=="__main__": main()
