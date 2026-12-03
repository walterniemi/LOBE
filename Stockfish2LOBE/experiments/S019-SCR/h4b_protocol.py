"""Pure H4-B observation parsing, deterministic opportunity selection and action audit."""
from collections import defaultdict
import hashlib
import json
from updated_oracle import records,one,require,expected

ACTIONS={"OBS":(0,100),"C25":(4,25),"C50":(4,50),"C100":(4,100),"LC50":(6,50)}
SEED=19082

def plan_scaled(plan,pct):return expected({"mutations":plan},pct)

def reserve(budget,n):return budget>=50000 and 0<=n<budget and budget-n>=max(5000,budget//10)

def parse_observation(raw,budget,legal,best):
    groups=[];current=None
    for line in raw.splitlines():
        if line.startswith("LOBE_H4B_TRIAL "):
            current=[line];groups.append(current)
        elif line.startswith(("LOBE_REPLAY_PROV ","LOBE_H4A2 ","LOBE_H4A ","LOBE_H4A_PLAN ","LOBE_H1 ","LOBE_H1_MUT ")):
            require(current is not None,"Orphan trial telemetry");current.append(line)
    summary=one(raw,"LOBE_H4B_SUMMARY")
    require(summary["best"]==best and summary["overflow"]==0 and summary["trials"]==len(groups)<=8192,"Observer summary")
    require(not records(raw,"LOBE_REPLAY") and not records(raw,"LOBE_SCR_R1_EVENT"),"Discovery used replay")
    rows=[];prior=defaultdict(lambda:[0,0,0]);last=0
    for i,group in enumerate(groups,1):
        t="\n".join(group);e=one(t,"LOBE_H4B_TRIAL");p=one(t,"LOBE_REPLAY_PROV")
        require(e["ordinal"]==i and e["move"] in legal and e["iteration"]>=6 and e["order"]>=2
                and 1<=e["reduced"]<e["nominal"] and last<=e["start"]<=e["end"]<=summary["nodes"]
                and reserve(budget,e["start"]) and e["admitted"] in (0,1) and e["complete"] in (0,1)
                and p["phase"]=="original" and p["calls"]>=1 and p["requested"]==e["reduced"]
                and p["returned"]==-e["original"] and p["nodes"]==e["end"]-e["start"],"Trial identity")
        stats=prior[e["move"]]
        require(stats==[e["prior_visits"],e["prior_rejections"],e["prior_effort"]],"Prior features")
        if e["complete"]:
            stats[0]+=1;stats[1]+=int(e["original"]<=e["alpha"]);stats[2]+=p["nodes"]
        last=e["end"]
        row=dict(event=e,original=p,certificate=None,updated=None,transaction=None,plan=[],actionable=False)
        if e["admitted"]:
            require(e["complete"] and e["original"]<=e["alpha"] and reserve(budget,e["end"]),"Admission")
            v=one(t,"LOBE_H4A");u=one(t,"LOBE_H4A2");tx=one(t,"LOBE_H1");plan=records(t,"LOBE_H4A_PLAN")
            require(v["mask"]==tx["mask"]==0 and v["strength"]==100 and v["source"]==p["reason"]
                    and v["status"] in range(1,8) and tx["applied"]==tx["changed"]==0 and not records(t,"LOBE_H1_MUT")
                    and tx["nodes_before"]==tx["nodes_after"]==e["end"] and tx["score"]==e["original"]
                    and tx["stop_before"]==tx["stop_after"]==p["stop_after"]
                    and 0<=u["probes"]<=2 and 0<=u["moves"]<=1 and (not u["moves"] or u["restored"]==1),"Observation invariants")
            if p["reason"]==5:require(u["path"]==1 and u["probes"]==u["moves"]==0,"Cached evidence work")
            elif p["reason"]==13:require(u["path"]==2,"Fresh evidence path")
            else:require(u["path"]==0 and u["probes"]==u["moves"]==0,"Unsupported source")
            if v["status"]==1:
                require(v["count"]==tx["count"]==len(plan) and tx["parsed"]==tx["attempted"]==tx["validated"]==1
                        and len(plan) in (0,4) and plan_scaled(plan,100)==plan,"Reconstructed plan")
                if plan:
                    require([x["table"] for x in plan]==[1,2,3,4] and [x["seq"] for x in plan]==list(range(4)),"Native coordinates")
                    b=min(112*v["depth"],695);c=plan[2]
                    require([x["bonus"] for x in plan]==[b,b*712//1024,(b*750//1024)*520*(103 if c["before"]>0 else 94)//65536+73,b*1104//1024],"Native bonus")
                if u["path"]==2:
                    require(u["stage"]==3 and u["reject"]==0 and u["probes"]==2 and u["moves"]==u["restored"]==1
                            and u["tt_value"]==u["returned"]==p["returned"] and u["tt_value"]>=u["beta"]
                            and (not u["successor_valid"] or -u["successor_value"]>=u["beta"]),"Fresh consistency")
            else:require(not plan and not tx["validated"],"Abstention")
            actionable=v["status"]==1 and any(o["table"] in (2,3) and o["before"]!=o["after"] for o in plan_scaled(plan,50))
            row.update(certificate=v,updated=u,transaction=tx,plan=plan,actionable=actionable)
        else:
            require(not any(records(t,tag) for tag in ("LOBE_H4A","LOBE_H4A2","LOBE_H1","LOBE_H4A_PLAN","LOBE_H1_MUT")),"Unadmitted direct action")
        rows.append(row)
    require(summary["admitted"]==sum(r["event"]["admitted"] for r in rows)
            and summary["ready"]==sum(bool(r["certificate"] and r["certificate"]["status"]==1) for r in rows)
            and summary["empty"]==sum(bool(r["certificate"] and r["certificate"]["status"]==1 and not r["plan"]) for r in rows),"Coverage counters")
    return summary,rows

def select(rows,pid,budget):
    eligible=[r for r in rows if r["actionable"]]
    if not eligible:return {"signal":None,"random":None,"match":"none"}
    signal=next((r for r in eligible if r["event"]["support"]>0 and 0<=r["event"]["alpha"]-r["event"]["original"]<=32),None)
    def rank(r):
        return hashlib.sha256(f'{SEED}:{pid}:{budget}:{r["event"]["ordinal"]}'.encode()).hexdigest()
    def band(r):return 5*r["event"]["end"]//budget
    if signal:
        pool=[r for r in eligible if r is not signal and r["updated"]["path"]==signal["updated"]["path"] and band(r)==band(signal)]
        match="source_band" if pool else "unmatched"
        if not pool:pool=[r for r in eligible if r is not signal]
        if not pool:pool=[signal];match="same_only"
    else:pool=eligible;match="random_only"
    control=min(pool,key=rank)
    return dict(signal=signal["event"]["ordinal"] if signal else None,random=control["event"]["ordinal"],match=match)

def selector(row):
    e=row["event"]
    return " ".join(map(str,(8,e["move"],e["attempt"],e["iteration"],e["order"],e["reduced"],e["nominal"],e["alpha"],e["original"],e["support"],e["start"],e["end"])))

def audit_action(raw,row,arm,best):
    mask,pct=ACTIONS[arm];s=one(raw,"LOBE_REPLAY");p=one(raw,"LOBE_REPLAY_PROV")
    v=one(raw,"LOBE_H4A");u=one(raw,"LOBE_H4A2");tx=one(raw,"LOBE_H1")
    ops=records(raw,"LOBE_H4A_PLAN");ms=records(raw,"LOBE_H1_MUT")
    require(s["action"]==8 and s["reached"]==s["matched"]==1 and s["fired"]==0 and s["best"]==best
            and p==row["original"] and u==row["updated"],"Scheduled original/evidence mismatch")
    require(not records(raw,"LOBE_H4B_TRIAL") and not records(raw,"LOBE_SCR_R1_EVENT"),"Unexpected discovery or replay")
    ref=dict(row["certificate"],mask=mask,strength=pct)
    require(v==ref and v["status"]==1,"Certificate mismatch")
    exp=plan_scaled(row["plan"],pct);selected=[x for x in exp if mask&(1<<(x["table"]-1))]
    require(ops==exp and ms==selected and tx["mask"]==mask and tx["count"]==len(exp)
            and tx["parsed"]==tx["attempted"]==tx["validated"]==1 and tx["applied"]==len(ms)
            and tx["changed"]==sum(x["before"]!=x["after"] for x in ms),"Action arithmetic")
    require(tx["nodes_before"]==tx["nodes_after"]==row["event"]["end"] and tx["score"]==row["event"]["original"]
            and tx["stop_before"]==tx["stop_after"]==p["stop_after"],"Action invariants")
    return dict(summary=s,certificate=v,updated=u,transaction=tx,plan=ops,mutations=ms,best=best)

def referee_queue(rows,results):
    """Deduplicate changed successor pairs, no expensive execution."""
    by_id={r["id"]:r for r in rows};tasks={};mapping=[]
    for r in results:
        if r["best"]==r["baseline"]:continue
        row={k:by_id[r["id"]][k] for k in ("root_fen","history","fen")}
        ids=[]
        for move in (r["baseline"],r["best"]):
            payload=dict(row=row,move=move)
            tid=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            tasks[tid]=dict(id=tid,**payload);ids.append(tid)
        mapping.append(dict(id=r["id"],ordinal=r["ordinal"],arm=r["arm"],baseline_task=ids[0],action_task=ids[1]))
    return {"schema":"h4b-blind-successor-queue-v1","checkpoints":[26,28,30],"threads":1,"hash_mib":512,
            "multipv":1,"tablebase_probe_limit":0,"node_limit":None,"time_limit":None,
            "tasks":[tasks[k] for k in sorted(tasks)]},mapping
