"""E018 one-click isolated build and short, fixed-node native development screen."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

R=Path(__file__).resolve().parents[2]
ROOT=R.parents[1]
RESULTS=R/"results"
sys.path.insert(0,str(R/"benchmarks"))
from benchmark_runner import analyse,open_engine,replay,scored_line
import chess.engine
import time

F_SHA="0c6b013d0f257ad25a4060a861a17186e86208adebe82e4282040a6bf5585b99"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
PIN="edb0d9db6731067ec50ce619ff372b463bc4dd5d"
BUDGETS=(100000,250000)

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for x in iter(lambda:f.read(1024*1024),b""):h.update(x)
    return h.hexdigest()

def dump(p,v):
    p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n",encoding="utf8")

def signature(r):
    return (r["move"],r["nodes"],[(x["depth"],x["seldepth"],x["nodes"],x["cp"],x["mate"],
                                  x["lowerbound"],x["upperbound"],x["pv"]) for x in r["uci_lines"]])

def perft(exe,net,env):
    commands=f'setoption name EvalFile value {net}\nsetoption name Threads value 1\nisready\nposition startpos\ngo perft 4\nquit\n'
    r=subprocess.run([str(exe)],input=commands,text=True,stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT,cwd=exe.parent,env=env,timeout=30,check=True)
    if "Nodes searched: 197281" not in r.stdout:
        raise ValueError("Perft gate failed: "+r.stdout[-1000:])
    return r.stdout

def search(engine,board,nodes):
    start=time.perf_counter();lines=[];events=[];counters={}
    with engine.analysis(board,chess.engine.Limit(nodes=nodes),game=object()) as analysis:
        for info in analysis:
            if info.get("string","").startswith("LOBE_E018 "):events.append(info["string"])
            for key in ("nodes","time","nps"):
                if key in info:counters[key]=info[key]
            if "score" in info and info.get("pv") and info.get("multipv",1)==1:
                lines.append(scored_line(info,board.turn))
        best=analysis.wait().move
    if best is None or best not in board.legal_moves:raise ValueError("Invalid bestmove")
    aligned=[l for l in lines if l["pv"][0]==best.uci()]
    return dict(move=best.uci(),nodes=counters.get("nodes"),elapsed_seconds=time.perf_counter()-start,
                last_score=aligned[-1] if aligned else None,uci_lines=lines,events=events)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build-only",action="store_true")
    p.add_argument("--holdout",action="store_true",help="Frozen candidate on 24 engine-blind new positions")
    a=p.parse_args()
    if a.holdout and a.build_only:p.error("Holdout requires full screen")
    RESULTS.mkdir(parents=True,exist_ok=True)
    if any((RESULTS/n).exists() for n in ("e025-auto.lock","magnitude.lock","referee.lock")):
        p.error("Another research experiment is active")
    lock=RESULTS/"e018.lock"
    try:lock.mkdir()
    except FileExistsError:p.error("E018 lock exists; check active processes")
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run=RESULTS/(("e018-holdout-" if a.holdout else "e018-")+stamp)
    run.mkdir()
    try:
        baseline=ROOT.parent/"LOBE-Arena"/"lobe-magnitude.exe"
        net=R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        if sha(baseline)!=F_SHA or sha(net)!=NET_SHA:raise ValueError("Frozen input hash mismatch")
        here=Path(__file__).parent
        patch=R/"patches"/"E018-root-relief.patch"
        magnitude=R/"patches"/"E020-F-magnitude.patch"
        buildkey=hashlib.sha256((sha(patch)+sha(magnitude)+sha(here/"build.sh")+sha(here/"test_verification.cpp")+sha(here/"lobe_verification.h")+NET_SHA+PIN).encode()).hexdigest()[:16]
        builds=RESULTS/"e018-builds";builds.mkdir(exist_ok=True)
        valid=[]
        for folder in sorted(builds.glob(buildkey+"-*")):
            marker=folder/"lobe-build.json";candidate=folder/"src"/"stockfish.exe"
            if marker.is_file() and candidate.is_file():
                v=json.loads(marker.read_bytes())
                if v.get("key")==buildkey and v.get("binary_sha256")==sha(candidate):valid.append(folder)
        if a.holdout:
            frozen="134b7ea246615c6201960f1567c3b2244da8e8fe5ffd4fd6f734a7de8fe67509"
            valid=[w for w in valid if sha(w/"src"/"stockfish.exe")==frozen]
            if not valid:raise ValueError("Frozen first-pilot binary not found; do not rebuild or substitute for holdout")
        if valid:
            work=valid[-1];print("Reusing verified build:",work,flush=True)
        else:
            work=builds/(buildkey+"-"+stamp)
            bash=Path(os.environ.get("MSYS2_ROOT",r"C:\msys64"))/"usr"/"bin"/"bash.exe"
            if not bash.is_file():raise ValueError("MSYS2 UCRT64 bash not found at "+str(bash))
            env={**os.environ,"MSYSTEM":"UCRT64","CHERE_INVOKING":"1",
                 "LOBE_ROOT":str(ROOT),"LOBE_E018_BUILD":str(work)}
            with (run/"build.log").open("x",encoding="utf8") as log:
                command='cd "$(cygpath -u "$LOBE_ROOT")" && bash research/engine/experiments/E018/build.sh'
                proc=subprocess.Popen([str(bash),"-lc",command],cwd=ROOT,env=env,stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT,text=True,encoding="utf8",errors="replace")
                try:
                    for line in proc.stdout:print(line,end="",flush=True);log.write(line);log.flush()
                    if proc.wait():raise RuntimeError("Isolated build failed")
                except BaseException:
                    if proc.poll() is None:
                        subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
                        proc.wait()
                    raise
            dump(work/"lobe-build.json",dict(key=buildkey,binary_sha256=sha(work/"src"/"stockfish.exe")))
        candidate=work/"src"/"stockfish.exe"
        corpus=R/"experiments"/"E010"/"discovery.jsonl"
        rows=[json.loads(l) for l in corpus.read_text(encoding="utf8").splitlines() if l.strip()]
        browser=RESULTS/"e025-referee-positions.jsonl"
        if browser.is_file():
            controls={"holdout-009-r04","holdout-007-r02","holdout-002-r03"}
            rows.extend(x for l in browser.read_text(encoding="utf8").splitlines() if l.strip()
                        for x in [json.loads(l)] if x["id"] in controls)
        if a.holdout:
            from holdout import prepare_holdout
            rows,selection=prepare_holdout(R,ROOT,RESULTS)
            dump(run/"selection.json",selection)
        if len({r["id"] for r in rows})!=len(rows):raise ValueError("Duplicate position IDs")
        env0={**os.environ,"LOBE_E018":"0"};env1={**os.environ,"LOBE_E018":"1"}
        corpus_copy=run/"positions.jsonl"
        corpus_copy.write_text("".join(json.dumps(row,sort_keys=True)+"\n" for row in rows),encoding="utf8")
        manifest=dict(schema="e018-root-relief-v1",source_pin=PIN,baseline_sha256=F_SHA,
                      candidate_sha256=sha(candidate),nnue_sha256=NET_SHA,patch_sha256=sha(patch),
                      magnitude_patch_sha256=sha(magnitude),build_key=buildkey,build_path=str(work),
                      corpus_sha256=sha(corpus_copy),positions=[r["id"] for r in rows],
                      budgets=list(BUDGETS),threads=1,hash_mib=32,
                      policy="one ply root LMR relief; at most one visit, admission only; fixed nodes",
                      cohort="holdout24" if a.holdout else "development",
                      note="Engine-blind new roots; known prior overlap excluded, not independent opening families." if a.holdout else "Development corpus, not independent holdout; no fixed percent verification cap.")
        dump(run/"manifest.json",manifest)
        (run/"perft.log").write_text(perft(candidate,net,env0),encoding="utf8")
        changed=triggers=0
        with ExitStack() as stack:
            engines={n:open_engine(stack,e.resolve(),env) for n,e,env in
                     (("F",baseline,env0),("disabled",candidate,env0),("relief",candidate,env1))}
            for e in engines.values():
                e.configure({"EvalFile":str(net.resolve()),"Hash":32,"SyzygyProbeLimit":0})
                e.ping()
            with (run/"screen.jsonl").open("x",encoding="utf8") as out:
                def emit(x):out.write(json.dumps(x,allow_nan=False)+"\n");out.flush()
                for row in rows:
                    board=replay(row)
                    first=analyse(engines["F"],board,chess.engine.Limit(nodes=100000),iterations=True)
                    off=analyse(engines["disabled"],board,chess.engine.Limit(nodes=100000),iterations=True)
                    passed=signature(first)==signature(off)
                    emit(dict(type="gate",position_id=row["id"],passed=passed,baseline=first,disabled=off))
                    if not passed:raise ValueError("Disabled candidate equivalence failed: "+row["id"])
                if not a.build_only:
                    for i,row in enumerate(rows):
                        board=replay(row)
                        for nodes in BUDGETS:
                            names=("F","relief") if i%2==0 else ("relief","F")
                            record={n:search(engines[n],board,nodes) for n in names}
                            trigger=sum(e.startswith("LOBE_E018 trigger ") for e in record["relief"]["events"])
                            if trigger>1 or record["F"]["events"]:
                                raise ValueError("Intervention gate failed")
                            triggers+=trigger
                            changed+=record["F"]["move"]!=record["relief"]["move"]
                            emit(dict(type="decision_pair",position=row,nodes_budget=nodes,results=record))
                            print(row["id"],nodes,record["F"]["move"],record["relief"]["move"],
                                  "trigger",trigger,flush=True)
        dump(run/"summary.json",dict(status="complete",gates=len(rows),
                                    pairs=0 if a.build_only else len(rows)*len(BUDGETS),
                                    changed_moves=changed,triggered_searches=triggers))
        print(f"Complete: {triggers} triggered searches, {changed} changed decisions.",flush=True)
    except BaseException as exc:
        dump(run/"error.json",dict(type=type(exc).__name__,message=str(exc)));raise
    finally:
        try:
            bundle=run.with_suffix(".zip")
            with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                for f in sorted(run.iterdir()):
                    if f.is_file():z.write(f,f.name)
            print("Upload:",bundle,flush=True)
        finally:lock.rmdir()

if __name__=="__main__":main()
