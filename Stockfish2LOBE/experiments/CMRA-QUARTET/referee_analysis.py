#!/usr/bin/env python3
"""Offline forced-candidate comparisons; never part of competitive move selection."""
import argparse
import json
from pathlib import Path
import random
import chess
import chess.engine
from build import BASE, NET, NET_SHA, sha

def analyze(exe, board, move, budget, timeout):
    with chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=timeout) as e:
        e.configure({"Threads":1,"Hash":32,"EvalFile":str(exe.parent/NET),
                     "SyzygyProbeLimit":0,"Skill Level":20,"UCI_LimitStrength":False})
        info=e.analyse(board,chess.engine.Limit(nodes=budget),root_moves=[move],info=chess.engine.INFO_ALL)
    score=info.get("score");s=score.pov(board.turn) if score is not None else None
    return {"uci":move.uci(),"budget":budget,"depth":info.get("depth"),"nodes":info.get("nodes"),
            "cp":s.score() if s is not None else None,"mate":s.mate() if s is not None else None,
            "bound":bool(info.get("upperbound") or info.get("lowerbound")),
            "pv":[x.uci() for x in info.get("pv",[])]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--positions",type=Path,required=True,help="JSONL rows with fen, control, variant UCI moves")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timeout",type=float,default=120)
    a=p.parse_args()
    if a.out.exists():p.error("New output required")
    mp=a.build.resolve()/"build-manifest.json";m=json.loads(mp.read_text())
    if m["status"]!="verified_builds" or m["source"]!=BASE or m["network_sha256"]!=NET_SHA:raise RuntimeError("Invalid referee build")
    asset=m["builds"]["CONTROL"];exe=(a.build.resolve()/asset["executable"]).resolve()
    if sha(exe)!=asset["sha256"] or sha(exe.parent/NET)!=NET_SHA:raise RuntimeError("Changed referee assets")
    rows=[json.loads(x) for x in a.positions.read_text().splitlines() if x.strip()]
    # Validate every row before starting any search.
    fixtures=[]
    for r in rows:
        b=chess.Board(r["fen"]);moves=[chess.Move.from_uci(r[k]) for k in ("control","variant")]
        if not b.is_valid() or any(x not in b.legal_moves for x in moves):raise ValueError("Invalid board/candidate")
        fixtures.append((r,b,moves))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    rng=random.Random(20261204)
    with a.out.open("x",encoding="utf8") as f:
        for i,(r,b,moves) in enumerate(fixtures):
            for budget in (1000000,5000000):
                pair={}
                if moves[0]==moves[1]:
                    x=analyze(exe,b,moves[0],budget,a.timeout);pair={"control":x,"variant":x}
                else:
                    order=[0,1];rng.shuffle(order)
                    for j in order:pair[("control","variant")[j]]=analyze(exe,b,moves[j],budget,a.timeout)
                c,v=pair["control"],pair["variant"]
                qualified=all(x["cp"] is not None and not x["bound"] and x["depth"] is not None and x["nodes"] is not None for x in pair.values()) and c["depth"]==v["depth"]
                row={"index":i,"input":r,"referee_sha256":asset["sha256"],"network_sha256":NET_SHA,
                     "budget":budget,"scores":pair,"qualified_same_depth":qualified,
                     "delta_cp":v["cp"]-c["cp"] if qualified else None}
                f.write(json.dumps(row)+"\n");f.flush()
                print(i,budget,"qualified",qualified,"delta",row["delta_cp"],flush=True)

if __name__=="__main__":main()
