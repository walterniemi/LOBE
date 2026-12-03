#!/usr/bin/env python3
"""S019-II: independent root recovery arms; equal aggregate node caps, no referee jobs."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import statistics

spec=importlib.util.spec_from_file_location(
    "s019_observatory",Path(__file__).resolve().parent/"run_observatory.py")
o=importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)
h=o.h
POLICIES={"RANDOM":1,"GAP":2,"MEM":3,"MG":4}

def audit(text, policy, budget, best, legal):
    rows=o.records(text,"R1")
    events=o.records(text,"R1_EVENT")
    if len(rows)!=1:
        raise ValueError("Expected exactly one R1 summary")
    s=rows[0]
    if s["policy"]!=POLICIES[policy] or s["budget"]!=budget or s["best"]!=best:
        raise ValueError("R1 summary identity mismatch")
    if s["overflow"] or s["fired"] not in (0,1) or s["fired"]!=len(events):
        raise ValueError("R1 overflow or intervention count violation")
    if not 0<=s["fired"]<=s["eligible"] or s["nodes"]<0:
        raise ValueError("R1 summary counter violation")
    if budget<50000 and (s["eligible"] or s["fired"]):
        raise ValueError("R1 fired below minimum budget")
    if not events:
        return dict(summary=s,event=None)
    e=events[0]
    if e["move"] not in legal or e["order"]<2 or e["iteration"]<6:
        raise ValueError("R1 invalid move or iteration")
    if not 1<=e["reduced"]<e["nominal"] or e["original"]>e["alpha"]:
        raise ValueError("R1 not a genuine reduced fail-low")
    if budget-e["before"]<max(5000,budget//10):
        raise ValueError("R1 admission violated reserve")
    if not 0<=e["before"]<=e["after"]<=e["visit_end"]<=s["nodes"]:
        raise ValueError("R1 node accounting violation")
    if any(e[k] not in (0,1) for k in ("completed","pv","visit_complete")):
        raise ValueError("R1 invalid completion flag")
    if e["pv"]!=int(bool(e["completed"] and e["recovered"]>e["alpha"])):
        raise ValueError("R1 PV routing mismatch")
    if e["visit_complete"] and not e["completed"]:
        raise ValueError("R1 interrupted recovery marked complete")
    if not e["pv"] and e["final"]!=e["recovered"]:
        raise ValueError("R1 result changed without PV")
    if policy in ("GAP","MG") and e["alpha"]-e["original"]>32:
        raise ValueError("R1 margin gate violation")
    if policy in ("MEM","MG") and not e["support"]>0:
        raise ValueError("R1 historical gate violation")
    e["recovery_depth"]=e["reduced"]+1
    e["recovery_nodes"]=e["after"]-e["before"]
    e["total_post_rejection_nodes"]=e["visit_end"]-e["before"]
    e["recovered_fail_high"]=bool(e["completed"] and e["recovered"]>e["alpha"])
    return dict(summary=s,event=e)

def prefix(infos, limit):
    result=[]
    for line in infos:
        match=re.search(r"\bnodes\s+(\d+)\b",line)
        if not match:
            raise ValueError("Missing UCI node counter")
        if int(match.group(1))<limit:
            result.append(line)
    return result

def expected_event(trace,e):
    # On a baseline fail-low no subsequent PV or deeper search occurs.
    # Baseline visit end is therefore exactly the recovery admission point.
    matches=[v for v in trace["visits"] if v["rejected"]
             and v["move"]==e["move"] and v["iteration"]==e["iteration"]
             and v["order"]==e["order"] and v["reduced"]==e["reduced"]
             and v["nominal"]==e["nominal"] and v["alpha"]==e["alpha"]
             and v["reduced_value"]==e["original"]
             and v["before"]+v["cost"]==e["before"]
             and v["prior_leaders"]==e["support"]]
    if len(matches)!=1:
        raise ValueError("Intervention does not match a unique archived baseline event")
    return matches[0]["attempt"]

def load_observatory(path, rows, budgets, hash_mib):
    import zipfile
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError("Observatory ZIP integrity failed")
        m=json.loads(z.read("manifest.json"))
        if m["status"]!="completed" or m["source"]!="806d9d0478e1f7c005b915cbb66f348c82d41e47" or m["net_sha256"]!=o.NET_SHA or m["hash_mib"]!=hash_mib or m["threads"]!=1:
            raise ValueError("Observatory provenance mismatch")
        archived={r["id"]:r for r in map(json.loads,z.read("positions.jsonl").splitlines())}
        for row in rows:
            if archived.get(row["id"])!=row:
                raise ValueError("Observatory corpus mismatch")
        traces={}
        needed={(r["id"],b) for r in rows for b in budgets}
        for r in m["roots"]:
            k=(r["id"],r["budget"])
            if k in needed:
                traces[k]=json.loads(z.read(r["trace"]))
        if set(traces)!=needed:
            raise ValueError("Observatory archive does not cover requested roots and budgets")
        return traces

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--positions",type=Path,default=h.ROOT/"research/engine/experiments/E010/discovery.jsonl")
    p.add_argument("--observatory",type=Path,help="Optional completed Increment I archive; verify exact admission events")
    p.add_argument("--limit",type=int,default=12)
    p.add_argument("--budgets",type=int,nargs="+",default=list(o.BUDGETS))
    p.add_argument("--seed",type=int,default=19029)
    p.add_argument("--make",default="make")
    p.add_argument("--arch",default="native")
    p.add_argument("--hash",type=int,default=32)
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    if not 1<=a.limit<=24 or min(a.hash,a.jobs,a.timeout)<1 or not 0<=a.seed<2**64 or len(set(a.budgets))!=len(a.budgets) or not a.budgets or any(b not in o.BUDGETS for b in a.budgets):
        p.error("Invalid root limit, seed, budgets or build bounds")
    net,out=a.net.resolve(),a.out.resolve()
    if not net.is_file() or h.sha(net)!=o.NET_SHA:
        p.error("Full pinned network SHA-256 mismatch")
    if out==h.ROOT or h.ROOT in out.parents or out.exists():
        p.error("--out must be a new directory outside LOBE")
    raw=a.positions.read_bytes()
    rows=[json.loads(line) for line in raw.splitlines() if line.strip()][:a.limit]
    if not rows or len({r["id"] for r in rows})!=len(rows):
        p.error("Empty or duplicate-ID corpus")
    positions=[(row,*o.position_command(row)) for row in rows]
    archived=load_observatory(a.observatory,rows,a.budgets,a.hash) if a.observatory else {}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_scr.h")
    flags={"S000":"","OFF":""}
    flags.update({name:f"-DLOBE_SCR_R1={mode} -DLOBE_SCR_SEED={a.seed}ULL" for name,mode in POLICIES.items()})
    out.mkdir(parents=True)
    logs=out/"logs";logs.mkdir()
    meta=dict(status="started",source=head,baseline=h.PIN,net_sha256=o.NET_SHA,
        corpus_sha256=hashlib.sha256(raw).hexdigest(),cohort="development unless independently established otherwise",
        positions=[r["id"] for r in rows],budgets=sorted(a.budgets),seed=a.seed,flags=flags,
        arch=a.arch,hash_mib=a.hash,threads=1,builds={},gates={},roots=[],
        observatory_sha256=h.sha(a.observatory) if a.observatory else None)
    (logs/"positions.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    def save():
        (logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    save()
    try:
        binaries={}
        for name,flag in flags.items():
            d=out/name;d.mkdir()
            rev=h.PIN if name=="S000" else head
            h.unpack(rev,d)
            src=d/h.PREFIX/"src"
            shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={flag}"]
            print("Building",name,flush=True)
            h.run(cmd,src,logs/f"{name}-build.log",a.timeout)
            if h.sha(src/h.NET)!=o.NET_SHA: raise RuntimeError("NNUE changed during build")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            binaries[name]=exe
            meta["builds"][name]=dict(revision=rev,sha256=h.sha(exe),command=cmd)
            save()
        perft=None
        for name,exe in binaries.items():
            log=logs/f"{name}-perft.log"
            h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            text=log.read_text(errors="replace")
            moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",text,re.M))
            if len(moves)!=20 or sum(int(n) for _,n in moves)!=197281 or not re.search(r"Nodes searched:\s*197281\b",text):
                raise RuntimeError(f"Perft failure: {log}")
            if perft is None: perft=moves
            elif moves!=perft: raise RuntimeError(f"Perft split mismatch: {log}")
        # Fixed-depth search is intentionally outside the intervention scope.
        # Fixed-node bench parity is required only of S000/OFF.
        for label,args in {"D13":[str(a.hash),"1","13","default","depth"],
                           "N100K":[str(a.hash),"1","100000","default","nodes"]}.items():
            control=None
            for name,exe in binaries.items():
                if label=="N100K" and name in POLICIES: continue
                log=logs/f"{name}-{label}.log"
                h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None: control=result
                else: h.compare(control,result,f"{name} {label}")
                meta["gates"][name+"-"+label]={k:result[k] for k in ("nodes","ms","nps")}
                save()
        candidates={}
        for idx,(row,command,legal) in enumerate(positions):
            pid=row["id"];candidates[pid]=set()
            for budget in sorted(a.budgets):
                control=None
                baseline=None
                for name,exe in binaries.items():
                    stem=f"r{idx:02}-{budget}-{name}"
                    print(pid,budget,name,flush=True)
                    result=o.search(exe,command,budget,a.hash,logs/(stem+".uci.txt"),logs/(stem+".stderr.txt"),a.timeout)
                    best=result["bestmove"].split()[1]
                    if best not in legal: raise ValueError("Illegal bestmove")
                    candidates[pid].add(best)
                    if name=="S000":
                        control=result;baseline=best
                    elif name=="OFF":
                        if control!=result: raise RuntimeError(f"OFF parity failure: {stem}")
                    else:
                        diag=audit((logs/(stem+".stderr.txt")).read_text(errors="replace"),name,budget,best,legal)
                        e=diag["event"]
                        if e is None:
                            if control!=result: raise RuntimeError(f"No-fire parity failure: {stem}")
                        else:
                            if prefix(control["infos"],e["before"])!=prefix(result["infos"],e["before"]):
                                raise RuntimeError(f"Pre-intervention UCI prefix mismatch: {stem}")
                            if archived:
                                e["archived_attempt"]=expected_event(archived[(pid,budget)],e)
                        meta["roots"].append(dict(id=pid,budget=budget,policy=name,
                            baseline=baseline,best=best,changed=best!=baseline,**diag))
                        save()
        (logs/"grade_candidates.json").write_text(json.dumps({k:sorted(v) for k,v in candidates.items()},indent=2),encoding="utf-8")
        meta["summary"]={}
        for budget in sorted(a.budgets):
            meta["summary"][str(budget)]={}
            for name in POLICIES:
                data=[r for r in meta["roots"] if r["budget"]==budget and r["policy"]==name]
                events=[r["event"] for r in data if r["event"]]
                costs=[e["recovery_nodes"] for e in events]
                meta["summary"][str(budget)][name]=dict(roots=len(data),fired=len(events),
                    completed=sum(e["completed"] for e in events),recovered_fail_high=sum(e["recovered_fail_high"] for e in events),
                    pv=sum(e["pv"] for e in events),changed=sum(r["changed"] for r in data),
                    interrupted_visits=sum(not e["visit_complete"] for e in events),
                    median_recovery_nodes=statistics.median(costs) if costs else None,
                    recovery_nodes=sum(costs),post_rejection_nodes=sum(e["total_post_rejection_nodes"] for e in events))
        meta["status"]="completed"
        print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e)
        raise
    finally:
        save()
        print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-r1-results"),"zip",logs),flush=True)

if __name__=="__main__":
    main()
