#!/usr/bin/env python3
"""S017-II: verify checkpoint-preserving fusion, then time isolated candidates."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import statistics

spec = importlib.util.spec_from_file_location(
    "s016_helpers", Path(__file__).resolve().parent.parent / "S016-RFC" / "run_econ.py")
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

CANDIDATES = {"T2S": 1, "T2A": 2, "T23": 3}
FLAGS = {"S000": "", "OFF": ""}
for name, mode in CANDIDATES.items():
    FLAGS[name] = f"-DLOBE_FLA_T={mode}"
    FLAGS["VERIFY_" + name] = FLAGS[name] + " -DLOBE_FLA_VERIFY"
TIMED = ("OFF", *CANDIDATES)
KINDS = ("single", "catchup", "shared")

def audit(log, candidate):
    text = log.read_text(encoding="utf-8", errors="replace")
    if "LOBE_FLA_MISMATCH" in text:
        raise RuntimeError(f"Checkpoint mismatch: {log}")
    rows = {}
    for k, n, a, f, c in re.findall(
        r"^LOBE_FLA_TILE kind=(\d+) length=(\d+) attempted=(\d+) fused=(\d+) checkpoints=(\d+)\s*$",
        text, re.M):
        k, n, a, f, c = map(int, (k,n,a,f,c))
        if k not in range(3) or n not in (2,3):
            raise RuntimeError(f"Unexpected fusion kind/length: {log}")
        if (candidate == "T2S" and k != 2) or (candidate != "T23" and n != 2):
            raise RuntimeError(f"Unexpected candidate path: {log}")
        if not 0 <= f <= a or c != f*n*(2 if k == 2 else 1):
            raise RuntimeError(f"Checkpoint conservation failure: {log}")
        key = f"{KINDS[k]}_{n}"
        row = rows.setdefault(key, {"attempted":0,"fused":0,"checkpoints":0,
                                    "logical_load_bytes_avoided":0})
        row["attempted"] += a
        row["fused"] += f
        row["checkpoints"] += c
        row["logical_load_bytes_avoided"] += f*(n-1)*(2 if k==2 else 1)*2080
    checked = sum(r["checkpoints"] for r in rows.values())
    if not checked or any(not r["fused"] for r in rows.values()):
        raise RuntimeError(f"Missing verification or unexercised attempted path: {log}")
    required = {"shared_2"} if candidate == "T2S" else {
        f"{kind}_{n}" for kind in KINDS for n in ((2,3) if candidate=="T23" else (2,))}
    if not required.issubset(rows):
        raise RuntimeError(f"Missing expected paths: {required-rows.keys()}: {log}")
    return {"paths":rows, "checked_checkpoints":checked,
            "coordinate_comparisons":1032*checked,
            "fallbacks":sum(r["attempted"]-r["fused"] for r in rows.values()),
            "logical_load_bytes_avoided":sum(r["logical_load_bytes_avoided"] for r in rows.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--make",default="make")
    p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--hash",type=int,default=32)
    p.add_argument("--reps",type=int,default=8,help="1..20 timing repetitions; 4 or 8 balance rotation")
    p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    if min(a.jobs,a.hash,a.timeout)<1 or not 1<=a.reps<=20:
        p.error("invalid run bounds")
    net,out=a.net.resolve(),a.out.resolve()
    if not net.is_file() or not h.sha(net).startswith("1a298aa575a0"):
        p.error("missing or incorrect pinned network")
    if out==h.ROOT or h.ROOT in out.parents or out.exists():
        p.error("--out must be a new directory outside LOBE")
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/nnue/lobe_fla_tile.h")
    out.mkdir(parents=True)
    logs=out/"logs"
    logs.mkdir()
    meta={"status":"started","source":head,"baseline":h.PIN,"net_sha256":h.sha(net),
          "flags":FLAGS,"arch":a.arch,"hash_mib":a.hash,"threads":1,
          "reps":a.reps,"jobs":a.jobs,"builds":{},"gates":{},"timing":[]}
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
        perft_control=None
        for name,exe in binaries.items():
            log=logs/f"{name}-perft.log"
            h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            text=log.read_text(errors="replace")
            if not re.search(r"Nodes searched:\s*197281\b",text):
                raise RuntimeError(f"Perft4 failed: {log}")
            moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",text,re.M))
            if len(moves)!=20 or sum(int(n) for _,n in moves)!=197281:
                raise RuntimeError(f"Incomplete perft split: {log}")
            if perft_control is None: perft_control=moves
            elif moves!=perft_control: raise RuntimeError(f"Perft split mismatch: {log}")
        workloads={"D13":[str(a.hash),"1","13","default","depth"],
                   "N100K":[str(a.hash),"1","100000","default","nodes"]}
        for label,args in workloads.items():
            control=None
            for name,exe in binaries.items():
                print("Parity",label,name,flush=True)
                log=logs/f"{name}-{label}-gate.log"
                h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None: control=result
                else: h.compare(control,result,f"{name} {label}")
                gate={k:result[k] for k in ("nodes","ms","nps")}
                meta["gates"][name+"-"+label]=gate
                if name.startswith("VERIFY_"):
                    gate["audit"]=audit(log,name[len("VERIFY_"):])
                save()
        # All correctness gates must pass before timing.
        for label,args in workloads.items():
            control=h.signature(logs/f"S000-{label}-gate.log")
            order=list(TIMED)
            for rep in range(a.reps):
                shift=rep%len(order)
                for name in order[shift:]+order[:shift]:
                    exe=binaries[name]
                    print("Timing",label,rep+1,name,flush=True)
                    log=logs/f"{name}-{label}-timing-{rep+1:02}.log"
                    host_ms=h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                    result=h.signature(log)
                    h.compare(control,result,f"{name} {label} {rep+1}")
                    meta["timing"].append({"workload":label,"rep":rep+1,"build":name,
                        "host_ms":host_ms,**{k:result[k] for k in ("nodes","ms","nps")}})
                    save()
        meta["summary"]={}
        for label in workloads:
            rows=[r for r in meta["timing"] if r["workload"]==label]
            med={n:statistics.median(r["nps"] for r in rows if r["build"]==n) for n in TIMED}
            paired={n:[] for n in CANDIDATES}
            for rep in range(1,a.reps+1):
                group={r["build"]:r["nps"] for r in rows if r["rep"]==rep}
                for n in paired:
                    paired[n].append(100*(group[n]/group["OFF"]-1))
            meta["summary"][label]={"median_nps":med,
                "percent_vs_off":{n:100*(med[n]/med["OFF"]-1) for n in paired},
                "paired_percent_vs_off":paired,
                "median_paired_percent_vs_off":{n:statistics.median(v) for n,v in paired.items()}}
        meta["status"]="completed"
        print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed"
        meta["error"]=str(e)
        raise
    finally:
        save()
        print("Evidence archive:",shutil.make_archive(str(out/"S017-FLA-tile-results"),"zip",logs),flush=True)

if __name__=="__main__":
    main()
