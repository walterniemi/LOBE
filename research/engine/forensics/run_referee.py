"""E025 full-coverage parallel reference and forced-move grading, resumable."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import csv
import statistics
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

from analyze_warm_memory import compare, score_at

R = Path(__file__).resolve().parents[1]
RESULTS = R / "results"
MODES = ("cold", "warm", "adaptive")
PAIRS = (("cold", "warm"), ("cold", "adaptive"), ("warm", "adaptive"))
BUDGETS = (50, 100, 200)
MAX_NEW = 4
CAP = 50_000_000
EXPECTED_PLANS = {"50ms": (50, 60, 4, 1), "100ms": (100, 110, 4, 1),
                  "tight206": (200, 206, 2, 0)}
SIGNATURE = re.compile(r"^info depth (\d+) seldepth (\d+).*? score (cp|mate) (-?\d+)( lowerbound| upperbound)?.*? nodes (\d+).*? pv (.+)$")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def rows(raw):
    return [json.loads(line) for line in raw.splitlines() if line.strip()]

def signature(result):
    if result.get("status") != "ok":
        raise ValueError("Gate search did not succeed")
    lines = [m.groups() for x in result["info"] if (m := SIGNATURE.match(x["line"]))]
    if not lines or not any(int(l[5]) >= 100000 for l in lines):
        raise ValueError("Missing gate node evidence")
    return result["move"], lines

def load_auto(raw, corpus_raw):
    corpus_rows = rows(corpus_raw)
    positions = {p["id"]: p for p in corpus_rows}
    if len(corpus_rows) != 60 or len(positions) != 60:
        raise ValueError("Expected exactly 60 unique referee positions")
    records = rows(raw)
    if not records or records[0].get("schema") != "e025-auto-v1":
        raise ValueError("Expected E025 automatic archive")
    if records[-1].get("type") != "automation_summary" or records[-1].get("status") != "complete":
        raise ValueError("Incomplete automatic archive")
    if any(r["type"] in ("automation_error", "page_error") for r in records):
        raise ValueError("Automation error present")
    if (records[-1]["pilots"], records[-1]["gate_searches"], records[-1]["timed_searches"]) != (3,60,540):
        raise ValueError("Wrong automation workload")
    inputs = [r for r in records if r["type"] == "inputs"]
    tests = [r for r in records if r["type"] == "tests"]
    if len(inputs)!=1 or inputs[0]["corpus_sha256"] != sha(corpus_raw) or len(tests)!=1 or tests[0]["status"]!=0:
        raise ValueError("Corpus hash or test status mismatch")
    grid = {}
    for pilot, settings in EXPECTED_PLANS.items():
        budget, deadline, margin, offset = settings
        rr = [r["record"] for r in records if r["type"]=="pilot_record" and r["pilot"]==pilot]
        if len(rr)!=192 or rr[0]["type"]!="manifest" or rr[-1]["type"]!="summary":
            raise ValueError("Incomplete pilot: "+pilot)
        m = rr[0]
        if (m["fixed_movetime_ms"],m["adaptive_deadline_ms"],m["margin_ms"],m["order_offset"])!=settings or (
                m["corpus_sha256"]!=sha(corpus_raw) or m["threads"]!=1 or m["hash_mib"]!=32 or
                tuple(m["conditions"])!=MODES or not m["cross_origin_isolated"]):
            raise ValueError("Pilot settings mismatch")
        gates, replies = rr[1:11], rr[11:-1]
        expected = {p["id"] for p in corpus_rows if p["reply"]==1}
        observed = set()
        for gate in gates:
            p = gate["position"]; pid=p["id"]
            if (gate["type"]!="gate" or not gate["passed"] or p!=positions.get(pid) or pid in observed
                    or signature(gate["results"]["cold"])!=signature(gate["results"]["warm"])):
                raise ValueError("Invalid fixed-node gate")
            observed.add(pid)
        if observed!=expected:
            raise ValueError("Wrong gate grid")
        for reply in replies:
            p=reply["position"]; pid=p["id"]; mode=reply["condition"]; r=reply["result"]
            k=(budget,pid,mode)
            if reply["type"]!="reply" or p!=positions.get(pid) or mode not in MODES or k in grid:
                raise ValueError("Invalid timed grid")
            if r["status"] not in ("ok","insufficient_budget") or (r["status"]=="ok" and not r.get("move")):
                raise ValueError("Invalid search status")
            grid[k]=r["move"] if r["status"]=="ok" else None
        if len(replies)!=180 or rr[-1] != dict(type="summary",gate_searches=20,timed_searches=180):
            raise ValueError("Wrong pilot summary")
    if len(grid)!=540:
        raise ValueError("Incomplete matched grid")
    return positions, grid

def plan(grid, grades, cap=MAX_NEW):
    wanted=defaultdict(set); priority=defaultdict(list)
    for budget in BUDGETS:
        for pid in sorted({k[1] for k in grid}):
            moves={grid[budget,pid,mode] for mode in MODES} - {None}
            if len(moves)>1:
                wanted[pid].update(moves);priority[pid].append(budget)
    pending={pid: sorted(m for m in ms if (pid,m) not in grades) for pid,ms in wanted.items()}
    order=sorted(wanted,key=lambda pid:(min(priority[pid]),-len(priority[pid]),pid))
    selected=[]
    # Complete a position's selected candidates together whenever possible.
    for pid in order:
        if pending[pid] and len(selected)+len(pending[pid])<=cap:
            selected.extend((pid,m) for m in pending[pid])
    # Fill any spare slot, without exceeding cap; resume remaining moves next run.
    for pid in order:
        for move in pending[pid]:
            if len(selected)<cap and (pid,move) not in selected:
                selected.append((pid,move))
    return wanted,selected

def report_grid(grid, grades, budgets=BUDGETS, pairs=PAIRS, unit="ms"):
    result=[];counts=defaultdict(Counter)
    for budget in budgets:
        for pid in sorted({k[1] for k in grid}):
            for first,second in pairs:
                a,b=grid[budget,pid,first],grid[budget,pid,second]
                row=(dict(verdict="missing_search",delta_cp=None,gaps_cp=[None]*3,direction=None)
                     if a is None or b is None else compare(pid,a,b,grades))
                tag=f"{budget}{unit}:{second} vs {first}"
                counts[tag][row["verdict"]]+=1
                result.append(dict(budget=budget,position_id=pid,pair=tag,first=a,second=b,**row))
    return dict(counts={k:dict(v) for k,v in counts.items()},comparisons=result)

def latest_complete(directory):
    for path in sorted(directory.glob("e025-auto-*.jsonl"),reverse=True):
        rr=rows(path.read_bytes())
        if rr and rr[-1].get("type")=="automation_summary" and rr[-1].get("status")=="complete":
            return path
    raise ValueError("No completed E025 automation archive; run E025 first")

def config_for(d):
    from referee_convergence import checkpoint_depths, MAX_DRIFT_CP, MEANINGFUL_CP, MAJOR_CP
    return dict(source_pin=d.PIN,referee_sha256=d.WINDOWS_BASELINE_SHA,nnue_sha256=d.NET_SHA,
                threads=1,hash_mib=512,requested_depth=30,max_nodes=CAP,multipv=1,
                ponder=False,syzygy_probe_limit=0,checkpoint_depths=checkpoint_depths(30),
                max_drift_cp=MAX_DRIFT_CP,meaningful_cp=MEANINGFUL_CP,major_cp=MAJOR_CP)

def validate_grade(result, move, board, d):
    from referee_convergence import checkpoints
    if ((move is not None and result["move"]!=move) or board.parse_uci(result["move"]) not in board.legal_moves
            or not isinstance(result.get("nodes"),int) or result["nodes"]<=0
            or not result["uci_lines"] or any(not l["pv"] or (move is not None and l["pv"][0]!=move) for l in result["uci_lines"])):
        raise ValueError("Invalid forced search")
    computed=checkpoints(result,30,CAP)
    if any(result.get(k)!=v for k,v in computed.items()):
        raise ValueError("Referee checkpoint mismatch")

def atomic_json(path,obj):
    tmp=path.with_suffix(".tmp")
    with tmp.open("w",encoding="utf8") as f:
        json.dump(obj,f,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def all_played(grid):
    wanted=defaultdict(set)
    for (_,pid,_),move in grid.items():
        if move is not None:
            wanted[pid].add(move)
    return wanted

def stable(value):
    return (value["move"],value["nodes"],[(l["depth"],l["seldepth"],l["nodes"],l["cp"],l["mate"],
            l["lowerbound"],l["upperbound"],l["pv"]) for l in value["uci_lines"]])

def forced_targets(wanted, references):
    return {(pid,m) for pid,moves in wanted.items() for m in moves} | {
        (pid,references[pid,None]["move"]) for pid in wanted if (pid,None) in references}

def move_report(grid, grades, unit="ms"):
    output=[];groups=defaultdict(list)
    for (budget,pid,mode),move in sorted(grid.items()):
        ref=grades.get((pid,None))
        preferred=ref["move"] if ref else None
        chosen=grades.get((pid,move)) if move is not None else None
        forced=grades.get((pid,preferred)) if preferred else None
        gaps=[]
        for depth in (26,28,30):
            a,b=score_at(forced,depth),score_at(chosen,depth)
            # An identical move has zero relative regret when reference selection is known.
            gaps.append(0 if preferred and move==preferred else a-b if a is not None and b is not None else None)
        # Node-capped or bounded unrestricted selection is provisional, not qualified.
        ref_status=ref["target_status"] if ref else "pending"
        qualified=ref_status in ("cp","mate")
        if not qualified:gaps=[None,None,None]
        if move is None:status="missing_search"
        elif not ref or not chosen or not forced:status="pending"
        elif not qualified:status="reference_unqualified"
        elif preferred==move:status="same_as_reference"
        elif None in gaps:status="unresolved"
        elif all(g>=25 for g in gaps):status="consistently_worse"
        elif all(g<=-25 for g in gaps):status="consistently_better"
        elif all(abs(g)<25 for g in gaps):status="small_difference"
        else:status="unresolved"
        # Preserve mate and bound status separately rather than converting to arbitrary cp.
        def target(v):
            if not v:return None
            c=v["checkpoints"]["30"]
            r=c["report"] or {}
            return dict(status=c["status"],cp=r.get("cp"),mate=r.get("mate"),
                        lowerbound=r.get("lowerbound"),upperbound=r.get("upperbound"),
                        pv=r.get("pv"),nodes=v["nodes"],achieved_depth=v["achieved_depth"])
        observed=[(m,score_at(v,30)) for (p,m),v in grades.items() if p==pid and m is not None]
        exact=[(m,x) for m,x in observed if x is not None]
        best_cp=max((x for _,x in exact),default=None)
        best_moves=sorted(m for m,x in exact if x==best_cp)
        row=dict(budget=budget,position_id=pid,condition=mode,played=move,
                 reference_move=preferred,reference_qualified=qualified,reference_search=target(ref),
                 played_grade=target(chosen),reference_forced_grade=target(forced),
                 regret_by_depth_cp=gaps,regret_cp=gaps[-1],status=status,
                 highest_qualified_forced_cp=best_cp,highest_qualified_forced_moves=best_moves)
        output.append(row);groups[f"{budget}{unit}:{mode}"].append(row)
    summary={}
    for tag,rr in groups.items():
        values=[r["regret_cp"] for r in rr if r["regret_cp"] is not None]
        summary[tag]=dict(n=len(rr),counts=dict(Counter(r["status"] for r in rr)),
                          regret_n=len(values),mean_regret_cp=statistics.mean(values) if values else None,
                          median_regret_cp=statistics.median(values) if values else None,
                          max_regret_cp=max(values) if values else None,
                          min_regret_cp=min(values) if values else None,
                          reference_matches=sum(r["played"] is not None and r["played"]==r["reference_move"] for r in rr))
    return output,summary

def search_one(exe,net,row,move):
    # Independent UCI process per task; no shared transposition table or mutable board.
    import deep_referee as d
    board=d.replay(row)
    with ExitStack() as stack:
        engine=d.open_engine(stack,exe.resolve())
        if engine.id.get("name")!="Stockfish 19":raise ValueError("Unexpected referee")
        engine.configure({"EvalFile":str(net.resolve()),"Hash":512,"SyzygyProbeLimit":0})
        engine.ping()
        return d.limited_search(engine,board,move,30,CAP)

def parallel_tasks(tasks,workers,search,accept):
    # Keep at most workers active. On an ordinary task failure, finish and persist
    # other active tasks, then stop dispatching. No automatic retries.
    pending=iter(tasks);active={};error=None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        def launch():
            for _ in range(workers-len(active)):
                key=next(pending,None)
                if key is None:break
                active[pool.submit(search,key)]=key
        launch()
        while active:
            done,_=wait(active,return_when=FIRST_COMPLETED)
            for future in done:
                key=active.pop(future)
                try:accept(key,future.result())
                except Exception as exc:
                    if error is None:error=exc
            if error is None:launch()
    if error is not None:raise error

def write_move_csv(path,report):
    fields=["budget","position_id","condition","played","reference_move","reference_qualified",
            "played_cp","played_mate","played_status","reference_cp","reference_mate","reference_status",
            "regret_d26_cp","regret_d28_cp","regret_d30_cp","status","highest_qualified_forced_cp",
            "highest_qualified_forced_moves"]
    with path.open("x",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in report:
            a=r["played_grade"] or {};b=r["reference_forced_grade"] or {}
            writer.writerow({**{k:r[k] for k in fields if k in r and k!="highest_qualified_forced_moves"},
                "played_cp":a.get("cp"),"played_mate":a.get("mate"),"played_status":a.get("status"),
                "reference_cp":b.get("cp"),"reference_mate":b.get("mate"),"reference_status":b.get("status"),
                "regret_d26_cp":r["regret_by_depth_cp"][0],"regret_d28_cp":r["regret_by_depth_cp"][1],
                "regret_d30_cp":r["regret_by_depth_cp"][2],
                "highest_qualified_forced_moves":" ".join(r["highest_qualified_forced_moves"])})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--archive",type=Path)
    p.add_argument("--native",action="store_true",help="Grade the completed E018 native screen")
    p.add_argument("--quick",action="store_true",help="Original four-search disagreement-only mode")
    p.add_argument("--workers",type=int,default=min(4,max(1,(os.cpu_count() or 2)//2)))
    p.add_argument("--max-new",type=int,help="Optional limit on new searches in full mode; default complete queue")
    a=p.parse_args()
    if not 1<=a.workers<=8 or (a.max_new is not None and a.max_new<1) or (a.quick and a.max_new is not None):
        p.error("Workers 1–8; positive optional full-mode cap")
    if a.native and a.quick:p.error("Native mode requires full coverage")
    import deep_referee as d
    import chess
    import unittest
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern="test_auto_referee.py")
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise SystemExit("Referee regression tests failed")
    RESULTS.mkdir(parents=True,exist_ok=True)
    if any((RESULTS/x).exists() for x in ("magnitude.lock","e025-auto.lock","e018.lock")):
        p.error("Another research workload is active")
    lock=RESULTS/"referee.lock"
    try:lock.mkdir()
    except FileExistsError:p.error("Referee lock exists; check for an active process")
    run=RESULTS/(("e018-referee-" if a.native else "referee-")+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir()
    try:
        if a.native:
            from referee_input_native import load_native, latest_native
            path=a.archive or latest_native(RESULTS)
            raw=path.read_bytes()
            corpus,positions,grid=load_native(raw)
            budgets=(100000,250000);pairs=(("F","relief"),);unit="nodes"
        else:
            path=a.archive or latest_complete(RESULTS)
            raw=path.read_bytes()
            corpus=(RESULTS/"e025-referee-positions.jsonl").read_bytes()
            positions,grid=load_auto(raw,corpus)
            budgets=BUDGETS;pairs=PAIRS;unit="ms"
        boards={pid:d.replay(row) for pid,row in positions.items()}
        for (_,pid,_),move in grid.items():
            if move is not None and chess.Move.from_uci(move) not in boards[pid].legal_moves:
                raise ValueError("Illegal selected move in experiment archive")
        # R=LOBE/research/engine; Arena is a sibling of LOBE.
        exe=R.parents[2]/"LOBE-Arena"/"stockfish-e000.exe"
        net=R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        config=config_for(d); csha=sha(canonical(config)); corpus_sha=sha(corpus)
        if d.checksum(exe)!=config["referee_sha256"] or d.checksum(net)!=config["nnue_sha256"]:
            raise ValueError("Frozen referee executable or NNUE mismatch")
        cache=RESULTS/"referee-cache"/corpus_sha/csha
        cache.mkdir(parents=True,exist_ok=True)
        grades={}; sources={}; skipped=[]
        def add(pid,move,value,source):
            validate_grade(value,move,boards[pid],d)
            k=(pid,move)
            if k in grades:
                # Compare only search evidence; elapsed time and NPS may differ.
                if stable(grades[k])!=stable(value):
                    raise ValueError("Conflicting compatible referee grades: "+str(k))
                return
            grades[k]=value;sources[k]=source
        for f in sorted(cache.glob("*.json")):
            v=json.loads(f.read_bytes())
            if v["config_sha256"]!=csha or v["corpus_sha256"]!=corpus_sha or v["position"]!=positions.get(v["position"]["id"]):
                raise ValueError("Cache identity mismatch")
            add(v["position"]["id"],v["move"],v["result"],str(f))
        for f in sorted(RESULTS.glob("e025-deep*.jsonl")):
            rr=rows(f.read_bytes())
            if not rr or rr[0].get("schema")!="f004-depth-v1" or rr[0].get("config")!=config or rr[0].get("config_sha256")!=csha or rr[0].get("corpus_sha256")!=corpus_sha:
                skipped.append(dict(path=str(f),reason="incompatible configuration or corpus"));continue
            if rr[-1].get("type")!="summary" or rr[-1].get("positions")!=len(rr)-2:
                skipped.append(dict(path=str(f),reason="incomplete archive"));continue
            for row in rr[1:-1]:
                pid=row["position"]["id"]
                if row["type"]!="position_grade" or row["position"]!=positions.get(pid):
                    raise ValueError("Legacy referee position mismatch")
                add(pid,None,row["reference"],str(f))
                for move,value in row["forced"].items():add(pid,move,value,str(f))
        # Cross-corpus reuse only from a known source corpus and exact full position row.
        # Verify configuration and corpus identities, and all checkpoint evidence.
        if a.native:
            old_path=RESULTS/"e025-referee-positions.jsonl"
            if old_path.is_file():
                old_raw=old_path.read_bytes();old_sha=sha(old_raw)
                old_positions={r["id"]:r for r in rows(old_raw)}
                old_cache=RESULTS/"referee-cache"/old_sha/csha
                for f in sorted(old_cache.glob("*.json")):
                    v=json.loads(f.read_bytes());pid=v["position"]["id"]
                    if pid not in positions or positions[pid]!=old_positions.get(pid):continue
                    if (v["config_sha256"]!=csha or v["corpus_sha256"]!=old_sha
                        or v["position"]!=positions[pid]):
                        raise ValueError("Cross-corpus cache identity mismatch")
                    add(pid,v["move"],v["result"],str(f))
                for f in sorted(RESULTS.glob("e025-deep*.jsonl")):
                    rr=rows(f.read_bytes())
                    if (not rr or rr[0].get("schema")!="f004-depth-v1" or rr[0].get("config")!=config
                        or rr[0].get("config_sha256")!=csha or rr[0].get("corpus_sha256")!=old_sha
                        or rr[-1].get("type")!="summary" or rr[-1].get("positions")!=len(rr)-2):continue
                    for row in rr[1:-1]:
                        pid=row["position"]["id"]
                        if pid not in positions or positions[pid]!=old_positions.get(pid):continue
                        if row["type"]!="position_grade" or row["position"]!=positions[pid]:
                            raise ValueError("Cross-corpus legacy position mismatch")
                        add(pid,None,row["reference"],str(f))
                        for move,value in row["forced"].items():add(pid,move,value,str(f))
        wanted=plan(grid,grades)[0] if a.quick else all_played(grid)
        played={(pid,m) for pid,ms in wanted.items() for m in ms}
        before=sum(k in grades for k in played)
        refs=[] if a.quick else [(pid,None) for pid in sorted(wanted) if (pid,None) not in grades]
        potential=len(refs)+len(forced_targets(wanted,grades)-grades.keys())+len(refs) if not a.quick else min(MAX_NEW,len(played-grades.keys()))
        cap=MAX_NEW if a.quick else a.max_new
        workers=a.workers
        manifest=dict(schema="e018-native-referee-v1" if a.native else "e025-auto-referee-v2",source=str(path),source_sha256=sha(raw),budget_unit=unit,
                      corpus_sha256=corpus_sha,config=config,config_sha256=csha,
                      mode="quick" if a.quick else "full",candidate_positions=len(wanted),
                      candidate_moves=len(played),cached_played_before=before,
                      cached_references_before=sum((pid,None) in grades for pid in wanted),
                      max_new_searches=cap,upper_bound_new_searches=min(potential,cap) if cap is not None else potential,
                      max_nodes_per_search=CAP,workers=workers,hash_mib_total=512*workers,
                      skipped_legacy=skipped,plan_only=a.plan_only)
        atomic_json(run/"manifest.json",manifest)
        print(f"Referee: {len(wanted)} positions, {before}/{len(played)} played grades cached, "
              f"{len(refs)} reference searches missing, {workers} independent workers.",flush=True)
        print(f"Upper bound on new searches: {manifest['upper_bound_new_searches']} (50M nodes each).",flush=True)
        finished=0
        def search(key):
            pid,move=key
            return search_one(exe,net,positions[pid],move)
        def accept(key,value):
            nonlocal finished
            pid,move=key
            validate_grade(value,move,boards[pid],d)
            entry=dict(config_sha256=csha,corpus_sha256=corpus_sha,position=positions[pid],move=move,result=value)
            dest=cache/(sha(canonical([pid,move]))+".json")
            # Existing grades are never overwritten; conflict detection precedes persistence.
            add(pid,move,value,str(dest))
            atomic_json(dest,entry)
            finished+=1
            print(f"[{finished}] {pid} {move or 'reference'} => {value['move']}: "
                  f"{value['nodes']:,} nodes, target {value['target_status']}",flush=True)
        if not a.plan_only:
            if potential and workers>1:
                # Verify fresh parallel execution against a fresh serial result and
                # compatible legacy forced evidence. Two diagnostic repeats, not new grades.
                known=sorted(k for k in grades if k[1] is not None and k[0] in wanted)
                gate_keys=known[:2] if len(known)>=2 else sorted(played)[:2]
                serial={k:search(k) for k in gate_keys}
                gate={}
                parallel_tasks(gate_keys,workers,search,lambda k,v:gate.update({k:v}))
                # Compare deterministic search evidence, not wall time.
                passed=all(stable(serial[k])==stable(gate[k]) and
                           (k not in grades or stable(serial[k])==stable(grades[k])) for k in gate_keys)
                atomic_json(run/"parallel_gate.json",dict(passed=passed,keys=gate_keys,
                    serial=[dict(key=k,result=serial[k]) for k in gate_keys],
                    parallel=[dict(key=k,result=gate[k]) for k in gate_keys]))
                if not passed:raise ValueError("Serial/parallel referee equivalence gate failed; rerun with --workers 1")
            if a.quick:
                _,tasks=plan(grid,grades,MAX_NEW)
                parallel_tasks(tasks,workers,search,accept)
            else:
                parallel_tasks(refs if cap is None else refs[:cap],workers,search,accept)
                tasks=sorted(forced_targets(wanted,grades)-grades.keys())
                remaining=None if cap is None else max(0,cap-finished)
                parallel_tasks(tasks if remaining is None else tasks[:remaining],workers,search,accept)
        report=report_grid(grid,grades,budgets,pairs,unit)
        targets=played if a.quick else forced_targets(wanted,grades)
        done=sum(k in grades for k in played)
        ref_done=sum((pid,None) in grades for pid in wanted)
        missing_forced=len(targets-grades.keys())
        report.update(candidate_moves=len(played),cached_before=before,graded=done,
                      remaining=len(played)-done,reference_positions=ref_done,
                      required_reference_positions=0 if a.quick else len(wanted),
                      forced_targets=len(targets),remaining_forced=missing_forced,
                      new_searches=finished,
                      status="complete" if missing_forced==0 and (a.quick or ref_done==len(wanted)) else "partial",
                      note="Reference-relative signed regret; unrestricted depth-30 choice is not proven optimal. Same positions recur; no Elo claim.")
        moves,summary=move_report(grid,grades,unit)
        report["budget_unit"]=unit
        report["reference_relative_summary"]=summary
        atomic_json(run/"report.json",report)
        atomic_json(run/"move_report.json",moves)
        write_move_csv(run/"move_report.csv",moves)
        atomic_json(run/"grades.json",[dict(position=positions[pid],move=move,source=sources[pid,move],result=grades[pid,move])
            for pid,move in sorted((k for k in grades if k[0] in wanted),key=lambda k:(k[0],k[1] or ""))])
        print(json.dumps(summary,indent=2));print(f"Played grades {done}/{len(played)}; references {ref_done}/{len(wanted)}; missing forced {missing_forced}.",flush=True)
    except BaseException as e:
        atomic_json(run/"error.json",dict(type=type(e).__name__,message=str(e)))
        raise
    finally:
        try:
            bundle=run.with_suffix(".zip")
            with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                for f in sorted(run.iterdir()):
                    if f.is_file():z.write(f,f.name)
            print("Upload: "+str(bundle),flush=True)
        finally:lock.rmdir()

if __name__=="__main__":
    main()
