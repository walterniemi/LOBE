#!/usr/bin/env python3
"""H4B5: frozen 48-family development experiment; no holdout or automatic referee."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
import time
from collections import Counter

from build_h4b_corpus import validate,H4A2_SHA,file_sha,archive_rows
from h4b_protocol import parse_observation,selector,audit_action,referee_queue
from h4b5_protocol import ACTIONS,SELECTORS,PROTOCOL,PILOT_SHA,CORPUS_SHA,ENGINE_SOURCE,select,costs,eligible,load_population,canonical
from updated_oracle import records,one,require
from history_factorial import NET,signature
import run_h4a2 as previous

h=previous.h;o=previous.o;r=previous.r
FLAGS=previous.FLAGS+" -DLOBE_SCR_H4B"
BUDGET=100000
REGRESSION={5,12,60,69,83,107}
TAGS=("LOBE_REPLAY","LOBE_REPLAY_PROV","LOBE_H4A2","LOBE_H4A","LOBE_H4A_PLAN","LOBE_H1","LOBE_H1_MUT")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("net","h4a2","corpus","out","pilot"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--actions",action="store_true",help="Execute frozen OBS/C100 arms after all discovery gates; otherwise observation only")
    p.add_argument("--make",default="make");p.add_argument("--arch",default="native")
    p.add_argument("--jobs",type=int,default=2);p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args();require(min(a.jobs,a.timeout)>0,"Invalid build parameters")
    for key in ("LOBE_REPLAY_CASE","LOBE_H1_PLAN","LOBE_H4A_CONFIG","LOBE_H4B_OBSERVE","LOBE_H4B_BASELINE"):os.environ.pop(key,None)
    net,out=a.net.resolve(),a.out.resolve()
    require(net.is_file() and h.sha(net)==NET,"Pinned network")
    require(not out.exists() and out!=h.ROOT and h.ROOT not in out.parents,"New output outside repository required")
    cm,old_pilot=validate(a.corpus)
    pilot=load_population(a.corpus,a.pilot,cm,old_pilot)
    historical=archive_rows(a.h4a2)
    head=h.git("rev-parse","HEAD").decode().strip()
    # Refuse modified experimental scripts rather than silently change the preregistration.
    for name in ("run_h4b5.py","h4b5_protocol.py","h4b_protocol.py","build_h4b_corpus.py","run_h4a2.py"):
        local=Path(__file__).with_name(name).read_text(encoding="utf8").replace("\r\n","\n")
        archived=h.git("show",head+":Stockfish2LOBE/experiments/S019-SCR/"+name).decode().replace("\r\n","\n")
        require(local==archived,"Uncommitted experiment script: "+name)
    h.git("cat-file","-e",ENGINE_SOURCE+":"+h.PREFIX+"/src/lobe_h4_observatory.h")
    out.mkdir(parents=True);logs=out/"logs";logs.mkdir()
    meta=dict(schema="h4b5-v1",status="started",source=head,engine_source=ENGINE_SOURCE,network_sha256=NET,h4a2_sha256=H4A2_SHA,pilot_archive_sha256=PILOT_SHA,protocol_sha256=hashlib.sha256(canonical(PROTOCOL)).hexdigest(),
        corpus_manifest_sha256=file_sha(a.corpus/"manifest.json"),pilot_sha256=cm["partitions"]["pilot"]["sha256"],
        flags=FLAGS,arch=a.arch,threads=1,hash_mib=32,budget=BUDGET,actions_requested=a.actions,
        max_pilot_searches=384 if a.actions else 96,max_pilot_nominal_nodes=38400000 if a.actions else 9600000,parallel_workers=1,
        gates={},historical=[],discovery=[],selection=[],actions=[],searches=0,nominal_nodes=0)
    def save():(logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf8")
    (logs/"positions.jsonl").write_bytes(b"".join(canonical(x)+b"\n" for x in pilot));shutil.copy2(a.corpus/"manifest.json",logs/"corpus-manifest.json")
    (logs/"protocol.json").write_bytes(canonical(PROTOCOL));meta["positions_sha256"]=file_sha(logs/"positions.jsonl")
    save()
    try:
        with zipfile.ZipFile(a.h4a2) as z:
            ref=json.loads(z.read("manifest.json"));require(a.arch==ref["arch"],"Architecture mismatch")
            schedule=json.loads(z.read("schedule.json"))
            old={(x["case"],x["arm"]):x for x in ref["results"]}
            commands={x["id"]:o.position_command(x) for x in historical+pilot}
            require(len(commands)==len(historical)+len(pilot),"Duplicate root id")
            d=out/"H4B5";d.mkdir();h.unpack(ENGINE_SOURCE,d);src=d/h.PREFIX/"src";shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={FLAGS}"]
            h.run(cmd,src,logs/"H4B-build.log",a.timeout);exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            meta["build"]=dict(sha256=h.sha(exe),command=cmd);save()
            control=logs/"archived-S000-perft.log";control.write_bytes(z.read("archived-S000-perft.log"))
            log=logs/"H4B-perft.log";h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            def split(path):
                moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",path.read_text(errors="replace"),re.M))
                require(len(moves)==20 and sum(int(n) for _,n in moves)==197281,"Perft4")
                return moves
            require(split(log)==split(control),"Perft split");meta["gates"]["perft4"]=197281
            for label,args in {"D13":["32","1","13","default","depth"],"N100K":["32","1","100000","default","nodes"]}.items():
                control=logs/f"archived-S000-{label}.log";control.write_bytes(z.read(f"archived-S000-{label}.log"))
                log=logs/f"H4B-{label}.log";h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log);h.compare(h.signature(control),result,label)
                meta["gates"][label]={k:result[k] for k in ("nodes","ms","nps")};save()
            def execute(pid,budget,tag,extra,pilot_run):
                command,legal=commands[pid];log=logs/(tag+".uci.txt");err=logs/(tag+".stderr.txt")
                print(pid,tag,budget,flush=True)
                start=time.perf_counter()
                result=o.search(exe,command,budget,32,log,err,a.timeout,env=dict(os.environ,**extra))
                elapsed=time.perf_counter()-start
                require(result==signature(log.read_bytes()),"Raw UCI signature")
                best=result["bestmove"].split()[1];require(best in legal,"Illegal final move")
                if pilot_run:
                    meta["searches"]+=1;meta["nominal_nodes"]+=budget
                    require(meta["searches"]<=meta["max_pilot_searches"],"Pilot search cap")
                return result,best,err.read_text(errors="replace"),elapsed
            for c in schedule:
                k=c["case"]
                if k not in REGRESSION:continue
                for arm,mask in (("OBS",0),("ALL100",15)):
                    tag=f"historical-c{k:03}-{arm}"
                    result,best,raw,elapsed=execute(c["id"],c["budget"],tag,
                        dict(LOBE_REPLAY_CASE=previous.h1.selector(c,8),LOBE_H4A_CONFIG=f"{mask} 100"),False)
                    prior=z.read(f"c{k:03}-{arm}.stderr.txt").decode()
                    require(result==signature(z.read(f"c{k:03}-{arm}.uci.txt"))
                        and all(records(raw,t)==records(prior,t) for t in TAGS)
                        and not records(raw,"LOBE_H4B_TRIAL"),"Historical H4-A regression")
                    meta["historical"].append(dict(case=k,arm=arm,nodes=one(raw,"LOBE_REPLAY")["nodes"],budget=c["budget"]));save()
            require(len(meta["historical"])==12,"Historical regression count")
            traces={};baselines={};all_trials={}
            for row in pilot:
                pid=row["id"]
                off,best,raw,off_elapsed=execute(pid,BUDGET,pid+"-OFF",{"LOBE_H4B_BASELINE":"1"},True)
                base=one(raw,"LOBE_H4B_BASELINE");require(base["best"]==best and not records(raw,"LOBE_H4B_TRIAL"),"Baseline telemetry")
                obs,obsbest,raw,obs_elapsed=execute(pid,BUDGET,pid+"-DISCOVERY",{"LOBE_H4B_OBSERVE":"1"},True)
                summary,trials=parse_observation(raw,BUDGET,commands[pid][1],obsbest)
                require(obs==off and summary["nodes"]==base["nodes"],"Discovery parity")
                traces[pid]=off;baselines[pid]=base;all_trials[pid]=trials
                meta["discovery"].append(dict(id=pid,baseline=base,summary=summary,actionable=sum(eligible(t) for t in trials),baseline_elapsed_s=off_elapsed,discovery_elapsed_s=obs_elapsed,discovery_cost=costs(trials),
                    status_counts=dict(Counter(str(t["certificate"]["status"]) for t in trials if t["certificate"]))))
                (logs/(pid+"-trials.json")).write_text(json.dumps(trials,indent=2),encoding="utf8");save()
            require(len(meta["discovery"])==48,"Complete development discovery")
            # Freeze every selection before any active arm is executed.
            for row in pilot:
                pid=row["id"];meta["selection"].append(dict(id=pid,**select(all_trials[pid],pid,BUDGET)))
            payload=json.dumps(meta["selection"],sort_keys=True,indent=2).encode()
            (logs/"selection.json").write_bytes(payload);meta["selection_sha256"]=hashlib.sha256(payload).hexdigest();save()
            if a.actions:
                for pick in meta["selection"]:
                    pid=pick["id"];ordinals=sorted({pick[x] for x in SELECTORS if pick[x] is not None})
                    for ordinal in ordinals:
                        trial=all_trials[pid][ordinal-1];require(eligible(trial),"Ineligible scheduled action")
                        for arm,(mask,pct) in ACTIONS.items():
                            tag=f"{pid}-e{ordinal:04}-{arm}"
                            result,best,raw,elapsed=execute(pid,BUDGET,tag,dict(LOBE_REPLAY_CASE=selector(trial),LOBE_H4A_CONFIG=f"{mask} {pct}"),True)
                            x=audit_action(raw,trial,arm,best);base=baselines[pid];off=traces[pid]
                            require(r.r.prefix(result["infos"],trial["event"]["end"])==r.r.prefix(off["infos"],trial["event"]["end"]),"Pre-action UCI prefix")
                            if arm=="OBS" or not x["transaction"]["changed"]:
                                require(result==off and x["summary"]["nodes"]==base["nodes"],"Observation/no-change parity")
                            meta["actions"].append(dict(x,id=pid,ordinal=ordinal,arm=arm,baseline=base["best"],budget=BUDGET,elapsed_s=elapsed));save()
                q,mapping=referee_queue(pilot,meta["actions"])
                (logs/"blind-referee-queue.json").write_text(json.dumps(q,indent=2),encoding="utf8")
                (logs/"referee-mapping.json").write_text(json.dumps(mapping,indent=2),encoding="utf8")
                meta["referee_tasks"]=len(q["tasks"]);meta["referee_review_required"]=len(q["tasks"])>24
            require(h.sha(exe)==meta["build"]["sha256"] and h.sha(src/h.NET)==NET,"Binary/network changed")
            meta["status"]="completed";meta["holdout_searches"]=0;meta["validation_searches"]=0
            meta["coverage"]=dict(roots=48,actionable_roots=sum(x["actionable"]>0 for x in meta["discovery"]),
                selector_roots={s:sum(x[s] is not None for x in meta["selection"]) for s in SELECTORS},
                memorygap_abstains_when_gap=sum(x["GAP"] is not None and x["MemoryGap"] is None for x in meta["selection"]),
                matches=dict(Counter(x["match"] for x in meta["selection"])))
            print(json.dumps(meta["coverage"],indent=2))
    except BaseException as e:
        meta["status"]="failed";meta["error"]=str(e);raise
    finally:
        save();print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-h4b5-results"),"zip",logs),flush=True)

if __name__=="__main__":main()
