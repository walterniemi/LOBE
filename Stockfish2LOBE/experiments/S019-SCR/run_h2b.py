#!/usr/bin/env python3
"""S019-H2B complete mask factorial; optional prespecified H3 strength sweep."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from collections import Counter, defaultdict
from history_factorial import (H1_SHA, ENGINE, NET, REF_SHA, OLD, PAIRS, STRENGTHS,
    require, scale_plan, load_frozen, signature, factorial_report, grade_value, family)

spec=importlib.util.spec_from_file_location("h1",Path(__file__).with_name("run_h1.py"))
h1=importlib.util.module_from_spec(spec);spec.loader.exec_module(h1)
r=h1.r;o=h1.o;h=h1.h
FLAGS="-DLOBE_SCR_R1=4 -DLOBE_SCR_REPLAY -DLOBE_SCR_H -DLOBE_SCR_H1"
STRENGTH_MASKS=(4,6)
SMOKE={5,12,60,79}

def summary(rows, common=None):
    valid=[grade_value(x) for x in rows]
    q=[v for v in valid if v is not None]
    groups=defaultdict(list)
    for x,v in zip(rows,valid):
        if v is not None and (common is None or x["case"] in common):
            groups[family(x["id"])].append(v)
    common_values=[v for x,v in zip(rows,valid) if v is not None and (common is None or x["case"] in common)]
    return dict(cases=len(rows),changed=sum(x["best"]!=x["baseline"] for x in rows),
        verdicts=dict(Counter(x["grade"]["verdict"] if x.get("grade") else "ungraded" for x in rows)),
        qualified=len(q),qualified_mean_cp=sum(q)/len(q) if q else None,
        common_qualified=len(common_values),common_mean_cp=sum(common_values)/len(common_values) if common_values else None,
        family_equal_common_mean_cp=sum(sum(g)/len(g) for g in groups.values())/len(groups) if groups else None,
        actual_nodes=sum(x["summary"]["nodes"] for x in rows),
        new_grade_needed=sum(bool(x.get("new_move_grade_needed")) for x in rows))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("net","out","h1","referee"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--engine",type=Path,help="Reuse exact archived H1 binary (SHA checked); NNUE must already be beside it")
    p.add_argument("--smoke",action="store_true",help="Four frozen integration cases; no H3")
    p.add_argument("--h3",action="store_true",help="After H2B, test fixed C and L+C masks at five new strengths")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    require(min(a.jobs,a.timeout)>0 and not(a.smoke and a.h3),"Invalid run mode")
    for key in ("LOBE_REPLAY_CASE","LOBE_H1_PLAN"):os.environ.pop(key,None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET,"Pinned network mismatch")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    m,rows,cases,old=load_frozen(a.h1)
    require(a.arch==m["arch"],"Architecture must match frozen run")
    require(h.sha(a.referee)==REF_SHA,"Frozen referee hash mismatch")
    grades,known=r.referee_index(a.referee,rows)
    def grade(pid,base,best):
        return dict(verdict="unchanged",delta_cp=0,gaps_cp=[0,0,0]) if best==base else grades.get((pid,base,best))
    for x in old.values():
        require(x["grade"]==grade(x["id"],x["baseline"],x["best"]),"Archived grade reconstruction mismatch")
    if a.smoke:
        cases=[c for c in cases if c["case"] in SMOKE]
        require(len(cases)==4,"Smoke schedule")
    commands={x["id"]:o.position_command(x) for x in rows}
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",ENGINE+":"+h.PREFIX+"/src/lobe_history_reinforcement.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    meta=dict(status="started",runner_commit=head,engine_source=ENGINE,baseline=m["baseline"],
        network_sha256=NET,h1_sha256=H1_SHA,referee_sha256=REF_SHA,arch=a.arch,threads=1,hash_mib=32,
        smoke=a.smoke,h3_requested=a.h3,h3_started=False,cases=len(cases),results=[],gates={},controls=[],
        h2b_masks=list(PAIRS),h3_masks=list(STRENGTH_MASKS),h3_new_strengths=list(STRENGTHS))
    def save():(logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    def dump(name,value):(logs/name).write_text(json.dumps(value,indent=2),encoding="utf-8")
    dump("schedule.json",cases)
    (logs/"positions.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    save()
    try:
        old_hash=m["builds"]["H1"]["sha256"]
        if a.engine:
            exe=a.engine.resolve()
            require(exe.is_file() and h.sha(exe)==old_hash,"Provided executable is not exact archived H1 binary")
            require((exe.parent/h.NET).is_file() and h.sha(exe.parent/h.NET)==NET,"Pinned NNUE must be beside provided executable")
            meta["build"]={"reused":True,"sha256":old_hash,"revision":ENGINE}
        else:
            d=out/"H1";d.mkdir()
            h.unpack(ENGINE,d);src=d/h.PREFIX/"src";shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={FLAGS}"]
            print("Building pinned H1 engine",flush=True);h.run(cmd,src,logs/"H1-build.log",a.timeout)
            require(h.sha(src/h.NET)==NET,"Network changed")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            meta["build"]={"reused":False,"revision":ENGINE,"sha256":h.sha(exe),"command":cmd}
        same_binary=meta["build"]["sha256"]==old_hash
        meta["exact_archived_binary"]=same_binary
        # A byte-identical binary still reruns ZERO, ALL and C per case. If
        # compilation differs, reproduce every archived mask before merging.
        control_masks=(0,15,4) if same_binary else tuple(sorted(OLD))
        meta["control_masks"]=list(control_masks)
        total=sum(c["budget"] for c in cases)
        meta["nominal_nodes"]=(len(control_masks)+len(PAIRS)+(len(STRENGTH_MASKS)*len(STRENGTHS) if a.h3 else 0))*total
        save()
        with zipfile.ZipFile(a.h1) as z:
            control=logs/"archived-S000-perft.log";control.write_bytes(z.read("S000-perft.log"))
            log=logs/"H1-perft.log";h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            def split(path):
                text=path.read_text(errors="replace")
                moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",text,re.M))
                require(len(moves)==20 and sum(int(n) for _,n in moves)==197281,"Perft4")
                return moves
            require(split(log)==split(control),"Perft split mismatch")
            for label,args in {"D13":["32","1","13","default","depth"],"N100K":["32","1","100000","default","nodes"]}.items():
                control=logs/f"archived-S000-{label}.log";control.write_bytes(z.read(f"S000-{label}.log"))
                log=logs/f"H1-{label}.log";h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log);h.compare(h.signature(control),result,label)
                meta["gates"][label]={k:result[k] for k in ("nodes","ms","nps")};save()
            data={}
            dose={}
            def archived(c,arm):
                return signature(z.read(f"c{c['case']:03}-{arm}.uci.txt"))
            def execute(c,mask,percent,stage):
                k=c["case"];pid=c["id"];budget=c["budget"];cmd,legal=commands[pid]
                plan=scale_plan(c,percent)
                env=dict(os.environ,LOBE_REPLAY_CASE=h1.selector(c,6),LOBE_H1_PLAN=h1.encode(plan,mask))
                tag=f"c{k:03}-{stage}-m{mask:02}-s{percent:03}"
                log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
                print(pid,budget,stage,mask,percent,flush=True)
                result=o.search(exe,cmd,budget,32,log,err,a.timeout,env=env)
                d=h1.direct_audit(err.read_text(errors="replace"),plan,mask,result,old[k,"P0"])
                require(d["best"] in legal,"Illegal final move")
                baseline=archived(c,"P0")
                require(r.r.prefix(result["infos"],c["event"]["before"])==r.r.prefix(baseline["infos"],c["event"]["before"]),"Pre-action UCI prefix")
                # A genuinely zero-change action must reproduce P0, including
                # the saturated-entry cases which still invoke operator<<.
                if d["transaction"]["changed"]==0:
                    require(result==baseline and d["summary"]["nodes"]==old[k,"P0"]["summary"]["nodes"],"Zero-change parity")
                d.update(case=k,id=pid,budget=budget,mask=mask,strength=percent,stage=stage,
                         baseline=c["baseline"],grade=grade(pid,c["baseline"],d["best"]),
                         new_move_grade_needed=(pid,d["best"]) not in known,log=tag)
                meta["results"].append(d);save()
                return result,d
            # All anchor gates pass before running any new factorial case.
            for c in cases:
                k=c["case"]
                for mask,arm in OLD.items():
                    data[k,mask]=dict(old[k,arm],strength=100,stage="archived",log=f"c{k:03}-{arm}")
                for mask in control_masks:
                    arm=OLD[mask];sig,d=execute(c,mask,100,"control");prior=old[k,arm]
                    require(sig==archived(c,arm) and d["summary"]==prior["summary"]
                            and d["transaction"]==prior["transaction"] and d["mutations"]==prior["mutations"]
                            and d["grade"]==prior["grade"],"Archived mask reproduction")
                    data[k,mask]=d
                    meta["controls"].append(dict(case=k,mask=mask,passed=True));save()
            meta["controls_passed"]=True;save()
            for c in cases:
                for mask in PAIRS:
                    _,d=execute(c,mask,100,"pair")
                    data[c["case"],mask]=d
            meta["h2b_complete"]=True
            dump("factorial_cases.json",[data[c["case"],mask] for c in cases for mask in range(16)])
            report=factorial_report(cases,data);dump("factorial_attribution.json",report)
            common={c["case"] for c in cases if all(grade_value(data[c["case"],mask]) is not None for mask in range(16))}
            meta["factorial_common_qualified_cases"]=len(common)
            meta["factorial_summary"]={str(mask):summary([data[c["case"],mask] for c in cases],common) for mask in range(16)}
            save()
            if a.h3:
                meta["h3_started"]=True;save()
                # Both masks and doses are frozen before H2B results. Never pick
                # the best retrospective mask and call its dose sweep a holdout.
                for c in cases:
                    k=c["case"]
                    for mask in STRENGTH_MASKS:
                        dose[k,mask,0]=dict(data[k,0],mask=mask,strength=0,stage="zero-anchor")
                        dose[k,mask,100]=dict(data[k,mask],strength=100,stage="hundred-anchor")
                        for percent in STRENGTHS:
                            _,d=execute(c,mask,percent,"strength");dose[k,mask,percent]=d
                strengths=(0,25,50,75,100,150,200)
                dump("strength_cases.json",[dose[c["case"],mask,pct] for c in cases for mask in STRENGTH_MASKS for pct in strengths])
                # Common qualification across both masks and every dose.
                common={c["case"] for c in cases if all(grade_value(dose[c["case"],mask,pct]) is not None
                    for mask in STRENGTH_MASKS for pct in strengths)}
                meta["strength_common_qualified_cases"]=len(common)
                meta["strength_summary"]={str(mask):{str(pct):summary([dose[c["case"],mask,pct] for c in cases],common)
                    for pct in strengths} for mask in STRENGTH_MASKS}
                meta["h3_complete"]=True
            all_data=list(data.values())+list(dose.values())
            dump("grade_candidates.json",{pid:sorted({x["best"] for x in all_data if x["id"]==pid}) for pid in commands})
            dump("new_grade_candidates.json",{pid:sorted({x["best"] for x in all_data if x["id"]==pid and (pid,x["best"]) not in known}) for pid in commands})
        require(h.sha(exe)==meta["build"]["sha256"] and h.sha(exe.parent/h.NET)==NET,"Executable or network changed")
        meta["status"]="completed"
        print(json.dumps({"factorial":meta["factorial_summary"],"strength":meta.get("strength_summary")},indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-h2b-results"),"zip",logs),flush=True)

if __name__=="__main__":main()
