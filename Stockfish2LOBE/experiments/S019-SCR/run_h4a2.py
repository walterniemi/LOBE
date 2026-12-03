#!/usr/bin/env python3
"""H4-A2: unified cached and fresh-TT live history reconstruction."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from collections import Counter
from contextlib import ExitStack
from history_factorial import H1_SHA, NET, signature
from build_live_schedule import H2B_SHA, SELECTIVE, frozen, strength_reference, require
from updated_oracle import H4A_SHA, SMOKE, frozen_a1, audit

spec=importlib.util.spec_from_file_location("h1",Path(__file__).with_name("run_h1.py"))
h1=importlib.util.module_from_spec(spec);spec.loader.exec_module(h1)
r=h1.r;o=h1.o;h=h1.h
FLAGS="-DLOBE_SCR_R1=4 -DLOBE_SCR_REPLAY -DLOBE_SCR_H -DLOBE_SCR_H1 -DLOBE_SCR_H4A -DLOBE_SCR_H4A2"
BASE={"P0":(None,None),"OBS":(0,100),"ALL100":(15,100)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("net","out","h1","h4a"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--h2b",type=Path,help="Exact H2B/H3 archive; required with --strength")
    p.add_argument("--strength",action="store_true",help="After all base gates, reproduce C100/C25/C50/LC50 on every selected case")
    p.add_argument("--smoke",action="store_true",help="Six integration cases: four updated events and two cached controls")
    p.add_argument("--updated-only",action="store_true",help="Run only the 13 A2 cases; no smoke or strength")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0 and not(a.smoke and a.strength) and (not a.strength or a.h2b) and not(a.updated_only and (a.smoke or a.strength)),"Invalid run mode")
    for key in ("LOBE_REPLAY_CASE","LOBE_H1_PLAN","LOBE_H4A_CONFIG"):os.environ.pop(key,None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET,"Pinned network mismatch")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    m,rows,cases,old=frozen(a.h1)
    require(a.arch==m["arch"],"Architecture differs from frozen reference")
    a1=frozen_a1(a.h4a,cases,old,m)
    refs=strength_reference(a.h2b,m,cases) if a.strength else {}
    if a.smoke:
        cases=[c for c in cases if c["case"] in SMOKE]
        require(len(cases)==6 and sum(c["cached"] for c in cases)==2,"Smoke schedule")
    if a.updated_only:
        cases=[c for c in cases if not c["cached"]]
        require(len(cases)==13,"Updated schedule")
    commands={x["id"]:o.position_command(x) for x in rows}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_updated_evidence.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    meta=dict(status="started",source=head,baseline=m["baseline"],network_sha256=NET,h1_sha256=H1_SHA,
        h4a_sha256=H4A_SHA,updated_only=a.updated_only,h2b_sha256=H2B_SHA if a.strength else None,arch=a.arch,threads=1,hash_mib=32,smoke=a.smoke,
        cases=len(cases),cached_cases=sum(c["cached"] for c in cases),strength_requested=a.strength,
        strength_started=False,base_nominal_nodes=3*sum(c["budget"] for c in cases),
        strength_nominal_nodes=4*sum(c["budget"] for c in cases) if a.strength else 0,
        results=[],gates={},equivalence=[],flags=FLAGS)
    def save():(logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    (logs/"schedule.json").write_text(json.dumps(cases,indent=2),encoding="utf-8")
    (logs/"positions.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    save()
    try:
        d=out/"H4A2";d.mkdir();h.unpack(head,d);src=d/h.PREFIX/"src";shutil.copy2(net,src/h.NET)
        cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={FLAGS}"]
        print("Building H4-A2",flush=True);h.run(cmd,src,logs/"H4A-build.log",a.timeout)
        exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
        require(h.sha(src/h.NET)==NET,"Network changed")
        meta["build"]=dict(revision=head,sha256=h.sha(exe),command=cmd);save()
        with ExitStack() as stack:
            z=stack.enter_context(zipfile.ZipFile(a.h1))
            z2=stack.enter_context(zipfile.ZipFile(a.h2b)) if a.strength else None
            za1=stack.enter_context(zipfile.ZipFile(a.h4a))
            control=logs/"archived-S000-perft.log";control.write_bytes(z.read("S000-perft.log"))
            log=logs/"H4A-perft.log";h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            def split(path):
                moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",path.read_text(errors="replace"),re.M))
                require(len(moves)==20 and sum(int(n) for _,n in moves)==197281,"Perft4")
                return moves
            require(split(log)==split(control),"Perft split")
            meta["gates"]["perft4"]=197281;save()
            for label,args in {"D13":["32","1","13","default","depth"],"N100K":["32","1","100000","default","nodes"]}.items():
                control=logs/f"archived-S000-{label}.log";control.write_bytes(z.read(f"S000-{label}.log"))
                log=logs/f"H4A-{label}.log";h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log);h.compare(h.signature(control),result,label)
                meta["gates"][label]={k:result[k] for k in ("nodes","ms","nps")};save()
            def execute(c,arm,mask,pct):
                k=c["case"];pid=c["id"];budget=c["budget"];command,legal=commands[pid]
                # Only timing selector and action parameters enter engine.
                # No journal, coordinates, history values or TT reply are sent.
                env=dict(os.environ,LOBE_REPLAY_CASE=h1.selector(c,0 if mask is None else 8))
                if mask is not None:env["LOBE_H4A_CONFIG"]=f"{mask} {pct}"
                tag=f"c{k:03}-{arm}";log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
                print(pid,budget,arm,flush=True)
                result=o.search(exe,command,budget,32,log,err,a.timeout,env=env)
                result_raw=signature(log.read_bytes());require(result==result_raw,"Raw UCI signature")
                d=audit(err.read_text(errors="replace"),c,mask,pct,result,old,a1)
                if c["cached"] or arm=="P0":
                    a1ref=a1[k,arm]
                    require(result==signature(za1.read(f"c{k:03}-{arm}.uci.txt")) and d["summary"]["nodes"]==a1ref["summary"]["nodes"]
                            and all(d[x]==a1ref[x] for x in ("certificate","transaction","plan","mutations")),"A1 regression")
                require(d["best"] in legal,"Illegal final move")
                baseline=signature(z.read(f"c{k:03}-P0.uci.txt"))
                require(r.r.prefix(result["infos"],c["event"]["before"])==r.r.prefix(baseline["infos"],c["event"]["before"]),"Pre-action prefix")
                status=d["certificate"]["status"] if mask is not None else 0
                if mask is None or status!=1 or d["transaction"]["changed"]==0:
                    require(result==baseline and d["summary"]["nodes"]==old[k,"P0"]["summary"]["nodes"],"No-change or abstention parity")
                d.update(case=k,id=pid,budget=budget,arm=arm,mask=mask,strength=pct,cached=c["cached"],baseline=c["baseline"])
                meta["results"].append(d);save()
                return result,d
            def compare(c,arm,result,d,prior,prior_sig):
                status=d["certificate"]["status"] if d["certificate"] else 0
                expected_status=0 if arm=="P0" else 1
                eq=dict(case=c["case"],arm=arm,status=status,expected_status=expected_status,
                        same_best=d["best"]==prior["best"],same_trace=result==prior_sig,
                        same_nodes=d["summary"]["nodes"]==prior["summary"]["nodes"])
                eq["passed"]=status==expected_status and all(eq[x] for x in ("same_best","same_trace","same_nodes"))
                meta["equivalence"].append(eq);save()
            for c in cases:
                k=c["case"]
                for arm,(mask,pct) in BASE.items():
                    result,d=execute(c,arm,mask,pct)
                    prior_arm="ALL" if arm=="ALL100" else "ZERO" if arm=="OBS" else "P0"
                    compare(c,arm,result,d,old[k,prior_arm],signature(z.read(f"c{k:03}-{prior_arm}.uci.txt")))
            meta["base_equivalent"]=all(x["passed"] for x in meta["equivalence"]);save()
            if a.strength and meta["base_equivalent"]:
                meta["strength_started"]=True;save()
                for c in cases:
                    k=c["case"]
                    for arm,(mask,pct) in SELECTIVE.items():
                        result,d=execute(c,arm,mask,pct);prior=refs[k,mask,pct]
                        compare(c,arm,result,d,prior,signature(z2.read(prior["log"]+".uci.txt")))
                meta["strength_complete"]=True
            meta["summary"]={}
            for arm in (*BASE,*SELECTIVE):
                data=[x for x in meta["results"] if x["arm"]==arm]
                if not data:continue
                certs=[x["certificate"] for x in data if x["certificate"]]
                meta["summary"][arm]=dict(cases=len(data),reconstructed=sum(v["status"]==1 for v in certs),
                    status_counts=dict(Counter(v["status"] for v in certs)),
                    planned=sum(len(x["plan"]) for x in data),applied=sum(len(x["mutations"]) for x in data),
                    updated_probes=sum(x["updated"]["probes"] for x in data if x["updated"]),
                    temporary_moves=sum(x["updated"]["moves"] for x in data if x["updated"]),
                    changed=sum(x["best"]!=x["baseline"] for x in data),actual_nodes=sum(x["summary"]["nodes"] for x in data))
            meta["status"]="completed" if all(x["passed"] for x in meta["equivalence"]) else "equivalence_failed"
            (logs/"grade_candidates.json").write_text(json.dumps({pid:sorted({x["best"] for x in meta["results"] if x["id"]==pid}) for pid in commands},indent=2),encoding="utf-8")
            require(h.sha(exe)==meta["build"]["sha256"] and h.sha(src/h.NET)==NET,"Executable or network changed")
            print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-h4a2-results"),"zip",logs),flush=True)

if __name__=="__main__":main()
