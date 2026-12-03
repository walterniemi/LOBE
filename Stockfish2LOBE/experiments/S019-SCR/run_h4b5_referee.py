#!/usr/bin/env python3
"""Explicitly authorized blinded H4B5 successor grading; retain raw UCI."""
import argparse, concurrent.futures, hashlib, json, os, queue, shutil, subprocess, threading, time, zipfile
from pathlib import Path
from h4b5_protocol import REFEREE_ORIGINAL,REFEREE_PILOT,canonical,sha,require
from history_factorial import NET
REFERENCE_SHA="da9fa4db18155ca0cfca3354f2c1187f9d62334e0a9deb68f5b443e8d0e6ff82"
DEPTHS=(26,28,30)
OPTIONS={"Threads":"1","Hash":"512","MultiPV":"1","Skill Level":"20","UCI_LimitStrength":"false",
         "UCI_Chess960":"false","SyzygyProbeLimit":"0"}
def file_sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def board_for(task):
    import chess
    row=task["row"]
    require(sha(canonical(dict(row=row,move=task["move"])))==task["id"],"Task identity")
    board=chess.Board(row["root_fen"])
    for m in row["history"]:board.push_uci(m)
    require(board.fen()==row["fen"] and board.is_valid(),"History mismatch")
    board.push_uci(task["move"])
    return board
def commands(task,net):
    row=task["row"]
    return ["uci"]+[f"setoption name {k} value {v}" for k,v in OPTIONS.items()]+[
        f"setoption name EvalFile value {net}","ucinewgame","isready",
        "position fen "+row["root_fen"]+" moves "+" ".join(row["history"]+[task["move"]]),"go depth 30","quit"]
def parse(raw,task,net):
    board=board_for(task);legal={m.uci() for m in board.legal_moves}
    lines=raw.splitlines()
    require([x[3:] for x in lines if x.startswith(">> ")]==commands(task,net)
            and lines.count("uciok")==lines.count("readyok")==1,"Referee command protocol")
    reports=[];best=[]
    for line in lines:
        if line.startswith("bestmove "):best.append(line.split()[1])
        if not line.startswith("info depth "):continue
        s=line.split()
        if "score" not in s or "pv" not in s:continue
        i=s.index("score");j=s.index("pv");kind=s[i+1];val=int(s[i+2]);depth=int(s[2])
        require(kind in ("cp","mate") and 1<=depth<=30 and "nodes" in s[:j],"Scored line")
        require("tbhits" not in s[:j] or int(s[s.index("tbhits")+1])==0,"Tablebase use")
        require(s[j+1:] and s[j+1] in legal,"Illegal PV root move")
        reports.append(dict(depth=depth,kind=kind,cp=-val if kind=="cp" else None,mate=-val if kind=="mate" else None,
            bounded="lowerbound" in s[i+3:j] or "upperbound" in s[i+3:j],nodes=int(s[s.index("nodes")+1]),pv=s[j+1:]))
    require(len(best)==1,"Missing/duplicate final move")
    terminal=board.is_game_over(claim_draw=False)
    if terminal:
        require(best[0] in legal or best[0] in ("(none)","0000"),"Terminal reply")
        cp={str(d):None for d in DEPTHS}
    else:
        require(best[0] in legal and reports and max(x["depth"] for x in reports)==30,"Incomplete D30")
        require(reports[-1]["pv"][0]==best[0],"Final PV mismatch")
        last={x["depth"]:x for x in reports}
        cp={str(d):last[d]["cp"] if d in last and not last[d]["bounded"] and last[d]["kind"]=="cp" else None for d in DEPTHS}
    return dict(task_id=task["id"],bestmove=best[0],terminal=terminal,nodes=reports[-1]["nodes"] if reports else 0,
                checkpoints=cp,reports=reports)
def search(task,engine,net,out,timeout,es):
    require(file_sha(engine)==es and file_sha(net)==NET,"Pre-search binary/network changed")
    tid=task["id"];log=out/"raw"/(tid+".uci.txt");err=out/"raw"/(tid+".stderr.txt");start=time.monotonic()
    with log.open("w",encoding="utf8") as lf,err.open("w",encoding="utf8") as ef:
        proc=subprocess.Popen([str(engine)],cwd=engine.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=ef,
            text=True,encoding="utf8",errors="replace",bufsize=1,env={k:v for k,v in os.environ.items() if not k.startswith("LOBE_")})
        q=queue.Queue()
        def read():
            try:
                for line in proc.stdout:q.put(line.rstrip("\r\n"))
            finally:q.put(None)
        threading.Thread(target=read,daemon=True).start()
        def send(s):
            lf.write(">> "+s+"\n");lf.flush();proc.stdin.write(s+"\n");proc.stdin.flush()
        def until(prefix):
            while True:
                remaining=start+timeout-time.monotonic()
                if remaining<=0:raise TimeoutError(tid)
                try:line=q.get(timeout=remaining)
                except queue.Empty:raise TimeoutError(tid)
                if line is None:raise RuntimeError("Early EOF "+tid)
                lf.write(line+"\n");lf.flush()
                if line.startswith(prefix):return
        try:
            for cmd in commands(task,net):
                send(cmd)
                if cmd=="uci":until("uciok")
                elif cmd=="isready":until("readyok")
                elif cmd=="go depth 30":until("bestmove ")
            proc.wait(timeout=10);require(proc.returncode==0,"Referee exit")
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
    grade=parse(log.read_text(encoding="utf8"),task,str(net))
    require(file_sha(engine)==es and file_sha(net)==NET,"Post-search binary/network changed")
    grade.update(raw_sha256=file_sha(log),elapsed_s=time.monotonic()-start)
    (out/"grades"/(tid+".json")).write_bytes(canonical(grade))
    return grade
def verify_grades(archive,results,expected_queue):
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None,"Referee CRC")
        m=json.loads(z.read("manifest.json"));p=json.loads(z.read("protocol.json"))
        require(m["status"]=="completed" and m["completed"]==len(expected_queue["tasks"])
                and m["protocol_sha256"]==sha(z.read("protocol.json"))
                and p["results_sha256"]==file_sha(results) and p["network_sha256"]==NET
                and p["engine_sha256"] in (REFEREE_ORIGINAL,REFEREE_PILOT)
                and p["reference_sha256"]==REFERENCE_SHA and p["options"]==OPTIONS
                and p["depth"]==30 and p["checkpoints"]==list(DEPTHS)
                and p["node_limit"] is None and p["time_limit"] is None
                and p["queue_sha256"]==sha(canonical(expected_queue))
                and json.loads(z.read("blind-referee-queue.json"))==expected_queue,"Referee provenance")
        grades={};nodes=0
        for t in expected_queue["tasks"]:
            tid=t["id"];raw=z.read("raw/"+tid+".uci.txt");g=json.loads(z.read("grades/"+tid+".json"))
            d=parse(raw.decode(),t,p["network_path"])
            require(g["raw_sha256"]==sha(raw) and all(g[k]==v for k,v in d.items()),"Raw grade mismatch")
            grades[tid]=d["checkpoints"];nodes+=d["nodes"]
        require(m["nodes"]==nodes,"Referee node total")
        return grades,p
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("results","corpus","pilot","reference","engine","net","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--use-pilot-referee",action="store_true",help="Explicitly use the newer pinned H4-B referee binary")
    p.add_argument("--approve-large-queue",action="store_true",help="Approve entire queue if >24 tasks")
    p.add_argument("--watchdog-seconds",type=int,default=7200)
    a=p.parse_args()
    from audit_h4b5 import audit
    require(1<=a.workers<=4 and a.watchdog_seconds>0,"Workers/watchdog")
    require(file_sha(a.reference)==REFERENCE_SHA,"Original S019-F reference archive")
    engine,net,out=a.engine.resolve(),a.net.resolve(),a.out.resolve()
    es=REFEREE_PILOT if a.use_pilot_referee else REFEREE_ORIGINAL
    require(file_sha(engine)==es and file_sha(net)==NET,"Pinned referee executable or network mismatch")
    x=audit(a.results,a.corpus,a.pilot);q=x["queue"];tasks=q["tasks"]
    require(len(tasks)<=24 or a.approve_large_queue,"Queue exceeds 24 tasks; review workload before approval")
    require(not out.exists(),"New referee directory required")
    out.mkdir(parents=True);(out/"raw").mkdir();(out/"grades").mkdir()
    protocol=dict(schema="h4b5-referee-v1",results_sha256=file_sha(a.results),reference_sha256=REFERENCE_SHA,
        queue_sha256=sha(canonical(q)),engine_sha256=es,network_sha256=NET,network_path=str(net),depth=30,
        checkpoints=list(DEPTHS),node_limit=None,time_limit=None,options=OPTIONS,workers=a.workers,
        script_sha256=file_sha(Path(__file__)),reference_kind="h4b_pilot" if a.use_pilot_referee else "s019_f_original")
    (out/"protocol.json").write_bytes(canonical(protocol));(out/"blind-referee-queue.json").write_bytes(canonical(q))
    m=dict(status="started",completed=0,tasks=len(tasks),protocol_sha256=file_sha(out/"protocol.json"),nodes=0)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
            fs=[pool.submit(search,t,engine,net,out,a.watchdog_seconds,es) for t in tasks]
            for f in concurrent.futures.as_completed(fs):
                g=f.result();m["completed"]+=1;m["nodes"]+=g["nodes"]
                print(f'{m["completed"]}/{len(tasks)} {g["task_id"][:12]} {g["checkpoints"]}',flush=True)
                (out/"manifest.json").write_bytes(canonical(m))
        require(m["completed"]==len(tasks),"Incomplete grading");m["status"]="completed"
    except BaseException as e:m.update(status="failed",error=str(e));raise
    finally:
        (out/"manifest.json").write_bytes(canonical(m))
        print("Evidence archive:",shutil.make_archive(str(out.parent/(out.name+"-referee-results")),"zip",out),flush=True)
if __name__=="__main__":main()
