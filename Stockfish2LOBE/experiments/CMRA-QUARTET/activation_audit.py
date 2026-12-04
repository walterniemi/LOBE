#!/usr/bin/env python3
"""Natural activation gate; diagnostic binaries only; no tournament tuning."""
import argparse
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
    p.add_argument("--positions",type=Path,required=True,help="Separate diagnostic EPD/FEN file")
    p.add_argument("--count",type=int,default=500)
    p.add_argument("--seed",type=int,default=20261204)
    p.add_argument("--timeout",type=float,default=60)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.count<1 or a.out.exists(): p.error("Positive count and NEW output path required")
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
    def save():
        tmp=a.out.with_suffix(a.out.suffix+".tmp")
        tmp.write_text(json.dumps(result,indent=2),encoding="utf8");tmp.replace(a.out)
    save()
    for arm in ARMS[1:]:
        asset=m["diagnostics"][arm+"-DIAG"]
        exe=(build/asset["executable"]).resolve()
        if sha(exe)!=asset["sha256"] or sha(exe.parent/NET)!=NET_SHA: raise RuntimeError("Changed binary/network")
        d=Diagnostic(exe,a.timeout)
        row={"diagnostic_sha256":asset["sha256"],"competitive_sha256":m["builds"][arm]["sha256"],
             "results":[]}
        result["arms"][arm]=row
        try:
            for i,fen in enumerate(cohort):
                for budget in result["budgets"]:
                    c,mv=d.search(fen,budget)
                    row["results"].append({"position":i,"budget":budget,"move":mv,"counters":c})
                if (i+1)%10==0:
                    print(arm,i+1,"/",len(cohort),flush=True);save()
        finally:
            d.close();save()
        row["applied"]=sum(r["counters"]["applied"] for r in row["results"])
        row["active_positions"]=len({r["position"] for r in row["results"] if r["counters"]["applied"]})
        row["passed"]=a.count>=500 and row["applied"]>=100 and row["active_positions"]/a.count>=.05
        print(arm,"applied",row["applied"],"positions",row["active_positions"],"pass",row["passed"],flush=True)
        save()
    result["passed"]=all(result["arms"][x]["passed"] for x in ARMS[1:])
    save()
    if not result["passed"]: raise SystemExit("Activation gate not passed; inspect counters before changing policy.")

if __name__=="__main__": main()
