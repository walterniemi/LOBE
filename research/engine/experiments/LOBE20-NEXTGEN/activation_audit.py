#!/usr/bin/env python3
"""Single-thread fixed-node OFF/COUNT parity and natural activation gates."""
import argparse,json,queue,subprocess,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import chess
from build import ARMS,NET,BASE,REG,sha,checked_manifest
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
    build=a.build.resolve();m=checked_manifest(build)
    from itertools import islice
    cohort=list(islice(boards(a.positions),a.count))
    if len(cohort)!=a.count:raise RuntimeError("Insufficient unique diagnostic positions")
    report={"schema":"lobe20-nextgen-activation-v1","build_manifest_sha256":sha(build/"build-manifest.json"),"positions_sha256":sha(a.positions),"cohort":cohort,"arms":{},"parent_parity":False,"passed":False}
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
            parents=[]
            rows=[]
            try:
                if m.get("parent_controls"):
                    parents.append(UCI(exe(arm+"-REF")))
                    parents.append(UCI(exe(arm+"-PARENT")))
                for i,f,n in chunk:
                    c,_=comp.search(f,n);o,_=off.search(f,n);d,k=cnt.search(f,n,True)
                    if o!=native[i,n]:raise RuntimeError(f"OFF trace mismatch {arm} {i} {n}")
                    if c!=d:raise RuntimeError(f"COUNT trace mismatch {arm} {i} {n}")
                    parent_diff=None
                    if parents:
                        ref,_=parents[0].search(f,n);poff,_=parents[1].search(f,n)
                        if ref!=poff:raise RuntimeError(f"Incremental OFF trace mismatch {arm} {i} {n}")
                        parent_diff=c!=ref
                    rows.append({"position":i,"budget":n,"move":c[-1].split()[1],"counters":k,"different":c!=o,"different_parent":parent_diff})
            finally:
                for e in (comp,off,cnt,*parents):e.close()
            return rows
        rows=sorted(parallel(arm,candidate),key=lambda r:(r["position"],r["budget"]))
        active={100000:0,1000000:0};applied={100000:0,1000000:0}
        diff=sum(r["different"] for r in rows)
        for row in rows:
            k=row["counters"];n=row["budget"]
            v=k[REG["lineage"][arm]["activation"]]
            active[n]+=v>0;applied[n]+=v
        # Activation only, no productivity/quality kill criterion.
        passed=bool(diff) and all(applied[n]>0 and active[n]>0 for n in active)
        # Require actual successor-specific action, not inherited mechanism counters alone.
        if arm in ("CONSENSUS","ECONOMY","SURPRISE"):
            passed=passed and all(any(r["budget"]==n and r["counters"]["applied"]>0 for r in rows) for n in active)
        if arm=="SALVAGE":
            passed=passed and all(any(r["budget"]==n and r["counters"]["rescued_search"]>0 for r in rows) for n in active)
        parent_diff=sum(r["different_parent"] is True for r in rows)
        if m.get("parent_controls"):passed=passed and parent_diff>0
        report["arms"][arm]={"passed":passed,"competitive_sha256":m["builds"][arm]["sha256"],"active":active,"applied":applied,"different":diff,"different_parent":parent_diff if m.get("parent_controls") else None,"results":rows}
        a.out.write_text(json.dumps(report,indent=2),encoding="utf8")
        print(arm,"active",active,"applied",applied,"different",diff,"pass",passed,flush=True)
    report["passed"]=all(x["passed"] for x in report["arms"].values()) and len(report["arms"])==5
    report["parent_parity"]=bool(m.get("parent_controls")) and report["passed"]
    a.out.write_text(json.dumps(report,indent=2),encoding="utf8")
    if not report["passed"]:raise RuntimeError("Activation gate failed; inspect audit")
if __name__=="__main__":main()
