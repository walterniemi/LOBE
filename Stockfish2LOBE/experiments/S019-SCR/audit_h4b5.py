"""Verify frozen population, raw telemetry, selector decisions and blind task mapping."""
import json
import zipfile
from pathlib import Path
from h4b5_protocol import PROTOCOL,SELECTORS,ACTIONS,ENGINE_SOURCE,PILOT_SHA,CORPUS_SHA,canonical,sha,select,costs,eligible,require
from h4b_protocol import parse_observation,audit_action,referee_queue
from updated_oracle import one,records
from history_factorial import NET,signature
import run_h4a2 as previous

def audit(path,corpus,pilot_archive):
    from build_h4b_corpus import validate,H4A2_SHA
    from h4b5_protocol import load_population
    cm,old=validate(corpus);roots=load_population(corpus,pilot_archive,cm,old)
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"Results CRC")
        m=json.loads(z.read("manifest.json"));positions=z.read("positions.jsonl")
        require(m["schema"]=="h4b5-v1" and m["status"]=="completed" and m["actions_requested"]
                and m["engine_source"]==ENGINE_SOURCE and m["pilot_archive_sha256"]==PILOT_SHA
                and m["network_sha256"]==NET and m["corpus_manifest_sha256"]==CORPUS_SHA and m["h4a2_sha256"]==H4A2_SHA
                and m["holdout_searches"]==m["validation_searches"]==0
                and m["threads"]==1 and m["hash_mib"]==32 and m["budget"]==100000
                and m["parallel_workers"]==1 and m["protocol_sha256"]==sha(canonical(PROTOCOL))
                and z.read("protocol.json")==canonical(PROTOCOL) and sha(positions)==m["positions_sha256"]
                and positions==b"".join(canonical(x)+b"\n" for x in roots)
                and sha(z.read("corpus-manifest.json"))==CORPUS_SHA,"Frozen result identity")
        require({(x["case"],x["arm"]) for x in m["historical"]}=={(k,a) for k in (5,12,60,69,83,107) for a in ("OBS","ALL100")} and len(m["historical"])==12 and set(m["gates"])=={"perft4","D13","N100K"}
                and m["gates"]["perft4"]==197281 and m["gates"]["D13"]["nodes"]==2341739
                and m["gates"]["N100K"]["nodes"]==4902906,"Historical correctness gates")
        picks=[];trials={};baseline={};trace={};disc={x["id"]:x for x in m["discovery"]}
        require(len(disc)==len(m["discovery"])==48,"Discovery count")
        for row in roots:
            pid=row["id"];_,legal=previous.o.position_command(row)
            off=signature(z.read(pid+"-OFF.uci.txt"));obs=signature(z.read(pid+"-DISCOVERY.uci.txt"))
            best=off["bestmove"].split()[1];b=one(z.read(pid+"-OFF.stderr.txt").decode(),"LOBE_H4B_BASELINE")
            s,rr=parse_observation(z.read(pid+"-DISCOVERY.stderr.txt").decode(),100000,legal,best)
            require(best in legal and b["best"]==best and off==obs and s["nodes"]==b["nodes"]
                    and b==disc[pid]["baseline"] and s==disc[pid]["summary"]
                    and rr==json.loads(z.read(pid+"-trials.json"))
                    and disc[pid]["discovery_cost"]==costs(rr),"Discovery raw parity")
            picks.append(dict(id=pid,**select(rr,pid,100000)));trials[pid]=rr;baseline[pid]=b;trace[pid]=off
        payload=json.dumps(picks,sort_keys=True,indent=2).encode()
        require(picks==m["selection"] and payload==z.read("selection.json") and sha(payload)==m["selection_sha256"],"Selection freeze")
        acts={(x["id"],x["ordinal"],x["arm"]):x for x in m["actions"]}
        want={(p["id"],n,a) for p in picks for n in {p[s] for s in SELECTORS if p[s] is not None} for a in ACTIONS}
        require(len(acts)==len(m["actions"]) and set(acts)==want and m["searches"]==96+len(acts)<=384
                and m["nominal_nodes"]==100000*m["searches"],"Action population")
        for (pid,n,arm),x in acts.items():
            t=trials[pid][n-1];tag=f"{pid}-e{n:04}-{arm}"
            result=signature(z.read(tag+".uci.txt"));best=result["bestmove"].split()[1]
            d=audit_action(z.read(tag+".stderr.txt").decode(),t,arm,best)
            _,legal=previous.o.position_command(next(row for row in roots if row["id"]==pid))
            require(best in legal and eligible(t) and all(x[k]==v for k,v in d.items()) and x["baseline"]==baseline[pid]["best"]
                    and previous.r.r.prefix(result["infos"],t["event"]["end"])==previous.r.r.prefix(trace[pid]["infos"],t["event"]["end"]),"Action raw provenance")
            if arm=="OBS" or not d["transaction"]["changed"]:
                require(result==trace[pid] and d["summary"]["nodes"]==baseline[pid]["nodes"],"No-change parity")
            if arm=="C100":require(d["transaction"]["applied"]==d["transaction"]["changed"]==1,"C100 actionability")
        q,mapping=referee_queue(roots,m["actions"])
        require(q==json.loads(z.read("blind-referee-queue.json")) and mapping==json.loads(z.read("referee-mapping.json"))
                and len(q["tasks"])==m["referee_tasks"],"Referee queue integrity")
        return dict(manifest=m,roots=roots,trials=trials,picks=picks,baseline=baseline,actions=acts,queue=q,mapping=mapping)
