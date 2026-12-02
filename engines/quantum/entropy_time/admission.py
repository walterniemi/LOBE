"""Sequential single-CPU admission; no matches or automatic launch."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import time
import chess
import chess.engine
import build_entropy as b
from affinity_exec import pin

NAMES=("Stockfish19","ENTROPY-TIME","ENTROPY-TIME-TRACE")
FIXTURE=Path(__file__).with_name("referee_positions.json")

def corpus():
    records=b.load(FIXTURE)
    rows=[]
    for r in records:
        p=r["position"]
        board=chess.Board(p["root_fen"])
        for uci in p["history"]:
            move=board.parse_uci(uci)
            if move not in board.legal_moves:
                raise ValueError("illegal history "+p["id"])
            board.push(move)
        if board.fen()!=p["fen"] or not board.is_valid() or board.is_game_over(claim_draw=True):
            raise ValueError("position replay mismatch "+p["id"])
        for uci in r["forced_d30"]:
            if board.parse_uci(uci) not in board.legal_moves:
                raise ValueError("illegal referee candidate "+uci)
        rows.append((p["id"],board,r))
    if len(rows)!=2 or len({id for id,_,_ in rows})!=2:
        raise ValueError("expected two distinct positions")
    return rows

def archived_comparison(group,reference):
    scores=reference["forced_d30"]
    a=group["Stockfish19"]["move"]
    t=group["ENTROPY-TIME"]["move"]
    out=dict(baseline_move=a,entropy_move=t,
             baseline_grade=scores.get(a),entropy_grade=scores.get(t))
    if a==t:
        out.update(status="same_move",delta_cp=0)
    elif a not in scores or t not in scores:
        out.update(status="ungraded_candidate",delta_cp=None)
    elif scores[a]["status"]==scores[t]["status"]=="qualified":
        out.update(status="qualified_pair",delta_cp=scores[t]["cp"]-scores[a]["cp"])
    elif scores[a]["status"]==scores[t]["status"]=="precap_unbounded":
        out.update(status="provisional_node_budget_pair",delta_cp=scores[t]["cp"]-scores[a]["cp"])
    else:
        out.update(status="unconfirmed_node_cap",delta_cp=None)
    return out

def parse_trace(s):
    vals=s.split()
    if len(vals)!=13 or vals[0]!="LOBE_ENTROPY": raise ValueError("bad trace "+s)
    d,stable,n,pos,mass,squares=map(int,vals[1:7])
    scale,before,after,maximum,clock=map(float,vals[7:12])
    ns=int(vals[12])
    h=n/(n-1)*(1-squares/(mass*mass)) if n>=2 and mass>0 else 0
    expected=1 if n<3 or pos<3 or mass<1024 else 1+max(0,min(.08,.08*(h-.65)/.30))
    if not (d>=8 and stable>=3 and 0<=pos<=n and 0<=squares<=mass*mass
            and 1<=scale<=1.080001 and abs(scale-expected)<=.00001
            and math.isclose(after,before*scale,rel_tol=.00003,abs_tol=.005)
            and before>=0 and maximum>=0 and clock>0 and ns>=0):
        raise ValueError("trace violates policy: "+s)
    return dict(depth=d,stable=stable,n=n,positive=pos,mass=mass,squares=squares,
                diversity=h,scale=scale,before=before,after=after,
                effective_before=min(before,maximum),effective_after=min(after,maximum),
                maximum=maximum,clock=clock,kernel_ns=ns)

def search(exe,net,board,limit):
    with chess.engine.SimpleEngine.popen_uci(exe,cwd=str(Path(exe).parent),timeout=30) as e:
        e.configure(dict(Threads=1,Hash=32,EvalFile=net,SyzygyProbeLimit=0,UCI_LimitStrength=False))
        e.ping()
        last={}
        trace=[]
        start=time.perf_counter()
        with e.analysis(board,limit,game=object(),info=chess.engine.INFO_ALL) as stream:
            for info in stream:
                if "string" in info and info["string"].startswith("LOBE_ENTROPY "):
                    trace.append(parse_trace(info["string"]))
                if "depth" in info and "nodes" in info: last.update(info)
            move=stream.wait().move
        wall=time.perf_counter()-start
        if move not in board.legal_moves or not last.get("nodes") or not last.get("time"):
            raise RuntimeError("missing search evidence or illegal bestmove")
        return dict(move=move.uci(),nodes=last["nodes"],depth=last["depth"],engine_seconds=last["time"],
                    wall_seconds=wall,trace=trace)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--builds",type=Path,default=b.DEFAULT_BUILD)
    p.add_argument("--cpu",type=int,default=0)
    p.add_argument("--out",type=Path,default=b.ARENA/"entropy-time-two-position-admission.json")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    bp,builds=b.verify_builds(a.builds.resolve(strict=True))
    rows=corpus()
    head=b.git(b.ROOT,"rev-parse","HEAD").decode().strip()
    for v in b.CONFIG["variants"]:
        if b.patch_identity(v,head)[1]!=bp["patches"][v["id"]]:
            raise ValueError("built patch differs from current source")
    b.log(f"ADMISSION | {len(rows)} positions | 3 builds | 200k nodes and 10+0.1 / 1+0.1 clocks")
    if not a.run:
        b.log("Preview only. No engine started.")
        return
    if a.out.exists(): raise ValueError("report exists; choose new output path")
    b.outside(a.out,b.ROOT)
    b.outside(a.out,a.builds)
    pin(1<<a.cpu)
    results=[]
    report_base=dict(schema="entropy-time-two-position-v1",source_commit=head,
                     build_source_commit=bp["source_commit"],fixture_sha256=b.sha(FIXTURE),
                     binaries=builds,cpu=a.cpu,expected_searches=18)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with b.lab_lock():
        if a.out.exists(): raise ValueError("report exists")
        b.dump(a.out,dict(**report_base,status="partial",results=results))
        for j,(id,board,reference) in enumerate(rows):
            for mode in ("nodes","clock10","clock1"):
                limit=chess.engine.Limit(nodes=200000) if mode=="nodes" else chess.engine.Limit(
                    white_clock=10 if mode=="clock10" else 1,black_clock=10 if mode=="clock10" else 1,
                    white_inc=.1,black_inc=.1)
                group={}
                row=dict(id=id,mode=mode,root_fen=board.root().fen(),
                         history=[m.uci() for m in board.move_stack],fen=board.fen(),
                         archived_referee=reference,results=group)
                results.append(row)
                order=NAMES[j%3:]+NAMES[:j%3]
                for name in order:
                    x=search(builds[name]["path"],bp["net"],board,limit)
                    if x["trace"] and (mode=="nodes" or name!="ENTROPY-TIME-TRACE"):
                        raise ValueError("unexpected diagnostic events")
                    group[name]=x
                    b.dump(a.out,dict(**report_base,status="partial",results=results))
                    b.log(f"{id} {mode} {name} {x['move']} D{x['depth']} {x['nodes']:,} nodes {len(x['trace'])} events")
                row["archived_comparison"]=archived_comparison(group,reference)
                b.dump(a.out,dict(**report_base,status="partial",results=results))
        fixed=[r["results"] for r in results if r["mode"]=="nodes"]
        timed=[r["results"] for r in results if r["mode"]!="nodes"]
        same=sum(all(g[n][k]==g[NAMES[0]][k] for n in NAMES[1:] for k in ("move","nodes","depth")) for g in fixed)
        ratios=[(g[NAMES[1]]["nodes"]/g[NAMES[1]]["engine_seconds"])/
                (g[NAMES[0]]["nodes"]/g[NAMES[0]]["engine_seconds"]) for g in fixed]
        events=[t for g in timed for t in g[NAMES[2]]["trace"]]
        active=[t for t in events if t["scale"]>1]
        effective=[t for t in active if t["effective_after"]>t["effective_before"]+.00001]
        changed=sum(g[NAMES[1]]["move"]!=g[NAMES[0]]["move"] for g in timed)
        alloc=sum(g[NAMES[1]]["nodes"]!=g[NAMES[0]]["nodes"] for g in timed)
        activated=sum(any(t["scale"]>1 for t in g[NAMES[2]]["trace"]) for g in timed)
        report=dict(**report_base,status="complete",results=results,
                    summary=dict(fixed_positions=len(fixed),fixed_identical=same,
                                 fixed_node_median_nps_ratio=statistics.median(ratios),
                                 timed_searches_per_build=len(timed),trace_events=len(events),
                                 active_events=len(active),effective_budget_events=len(effective),
                                 searches_with_activation=activated,clean_move_changes=changed,
                                 clean_node_changes=alloc,
                                 diagnostic_kernel_ns_median=statistics.median([t["kernel_ns"] for t in events]) if events else None,
                                 diagnostic_kernel_ns_total=sum(t["kernel_ns"] for t in events)),
                    gates=dict(fixed_behavior=same==len(fixed),activation=bool(active),
                               selectivity_and_magnitude=bool(events),effective_budget=bool(effective),
                               fixed_node_throughput=statistics.median(ratios)>=.98,legal_moves=True),
                    note="Fixed-node NPS measures inactive-path throughput only; timed allocation differs with OS noise. Trace twin measures kernel duration, not clean-build overhead. Move changes are observational, not causal quality gains. Archived candidate scores are conditional estimates; unknown moves remain ungraded. No Elo estimate or automatic tournament admission.")
        a.out.parent.mkdir(parents=True,exist_ok=True)
        b.dump(a.out,report)
        b.log(json.dumps(report["summary"],indent=2))
        b.log(json.dumps(report["gates"],indent=2))
        b.log("REPORT "+str(a.out))
if __name__=="__main__":
    main()
