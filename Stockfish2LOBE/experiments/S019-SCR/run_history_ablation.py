#!/usr/bin/env python3
"""Frozen S019-H retrospective factorial experiment on zero-node TT replays."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from collections import Counter

from build_replay_schedule import sha, require, load, selector, NET_SHA
spec=importlib.util.spec_from_file_location("replay",Path(__file__).with_name("run_replay.py"))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
o=r.o;h=r.h
REPLAY_SHA="eff0e71412908054cbca580c91b4061424c1390189824ebf2dfeb5c1d5eaf4ee"
REPLAY_COMMIT="51b52f3e08c92e976b6fb90b330b32ad8a7daeb2"
ACTIONS={"P0":0,"R0":1,"H":3,"B":4,"HB":5}
r.ACTIONS=ACTIONS
SMOKE={5,12,60,79}
HISTORY_FIELDS={"history","history_changed","correction","correction_changed","digest"}
BOUNDS={1:7183,2:7183,3:30000,4:8192}

def frozen(path):
    require(sha(path)==REPLAY_SHA,"Frozen S019-III archive SHA mismatch")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"ZIP integrity")
        m=load(z,"manifest.json")
        require(m["status"]=="completed" and m["source"]==REPLAY_COMMIT and m["network_sha256"]==NET_SHA
                and m["threads"]==1 and m["hash_mib"]==32 and m["cases"]==108 and len(m["results"])==324,
                "Frozen replay provenance")
        rows=[json.loads(x) for x in z.read("positions.jsonl").splitlines()]
        cases={x["case"]:x for x in load(z,"schedule.json")}
        records={(x["case"],x["arm"]):x for x in m["results"]}
        require(len(records)==324 and len(cases)==108,"Replay identity")
        selected=[]
        for k,c in cases.items():
            p0=records[k,"P0"];x=records[k,"R0"];p=x["provenance"]["extra"]
            if p["reason_name"]!="tt":continue
            require(p["nodes"]==0 and p["calls"]==1 and p["qcalls"]==0
                    and p["writes"]==p["penalties"]==0 and p["stop_before"]>1
                    and p["stop_after"]==p["stop_before"]-1
                    and x["event"]["completed"]==x["event"]["visit_complete"]==1
                    and x["event"]["recovered"]==x["event"]["original"],"Nonisolated TT replay")
            require(p0["best"]==c["baseline"] and p0["provenance"]["original"]==x["provenance"]["original"],
                    "Original-call identity")
            selected.append(c)
        require(len(selected)==61 and Counter(c["budget"] for c in selected)=={50000:13,100000:15,200000:16,500000:17},
                "Population mismatch")
        require(sum(records[c["case"],"R0"]["best"]!=c["baseline"] for c in selected)==9,"Changed population mismatch")
        return rows,selected,records

def journal(text,arm,p):
    s=o.records(text,"H");ms=o.records(text,"H_MUT")
    if arm=="P0":
        require(not s and not ms,"Unexpected P0 journal")
        return None,[]
    require(len(s)==1,"Missing history journal")
    j=s[0];supp=arm in ("H","HB");restore=arm in ("B","HB")
    require(j["action"]==ACTIONS[arm] and not j["overflow"] and not j["unknown_context"]
            and j["entries"]==len(ms) and j["quiet"]==p["quiet_hooks"] and j["continuation"]==p["continuation_hooks"],
            "Journal identity")
    require(j["skipped_quiet"]==(j["quiet"] if supp else 0)
            and j["skipped_continuation"]==(j["continuation"] if supp else 0),"Suppression not applied")
    require(j["restored"]==int(restore) and j["post_counter"]==(p["stop_before"] if restore else p["stop_after"]),
            "Cadence action not applied")
    require(len(ms)==p["history"] and sum(x["before"]!=x["after"] for x in ms)==p["history_changed"]
            and (not supp or not ms) and p["correction"]==0,"Journal/provenance count mismatch")
    last={}
    for i,x in enumerate(ms):
        require(x["seq"]==i and x["hook"] in (1,2) and x["table"] in BOUNDS,"Mutation identity")
        t=x["table"];D=BOUNDS[t];v=x["before"];b=max(-D,min(D,x["bonus"]))
        require(-D<=v<=D and x["after"]==v+b-int(v*abs(b)/D),"Native bounded update mismatch")
        require((t==1 and 0<=x["context"]<2 and 0<=x["a"]<65536 and x["b"]==0)
                or (t==2 and 0<=x["context"]<5 and 0<=x["a"]<65536 and x["b"]==0)
                or (t==3 and 0<=x["context"]<4096 and 0<=x["a"]<16 and 0<=x["b"]<64)
                or (t==4 and 0<=x["context"]<8192 and 0<=x["a"]<16 and 0<=x["b"]<64),
                "Logical coordinate out of range")
        k=(t,x["context"],x["a"],x["b"])
        require(k not in last or last[k]==v,"Repeated entry sequence mismatch")
        last[k]=x["after"]
    return j,ms

def verify_extra(p,ref,arm):
    require(all(p[k]==v for k,v in ref.items() if k not in HISTORY_FIELDS),"Nonhistory replay provenance mismatch")
    if arm in ("R0","B"):
        require(p==ref,"Retained history provenance mismatch")
    else:
        require(p["history"]==p["history_changed"]==p["correction"]==p["correction_changed"]==0,
                "History changes survived suppression")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("net","out","replay"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--referee",type=Path)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0,"Invalid build bounds")
    os.environ.pop("LOBE_REPLAY_CASE",None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET_SHA,"Pinned network mismatch")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    rows,cases,old=frozen(a.replay)
    if a.smoke:
        cases=[c for c in cases if c["case"] in SMOKE]
        require(len(cases)==4,"Smoke cases")
    grades,known=r.referee_index(a.referee,rows) if a.referee else ({},set())
    commands={x["id"]:o.position_command(x) for x in rows}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_history_ablation.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    flags={"S000":"","OFF":"","H":"-DLOBE_SCR_R1=4 -DLOBE_SCR_REPLAY -DLOBE_SCR_H"}
    meta=dict(status="started",source=head,baseline=h.PIN,network_sha256=NET_SHA,replay_sha256=REPLAY_SHA,
        referee_sha256=sha(a.referee) if a.referee else None,smoke=a.smoke,cases=len(cases),
        nominal_nodes=5*sum(c["budget"] for c in cases),threads=1,hash_mib=32,arch=a.arch,builds={},gates={},results=[])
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
        with zipfile.ZipFile(a.replay) as z:
            for c in cases:
                k=c["case"];pid=c["id"];budget=c["budget"];command,legal=commands[pid]
                archived={arm:r.signature(z.read(f"c{k:03}-{arm}.uci.txt").decode("utf-8",errors="replace")) for arm in ("P0","R0")}
                prior=old[k,"R0"]["provenance"]["extra"];arms={};sigs={}
                for arm,action in ACTIONS.items():
                    tag=f"c{k:03}-{arm}";env=dict(os.environ,LOBE_REPLAY_CASE=selector(c,action))
                    print(pid,budget,c["event"]["move"],arm,flush=True)
                    log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
                    result=o.search(binaries["H"],command,budget,32,log,err,a.timeout,env=env)
                    txt=err.read_text(errors="replace");d=r.audit(txt,c,arm,result)
                    require(d["best"] in legal,"Illegal final move")
                    require(d["provenance"]["original"]==old[k,"P0"]["provenance"]["original"],"Original child provenance changed")
                    if arm=="P0":
                        require(result==archived["P0"] and d["summary"]["nodes"]==old[k,"P0"]["summary"]["nodes"],"P0 reproduction")
                        j,ms=journal(txt,arm,None)
                    else:
                        p=d["provenance"]["extra"]
                        verify_extra(p,prior,arm)
                        require(d["event"]==old[k,"R0"]["event"],"Replay event differs")
                        require(r.r.prefix(result["infos"],c["event"]["before"])==r.r.prefix(archived["P0"]["infos"],c["event"]["before"]),"Pre-replay prefix")
                        j,ms=journal(txt,arm,p)
                        if arm=="R0":
                            require(result==archived["R0"] and d["summary"]["nodes"]==old[k,"R0"]["summary"]["nodes"],"R0 reproduction")
                        if arm=="B":require(ms==arms["R0"]["mutations"],"B journal differs from R0")
                        if arm=="HB":require(p==arms["H"]["provenance"]["extra"],"HB differs from H within replay")
                    d["journal"]=j;d["mutations"]=ms
                    d["grade"]=dict(verdict="unchanged",delta_cp=0,gaps_cp=[0,0,0]) if d["best"]==c["baseline"] else grades.get((pid,c["baseline"],d["best"]))
                    d["new_move_grade_needed"]=bool(a.referee and (pid,d["best"]) not in known)
                    arms[arm]=d;sigs[arm]=result
                    meta["results"].append(dict(case=k,id=pid,budget=budget,arm=arm,baseline=c["baseline"],**d));save()
                contrasts={}
                for x,y in (("R0","H"),("B","HB"),("R0","B"),("H","HB"),("P0","HB")):
                    contrasts[x+"_"+y]={"same_best":arms[x]["best"]==arms[y]["best"],"same_trace":sigs[x]==sigs[y],
                        "same_nodes":arms[x]["summary"]["nodes"]==arms[y]["summary"]["nodes"]}
                meta.setdefault("contrasts",[]).append(dict(case=k,**contrasts));save()
        meta["summary"]={}
        for arm in ACTIONS:
            data=[x for x in meta["results"] if x["arm"]==arm]
            qualified=[x["grade"]["delta_cp"] for x in data if x["grade"] and x["grade"]["verdict"]!="unresolved"]
            meta["summary"][arm]=dict(cases=len(data),changed=sum(x["best"]!=x["baseline"] for x in data),
                actual_nodes=sum(x["summary"]["nodes"] for x in data),mutations=sum(len(x["mutations"]) for x in data),
                verdicts=dict(Counter(x["grade"]["verdict"] if x["grade"] else "ungraded" for x in data)),
                qualified_count=len(qualified),qualified_sum_cp=sum(qualified),
                qualified_mean_cp=sum(qualified)/len(qualified) if qualified else None)
        (logs/"grade_candidates.json").write_text(json.dumps({pid:sorted({x["best"] for x in meta["results"] if x["id"]==pid}) for pid in commands},indent=2),encoding="utf-8")
        meta["status"]="completed";print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-history-results"),"zip",logs),flush=True)
if __name__=="__main__":main()
