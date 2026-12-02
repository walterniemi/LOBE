"""Export full-history positions from reviewed Generation II games.
No D30 engine calls. These are D15-screened actual-move vs referee candidates,
NOT matched stock-engine move choices or causal attribution.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import chess
import chess.pgn
import build_generation2 as b
import run_generation2 as r
from types import SimpleNamespace


def records(j,review_path):
    data=b.load(review_path)
    with Path(j["pgn"]).open(encoding="utf-8-sig") as f:
        game=chess.pgn.read_game(f)
    if game is None or game.errors or b.sha(Path(j["pgn"]))!=j["sha256"]:
        raise ValueError("review PGN identity mismatch")
    board=game.board()
    root=board.fen()
    history=[]
    if len(data["grades"])!=j["plies"] or len(data["moves"])!=j["plies"]:
        raise ValueError("review length mismatch")
    for i,m in enumerate(game.mainline_moves()):
        rec=data["grades"][i]
        saved=data["moves"][i]
        if saved["uci"]!=m.uci() or saved["beforeFen"]!=board.fen(en_passant="fen"):
            raise ValueError("review position mismatch")
        if rec:
            best=rec.get("bestUci")
            if best and best!=m.uci() and chess.Move.from_uci(best) in board.legal_moves:
                # Select surprising/inferior actual moves and preserve both
                # candidates. Greats normally equal the D15 best and are not
                # useful for this particular two-candidate export.
                grade=rec.get("grade")
                raw=rec.get("rawCpChange")
                if grade in ("mistake","blunder","inaccuracy") or (isinstance(raw,(int,float)) and raw>=75):
                    pid=f"{j['id']}-p{i+1:04d}"
                    yield dict(id=pid,root_fen=root,history=list(history),fen=board.fen(),
                               source=dict(game=j["id"],pgn_sha256=j["sha256"],review_sha256=b.sha(review_path),
                                           ply=i+1,variant=j["variant"],round=j["round"],
                                           player=j["variant"] if saved["side"]==j["color"] else "Stockfish19",
                                           mover=saved["side"],grade=grade,raw_cp_change=raw),
                               candidates=[m.uci(),best],
                               candidate_roles=["actual_played","D15_free_root_preferred"])
        if m not in board.legal_moves:
            raise ValueError("illegal move")
        board.push(m)
        history.append(m.uci())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path,default=b.ARENA/"qrel-generation2-study-v1")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--per-variant",type=int,default=4)
    a=p.parse_args()
    if not 1<=a.per_variant<=20:
        p.error("per-variant 1..20")
    study=a.study.resolve(strict=True)
    plan=b.load(study/"plan.json")
    done=r.scan(SimpleNamespace(out=study),plan)
    pool=defaultdict(list)
    for j in done.values():
        d=study/"reviews"/j["id"]
        status=d/"status.json"
        if not status.exists():
            continue
        s=b.load(status)
        if s["job"]!=j or not s["complete"] or s["qualified"]!=s["total"]:
            continue
        for row in records(j,d/"review.json"):
            pool[j["variant"]].append(row)
    rows=[]
    for v in plan["inputs"]["variants"]:
        # Deterministic severity ranking and one position per game.
        selected=set()
        for row in sorted(pool[v],key=lambda x:(-abs(x["source"]["raw_cp_change"] or 0),x["id"])):
            gid=row["source"]["game"]
            if gid in selected:
                continue
            selected.add(gid)
            rows.append(row)
            if len(selected)>=a.per_variant:
                break
    if not rows:
        raise ValueError("no fully qualified candidate reviews yet")
    out=a.out.resolve()
    b.outside(out,b.ROOT)
    b.outside(out,study)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,allow_nan=False)+"\n")
    print(f"{len(rows)} full-history positions exported; no engine launched: {out}")
    print("F004 candidate argument pairs:")
    for row in rows:
        print(" ".join(f"--candidate {row['id']} {uci}" for uci in row["candidates"]))

if __name__=="__main__":
    main()
