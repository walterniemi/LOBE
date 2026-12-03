#!/usr/bin/env python3
"""S019-H1 frozen-journal sufficiency; optional H2 masks only after full H1 parity."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from collections import Counter

from build_reinforcement_schedule import H_SHA, NET_SHA, FIELDS, SMOKE, frozen, encode, require
spec=importlib.util.spec_from_file_location("hablation",Path(__file__).with_name("run_history_ablation.py"))
a0=importlib.util.module_from_spec(spec);spec.loader.exec_module(a0)
r=a0.r;o=a0.o;h=a0.h
from build_replay_schedule import selector,sha
BASE_ARMS={"P0":None,"B":None,"ZERO":0,"ALL":15}
H2_ARMS={"M":1,"L":2,"C":4,"P":8,"noM":14,"noL":13,"noC":11,"noP":7}

def direct_audit(text,c,mask,result,old):
    s=o.records(text,"REPLAY")
    require(len(s)==1 and s[0]["action"]==6 and s[0]["reached"]==s[0]["matched"]==1
            and s[0]["fired"]==0 and s[0]["best"]==result["bestmove"].split()[1],"Direct event identity or unexpected replay")
    s=s[0]
    ps=o.records(text,"REPLAY_PROV")
    require(len(ps)==1 and ps[0]["phase"]=="original","Direct call scope")
    p=ps[0];p["reason_name"]=r.REASONS[p["reason"]]
    require(p==old["provenance"]["original"],"Original child changed")
    require(not o.records(text,"R1_EVENT") and not o.records(text,"H") and not o.records(text,"H_MUT"),"Unexpected replay/history hook")
    js=o.records(text,"H1");ms=o.records(text,"H1_MUT")
    require(len(js)==1,"Missing direct transaction status")
    j=js[0]
    expected=[{k:x[k] for k in ("seq",*FIELDS)} for x in c["mutations"] if mask&(1<<(x["table"]-1))]
    require(j["mask"]==mask and j["count"]==len(c["mutations"]) and j["parsed"]==j["attempted"]==j["validated"]==1
            and j["applied"]==len(expected) and j["changed"]==sum(x["before"]!=x["after"] for x in expected)
            and ms==expected,"Direct mutation mismatch")
    require(j["nodes_before"]==j["nodes_after"]==c["event"]["before"] and j["score"]==c["event"]["original"]
            and j["stop_before"]==j["stop_after"]==p["stop_after"],"Direct action changed nodes, score or cadence")
    return dict(summary=s,provenance={"original":p},transaction=j,mutations=ms,best=s["best"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("net","out","history"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--referee",type=Path)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--h2",action="store_true",help="After full H1 equivalence, run four singletons and four leave-one-out masks in same executable")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0 and not(a.smoke and a.h2),"Invalid run mode")
    for key in ("LOBE_REPLAY_CASE","LOBE_H1_PLAN"):os.environ.pop(key,None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET_SHA,"Pinned network mismatch")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    rows,cases,old=frozen(a.history)
    if a.smoke:
        cases=[c for c in cases if c["case"] in SMOKE]
        require(len(cases)==4,"Smoke schedule mismatch")
    grades,known=r.referee_index(a.referee,rows) if a.referee else ({},set())
    commands={x["id"]:o.position_command(x) for x in rows}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_history_reinforcement.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    flags={"S000":"","OFF":"","H1":"-DLOBE_SCR_R1=4 -DLOBE_SCR_REPLAY -DLOBE_SCR_H -DLOBE_SCR_H1"}
    meta=dict(status="started",source=head,baseline=h.PIN,network_sha256=NET_SHA,history_sha256=H_SHA,
        referee_sha256=sha(a.referee) if a.referee else None,smoke=a.smoke,h2_requested=a.h2,h2_started=False,
        cases=len(cases),nominal_h1_nodes=4*sum(c["budget"] for c in cases),
        nominal_h2_nodes=8*sum(c["budget"] for c in cases) if a.h2 else 0,
        threads=1,hash_mib=32,arch=a.arch,builds={},gates={},results=[],equivalence=[])
    (logs/"schedule.json").write_text(json.dumps(cases,indent=2),encoding="utf-8")
    (logs/"positions.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    def save():(logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    save()
    try:
        binaries={}
        for name,flag in flags.items():
            d=out/name;d.mkdir();rev=h.PIN if name=="S000" else head
            h.unpack(rev,d);src=d/h.PREFIX/"src";shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={flag}"]
            print("Building",name,flush=True);h.run(cmd,src,logs/f"{name}-build.log",a.timeout)
            require(h.sha(src/h.NET)==NET_SHA,"Network changed")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish");binaries[name]=exe
            meta["builds"][name]=dict(revision=rev,sha256=h.sha(exe),command=cmd);save()
        split=None
        for name,exe in binaries.items():
            log=logs/f"{name}-perft.log";h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",log.read_text(errors="replace"),re.M))
            require(len(moves)==20 and sum(int(n) for _,n in moves)==197281,"Perft4")
            if split is None:split=moves
            else:require(split==moves,"Perft split mismatch")
        for label,args in {"D13":["32","1","13","default","depth"],"N100K":["32","1","100000","default","nodes"]}.items():
            control=None
            for name,exe in binaries.items():
                log=logs/f"{name}-{label}.log";h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None:control=result
                else:h.compare(control,result,name+" "+label)
                meta["gates"][name+"-"+label]={k:result[k] for k in ("nodes","ms","nps")};save()
        def grade(c,d):
            pid,best,base=c["id"],d["best"],c["baseline"]
            d["grade"]=dict(verdict="unchanged",delta_cp=0,gaps_cp=[0,0,0]) if best==base else grades.get((pid,base,best))
            # All archived directional outcomes remain usable even without external referee ZIP.
            if d["grade"] is None:
                for arm in ("P0","R0","H","B","HB"):
                    x=old[c["case"],arm]
                    if x["best"]==best and x["grade"] is not None:d["grade"]=x["grade"];break
            d["new_move_grade_needed"]=bool(a.referee and (pid,best) not in known)
        def execute(c,arm,mask):
            k=c["case"];pid=c["id"];budget=c["budget"];cmd,legal=commands[pid]
            env=dict(os.environ,LOBE_REPLAY_CASE=selector(c,0 if arm=="P0" else 4 if arm=="B" else 6))
            if mask is not None:env["LOBE_H1_PLAN"]=encode(c,mask)
            tag=f"c{k:03}-{arm}";log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
            print(pid,budget,c["event"]["move"],arm,flush=True)
            result=o.search(binaries["H1"],cmd,budget,32,log,err,a.timeout,env=env)
            txt=err.read_text(errors="replace")
            if mask is None:
                d=r.audit(txt,c,arm,result);prior=old[k,arm]
                require(d["provenance"]==prior["provenance"] and d["summary"]==prior["summary"] and d["event"]==prior["event"],"Control provenance mismatch")
                j,ms=a0.journal(txt,arm,d["provenance"].get("extra"))
                require(j==prior["journal"] and ms==prior["mutations"],"Control journal mismatch")
                require(not o.records(txt,"H1"),"Unexpected direct plan")
                d["journal"]=j;d["mutations"]=ms
            else:d=direct_audit(txt,c,mask,result,old[k,"P0"])
            require(d["best"] in legal,"Illegal final move")
            grade(c,d)
            meta["results"].append(dict(case=k,id=pid,budget=budget,arm=arm,mask=mask,baseline=c["baseline"],**d));save()
            return result,d
        with zipfile.ZipFile(a.history) as z:
            for c in cases:
                k=c["case"];data={}
                archived={arm:r.signature(z.read(f"c{k:03}-{arm}.uci.txt").decode("utf-8",errors="replace")) for arm in ("P0","B")}
                for arm,mask in BASE_ARMS.items():
                    sig,d=execute(c,arm,mask);data[arm]=(sig,d)
                    if arm in archived:
                        require(sig==archived[arm],"Archived control trace mismatch")
                    if arm=="ZERO":
                        require(sig==archived["P0"] and d["summary"]["nodes"]==old[k,"P0"]["summary"]["nodes"],"Zero-mask parity")
                    if arm=="ALL":
                        require(r.r.prefix(sig["infos"],c["event"]["before"])==r.r.prefix(archived["P0"]["infos"],c["event"]["before"]),"Direct pre-intervention prefix")
                        eq=dict(case=k,same_best=d["best"]==old[k,"B"]["best"],same_trace=sig==archived["B"],
                            same_nodes=d["summary"]["nodes"]==old[k,"B"]["summary"]["nodes"])
                        meta["equivalence"].append(eq);save()
            equivalence=all(x["same_best"] and x["same_trace"] and x["same_nodes"] for x in meta["equivalence"])
            meta["h1_equivalent"]=equivalence
            if a.h2 and equivalence:
                meta["h2_started"]=True;save()
                for c in cases:
                    k=c["case"];baseline=r.signature(z.read(f"c{k:03}-P0.uci.txt").decode("utf-8",errors="replace"))
                    for arm,mask in H2_ARMS.items():
                        sig,d=execute(c,arm,mask)
                        require(r.r.prefix(sig["infos"],c["event"]["before"])==r.r.prefix(baseline["infos"],c["event"]["before"]),"Mask pre-intervention prefix")
                        if not d["mutations"]:
                            require(sig==baseline and d["summary"]["nodes"]==old[k,"P0"]["summary"]["nodes"],"Empty selected mask parity")
        meta["summary"]={}
        for arm in (*BASE_ARMS,*H2_ARMS):
            data=[x for x in meta["results"] if x["arm"]==arm]
            if not data:continue
            qualified=[x["grade"]["delta_cp"] for x in data if x["grade"] and x["grade"]["verdict"]!="unresolved"]
            meta["summary"][arm]=dict(cases=len(data),changed=sum(x["best"]!=x["baseline"] for x in data),
                actual_nodes=sum(x["summary"]["nodes"] for x in data),mutations=sum(len(x["mutations"]) for x in data),
                verdicts=dict(Counter(x["grade"]["verdict"] if x["grade"] else "ungraded" for x in data)),
                qualified_count=len(qualified),qualified_sum_cp=sum(qualified),qualified_mean_cp=sum(qualified)/len(qualified) if qualified else None)
        (logs/"grade_candidates.json").write_text(json.dumps({pid:sorted({x["best"] for x in meta["results"] if x["id"]==pid}) for pid in commands},indent=2),encoding="utf-8")
        meta["status"]="completed" if equivalence else "equivalence_failed"
        print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-h1-results"),"zip",logs),flush=True)
if __name__=="__main__":main()
