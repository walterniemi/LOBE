"""Read-only live competitive scoreboard; optional review STOP at final game.

External observer: no imports from runner, no change to its frozen inputs.
Only accepted receipts count. --stop-reviews-at-end writes reviews/STOP
after every scheduled game has an accepted receipt. No engines launched.
"""
import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import time


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def say(msg):
    print(f"{datetime.now():%H:%M:%S} | {msg}",flush=True)


def scan(study,tasks):
    accepted,active,failed={},{},{}
    for tid,t in tasks.items():
        d=study/"games"/tid
        for a in sorted(d.glob("attempt-*")):
            f=a/"accepted.json"
            status=a/"attempt-status.json"
            if f.is_file():
                r=load(f)
                g=r["game"]
                if r["task"]!=t or g["variant"]!=t["variant"] or g["white"]!=(t["color"]=="white"):
                    raise ValueError("receipt task mismatch: "+tid)
                if tid in accepted or g["points"] not in (0,.5,1):
                    raise ValueError("duplicate or invalid receipt: "+tid)
                accepted[tid]=r
            elif status.is_file():
                s=load(status)
                # Acceptance might have appeared between the two checks.
                if s.get("status")=="failed":
                    failed[str(a)]=(tid,s.get("error","unknown error"))
            elif (a/"command.json").is_file():
                active[str(a)]=tid
    return accepted,active,failed


def board(accepted,variants,total,active,study):
    say(f"SCOREBOARD | {len(accepted)}/{total} accepted | {len(active)} pending game attempts")
    for v in variants:
        games=[r["game"] for r in accepted.values() if r["task"]["variant"]==v]
        c=Counter(g["points"] for g in games)
        n=len(games)
        score=sum(g["points"] for g in games)/n if n else None
        elo=400*math.log10(score/(1-score)) if score is not None and 0<score<1 else None
        score_str=f"{score:.1%}" if score is not None else "n/a"
        elo_str=f"{elo:+.1f}" if elo is not None else "n/a"
        say(f"  {v:16} {n:2}/40 | W/D/L {c[1]}/{c[.5]}/{c[0]} | {score_str} | Elo* {elo_str}")
    reviewed=0
    for tid in accepted:
        f=study/"reviews"/tid/"status.json"
        if f.is_file() and load(f).get("complete"):
            reviewed+=1
    say(f"  Reviewed {reviewed}/{len(accepted)} | Elo* descriptive only")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path,required=True)
    p.add_argument("--stop-reviews-at-end",action="store_true")
    p.add_argument("--interval",type=float,default=2)
    a=p.parse_args()
    if a.interval<.5:
        p.error("interval must be >= 0.5 seconds")
    study=a.study.resolve(strict=True)
    plan=load(study/"plan.json")
    if plan["inputs"]["schema"]!="qrel-generation2-individual-v1":
        p.error("not a Generation II individual-game study")
    tasks={t["id"]:t for t in plan["tasks"]}
    if len(tasks)!=len(plan["tasks"]) or not tasks:
        p.error("invalid frozen task IDs")
    variants=plan["inputs"]["variants"]
    lock=study.parent/"runs"/".active.lock"
    accepted,active,failed=scan(study,tasks)
    seen=set(accepted)
    started=set(active)
    failures=set()
    say("LIVE COMPETITION | accepted receipts, not review position messages")
    for tid in sorted(active.values()):
        say("IN PROGRESS "+tid)
    board(accepted,variants,len(tasks),active,study)
    last=time.monotonic()
    while True:
        if len(accepted)==len(tasks):
            if a.stop_reviews_at_end:
                d=study/"reviews"
                d.mkdir(exist_ok=True)
                (d/"STOP").touch(exist_ok=True)
                say("ALL GAMES ACCEPTED | review STOP created; current searches checkpoint before ZIP")
            else:
                say("ALL GAMES ACCEPTED")
            return
        if not lock.exists():
            say("Runner lock absent; batch ended or not running. Reopen observer on next batch.")
            return
        time.sleep(a.interval)
        accepted,active,failed=scan(study,tasks)
        for path in sorted(set(active)-started):
            say("GAME START "+active[path])
        started.update(active)
        for tid in sorted(set(accepted)-seen,key=lambda x:(accepted[x]["accepted_ns"],x)):
            r=accepted[tid]
            g=r["game"]
            outcome={1:"WIN",.5:"DRAW",0:"LOSS"}[g["points"]]
            say(f"GAME END {tid} | {g['result']} | {outcome} | {g['plies']} plies | {g['cause']}")
        for path in sorted(set(failed)-failures):
            tid,error=failed[path]
            say(f"FAILED {tid} | {error}")
        failures.update(failed)
        if set(accepted)!=seen or time.monotonic()-last>=15:
            board(accepted,variants,len(tasks),active,study)
            last=time.monotonic()
        seen=set(accepted)


if __name__=="__main__":
    main()
