#!/usr/bin/env python3
"""Single-thread fixed-node OFF/COUNT parity and natural activation gates."""
import argparse,json,queue,subprocess,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import chess
from build import ARMS,NET,BASE,sha,checked_manifest
def boards(path):
    seen=set()
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line=line.strip()
        if not line or line.startswith("#"):continue
        f=line.split()
        b=chess.Board(" ".join(f[:6]) if len(f)>=6 and f[4].isdigit() and f[5].isdigit() else " ".join(f[:4])+" 0 1")
        if not b.is_valid() or b.is_game_over():continue
        fen=b.fen();key=" ".join(fen.split()[:4])
        if key not in seen:seen.add(key);yield fen
class UCI:
    def __init__(self,exe):
        self.p=subprocess.Popen([str(exe)],cwd=exe.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1,encoding="utf8",errors="replace")
        self.q=queue.Queue();self.err=queue.Queue()
        for stream,q in ((self.p.stdout,self.q),(self.p.stderr,self.err)):
            threading.Thread(target=self.read,args=(stream,q),daemon=True).start()
        self.send("uci");self.until("uciok")
        for line in ["setoption name Threads value 1","setoption name Hash value 32","setoption name SyzygyProbeLimit value 0","setoption name MultiPV value 1"]:
            self.send(line)
        self.ready()
    @staticmethod
    def read(stream,q):
        for line in stream:q.put(line.strip())
        q.put(None)
    def send(self,s):self.p.stdin.write(s+"\n");self.p.stdin.flush()
    def until(self,prefix):
        rows=[]
        while True:
            line=self.q.get(timeout=120)
            if line is None:raise RuntimeError("Engine exited")
            rows.append(line)
            if line.startswith(prefix):return rows
    def ready(self):self.send("isready");self.until("readyok")
    def search(self,fen,n,count=False):
        self.send("ucinewgame");self.send("setoption name Clear Hash");self.ready()
        self.send("position fen "+fen);self.send("go nodes "+str(n))
        rows=self.until("bestmove")
        # Strip timing-dependent fields, not score bounds, depth, nodes or PV.
        import re
        trace=[re.sub(r"\b(?:time|nps|hashfull|tbhits) \d+ ?", "",s).strip() for s in rows if s.startswith(("info depth ","bestmove "))]
        if not any(s.startswith("info depth ") for s in trace):raise RuntimeError("Missing search trace")
        c={}
        if count:
            while True:
                line=self.err.get(timeout=120)
                if line is None:raise RuntimeError("COUNT exited")
                if line.startswith("LOBE20 "):
                    c={k:int(v) for k,v in (x.split("=") for x in line.split()[1:])};break
            if "applied" not in c:raise RuntimeError("Missing counter")
        return trace,c
    def close(self):
        try:self.send("quit");self.p.wait(timeout=10)
        except Exception:self.p.kill();self.p.wait()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("build","positions","out"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--count",type=int,default=128)
    p.add_argument("--workers",type=int,default=4);a=p.parse_args()
    if min(a.count,a.workers)<1:p.error("positive limits required")
    if a.count<128:p.error("minimum 128 unique positions")
    if a.out.exists():p.error("use a new audit output path")
    build=a.build.resolve();m=checked_manifest(build)
    cohort=list(boards(a.positions))[:a.count]
    if len(cohort)!=a.count:raise RuntimeError("Insufficient unique diagnostic positions")
    report={"schema":"lobe20-activation-v1","build_manifest_sha256":sha(build/"build-manifest.json"),"positions_sha256":sha(a.positions),"cohort":cohort,"arms":{},"passed":False}
    def exe(label):return build/m["builds"][label]["executable"]
    jobs=[(i,f,n) for i,f in enumerate(cohort) for n in (100000,1000000)]
    def parallel(label,fn):
        chunks=[jobs[i::a.workers] for i in range(a.workers)]
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            return [r for batch in pool.map(fn,chunks) for r in batch]
    def baseline(chunk):
        parent=UCI(exe("CONTROL"))
        try:return [(i,n,parent.search(f,n)[0]) for i,f,n in chunk]
        finally:parent.close()
    native={(i,n):t for i,n,t in parallel("CONTROL",baseline)}
    for arm in ARMS[1:]:
        def candidate(chunk):
            comp=UCI(exe(arm));off=UCI(exe(arm+"-OFF"));cnt=UCI(exe(arm+"-COUNT"))
            rows=[]
            try:
                for i,f,n in chunk:
                    c,_=comp.search(f,n);o,_=off.search(f,n);d,k=cnt.search(f,n,True)
                    if o!=native[i,n]:raise RuntimeError(f"OFF trace mismatch {arm} {i} {n}")
                    if c!=d:raise RuntimeError(f"COUNT trace mismatch {arm} {i} {n}")
                    rows.append({"position":i,"budget":n,"move":c[-1].split()[1],"counters":k,"different":c!=o})
            finally:
                for e in (comp,off,cnt):e.close()
            return rows
        rows=sorted(parallel(arm,candidate),key=lambda r:(r["position"],r["budget"]))
        budgets=(100000,1000000)
        totals={n:{} for n in budgets}
        changed={n:0 for n in budgets}
        for row in rows:
            n=row["budget"];changed[n]+=row["different"]
            for k,v in row["counters"].items():totals[n][k]=totals[n].get(k,0)+v
        required=("applied","changed_lists","rank_displaced")
        passed=all(changed[n]>0 and all(totals[n].get(k,0)>0 for k in required) for n in budgets)
        if arm=="CONTEXT4096":
            passed=passed and all(totals[n].get("h_weak",0)>0 and totals[n].get("h_strong",0)>0 for n in budgets)
        if arm=="DEPTH4096":
            passed=passed and all(all(totals[n].get(k,0)>0 for k in ("depth_shallow","depth_mid","depth_deep")) for n in budgets)
        if arm=="SAFE4096":
            passed=passed and all(0<totals[n].get("see_pass",0)<totals[n].get("see_calls",0) for n in budgets)
        active={n:sum(r["budget"]==n and r["counters"]["applied"]>0 for r in rows) for n in budgets}
        applied={n:totals[n].get("applied",0) for n in budgets}
        diff=sum(changed.values())
        report["arms"][arm]={"passed":passed,"competitive_sha256":m["builds"][arm]["sha256"],"active":active,"applied":applied,"different":diff,"trace_changes_by_budget":changed,"totals_by_budget":totals,"results":rows}
        a.out.write_text(json.dumps(report,indent=2),encoding="utf8")
        print(arm,"active",active,"applied",applied,"different",diff,"pass",passed,flush=True)
    report["passed"]=all(x["passed"] for x in report["arms"].values()) and len(report["arms"])==len(ARMS)-1
    a.out.write_text(json.dumps(report,indent=2),encoding="utf8")
    if not report["passed"]:raise RuntimeError("Activation gate failed; inspect audit")
if __name__=="__main__":main()
