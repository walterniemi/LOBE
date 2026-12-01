"""N010: recover statically evaluable continuation positions from saved forced PVs.

Offline planning costs zero new engine nodes. Actual leaf labels require explicit
execution and independent teacher searches from the leaf, NOT inherited root CP.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys

from common import (archive_groups, board_key, exact, jsonl, lock_results,
                    require_assets, save, sha)
import chess
import chess.engine
from benchmark_runner import analyse, replay
from recover import configure
from networks import static_eval
from smallnet import SmallNet

MAX_PLIES=6
TIERS=(200000,1000000)


def quiet_leaf(board, pv, max_plies=MAX_PLIES):
    """First non-check, nonterminal position after an initially checking move.

    Require the next recorded PV move to be quiet, if present. This is a
    heuristic for a settled continuation, not proof of tactical quietness.
    Validate the entire supplied PV before accepting any prefix.
    """
    if not pv or max_plies<2:
        return None
    b=board.copy()
    parsed=[]
    for uci in pv:
        if b.is_game_over():
            raise ValueError("PV continues past terminal position")
        m=b.parse_uci(uci)
        if m not in b.legal_moves:
            raise ValueError("Illegal PV move")
        parsed.append(m)
        b.push(m)
    b=board.copy()
    if not b.gives_check(parsed[0]):
        return None
    for i,m in enumerate(parsed[:max_plies],1):
        b.push(m)
        if b.is_game_over():
            return None
        if i<2 or b.is_check() or i>=len(parsed):
            continue
        nxt=parsed[i]
        if not (b.is_capture(nxt) or b.gives_check(nxt) or nxt.promotion):
            return i,b
    return None


def report_pv(group,move):
    forced=group.get("deep",{}).get("forced",{}).get(move,{})
    report=forced.get("checkpoints",{}).get("30",{})
    if report.get("status")=="cp" and report["report"].get("pv"):
        return "D30",report["report"]["pv"]
    for t in (1000000,200000,50000):
        r=group["tiers"][str(t)].get(move,{})
        # Even a bounded score can nominate a legal continuation; it is not a label.
        if r.get("score_reported") and r.get("pv"):
            return str(t),r["pv"]
    return None,[]


def nominate(groups, all_roots):
    seen={board_key(r["fen"]) for r in all_roots}
    leaves=[]
    counts=Counter()
    for g in groups:
        root=g["root"]
        board=replay(root)
        for move,child in sorted(g["children"].items()):
            counts["children"]+=1
            if child["small_static_child_stm"]["status"]!="in_check":
                continue
            counts["checking_children"]+=1
            cb=board.copy()
            cb.push(cb.parse_uci(move))
            if not cb.is_check() or cb.fen()!=child["child_fen"]:
                raise ValueError("Checking child identity mismatch")
            tier,pv=report_pv(g,move)
            if not pv or pv[0]!=move:
                counts["missing_pv"]+=1
                continue
            hit=quiet_leaf(board,pv)
            if hit is None:
                counts["no_settled_leaf"]+=1
                continue
            n,b=hit
            key=board_key(b.fen())
            if key in seen:
                counts["duplicate_board"]+=1
                continue
            seen.add(key)
            row=dict(id=f"{root['id']}-leaf-{move}",game=root["game"],
                     group=root["group"],root_fen=root["root_fen"],
                     history=[*root["history"],*pv[:n]],fen=b.fen(),
                     source_root=root["id"],source_move=move,
                     source_tier=tier,source_pv=pv,leaf_plies=n,
                     material_bucket=(len(b.piece_map())-1)//4,
                     parent_turn=board.turn,leaf_turn=b.turn,
                     source_audit=root["deep_audit"],
                     use="development_only")
            replay(row)
            leaves.append(row)
            counts["nominated"]+=1
    return leaves,dict(counts)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--label",action="store_true",help="Explicit opt-in to new leaf teacher searches")
    p.add_argument("--max-new",type=int,choices=range(1,9),default=4)
    for arg in ("full","full-net","small","small-net"):
        p.add_argument("--"+arg,type=Path)
    a=p.parse_args()
    manifest,roots,groups=archive_groups(a.archive)
    leaves,counts=nominate(groups,roots)
    meta=dict(schema="n010-leaves-v1",archive_sha256=sha(a.archive),
              source_manifest=manifest,roots_observed=len(groups),counts=counts,
              tiers=list(TIERS),max_plies=MAX_PLIES,
              label_rule="independent leaf STM CP; both unbounded, drift<=50cp (provisional)",
              limitation="PV-selected noncheck positions are development examples, not independent confirmation.")
    a.out.mkdir(parents=True,exist_ok=True)
    mp=a.out/"manifest.json"
    rp=a.out/"leaves.jsonl"
    raw="".join(json.dumps(r,sort_keys=True)+"\n" for r in leaves)
    if mp.exists():
        if json.loads(mp.read_text())!=meta or rp.read_text()!=raw:
            p.error("Output belongs to a different frozen archive")
    else:
        if rp.exists() or list(a.out.glob("leaf-*.json")):
            p.error("Existing records without manifest")
        rp.write_text(raw,encoding="utf8")
        save(mp,meta)
    print(json.dumps(counts,indent=2),flush=True)
    if not a.label:
        print("Offline plan complete; no engine searches.")
        return
    if any(getattr(a,k) is None for k in ("full","full_net","small","small_net")):
        p.error("--label requires all four frozen engine/network paths")
    require_assets(a.full,a.full_net,a.small,a.small_net,manifest["small_sha256"])
    lock=lock_results()
    try:
        model=SmallNet(a.small_net.read_bytes())
        todo=[(i,r) for i,r in enumerate(leaves) if not (a.out/f"leaf-{i:03}.json").exists()]
        with ExitStack() as stack:
            if todo:
                teacher=configure(stack,a.full,a.full_net)
            for i,row in todo[:a.max_new]:
                board=replay(row)
                static=static_eval(a.small,a.small_net,board)
                bucket,_,raw_value=model.features(board)
                if (static["status"]!="ok" or static["raw_stm_units"]!=raw_value
                        or bucket!=row["material_bucket"]):
                    raise ValueError("Leaf native/Python static parity failed")
                scores={str(t):analyse(teacher,board,chess.engine.Limit(nodes=t),iterations=True)
                        for t in TIERS}
                x,y=(exact(scores[str(t)]) for t in TIERS)
                drift=None if x is None or y is None else abs(x-y)
                qualified=y if drift is not None and drift<=50 else None
                save(a.out/f"leaf-{i:03}.json",dict(position=row,static_leaf_stm=static,
                     scores_leaf_stm=scores,drift_cp=drift,provisional_target_leaf_stm_cp=qualified,
                     provisional_target_parent_cp=None if qualified is None else
                        qualified if row["parent_turn"]==row["leaf_turn"] else -qualified))
                print("Labeled",row["id"],flush=True)
        labels=[]
        for i,row in enumerate(leaves):
            f=a.out/f"leaf-{i:03}.json"
            if f.exists():
                record=json.loads(f.read_text())
                if record["position"]!=row:
                    raise ValueError("Cached leaf identity mismatch")
                labels.append(record)
        save(a.out/"summary.json",dict(nominated=len(leaves),labeled=len(labels),
             provisional=sum(r["provisional_target_leaf_stm_cp"] is not None for r in labels),
             nodes=sum(s["nodes"] for r in labels for s in r["scores_leaf_stm"].values()),
             note="No root target transferred to a descendant; no network training performed."))
    finally:
        lock.rmdir()


if __name__=="__main__":
    main()
