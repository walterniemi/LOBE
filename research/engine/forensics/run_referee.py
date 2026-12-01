"""E025 automated paired decision grading. Fixed configuration; resumable, bounded."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

from analyze_warm_memory import compare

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

def report_grid(grid, grades):
    result=[];counts=defaultdict(Counter)
    for budget in BUDGETS:
        for pid in sorted({k[1] for k in grid}):
            for first,second in PAIRS:
                a,b=grid[budget,pid,first],grid[budget,pid,second]
                row=(dict(verdict="missing_search",delta_cp=None,gaps_cp=[None]*3,direction=None)
                     if a is None or b is None else compare(pid,a,b,grades))
                tag=f"{budget}ms:{second} vs {first}"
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
    if (result["move"]!=move or board.parse_uci(move) not in board.legal_moves
            or not isinstance(result.get("nodes"),int) or result["nodes"]<=0
            or not result["uci_lines"] or any(not l["pv"] or l["pv"][0]!=move for l in result["uci_lines"])):
        raise ValueError("Invalid forced search")
    computed=checkpoints(result,30,CAP)
    if any(result.get(k)!=v for k,v in computed.items()):
        raise ValueError("Referee checkpoint mismatch")

def atomic_json(path,obj):
    tmp=path.with_suffix(".tmp")
    with tmp.open("w",encoding="utf8") as f:
        json.dump(obj,f,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--archive",type=Path)
    a=p.parse_args()
    import deep_referee as d
    import chess
    import unittest
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern="test_auto_referee.py")
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise SystemExit("Referee regression tests failed")
    RESULTS.mkdir(parents=True,exist_ok=True)
    if any((RESULTS/x).exists() for x in ("magnitude.lock","e025-auto.lock")):
        p.error("Another research workload is active")
    lock=RESULTS/"referee.lock"
    try:lock.mkdir()
    except FileExistsError:p.error("Referee lock exists; check for an active process")
    run=RESULTS/("referee-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir()
    try:
        path=a.archive or latest_complete(RESULTS)
        raw=path.read_bytes()
        corpus=(RESULTS/"e025-referee-positions.jsonl").read_bytes()
        positions,grid=load_auto(raw,corpus)
        boards={pid:d.replay(row) for pid,row in positions.items()}
        for (_,pid,_),move in grid.items():
            if move is not None and chess.Move.from_uci(move) not in boards[pid].legal_moves:
                raise ValueError("Illegal selected move in browser archive")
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
                def stable(v):
                    return (v["move"],v["nodes"],[(l["depth"],l["seldepth"],l["nodes"],l["cp"],l["mate"],l["lowerbound"],l["upperbound"],l["pv"]) for l in v["uci_lines"]])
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
                for move,value in row["forced"].items():add(pid,move,value,str(f))
        wanted,selected=plan(grid,grades)
        before=sum((pid,m) in grades for pid,ms in wanted.items() for m in ms)
        total=sum(map(len,wanted.values()))
        manifest=dict(schema="e025-auto-referee-v1",source=str(path),source_sha256=sha(raw),
                      corpus_sha256=corpus_sha,config=config,config_sha256=csha,
                      candidate_positions=len(wanted),candidate_moves=total,cached_before=before,
                      selected=[list(k) for k in selected],max_new_searches=MAX_NEW,
                      max_nodes_per_search=CAP,nominal_batch_node_cap=MAX_NEW*CAP,
                      skipped_legacy=skipped,plan_only=a.plan_only)
        atomic_json(run/"manifest.json",manifest)
        print(f"Referee: {len(wanted)} positions, {before}/{total} grades cached; {len(selected)} new searches (cap {MAX_NEW}).",flush=True)
        if selected and not a.plan_only:
            with ExitStack() as stack:
                engine=d.open_engine(stack,exe.resolve())
                if engine.id.get("name")!="Stockfish 19":raise ValueError("Unexpected referee")
                engine.configure({"EvalFile":str(net.resolve()),"Hash":512,"SyzygyProbeLimit":0})
                engine.ping()
                for i,(pid,move) in enumerate(selected,1):
                    print(f"[{i}/{len(selected)}] {pid} {move} depth 30 (50M node cap)",flush=True)
                    value=d.limited_search(engine,boards[pid],move,30,CAP)
                    validate_grade(value,move,boards[pid],d)
                    entry=dict(config_sha256=csha,corpus_sha256=corpus_sha,position=positions[pid],move=move,result=value)
                    dest=cache/(sha(canonical([pid,move]))+".json")
                    atomic_json(dest,entry)
                    add(pid,move,value,str(dest))
                    print(f"Saved: {value['nodes']:,} nodes, target {value['target_status']}",flush=True)
        report=report_grid(grid,grades)
        done=sum((pid,m) in grades for pid,ms in wanted.items() for m in ms)
        report.update(candidate_moves=total,cached_before=before,graded=done,remaining=total-done,
                      status="complete" if done==total else "partial",
                      note="Relative forced-root grades, not optimal-move regret. Same 60 positions recur; no Elo claim.")
        atomic_json(run/"report.json",report)
        atomic_json(run/"grades.json",[dict(position=positions[pid],move=move,source=sources[pid,move],result=grades[pid,move])
            for pid,ms in sorted(wanted.items()) for move in sorted(ms) if (pid,move) in grades])
        print(json.dumps(report["counts"],indent=2));print(f"Coverage {done}/{total}; remaining {total-done}. Run the same launcher to resume.",flush=True)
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
