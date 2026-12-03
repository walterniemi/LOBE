#!/usr/bin/env python3
"""Small frozen RAE-MINI integration pilot; no automatic referee or tournament."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "S019-SCR"))
import run_observatory as o
h = o.h
PARENT = "153b4f05fc3c49d34a55e558fe216901e452010f"
ARCHIVE_SHA = "a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5"
BUDGET = 100000
IDS = {f"h4b-{ply:03d}-{i:02d}" for ply in (40,41,60,61) for i in (7,8,9)}

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def rows_from(path):
    require(h.sha(path) == ARCHIVE_SHA, "H4B5 archive identity")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Archive CRC")
        rows = [json.loads(x) for x in z.read("positions.jsonl").splitlines()]
    require(len(rows) == 48 and all(r["partition"] == "development" for r in rows), "Development cohort only")
    chosen = sorted((r for r in rows if r["id"] in IDS), key=lambda r:r["id"])
    require(len(chosen)==12 and {r["id"] for r in chosen}==IDS and len({r["family"] for r in chosen})==12,"Frozen smoke IDs")
    return chosen

def summary(raw, mode, best):
    lines = [l for l in raw.splitlines() if l.startswith("LOBE_RAE_MINI ")]
    require(len(lines)==1, "Missing/duplicate RAE summary")
    d = dict(x.split("=",1) for x in lines[0].split()[1:])
    require(set(d)=={"mode","screened","eligible","applied","failhigh","research","nodes","best"}, "Summary schema")
    d = {k:(v if k=="best" else int(v)) for k,v in d.items()}
    require(d["mode"]==mode and d["best"]==best and d["nodes"]>0,"Summary identity")
    require(0<=d["research"]<=d["failhigh"]<=d["eligible"]<=d["screened"],"Counter ordering")
    require(d["applied"]==(d["eligible"] if mode==2 else 0),"Mutation count")
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("net","archive","out"):
        p.add_argument("--"+k, type=Path, required=True)
    p.add_argument("--make",default="make")
    p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--timeout",type=int,default=1800)
    p.add_argument("--active",action="store_true")
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0,"Invalid limits")
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==o.NET_SHA,"Pinned NNUE")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repo")
    rows=rows_from(a.archive)
    positions=[(r,*o.position_command(r)) for r in rows]
    head=h.git("rev-parse","HEAD").decode().strip()
    script=Path(__file__).read_text(encoding="utf8").replace("\r\n","\n")
    require(script==h.git("show",head+":Stockfish2LOBE/experiments/RAE-MINI/run_mini.py").decode().replace("\r\n","\n"),"Commit the runner first")
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_rae_mini.h")
    arms={"OFF":(PARENT,""),"OBS":(head,"-DLOBE_RAE_MINI=1")}
    if a.active: arms["MINI"]=(head,"-DLOBE_RAE_MINI=2")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    meta={"schema":"rae-mini-v1","status":"started","source":head,"parent":PARENT,"archive_sha256":ARCHIVE_SHA,"network_sha256":o.NET_SHA,
          "arch":a.arch,"budget":BUDGET,"threads":1,"hash_mib":32,"builds":{},"gates":{},"results":[],"changed":[],"max_nominal_nodes":len(arms)*12*BUDGET}
    def save():
        (logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf8")
    (logs/"positions.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8");save()
    try:
        bins={};perft=None
        for arm,(rev,flags) in arms.items():
            d=out/arm;d.mkdir();h.unpack(rev,d);src=d/h.PREFIX/"src";shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={flags}"]
            print("Building",arm,flush=True)
            h.run(cmd,src,logs/f"{arm}-build.log",a.timeout)
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            require(h.sha(src/h.NET)==o.NET_SHA,"Network changed during build")
            bins[arm]=exe;meta["builds"][arm]={"source":rev,"sha256":h.sha(exe),"command":cmd};save()
            log=logs/f"{arm}-perft.log"
            h.run([str(exe),"go","perft","4"],src,log,a.timeout)
            raw=log.read_text(errors="replace")
            moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",raw,re.M))
            require(len(moves)==20 and sum(int(n) for _,n in moves)==197281 and re.search(r"Nodes searched:\s*197281\b",raw),"Perft4")
            if perft is None: perft=moves
            else: require(moves==perft,"Perft split")
            meta["gates"][arm+"-perft4"]=True;save()
        off={};obs_eligible=0
        for arm in arms:
            if arm=="MINI":
                require(meta["gates"].get("observation_parity")==12,"OBS gate")
                if not obs_eligible:
                    meta["status"]="no_eligible_events";break
            for row,command,legal in positions:
                pid=row["id"];stem=pid+"-"+arm;err=logs/(stem+".stderr.txt")
                print(pid,arm,flush=True);t=time.perf_counter()
                result=o.search(bins[arm],command,BUDGET,32,logs/(stem+".uci.txt"),err,a.timeout)
                elapsed=time.perf_counter()-t
                best=result["bestmove"].split()[1];require(best in legal,"Illegal bestmove")
                raw=err.read_text(errors="replace")
                if arm=="OFF":
                    require("LOBE_RAE_MINI " not in raw,"Unexpected OFF instrumentation");off[pid]=result
                    stats=None
                else:
                    stats=summary(raw,1 if arm=="OBS" else 2,best)
                    if arm=="OBS":
                        require(result==off[pid],"OFF/OBS trace mismatch "+pid)
                        obs_eligible+=stats["eligible"]
                    elif best!=off[pid]["bestmove"].split()[1]:
                        meta["changed"].append({"id":pid,"baseline":off[pid]["bestmove"].split()[1],"candidate":best})
                meta["results"].append({"id":pid,"arm":arm,"best":best,"summary":stats,"elapsed_s":elapsed,"trace":result})
                save()
            if arm=="OBS":
                meta["gates"]["observation_parity"]=12;meta["observation_eligible"]=obs_eligible;save()
        for arm,exe in bins.items():
            require(h.sha(exe)==meta["builds"][arm]["sha256"] and h.sha(exe.parent/h.NET)==o.NET_SHA,"Asset changed")
        if meta["status"]=="started": meta["status"]="completed"
        save()
    except Exception as exc:
        meta["status"]="failed";meta["error"]=str(exc);save();raise
    finally:
        print("Evidence archive:",shutil.make_archive(str(out/"RAE-MINI-results"),"zip",logs),flush=True)

if __name__=="__main__":
    main()
