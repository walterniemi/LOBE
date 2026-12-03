#!/usr/bin/env python3
"""S019-I: bounded root decision traces and exact fixed-node behavioral gates."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
import time

spec = importlib.util.spec_from_file_location(
    "s016_helpers", Path(__file__).resolve().parent.parent / "S016-RFC" / "run_econ.py")
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
FLAGS = {"S000": "", "OFF": "", "OBS": "-DLOBE_SCR_OBSERVE"}
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
BUDGETS = (25000, 50000, 100000, 200000, 500000)

def records(text, kind):
    rows = []
    for line in text.splitlines():
        if line.startswith("LOBE_SCR_" + kind + " "):
            fields = {}
            for item in line.split()[1:]:
                k, v = item.split("=", 1)
                if k in fields:
                    raise ValueError("duplicate trace field")
                fields[k] = int(v) if re.fullmatch(r"-?\d+", v) else v
            rows.append(fields)
    return rows

def audit(text, best, legal):
    summaries = records(text, "SUMMARY")
    if len(summaries) != 1:
        raise ValueError("expected one diagnostic summary per root")
    s = summaries[0]
    if s["dropped"] or s["best"] != best:
        raise ValueError("trace overflow or final move mismatch")
    attempts = records(text, "ATTEMPT")
    visits = records(text, "VISIT")
    iterations = records(text, "ITER")
    if [len(visits),len(attempts),len(iterations)] != [s["visits"],s["attempts"],s["iterations"]]:
        raise ValueError("trace record count mismatch")
    if not attempts or not visits or not iterations:
        raise ValueError("empty trace")
    if [a["id"] for a in attempts] != list(range(1,len(attempts)+1)):
        raise ValueError("attempt identity mismatch")
    for a in attempts:
        if not 0 <= a["before"] <= a["after"] <= s["nodes"] or a["leader"] not in legal:
            raise ValueError("invalid attempt")
    by_depth = {}
    for it in iterations:
        if it["iteration"] in by_depth or it["leader"] not in legal or not 0 <= it["nodes"] <= s["nodes"]:
            raise ValueError("invalid iteration")
        by_depth[it["iteration"]] = it
    evidence = {}
    first = {}
    rejected = 0
    rejected_supported = 0
    next_depth = iter(sorted(by_depth))
    pending = next(next_depth, None)
    last_before = 0
    def entry(m):
        return evidence.setdefault(m, dict(leaders=0,rejections=0,visits=0,last_support=0,last_reject=0,effort=0))
    for v in visits:
        m = v["move"]
        a = attempts[v["attempt"]-1]
        if v["attempt"] < 1 or m not in legal or v["iteration"] != a["iteration"]:
            raise ValueError("invalid visit identity")
        if not a["before"] <= v["before"] <= v["before"]+v["cost"] <= a["after"] or v["before"] < last_before:
            raise ValueError("invalid visit node span")
        last_before = v["before"]
        if not 0 <= v["reduced_nodes"] <= v["cost"]:
            raise ValueError("invalid reduced-search cost")
        while pending is not None and pending < v["iteration"]:
            it = by_depth[pending]
            if it["qualified"]:
                e = entry(it["leader"])
                if pending > e["last_support"]:
                    e["leaders"] += 1
                    e["last_support"] = pending
            pending = next(next_depth,None)
        e = entry(m)
        for trace_key, key in (("prior_leaders","leaders"),("prior_rejections","rejections"),
                               ("prior_visits","visits"),("last_support","last_support"),
                               ("last_reject","last_reject"),("prior_effort","effort")):
            if v[trace_key] != e[key]:
                raise ValueError("candidate evidence lifecycle mismatch")
        r = bool(v["complete"] and v["lmr"] and v["reduced_complete"] and
                 v["reduced"] < v["nominal"] and v["reduced_value"] <= v["alpha"])
        if int(r) != v["rejected"]:
            raise ValueError("rejection predicate mismatch")
        if v["complete"]:
            first.setdefault(m,v["before"]+v["cost"])
            e["visits"] += 1
            e["effort"] += v["cost"]
            if r:
                rejected += 1
                rejected_supported += bool(e["leaders"])
                e["rejections"] += 1
                e["last_reject"] = v["iteration"]
    while pending is not None:
        it = by_depth[pending]
        if it["qualified"]:
            e = entry(it["leader"])
            if pending > e["last_support"]:
                e["leaders"] += 1
                e["last_support"] = pending
        pending = next(next_depth,None)
    if len(evidence) != s["candidates"]:
        raise ValueError("candidate count mismatch")
    return dict(summary=s, attempts=attempts, visits=visits, iterations=iterations,
                first_completed_visit=first, reduced_rejections=rejected,
                previously_supported_rejections=rejected_supported)

def position_command(row):
    import chess
    board = chess.Board(row["root_fen"])
    if not board.is_valid():
        raise ValueError("invalid initial board")
    for move in row["history"]:
        board.push_uci(move)
    if not board.is_valid() or board.fen()!=row["fen"] or board.is_game_over():
        raise ValueError(f"history mismatch or terminal position: {row['id']}")
    command = "position fen " + row["root_fen"]
    if row["history"]:
        command += " moves " + " ".join(row["history"])
    return command, {board.uci(m) for m in board.legal_moves}

def search(exe, command, budget, hash_mib, log, err, timeout, env=None):
    """Fresh process for every budget; stdout drained asynchronously, stderr to disk."""
    deadline = time.monotonic()+timeout
    q = queue.Queue()
    with err.open("w",encoding="utf-8") as ef, log.open("w",encoding="utf-8") as lf:
        proc = subprocess.Popen([str(exe)], cwd=exe.parent, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=ef,env=env,text=True,encoding="utf-8",errors="replace",bufsize=1)
        def read():
            try:
                for line in proc.stdout:
                    q.put(line.rstrip("\r\n"))
            finally:
                q.put(None)
        reader=threading.Thread(target=read,daemon=True)
        reader.start()
        def send(line):
            proc.stdin.write(line+"\n")
            proc.stdin.flush()
        def until(prefix):
            lines=[]
            while True:
                left=deadline-time.monotonic()
                if left<=0:
                    raise TimeoutError(str(log))
                line=q.get(timeout=left)
                if line is None:
                    raise RuntimeError(f"Engine exited before {prefix}: {log}")
                lf.write(line+"\n"); lf.flush()
                lines.append(line)
                if line.startswith(prefix):
                    return lines
        try:
            send("uci"); until("uciok")
            for name,value in (("Threads",1),("Hash",hash_mib),("MultiPV",1),("Skill Level",20),
                               ("UCI_LimitStrength","false"),("UCI_Chess960","false"),
                               ("SyzygyProbeLimit",0),("EvalFile",h.NET)):
                send(f"setoption name {name} value {value}")
            send("ucinewgame"); send("isready"); until("readyok")
            send(command); send(f"go nodes {budget}")
            lines=until("bestmove ")
            send("quit")
            if proc.wait(timeout=max(1,deadline-time.monotonic())):
                raise RuntimeError("engine returned nonzero")
            scored=[re.sub(r"\b(?:time|nps)\s+\d+\s*","",x).strip() for x in lines
                    if x.startswith("info depth ") and " score " in x]
            if not scored:
                raise ValueError(f"no scored UCI records: {log}")
            return {"bestmove":lines[-1],"infos":scored}
        finally:
            if proc.poll() is None:
                proc.kill(); proc.wait()
            reader.join(timeout=2)
            proc.stdin.close(); proc.stdout.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--net",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--positions",type=Path,default=h.ROOT/"research/engine/experiments/E010/discovery.jsonl")
    p.add_argument("--limit",type=int,default=12)
    p.add_argument("--budgets",nargs="+",type=int,default=list(BUDGETS))
    p.add_argument("--make",default="make")
    p.add_argument("--arch",default="native")
    p.add_argument("--hash",type=int,default=32)
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--timeout",type=int,default=1800)
    a=p.parse_args()
    if not 1<=a.limit<=24 or min(a.jobs,a.hash,a.timeout)<1 or not 1<=len(a.budgets)<=5 or any(n not in BUDGETS for n in a.budgets) or len(set(a.budgets))!=len(a.budgets):
        p.error("Use 1–24 roots and unique budgets from 25K/50K/100K/200K/500K")
    net,out=a.net.resolve(),a.out.resolve()
    if not net.is_file() or h.sha(net)!=NET_SHA:
        p.error("missing or incorrect full pinned network SHA-256")
    if out==h.ROOT or h.ROOT in out.parents or out.exists():
        p.error("--out must be a new directory outside LOBE")
    raw=a.positions.read_bytes()
    rows=[json.loads(line) for line in raw.splitlines() if line.strip()][:a.limit]
    if not rows or len({r["id"] for r in rows})!=len(rows):
        p.error("empty or duplicate-ID corpus")
    positions=[(row,*position_command(row)) for row in rows]
    head=h.git("rev-parse","HEAD").decode().strip()
    h.git("cat-file","-e",head+":"+h.PREFIX+"/src/lobe_decision_trace.h")
    out.mkdir(parents=True)
    logs=out/"logs"; logs.mkdir()
    meta={"status":"started","source":head,"baseline":h.PIN,"net_sha256":NET_SHA,
          "corpus_sha256":hashlib.sha256(raw).hexdigest(),"cohort":"development unless independently established otherwise",
          "positions":[r["id"] for r in rows],"budgets":a.budgets,"flags":FLAGS,"arch":a.arch,
          "hash_mib":a.hash,"threads":1,"builds":{},"gates":{},"roots":[]}
    (logs/"positions.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    def save():
        (logs/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    save()
    try:
        binaries={}
        for name,flags in FLAGS.items():
            d=out/name; d.mkdir()
            rev=h.PIN if name=="S000" else head
            h.unpack(rev,d)
            src=d/h.PREFIX/"src"
            shutil.copy2(net,src/h.NET)
            cmd=[a.make,f"-j{a.jobs}","build",f"ARCH={a.arch}",f"EXTRACXXFLAGS={flags}"]
            print("Building",name,flush=True)
            h.run(cmd,src,logs/f"{name}-build.log",a.timeout)
            if h.sha(src/h.NET)!=NET_SHA:
                raise RuntimeError("NNUE changed during build")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            binaries[name]=exe
            meta["builds"][name]={"revision":rev,"sha256":h.sha(exe),"command":cmd}
            save()
        perft=None
        for name,exe in binaries.items():
            log=logs/f"{name}-perft.log"
            h.run([str(exe),"go","perft","4"],exe.parent,log,a.timeout)
            text=log.read_text(errors="replace")
            moves=sorted(re.findall(r"^([a-h][1-8][a-h][1-8][qrbn]?):\s*(\d+)\s*$",text,re.M))
            if len(moves)!=20 or sum(int(n) for _,n in moves)!=197281 or not re.search(r"Nodes searched:\s*197281\b",text):
                raise RuntimeError(f"perft failed: {log}")
            if perft is None: perft=moves
            elif moves!=perft: raise RuntimeError(f"perft split mismatch: {log}")
        for label,args in {"D13":[str(a.hash),"1","13","default","depth"],
                           "N100K":[str(a.hash),"1","100000","default","nodes"]}.items():
            control=None
            for name,exe in binaries.items():
                log=logs/f"{name}-{label}.log"
                h.run([str(exe),"bench",*args],exe.parent,log,a.timeout)
                result=h.signature(log)
                if control is None: control=result
                else: h.compare(control,result,name+" "+label)
                meta["gates"][name+"-"+label]={k:result[k] for k in ("nodes","ms","nps")}
                save()
        candidates={}
        for idx,(row,command,legal) in enumerate(positions):
            pid=row["id"]; candidates[pid]=set()
            for budget in sorted(a.budgets):
                control=None
                for name,exe in binaries.items():
                    stem=f"r{idx:02}-{budget}-{name}"
                    print(pid,budget,name,flush=True)
                    result=search(exe,command,budget,a.hash,logs/(stem+".uci.txt"),logs/(stem+".stderr.txt"),a.timeout)
                    best=result["bestmove"].split()[1]
                    if best not in legal: raise ValueError("illegal bestmove")
                    if control is None: control=result
                    elif control!=result: raise RuntimeError(f"root signature mismatch: {stem}")
                    if name=="OBS":
                        diag=audit((logs/(stem+".stderr.txt")).read_text(errors="replace"),best,legal)
                        (logs/(stem+".json")).write_text(json.dumps(diag,indent=2),encoding="utf-8")
                        candidates[pid].add(best)
                        candidates[pid].update(it["leader"] for it in diag["iterations"] if it["qualified"])
                        meta["roots"].append(dict(id=pid,budget=budget,best=best,
                            actual_nodes_obs=diag["summary"]["nodes"],
                            visits=diag["summary"]["visits"],rejections=diag["reduced_rejections"],
                            supported_rejections=diag["previously_supported_rejections"],
                            trace=stem+".json"))
                        save()
        (logs/"grade_candidates.json").write_text(json.dumps({k:sorted(v) for k,v in candidates.items()},indent=2),encoding="utf-8")
        meta["status"]="completed"
    except BaseException as e:
        meta["status"]="failed"; meta["error"]=str(e)
        raise
    finally:
        save()
        print("Evidence archive:",shutil.make_archive(str(out/"S019-SCR-observatory-results"),"zip",logs),flush=True)

if __name__=="__main__":
    main()
