#!/usr/bin/env python3
"""S019-III: retrospective P0/R0/R1 causal replay; no training or games."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from collections import Counter
from build_replay_schedule import schedule, selector, sha, require, load, REF_SHA, R1_SHA, OBS_SHA, NET_SHA

spec=importlib.util.spec_from_file_location("r1",Path(__file__).with_name("run_r1.py"))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
o=r.o;h=o.h
ACTIONS={"P0":0,"R0":1,"R1":2}
EVENT_FIELDS=("move","support","iteration","order","reduced","nominal","alpha","original","recovered","final","before","after","visit_end","completed","pv","visit_complete")
REASONS=("unknown","qsearch","repetition","stop_draw_max","mate_window","tt","tb","razor","futility","null","probcut","singular","aborted","full")

def signature(text):
    lines=text.splitlines()
    best=[x for x in lines if x.startswith("bestmove ")]
    require(len(best)==1,"Archived bestmove record")
    return dict(bestmove=best[0],infos=[re.sub(r"\b(?:time|nps)\s+\d+\s*","",x).strip()
        for x in lines if x.startswith("info depth ") and " score " in x])

def audit(text,c,arm,result):
    rows=o.records(text,"REPLAY")
    require(len(rows)==1,"Missing replay summary")
    s=rows[0];e=c["event"]
    require(s["action"]==ACTIONS[arm] and s["reached"]==s["matched"]==1
            and s["fired"]==int(arm!="P0") and s["best"]==result["bestmove"].split()[1],"Replay mismatch")
    ps=o.records(text,"REPLAY_PROV");p={x["phase"]:x for x in ps}
    require(len(ps)==len(p) and set(p)==({"original"} if arm=="P0" else {"original","extra"}),"Scope count")
    for x in p.values():
        require(0<x["reason"]<len(REASONS) and x["calls"]>=1 and 0<=x["changed"]<=x["writes"]
                and 0<=x["penalty_changed"]<=x["penalties"] and 0<=x["correction_changed"]<=x["correction"]<=x["history"]
                and 0<=x["history_changed"]<=x["history"],"Invalid provenance counters")
        x["reason_name"]=REASONS[x["reason"]]
    original=p["original"]
    require(original["requested"]==e["reduced"] and original["returned"]==-e["original"]
            and original["nodes"]==e["before"]-c["start"],"Original call not reproduced")
    events=o.records(text,"R1_EVENT")
    require(len(events)==int(arm!="P0"),"Replay event count")
    event=events[0] if events else None
    if event:
        require(all(event[k]==e[k] for k in ("move","support","iteration","order","reduced","nominal","alpha","original","before")),"Admission identity")
        require(0<=event["before"]<=event["after"]<=event["visit_end"]<=s["nodes"],"Node accounting")
        extra=p["extra"]
        require(extra["requested"]==e["reduced"]+int(arm=="R1") and extra["returned"]==-event["recovered"]
                and extra["nodes"]==event["after"]-event["before"],"Replay call mismatch")
        require(event["pv"]==int(bool(event["completed"] and event["recovered"]>event["alpha"])),"PV routing")
    return dict(summary=s,provenance=p,event=event,best=s["best"])

def referee_index(path,rows):
    require(sha(path)==REF_SHA,"Frozen referee ZIP hash mismatch")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"Referee integrity")
        p=load(z,"protocol.json");m=load(z,"manifest.json")
        require(m["status"]=="completed" and p["source_archive_sha256"]==R1_SHA and p["network_sha256"]==NET_SHA
                and p["checkpoints"]==[26,28,30] and p["max_gap_drift_cp"]==15 and p["material_gap_cp"]==25
                and p["major_gap_cp"]==75,"Referee protocol")
        byid={r["id"]:r for r in rows}
        tasks=load(z,"blind_tasks.json")
        for t in tasks["parents"]:
            a=t["row"]; b=byid[a["id"]]
            require(all(a[k]==b[k] for k in ("id","root_fen","history","fen")),"Referee history mismatch")
        grades={}
        for g in load(z,"decision_grades.json"):
            k=(g["id"],g["baseline"],g["best"])
            value={x:g[x] for x in ("verdict","delta_cp","gaps_cp")}
            if k in grades: require(grades[k]==value,"Referee directional grade conflict")
            grades[k]=value
        # Reconstruct all comparable pairs using exact existing checkpoint reports;
        # verify the reconstruction against every frozen verdict before reuse.
        checkpoints={}
        for task in tasks["successors"]:
            a=task["row"];b=byid[a["id"]]
            require(all(a[k]==b[k] for k in ("id","root_fen","history","fen")),"Referee successor history mismatch")
            g=load(z,"grades/"+task["id"]+".json")
            require(g["history"]==b["history"]+[task["move"]] and g["root_fen"]==b["root_fen"],"Referee grade history mismatch")
            cp=[]
            for depth in (26,28,30):
                x=g["checkpoints"][str(depth)];v=x["report"]
                require(x["status"]=="cp" and v["depth"]==depth and not v["lowerbound"] and not v["upperbound"] and isinstance(v["cp"],int),"Unqualified frozen checkpoint")
                cp.append(v["cp"])
            checkpoints[a["id"],task["move"]]=cp
        derived={}
        for (pid,m1),a in checkpoints.items():
            for (qid,m2),b in checkpoints.items():
                if pid!=qid:continue
                gaps=[v-u for u,v in zip(a,b)];delta=gaps[-1]
                verdict=("unchanged" if m1==m2 else "unresolved" if max(gaps)-min(gaps)>15 else
                         "major_improvement" if delta>=75 else "improvement" if delta>=25 else
                         "major_regression" if delta<=-75 else "regression" if delta<=-25 else "no_material_difference")
                derived[pid,m1,m2]=dict(verdict=verdict,delta_cp=delta,gaps_cp=gaps)
        require(all(derived[k]==v for k,v in grades.items()),"Frozen referee verdict reconstruction mismatch")
        return derived,set(checkpoints)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("net","out","r1","observatory"): p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--referee",type=Path)
    p.add_argument("--smoke",action="store_true",help="Four prespecified integration cases")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0,"Invalid build bounds")
    os.environ.pop("LOBE_REPLAY_CASE",None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET_SHA,"Pinned NNUE SHA-256 mismatch")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    rows,cases=schedule(a.r1,a.observatory)
    if a.smoke:
        keys={("CF001",100000,"e8e2"),("CF001-d7",50000,"d4d3"),("ordinary-11",200000,"e6e5"),("ordinary-11",200000,"a8a7")}
        cases=[c for c in cases if (c["id"],c["budget"],c["event"]["move"]) in keys]
        require(len(cases)==4,"Smoke schedule mismatch")
    grades,known=referee_index(a.referee,rows) if a.referee else ({},set())
    commands={x["id"]:o.position_command(x) for x in rows}
    indices={x["id"]:i for i,x in enumerate(rows)}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_replay.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    flags={"S000":"","OFF":"","REPLAY":"-DLOBE_SCR_R1=4 -DLOBE_SCR_REPLAY"}
    meta=dict(status="started",source=head,baseline=h.PIN,network_sha256=NET_SHA,
        r1_sha256=R1_SHA,observatory_sha256=OBS_SHA,referee_sha256=REF_SHA if a.referee else None,
        smoke=a.smoke,cases=len(cases),nominal_nodes=3*sum(c["budget"] for c in cases),
        threads=1,hash_mib=32,arch=a.arch,builds={},gates={},results=[])
    (logs/"schedule.json").write_text(json.dumps(cases,indent=2),encoding="utf-8")
    (logs/"positions.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    def save(): (logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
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
            if split is None: split=moves
            else: require(split==moves,"Perft split mismatch")
        for label,args in {"D13":["32","1","13","default","depth"],"N100K":["32","1","100000","default","nodes"]}.items():
            control=None
            for name,exe in binaries.items():
                log=logs/f"{name}-{label}.log";h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None:control=result
                else:h.compare(control,result,name+" "+label)
                meta["gates"][name+"-"+label]={k:result[k] for k in ("nodes","ms","nps")};save()
        with zipfile.ZipFile(a.r1) as z:
            for c in cases:
                pid,b=c["id"],c["budget"];cmd,legal=commands[pid]
                stem=f"r{indices[pid]:02}-{b}"
                archived=lambda arm:signature(z.read(stem+"-"+arm+".uci.txt").decode("utf-8",errors="replace"))
                baseline=archived("S000"); original=None; arms={}; signatures={}
                for arm,action in ACTIONS.items():
                    tag=f"c{c['case']:03}-{arm}";env=dict(os.environ,LOBE_REPLAY_CASE=selector(c,action))
                    print(pid,b,c["event"]["move"],arm,flush=True)
                    log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
                    result=o.search(binaries["REPLAY"],cmd,b,32,log,err,a.timeout,env=env)
                    d=audit(err.read_text(errors="replace"),c,arm,result)
                    require(d["best"] in legal,"Illegal final move")
                    if arm=="P0":
                        require(result==baseline and d["summary"]["nodes"]==c["baseline_nodes"],"P0 archived parity")
                        original=d["provenance"]["original"]
                    else:
                        require(d["provenance"]["original"]==original,"Original provenance differs across arms")
                        require(r.prefix(result["infos"],c["event"]["before"])==r.prefix(baseline["infos"],c["event"]["before"]),"Pre-replay prefix mismatch")
                        if arm=="R1":
                            require(all(result==archived(policy) for policy in c["policies"])
                                    and d["summary"]["nodes"]==c["r1_nodes"]
                                    and all(d["event"][k]==c["event"][k] for k in EVENT_FIELDS),"R1 archived reproduction failure")
                    grade=grades.get((pid,c["baseline"],d["best"]))
                    d["grade"]=dict(verdict="unchanged",delta_cp=0,gaps_cp=[0,0,0]) if d["best"]==c["baseline"] else grade
                    d["new_move_grade_needed"]=bool(a.referee and (pid,d["best"]) not in known)
                    arms[arm]=d; signatures[arm]=result
                    meta["results"].append(dict(case=c["case"],id=pid,budget=b,arm=arm,baseline=c["baseline"],**d));save()
                # Trace equality is stronger than final-move equality, but not state identity.
                meta["results"][-1]["r0_r1_same_final"]=arms["R0"]["best"]==arms["R1"]["best"]
                meta["results"][-1]["r0_r1_same_trace"]=signatures["R0"]==signatures["R1"]
                save()
        meta["summary"]={}
        for arm in ACTIONS:
            data=[x for x in meta["results"] if x["arm"]==arm]
            extra=[x["provenance"]["extra"] for x in data if "extra" in x["provenance"]]
            meta["summary"][arm]=dict(cases=len(data),changed=sum(x["best"]!=x["baseline"] for x in data),
                reasons=dict(Counter(x["reason_name"] for x in extra)),zero_descendants=sum(x["nodes"]==0 for x in extra),
                history_changed=sum(x["history_changed"] for x in extra),tt_actual_changes=sum(x["changed"]+x["penalty_changed"] for x in extra),
                verdicts=dict(Counter(x["grade"]["verdict"] if x["grade"] else "ungraded" for x in data)))
        (logs/"grade_candidates.json").write_text(json.dumps({pid:sorted({x["best"] for x in meta["results"] if x["id"]==pid}) for pid in indices},indent=2),encoding="utf-8")
        meta["status"]="completed";print(json.dumps(meta["summary"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-replay-results"),"zip",logs),flush=True)
if __name__=="__main__":main()
