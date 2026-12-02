"""OTA Stage 2A: eight archived games, independent Stockfish19 D30 MultiPV1.
Read-only source archive; no tournament, training, or engine changes.
"""
import argparse
import concurrent.futures as cf
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARENA = ROOT.parent / "LOBE-Arena"
sys.path.insert(0, str(HERE.parent / "game_review"))
import analyze_game as ag
import chess
import chess.engine

SCHEMA = "ota-stage2a-d30-multipv1-v1"
ARCHIVE_SHA = "cfa85417a554c7c8d74fe13b4d987f44b2acc7143d51457afe2d66e26af3b226"
BASE_COMMIT = "80713b33b683535267e05b507fbfc763ec030e7f"
COHORT = (
    ("15-StockfishC-black", 157),
    ("15-M448-ORIGINAL-black", 128),
    ("15-M448-SEVENTH-black", 238),
    ("15-QREL-FLOW-black", 198),
    ("39-QREL-FLOW-white", 123),
    ("39-QREL-FLOW-black", 158),
    ("39-StockfishC-black", 93),
    ("39-M448-SEVENTH-black", 105),
)
CORE = (
    ("OTA-CORE-01", "15-M448-ORIGINAL-black", 17, ["c7c6","d5c4"]),
    ("OTA-CORE-02", "15-StockfishC-black", 73, ["f8c8","c1g1","c1b1"]),
    ("OTA-CORE-03", "15-QREL-FLOW-black", 94, ["c3c1","c3c5"]),
    ("OTA-CORE-04", "39-QREL-FLOW-white", 2, ["a2a4","c3d5"]),
    ("OTA-CORE-05", "39-QREL-FLOW-black", 1, ["e8f7","d7d6"]),
    ("OTA-CORE-06", "39-QREL-FLOW-white", 21, ["e8d7","f8h6","f7g6"]),
    ("OTA-CORE-07", "39-QREL-FLOW-black", 113, ["c4c3","e3f3"]),
    ("OTA-CORE-08", "39-M448-SEVENTH-black", 27, ["d7b5","g6h6","a8c8"]),
    ("OTA-CORE-09", "39-QREL-FLOW-black", 112, ["f6f7","d2d1"]),
)
CHECKPOINTS = (15,18,20,22,24,26,28,30)
REF_SHA = "b03afe6164ef319259cd546969c74d72a012e4b2fd66bb6d3edf55731c8db718"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")

def read(path):
    return ag.load(path)

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    ag.save(path, value)

def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_bytes() == raw, "immutable evidence mismatch: "+str(path))
    else:
        tmp = path.with_suffix(path.suffix+".tmp")
        tmp.write_bytes(raw)
        tmp.replace(path)

def zjson(z, name):
    return json.loads(z.read(name))

def archive_inputs(a):
    require(ag.sha(a.archive) == ARCHIVE_SHA, "wrong Stage 1 ZIP hash")
    with zipfile.ZipFile(a.archive) as z:
        require(z.testzip() is None, "corrupt archive")
        plan = zjson(z, "ota_plan.json")
        p = plan["review_protocol"]
        require(p["referee"]["sha256"] == REF_SHA and p["network"]["sha256"] == NET_SHA,
                "Stage 1 referee identity changed")
        require((p["depth"],p["multipv"],p["hash_mib"]) == (15,2,16), "unexpected Stage 1 settings")
        games = []
        for gid, count in COHORT:
            prefix = "reviews/"+gid+"/"
            job = zjson(z, prefix+"job.json")
            status = zjson(z, prefix+"status.json")
            old = zjson(z, prefix+"review.json")
            pgn = z.read("pgn/"+gid+".pgn")
            require(job["session"] == p, gid+": session mismatch")
            require(status["complete"] and job["job"]["id"] == gid, gid+": incomplete or mismatched review")
            require(digest(pgn) == job["job"]["sha256"], gid+": PGN hash mismatch")
            require(len(old["positions"]) == count and len(old["moves"])+1 == count,
                    gid+": position count mismatch")
            # Replay original PGN using existing LOBE parser without touching Arena input.
            import tempfile
            with tempfile.TemporaryDirectory() as temp:
                f = Path(temp)/"game.pgn"
                f.write_bytes(pgn)
                data, boards = ag.game_data(f, 1)
            require(data["headers"] == old["headers"] and data["moves"] == old["moves"],
                    gid+": replay differs from archived move records")
            require(len(boards)==count, gid+": replay length mismatch")
            for i,b in enumerate(boards):
                checkpoint = zjson(z, prefix+f"position-{i:04d}.json")
                require(checkpoint == old["positions"][i] and checkpoint["qualified"] and
                        checkpoint["fen"] == b.fen(en_passant="fen"),
                        gid+f": invalid archived position {i}")
            seq = " ".join(m["uci"] for m in data["moves"]).encode()
            require(digest(seq)==job["job"]["move_sequence_sha256"],gid+": sequence hash mismatch")
            games.append(dict(id=gid, count=count, job=job["job"], data=data, boards=boards,
                              old=old, pgn=pgn, review_raw=z.read(prefix+"review.json"),
                              job_raw=z.read(prefix+"job.json"), status_raw=z.read(prefix+"status.json")))
        require(len({g["job"]["move_sequence_sha256"] for g in games})==8, "duplicate game sequence")
        gm = {g["id"]:g for g in games}
        for cid,gid,ply,choices in CORE:
            g = gm[gid]
            require(1 <= ply < g["count"], cid+": invalid played ply")
            b = g["boards"][ply-1]
            require(all(chess.Move.from_uci(u) in b.legal_moves for u in choices),
                    cid+": illegal candidate at frozen root")
            require(g["data"]["moves"][ply-1]["uci"] in choices, cid+": historical move absent")
        return plan, games

def validate_assets(a, stage1):
    p = stage1["review_protocol"]
    ref, net, cj = map(ag.ident, (a.referee,a.nnue,a.chess_js))
    book = ag.ident(a.chess_js.resolve().parent/"opening_book.8fa1135a.js")
    for item, old in ((ref,p["referee"]),(net,p["network"]),(cj,p["chess_js"]),(book,p["book"])):
        require(item["sha256"]==old["sha256"], "asset mismatch: "+item["path"])
    ev = Path(ref["path"]).parents[2]/"validated.json"
    require(ev.is_file() and read(ev)["id"]=="Stockfish19", "missing clean Stockfish19 validated.json")
    node = shutil.which(a.node)
    require(node is not None, "Node.js not found")
    js = HERE.parent/"game_review"/"review.js"
    # Existing adapter validates its pinned JS dependencies and master book.
    subprocess.run([node,str(js),cj["path"]],input='{"positions":[],"moves":[]}',
                   text=True,encoding="utf-8",capture_output=True,check=True,timeout=60)
    src = {str(f.relative_to(ROOT)):ag.sha(f) for f in
           [Path(__file__),HERE.parent/"game_review"/"analyze_game.py",js,
            HERE.parent/"game_review"/"provenance.json",
            HERE.parent/"game_review"/"vendor"/"move_classifier.js",
            HERE.parent/"game_review"/"vendor"/"game_score.js"]}
    return dict(referee=ref,network=net,chess_js=cj,book=book,validated=ag.ident(ev),
                node=ag.ident(Path(node)),sources=src)

def resource_check():
    logical = os.cpu_count() or 1
    require(logical >= 8, "eight logical CPUs required")
    available = None
    if sys.platform == "win32":
        import ctypes
        class Memory(ctypes.Structure):
            _fields_ = [("length",ctypes.c_ulong),("load",ctypes.c_ulong)] + [
                (n,ctypes.c_ulonglong) for n in
                ("total","available","total_page","avail_page","total_virtual","avail_virtual","extended")]
        m=Memory()
        m.length=ctypes.sizeof(m)
        require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)), "memory query failed")
        available=int(m.available)
    elif hasattr(os,"sysconf"):
        try:
            available=os.sysconf("SC_AVPHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")
        except (ValueError,OSError):
            pass
    if available is not None:
        require(available>=6*1024**3, "need at least 6 GiB currently available for eight 512 MiB hashes plus overhead")
    return dict(logical_cpus=logical,available_memory_bytes=available,
                hash_total_mib=4096,affinity="OS scheduling; no dedicated-core guarantee")

def make_plan(a, stage1, games, assets):
    return dict(schema=SCHEMA,base_commit=BASE_COMMIT,archive_sha256=ARCHIVE_SHA,
                stage1_plan=stage1,assets=assets,workers=8,games=8,depth=30,multipv=1,
                threads=1,hash_mib=512,node_cap=None,ponder=False,syzygy_probe_limit=0,
                position_mode="isolated FEN; fresh game state every search",
                checkpoints=list(CHECKPOINTS),special_badges="provisional only; no second-PV gap",
                cohort=[dict(id=g["id"],positions=g["count"],job=g["job"]) for g in games],
                core=[dict(id=i,game_id=g,played_ply=p,candidates=c) for i,g,p,c in CORE])

def pv_record(b,info):
    r=ag.pv_line(b,info,1)
    for k in ("seldepth","nps","hashfull","tbhits","time"):
        r[k]=info.get(k)
    wdl=info.get("wdl")
    if wdl is not None:
        w=wdl.pov(b.turn)
        r["wdl"]=[w.wins,w.draws,w.losses]
    else:
        r["wdl"]=None
    return r

def exact(r):
    return bool(r.get("uci") and not r.get("lowerbound") and not r.get("upperbound"))

def search(e, board):
    start=time.monotonic()
    fen=board.fen(en_passant="fen")
    if board.is_game_over():
        r=ag.analyze(e,board,type("Terminal",(),{})())
        return dict(r,trajectory=[],discovery={},elapsed_seconds=time.monotonic()-start)
    b=board.copy(stack=False)
    trace=[]
    events=[]
    # Distinct game token triggers ucinewgame, clearing hash and search state.
    with e.analysis(b,chess.engine.Limit(depth=30),multipv=1,game=object(),
                    info=chess.engine.INFO_ALL) as analysis:
        for info in analysis:
            if "score" in info and "depth" in info:
                trace.append(pv_record(b,info))
            elif info:
                # Unscored telemetry is retained without inventing missing scores.
                events.append({k:info[k] for k in ("depth","seldepth","nodes","nps","time","hashfull","tbhits","string") if k in info})
        result=analysis.wait()
    best=result.move.uci() if result.move else None
    # Require the final scored report, not an earlier attractive aspiration line.
    last=trace[-1] if trace else {}
    qualified=bool(last.get("depth")==30 and exact(last) and last.get("uci")==best)
    checks={}
    for d in CHECKPOINTS:
        rows=[r for r in trace if r["depth"]==d]
        checks[str(d)]=rows[-1] if rows and exact(rows[-1]) else None
    good=[r for r in trace if exact(r)]
    # First observed matching exact line and start of final uninterrupted preference.
    # Bound-only updates are excluded; not a proof of globally stable preference.
    first=next((r for r in good if r["uci"]==best),None) if qualified else None
    stable=None
    if qualified:
        for r in reversed(good):
            if r["uci"]!=best:
                break
            stable=r
    return dict(fen=fen,qualified=qualified,status="exact_depth" if qualified else "unqualified",
                depth=last.get("depth"),nodes=max([r.get("nodes") or 0 for r in trace+events] or [0]),
                pvs=[last] if last else [],bestmove=best,trajectory=trace,unscored_telemetry=events,
                depth_checkpoints=checks,discovery=dict(first=first,stable=stable),
                elapsed_seconds=time.monotonic()-start)

def checkpoint(g,folder,i,plan_sha):
    p=folder/f"position-{i:04d}.json"
    if not p.exists():
        return None
    r=read(p)
    require(r.get("plan_sha256")==plan_sha and r.get("game_id")==g["id"] and
            r.get("index")==i and r["fen"]==g["boards"][i].fen(en_passant="fen"),
            "checkpoint identity mismatch: "+str(p))
    return r

def classify(a,plan,g,positions):
    payload=dict(g["data"],positions=positions,greatChecks={},loser=g["old"]["loser"])
    r=subprocess.run([plan["assets"]["node"]["path"],str(HERE.parent/"game_review"/"review.js"),
                      plan["assets"]["chess_js"]["path"]],
                     input=json.dumps(payload),text=True,encoding="utf-8",capture_output=True,check=True,timeout=60)
    output=json.loads(r.stdout)
    output["warnings"].append("OTA D30 MultiPV1: second-best gaps unavailable; special annotations provisional, not D20 Great-verified. D15/D30 configuration differs in depth, hash and MultiPV.")
    return output

def worker(a,plan,g,plan_sha,stop):
    folder=a.out/"reviews"/g["id"]
    folder.mkdir(parents=True,exist_ok=True)
    positions=[checkpoint(g,folder,i,plan_sha) for i in range(g["count"])]
    pending=[i for i,r in enumerate(positions) if r is None or
             (a.retry_unqualified and not r["qualified"])]
    if pending and not stop.is_set() and not (a.out/"STOP").exists():
        exe=plan["assets"]["referee"]["path"]
        with chess.engine.SimpleEngine.popen_uci(exe,cwd=str(Path(exe).parent),timeout=60) as e:
            require(e.id.get("name")=="Stockfish 19", "unexpected UCI referee")
            options=dict(Threads=1,Hash=512,EvalFile=plan["assets"]["network"]["path"],
                         SyzygyProbeLimit=0,UCI_LimitStrength=False)
            if "UCI_ShowWDL" in e.options:
                options["UCI_ShowWDL"]=True
            e.configure(options)
            for i in pending:
                if stop.is_set() or (a.out/"STOP").exists():
                    break
                r=search(e,g["boards"][i])
                r.update(plan_sha256=plan_sha,game_id=g["id"],index=i)
                old=positions[i]
                if old is not None:
                    save(folder/"attempts"/f"position-{i:04d}-{stamp()}.json",old)
                save(folder/f"position-{i:04d}.json",r)
                positions[i]=r
                ag.say(f'{g["id"]} | {i+1}/{g["count"]} | {r["status"]} D{r["depth"]} | {r["nodes"]:,} nodes | {r["elapsed_seconds"]:.2f}s')
    return positions

def score_cp(r):
    if r and r.get("qualified") and r.get("pvs"):
        p=r["pvs"][0]
        return p["cp"] if p.get("mate") is None else None
    return None

def top(r):
    return r["pvs"][0] if r and r.get("qualified") and r.get("pvs") else {}

def parsed_comment(s):
    m=re.search(r"([+-]?(?:M\d+|\d+(?:\.\d+)?))/(\d+)\s+([\d.]+)s,\s*n=(\d+)",s)
    return dict(historical_score=m[1],historical_depth=int(m[2]),historical_seconds=float(m[3]),
                historical_nodes=int(m[4])) if m else {}

def report(a,plan,games,plan_sha,errors):
    all_rows=[]
    summaries=[]
    by_id={}
    for g in games:
        folder=a.out/"reviews"/g["id"]
        positions=[checkpoint(g,folder,i,plan_sha) for i in range(g["count"])]
        by_id[g["id"]]=positions
        attempted=sum(r is not None for r in positions)
        qualified=sum(bool(r and r["qualified"]) for r in positions)
        new=None
        try:
            new=classify(a,plan,g,positions)
            save(folder/"review_d30.json",dict(g["data"],positions=positions,**new))
        except Exception as exc:
            errors["classification:"+g["id"]]=repr(exc)
        old=g["old"]
        summary=dict(id=g["id"],result=g["job"]["result"],variant=g["job"]["variant"],
                     color=g["job"]["color"],points=g["job"]["points"],cause=g["job"]["cause"],
                     attempted=attempted,qualified=qualified,total=g["count"],
                     complete=qualified==g["count"],nodes=sum(r["nodes"] for r in positions if r),
                     elapsed_seconds=sum(r["elapsed_seconds"] for r in positions if r),
                     d15_nodes=sum(r["nodes"] for r in old["positions"]),
                     d15_accuracy=old["accuracy"],d30_accuracy=new.get("accuracy") if new else None,
                     d15_stats=old["stats"],d30_stats=new.get("stats") if new else None,
                     d15_phases=old["phases"],d30_phases=new.get("phases") if new else None,
                     d15_game_rating=old["gameRating"],d30_game_rating=new.get("gameRating") if new else None)
        save(folder/"status.json",summary)
        summaries.append(summary)
        rows=[]
        for i,m in enumerate(g["data"]["moves"]):
            before,after=positions[i:i+2]
            d15b,d15a=old["positions"][i:i+2]
            bcp,acp=score_cp(before),score_cp(after)
            b15,a15=score_cp(d15b),score_cp(d15a)
            oldgrade=old["grades"][i] or {}
            newgrade=(new["grades"][i] or {}) if new else {}
            first=(before or {}).get("discovery",{}).get("first") or {}
            stable=(before or {}).get("discovery",{}).get("stable") or {}
            row=dict(game_id=g["id"],played_ply=i+1,actual_mover=g["data"]["headers"]["White" if m["side"]=="white" else "Black"],
                     result=g["job"]["result"],**m,**parsed_comment(m["match_comment"]),
                     d15_before_score=top(d15b).get("score"),d15_after_score=top(d15a).get("score"),
                     d15_best=top(d15b).get("uci"),d15_nodes=d15b["nodes"],
                     d15_raw_deterioration_cp=b15+a15 if b15 is not None and a15 is not None else None,
                     d30_before_score=top(before).get("score"),d30_after_score=top(after).get("score"),
                     d30_best=top(before).get("uci"),d30_nodes=(before or {}).get("nodes"),
                     d30_before_qualified=bool(before and before["qualified"]),
                     d30_after_qualified=bool(after and after["qualified"]),
                     d30_raw_deterioration_cp=bcp+acp if bcp is not None and acp is not None else None,
                     d30_minus_d15_root_cp=bcp-b15 if bcp is not None and b15 is not None else None,
                     d15_grade=oldgrade.get("grade"),d30_grade=newgrade.get("grade"),
                     d15_special=oldgrade.get("special"),d30_special_provisional=newgrade.get("special"),
                     d30_rdd=first.get("depth"),d30_rdn=first.get("nodes"),
                     d30_stable_depth=stable.get("depth"),d30_stable_nodes=stable.get("nodes"))
            rows.append(row)
        all_rows.extend(rows)
        ranked=sorted([r for r in rows if r["d30_raw_deterioration_cp"] is not None],
                      key=lambda r:r["d30_raw_deterioration_cp"],reverse=True)
        save(folder/"outcome_diagnostics.json",dict(
            largest_deteriorations=ranked[:20],
            largest_apparent_improvements=list(reversed(ranked[-20:])),
            referee_move_reversals=[r for r in rows if r["d30_best"] and r["d15_best"]!=r["d30_best"]],
            note="Before/after estimates are screening indicators, not matched forced-move regret or causal proof."))
    save(a.out/"move_report.json",all_rows)
    fields=list(dict.fromkeys(k for r in all_rows for k in r))
    with (a.out/"move_report.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)
    gm={g["id"]:g for g in games}
    candidates=[]
    for cid,gid,ply,choices in CORE:
        g=gm[gid]
        b=g["boards"][ply-1]
        moves=[chess.Move.from_uci(u) for u in choices]
        require(all(m in b.legal_moves for m in moves),cid+": illegal shortlisted candidate")
        d30=by_id[gid][ply-1]
        candidates.append(dict(id=cid,game_id=gid,played_ply=ply,root_fen=g["boards"][0].fen(en_passant="fen"),
                               fen=b.fen(en_passant="fen"),history_uci=[m["uci"] for m in g["data"]["moves"][:ply-1]],
                               historical_move=g["data"]["moves"][ply-1],result=g["job"]["result"],
                               choices=[dict(uci=m.uci(),san=b.san(m)) for m in moves],
                               root_d15=g["old"]["positions"][ply-1],
                               successor_d15=g["old"]["positions"][ply],
                               root_d30=d30,successor_d30=by_id[gid][ply],
                               additional_d30_reference=top(d30).get("uci") if top(d30).get("uci") not in choices else None))
    save(a.out/"stage2b_candidates.json",dict(schema="ota-stage2b-input-v1",plan_sha256=plan_sha,candidates=candidates,
                                             note="No forced searches have been executed."))
    # Compare each experimental game with the same-opening StockfishC control
    # only when the actual starting root matches. The selected controls are Black.
    divergence=[]
    for g in games:
        ctrl=gm.get(g["id"][:2]+"-StockfishC-black")
        if not ctrl or ctrl is g or g["boards"][0].fen()!=ctrl["boards"][0].fen():
            continue
        pair=next(((i,x,y) for i,(x,y) in enumerate(zip(g["data"]["moves"],ctrl["data"]["moves"])) if x["uci"]!=y["uci"]),None)
        if pair:
            i,x,y=pair
            divergence.append(dict(game=g["id"],control=ctrl["id"],played_ply=i+1,experimental=x,control_move=y,
                                   same_named_color=g["job"]["color"]==ctrl["job"]["color"],
                                   note="First sequence divergence, not necessarily a decision by the experimental engine."))
    save(a.out/"first_divergences.json",divergence)
    status=dict(schema=SCHEMA,plan_sha256=plan_sha,expected_games=8,expected_positions=1200,
                attempted=sum(s["attempted"] for s in summaries),qualified=sum(s["qualified"] for s in summaries),
                completed_games=sum(s["complete"] for s in summaries),actual_nodes=sum(s["nodes"] for s in summaries),
                games=summaries,errors=errors,complete=all(s["complete"] for s in summaries) and not errors,
                limitations=["Selected forensic cohort, not Elo or unbiased strength sample.",
                             "D30 MultiPV1 vs D15 MultiPV2 differs in depth, hash and MultiPV.",
                             "Before/after evaluation differences are not same-root forced regret.",
                             "No second PV or verified Great gap is available in Stage 2A."])
    save(a.out/"summary.json",status)
    lines=["# OTA Stage 2A — D30 MultiPV1","",
           f'Qualified: {status["qualified"]}/1200; completed games: {status["completed_games"]}/8.',
           f'Actual nodes: {status["actual_nodes"]:,}.',"",
           "| Game | Result | Qualified | Nodes |","|---|---|---:|---:|"]
    for s in summaries:
        lines.append(f'| {s["id"]} | {s["result"]} | {s["qualified"]}/{s["total"]} | {s["nodes"]:,} |')
    lines+=["","## Limitations",*["- "+x for x in status["limitations"]]]
    (a.out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return status

def export(a):
    target=a.out.parent/("ota-stage2a-d30-mpv1-v1-"+stamp()+".zip")
    tmp=target.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(a.out.rglob("*")):
            if p.is_file() and p.name!="STOP" and not p.name.endswith(".tmp"):
                z.write(p,p.relative_to(a.out).as_posix())
    tmp.replace(target)
    ag.say("UPLOAD THIS ZIP: "+str(target))
    return target

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--stage",choices=["2a"],default="2a")
    p.add_argument("--workers",type=int,choices=[8],default=8)
    p.add_argument("--games",type=int,choices=[8],default=8)
    p.add_argument("--depth",type=int,choices=[30],default=30)
    p.add_argument("--multipv",type=int,choices=[1],default=1)
    p.add_argument("--hash-mib",type=int,choices=[512],default=512)
    p.add_argument("--referee",type=Path,default=ARENA/"m448-ablation-build/Stockfish19/stockfish/src/stockfish.exe")
    p.add_argument("--nnue",type=Path,default=ROOT/"research/engine/upstream/stockfish/src/nn-1a298aa575a0.nnue")
    p.add_argument("--chess-js",type=Path,default=ROOT.parent/"LobbyChess-Review-Source/static/js/chess.min.js")
    p.add_argument("--node",default="node")
    p.add_argument("--out",type=Path,default=ARENA/SCHEMA)
    p.add_argument("--retry-unqualified",action="store_true")
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--plan-only",action="store_true")
    modes.add_argument("--run",action="store_true")
    modes.add_argument("--export-only",action="store_true")
    a=p.parse_args()
    a.archive=a.archive.resolve(strict=True)
    a.out=a.out.resolve()
    require(a.out.parent==ARENA.resolve() and a.out.name.startswith("ota-stage2a-"),
            "output must be a separate ota-stage2a-* directory directly under LOBE-Arena")
    stage1,games=archive_inputs(a)
    assets=validate_assets(a,stage1)
    plan=make_plan(a,stage1,games,assets)
    ph=digest(json.dumps(plan,sort_keys=True,separators=(",",":")).encode())
    ag.say("OTA Stage 2A | 8 games | 1200 positions | D30 | MultiPV1 | 8 workers | no node cap")
    for g in games:
        ag.say(f'{g["id"]}: {g["count"]} positions, {g["job"]["result"]}')
    if not a.run and not a.export_only:
        ag.say(json.dumps(resource_check(),indent=2))
        ag.say("Plan SHA256: "+ph)
        ag.say("Preview only. No engine searches and no output changes.")
        return
    # Same shared Arena lock used by LOBE review jobs. No concurrent tournament.
    with ag.lock():
        a.out.mkdir(parents=True,exist_ok=True)
        manifest=a.out/"plan.json"
        if manifest.exists():
            require(read(manifest)==plan,"frozen plan differs; use a new output directory")
        else:
            require(not any(a.out.iterdir()),"unplanned files in output")
            require(not a.export_only,"nothing to export")
            save(manifest,plan)
        for g in games:
            gid=g["id"]
            put(a.out/"pgn"/(gid+".pgn"),g["pgn"])
            put(a.out/"stage1"/gid/"review.json",g["review_raw"])
            put(a.out/"stage1"/gid/"job.json",g["job_raw"])
            put(a.out/"stage1"/gid/"status.json",g["status_raw"])
        errors={}
        stop=threading.Event()
        if a.run:
            save(a.out/"last_resource_check.json",resource_check())
            require(not (a.out/"STOP").exists(),"remove STOP before resuming")
            pool=cf.ThreadPoolExecutor(max_workers=8)
            jobs={pool.submit(worker,a,plan,g,ph,stop):g["id"] for g in games}
            try:
                for future in cf.as_completed(jobs):
                    try:
                        future.result()
                    except Exception as exc:
                        errors[jobs[future]]=repr(exc)
                        stop.set()
                        ag.say("WORKER ERROR: "+jobs[future]+" "+repr(exc))
            except KeyboardInterrupt:
                stop.set()
                ag.say("Stopping admission; current position searches drain and checkpoint.")
            finally:
                pool.shutdown(wait=True)
            for future,gid in jobs.items():
                if future.done() and future.exception() is not None:
                    errors[gid]=repr(future.exception())
        status=report(a,plan,games,ph,errors)
        export(a)
        ag.say(f'{status["qualified"]}/1200 qualified | {status["completed_games"]}/8 games complete')
        if errors:
            return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
