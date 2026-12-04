#!/usr/bin/env python3
"""Natural activation gate; diagnostic binaries only; no tournament tuning."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import time
import json
import queue
import random
import re
import subprocess
import threading
from pathlib import Path
import chess
from build import ARMS, BASE, NET, NET_SHA, sha

def boards(path):
    found = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 4:
            raise ValueError("Expected EPD or FEN: "+line)
        fen = " ".join(parts[:6]) if len(parts)>=6 and parts[4].isdigit() and parts[5].isdigit() else " ".join(parts[:4])+" 0 1"
        b = chess.Board(fen)
        if not b.is_valid():
            raise ValueError("Invalid position: "+fen)
        if not b.is_game_over(claim_draw=True):
            found.setdefault(" ".join(b.fen().split()[:4]), b.fen())
    return list(found.values())

class Diagnostic:
    def __init__(self, exe, timeout):
        self.timeout=timeout
        self.p=subprocess.Popen([str(exe)],cwd=exe.parent,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace",bufsize=1)
        self.q=queue.Queue()
        def read():
            for line in self.p.stdout:
                self.q.put(line.rstrip())
            self.q.put(None)
        threading.Thread(target=read,daemon=True).start()
        try:
            self.send("uci"); self.until("uciok")
            for key,value in (("Threads",1),("Hash",32),("MultiPV",1),("SyzygyProbeLimit",0),
                              ("EvalFile",str(exe.parent/NET))):
                self.send(f"setoption name {key} value {value}")
            self.send("isready"); self.until("readyok")
        except BaseException:
            self.close()
            raise
    def send(self,s):
        self.p.stdin.write(s+"\n"); self.p.stdin.flush()
    def until(self,prefix):
        lines=[]
        while True:
            line=self.q.get(timeout=self.timeout)
            if line is None:
                raise RuntimeError("Unexpected engine exit: "+str(self.p.poll()))
            lines.append(line)
            if line.startswith(prefix):
                return lines
    def search(self,fen,nodes):
        self.send("ucinewgame");self.send("setoption name Clear Hash")
        self.send("isready");self.until("readyok")
        self.send("position fen "+fen);self.send("go nodes "+str(nodes))
        lines=self.until("bestmove ")
        reports=[dict((k,int(v)) for k,v in re.findall(r"(\w+)=(\d+)",x))
                 for x in lines if x.startswith("CMRA ")]
        if len(reports)!=1 or "applied" not in reports[0]:
            raise RuntimeError("Missing/ambiguous diagnostic counters: "+str(lines[-8:]))
        move=lines[-1].split()[1]
        if chess.Move.from_uci(move) not in chess.Board(fen).legal_moves:
            raise RuntimeError("Illegal diagnostic move")
        return reports[0],move
    def close(self):
        if self.p.poll() is None:
            try:
                self.send("quit");self.p.wait(timeout=5)
            except Exception:
                self.p.kill();self.p.wait()
        self.p.stdin.close();self.p.stdout.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--positions",type=Path,required=True)
    p.add_argument("--count",type=int,default=500)
    p.add_argument("--seed",type=int,default=20261204)
    p.add_argument("--timeout",type=float,default=60)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--workers",type=int,default=12)
    a=p.parse_args()
    if min(a.count,a.workers,a.timeout)<=0: p.error("Positive count, workers and timeout required")
    build=a.build.resolve(); mp=build/"build-manifest.json"
    m=json.loads(mp.read_text())
    if m["status"]!="verified_builds" or m["source"]!=BASE or m["network_sha256"]!=NET_SHA:
        raise RuntimeError("Build gate not satisfied")
    cohort=boards(a.positions)
    if len(cohort)<a.count: raise ValueError("Insufficient unique positions")
    random.Random(a.seed).shuffle(cohort);cohort=cohort[:a.count]
    result={"schema":"cmra-activation-v1","build_manifest_sha256":sha(mp),
            "positions_sha256":sha(a.positions),"cohort":cohort,"budgets":[100000,1000000],
            "thresholds":{"min_positions":500,"min_interventions":100,"min_position_fraction":0.05},
            "passed":False,"arms":{}}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    lock=a.out.with_suffix(".RUNNING")
    with lock.open("x") as f: f.write(str(time.time_ns()))
    try:
        if a.out.exists():
            old=json.loads(a.out.read_text(encoding="utf8"))
            for k in ("schema","build_manifest_sha256","positions_sha256","cohort","budgets","thresholds"):
                if old[k]!=result[k]: raise RuntimeError("Resume identity mismatch: "+k)
            result=old
        result["passed"]=False
        result["workers"]=a.workers
        def save():
            tmp=a.out.with_suffix(a.out.suffix+".tmp")
            tmp.write_text(json.dumps(result,indent=2),encoding="utf8");tmp.replace(a.out)
        paths={}; tasks=[]; completed=0
        expected={(i,b) for i in range(a.count) for b in result["budgets"]}
        counter_names=set("eligible evidence applied completed reversed cutoff rejected aborted charged_nodes reward_native reward_actual nested boundary rechecks reward_up reward_down".split())
        if set(result["arms"])-set(ARMS[1:]): raise RuntimeError("Unknown arm in checkpoint")
        for arm in ARMS[1:]:
            asset=m["diagnostics"][arm+"-DIAG"]
            exe=(build/asset["executable"]).resolve()
            competitive=m["builds"][arm]
            race=(build/competitive["executable"]).resolve()
            if sha(exe)!=asset["sha256"] or sha(exe.parent/NET)!=NET_SHA or sha(race)!=competitive["sha256"] or sha(race.parent/NET)!=NET_SHA:
                raise RuntimeError("Changed binary/network: "+arm)
            paths[arm]=exe
            row=result["arms"].setdefault(arm,{"diagnostic_sha256":asset["sha256"],
                 "competitive_sha256":competitive["sha256"],"results":[]})
            if row["diagnostic_sha256"]!=asset["sha256"] or row["competitive_sha256"]!=competitive["sha256"]:
                raise RuntimeError("Checkpoint binary mismatch: "+arm)
            done=set()
            for r in row["results"]:
                key=(r["position"],r["budget"])
                if key not in expected or key in done or not counter_names.issubset(r["counters"]) or any(type(v)!=int or v<0 for v in r["counters"].values()):
                    raise RuntimeError("Invalid saved search: "+arm)
                if chess.Move.from_uci(r["move"]) not in chess.Board(cohort[key[0]]).legal_moves:
                    raise RuntimeError("Illegal saved move")
                done.add(key)
            completed+=len(done)
            row.pop("passed",None)
            for i in range(a.count):
                for b in result["budgets"]:
                    if (i,b) not in done: tasks.append((arm,i,b))
        # Each worker owns a persistent single-threaded engine. Keep work grouped by arm
        # to avoid repeatedly loading the NNUE. Each search resets hash/history as before.
        total=len(ARMS[1:])*len(expected)
        print(f"RESUME {completed}/{total} saved searches | {a.workers} workers | {len(tasks)} remaining",flush=True)
        save()
        local=threading.local()
        engines=[]
        guard=threading.Lock()
        def work(task):
            arm,i,budget=task
            if getattr(local,"arm",None)!=arm:
                if getattr(local,"engine",None) is not None:
                    local.engine.close()
                    local.engine=None
                d=Diagnostic(paths[arm],a.timeout)
                with guard: engines.append(d)
                local.engine=d;local.arm=arm
            c,mv=local.engine.search(cohort[i],budget)
            if not counter_names.issubset(c): raise RuntimeError("Incomplete counter report")
            return arm,{"position":i,"budget":budget,"move":mv,"counters":c}
        started=time.monotonic(); initial=completed
        pool=ThreadPoolExecutor(max_workers=a.workers)
        pending={}; it=iter(tasks)
        def fill():
            while len(pending)<a.workers:
                t=next(it,None)
                if t is None:break
                pending[pool.submit(work,t)]=t
        def accept(fut):
            nonlocal completed
            arm,r=fut.result()
            result["arms"][arm]["results"].append(r)
            completed+=1
        def progress():
            elapsed=time.monotonic()-started
            counts=" | ".join(f"{arm.split('-')[-1]} {len(result['arms'][arm]['results'])}/{len(expected)}" for arm in ARMS[1:])
            print(f"AUDIT {completed}/{total} | {counts} | {elapsed:.0f}s session",flush=True)
        try:
            fill()
            while pending:
                ready,_=wait(pending,return_when=FIRST_COMPLETED,timeout=5)
                for fut in ready:
                    pending.pop(fut)
                    accept(fut)
                if completed-initial>=10:
                    save();progress();initial=completed
                elif not ready:progress()
                fill()
        finally:
            # No new work admitted on error or Ctrl+C. Drain at most one search per worker.
            pool.shutdown(wait=True,cancel_futures=True)
            for fut in pending:
                if not fut.cancelled() and fut.exception() is None:
                    accept(fut)
            for d in engines:
                if not d.p.stdin.closed:d.close()
            save()
        for arm in ARMS[1:]:
            row=result["arms"][arm]
            row["results"].sort(key=lambda r:(r["position"],r["budget"]))
            if {(r["position"],r["budget"]) for r in row["results"]}!=expected or len(row["results"])!=len(expected):
                raise RuntimeError("Incomplete search coverage: "+arm)
            row["applied"]=sum(r["counters"]["applied"] for r in row["results"])
            row["active_positions"]=len({r["position"] for r in row["results"] if r["counters"]["applied"]})
            row["passed"]=a.count>=500 and row["applied"]>=100 and row["active_positions"]/a.count>=.05
            print(arm,"applied",row["applied"],"positions",row["active_positions"],"pass",row["passed"],flush=True)
        result["passed"]=all(result["arms"][arm]["passed"] for arm in ARMS[1:])
        save()
        if not result["passed"]:raise SystemExit("Activation gate not passed; inspect counters before changing policy.")
        print("ALL ACTIVATION GATES PASSED",flush=True)
    finally:
        lock.unlink()

if __name__=="__main__":main()
