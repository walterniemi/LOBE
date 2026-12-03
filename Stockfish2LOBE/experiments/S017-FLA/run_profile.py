#!/usr/bin/env python3
"""S017 observational native test. No live FLA and no competitive games."""
import argparse
import importlib.util
import json
from pathlib import Path
import os
import re
import shutil

# Reuse the already exercised S016 archive/build/signature helpers, not its main.
spec = importlib.util.spec_from_file_location(
    "s016_helpers", Path(__file__).resolve().parent.parent / "S016-RFC" / "run_econ.py")
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

FLAGS = {"S000": "", "OFF": "", "PROFILE": "-DLOBE_FLA_PROFILE"}
KINDS = ("single", "catchup", "shared", "backward")

def profile(log):
    text = log.read_text(encoding="utf-8", errors="replace")
    totals = {}
    hist = {k:{} for k in KINDS}
    work = {k:{} for k in KINDS}
    def add(dest, line):
        for k,v in re.findall(r"(\w+)=(\d+)",line):
            if k != "kind":
                dest[k] = dest.get(k,0)+int(v)
    for line in re.findall(r"^LOBE_FLA_PROFILE (.+)$",text,re.M):
        add(totals,line)
    for k,n,v in re.findall(r"^LOBE_FLA_CHAIN (\d+) (\d+) (\d+)$",text,re.M):
        d=hist[KINDS[int(k)]]
        n=int(n)
        d[n]=d.get(n,0)+int(v)
    for k,line in re.findall(r"^LOBE_FLA_WORK kind=(\d+) (.+)$",text,re.M):
        add(work[KINDS[int(k)]],line)
    if not totals.get("evaluations") or not all(work.values()):
        raise RuntimeError(f"Missing profile summaries: {log}")
    def transitions(k):
        return sum(n*v for n,v in hist[k].items())
    if sum(transitions(k) for k in KINDS[:3]) != totals["native_forward"] or transitions("backward") != totals["native_backward"]:
        raise RuntimeError(f"Chain conservation failure: {log}")
    if totals["skipped"] != sum(totals[x] for x in ("rematerialized","discarded","pending")):
        raise RuntimeError(f"Shadow checkpoint conservation failure: {log}")
    issues=[]
    for k,w in work.items():
        short=sum(hist[k].get(n,0) for n in (2,3))
        if w["eligible"] + w["boundary"] + w["capacity"] != short:
            issues.append(k+": short-chain conservation")
        if not 2*w["eligible"] <= w["transitions"] <= 3*w["eligible"]:
            issues.append(k+": eligible transitions")
        for family in ("psq","threat","pawn"):
            raw,net=w[family+"_raw"],w[family+"_net"]
            if not 0 <= net <= raw or (raw-net)%2:
                issues.append(k+": "+family+" cancellation")
        if w["endpoint_checked"]+w["discontinuity"] != w["eligible"]:
            issues.append(k+": endpoint conservation")
        if w["endpoint_net"]>w["endpoint_raw"] or (w["endpoint_raw"]-w["endpoint_net"])%2:
            issues.append(k+": endpoint arithmetic")
        for key in ("endpoint_mismatch","boundary","capacity","discontinuity"):
            if w[key]:
                issues.append(k+": "+key+"="+str(w[key]))
    # These are logical accumulator bytes, NOT cache/DRAM traffic.
    short_forward_load_bytes=sum(
        (n-1)*v*2080 for k in KINDS[:3] for n,v in hist[k].items() if n in (2,3))
    return {"totals":totals,"chain_histogram":hist,"work":work,
            "forward_short_logical_load_bytes":short_forward_load_bytes,
            "shadow_transition_difference":totals["shadow_forward"]+totals["shadow_backward"]-totals["native_forward"]-totals["native_backward"],
            "issues":issues}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--make",default="make")
    p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--hash",type=int,default=32)
    p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    if min(a.jobs,a.hash,a.timeout)<1:
        p.error("invalid run bounds")
    net,out=a.net.resolve(),a.out.resolve()
    if not net.is_file() or not h.sha(net).startswith("1a298aa575a0"):
        p.error("missing or incorrect pinned network")
    if out==h.ROOT or h.ROOT in out.parents or out.exists():
        p.error("--out must be a new directory outside LOBE")
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/nnue/lobe_fla.h")
    out.mkdir(parents=True)
    logs=out/"logs"
    logs.mkdir()
    meta={"status":"started","source":head,"baseline":h.PIN,"net_sha256":h.sha(net),
          "flags":FLAGS,"arch":a.arch,"hash_mib":a.hash,"threads":1,"builds":{},"gates":{}}
    def save():
        (logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    save()
    try:
        binaries={}
        for name,flags in FLAGS.items():
            d=out/name
            d.mkdir()
            rev=h.PIN if name=="S000" else head
            h.unpack(rev,d)
            src=d/h.PREFIX/"src"
            shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={flags}"]
            print("Building",name,flush=True)
            h.run(cmd,src,logs/f"{name}-build.log",a.timeout)
            if h.sha(src/h.NET)!=meta["net_sha256"]:
                raise RuntimeError("Network changed during build")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            binaries[name]=exe
            meta["builds"][name]={"revision":rev,"command":cmd,"sha256":h.sha(exe)}
            save()
        for name,exe in binaries.items():
            log=logs/f"{name}-perft.log"
            h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            if not re.search(r"Nodes searched:\s*197281\b",log.read_text(errors="replace")):
                raise RuntimeError(f"Perft4 failed: {log}")
        workloads={"D13":[str(a.hash),"1","13","default","depth"],
                   "N100K":[str(a.hash),"1","100000","default","nodes"]}
        for label,args in workloads.items():
            control=None
            for name,exe in binaries.items():
                print("Running",label,name,flush=True)
                log=logs/f"{name}-{label}.log"
                h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None:
                    control=result
                else:
                    h.compare(control,result,f"{name} {label}")
                gate={k:result[k] for k in ("nodes","ms","nps")}
                meta["gates"][name+"-"+label]=gate
                if name=="PROFILE":
                    gate["profile"]=profile(log)
                save()
        issues=[issue for gate in meta["gates"].values()
                for issue in gate.get("profile",{}).get("issues",[])]
        meta["status"]="completed_with_diagnostic_issues" if issues else "completed"
        meta["issues"]=issues
        print(json.dumps({k:v.get("profile") for k,v in meta["gates"].items() if "profile" in v},indent=2))
    except BaseException as e:
        meta["status"]="failed"
        meta["error"]=str(e)
        raise
    finally:
        save()
        archive=shutil.make_archive(str(out/"S017-FLA-profile-results"),"zip",logs)
        print("Evidence archive:",archive,flush=True)

if __name__=="__main__":
    main()
