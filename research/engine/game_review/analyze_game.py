"""LobbyChess game review for Arena PGNs. One referee, bounded resumable batches.

Preview is read-only; --run explicitly authorizes independent engine analysis.
No tournament or model changes. Requires local python-chess, Node, original
LobbyChess chess.min.js and pinned Stockfish/NNUE.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import zipfile
from contextlib import contextmanager

import chess
import chess.pgn
import chess.engine

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARENA=ROOT.parent/"LOBE-Arena"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()


def ident(path):
    p=path.resolve(strict=True)
    return {"path":str(p),"sha256":sha(p)}


def save(path,data):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def say(s):
    print(s,flush=True)


@contextmanager
def lock():
    d=ARENA/"runs"
    d.mkdir(parents=True,exist_ok=True)
    if list((ROOT/"research/engine/results").glob("*.lock")):
        raise RuntimeError("another research workload may be active")
    p=d/".active.lock"
    with p.open("x",encoding="utf-8") as f:
        f.write("LobbyChess review\n")
    try:
        yield
    finally:
        p.unlink()


def game_data(path,n):
    with path.open(encoding="utf-8-sig") as f:
        for i in range(1,n+1):
            g=chess.pgn.read_game(f)
            if g is None:
                raise ValueError("game number out of range")
    b=g.board()
    if g.errors or not b.is_valid() or b.chess960:
        raise ValueError("invalid standard PGN")
    boards=[b.copy(stack=True)]
    moves=[]
    for node in g.mainline():
        m=node.move
        if m not in b.legal_moves or b.is_game_over():
            raise ValueError("invalid continuation")
        d=dict(side="white" if b.turn else "black",san=b.san(m),uci=m.uci(),
               beforeFen=b.fen(en_passant="fen"),move_number=b.fullmove_number,
               capture=b.is_capture(m),match_comment=node.comment)
        b.push(m)
        d["afterFen"]=b.fen(en_passant="fen")
        moves.append(d)
        boards.append(b.copy(stack=True))
    if not moves or g.headers.get("Result") not in ("1-0","0-1","1/2-1/2"):
        raise ValueError("completed scored game required")
    natural=b.result(claim_draw=False)
    if natural!="*" and natural!=g.headers["Result"]:
        raise ValueError("terminal result mismatch")
    return dict(headers=dict(g.headers),moves=moves),boards


def pv_line(b,info,rank):
    sc=info["score"].pov(b.turn)
    mate=sc.mate()
    cp=sc.score(mate_score=10000)
    # LobbyChess uses +/-10000 exactly for mates, not mate-distance offsets.
    if mate is not None:
        cp=10000 if sc>chess.engine.Cp(0) else -10000
    line=info.get("pv",[])
    board=b.copy(stack=True)
    sans=[]
    for m in line:
        if m not in board.legal_moves:
            raise ValueError("illegal referee PV")
        sans.append(board.san(m))
        board.push(m)
    return dict(rank=rank,cp=cp,mate=mate,score=f"mate {mate}" if mate is not None else f"cp {cp}",
                uci=line[0].uci() if line else "",pv_uci=[m.uci() for m in line],
                pv_san=sans,depth=info.get("depth"),nodes=info.get("nodes"),
                lowerbound=bool(info.get("lowerbound")),upperbound=bool(info.get("upperbound")))


def analyze(e,b,a):
    fen=b.fen(en_passant="fen")
    if b.is_game_over():
        mate=0 if b.is_checkmate() else None
        cp=-10000 if mate==0 else 0
        return dict(fen=fen,qualified=True,status="terminal",depth=None,nodes=0,
                    pvs=[dict(cp=cp,mate=mate,score="mate 0" if mate==0 else "cp 0",uci="",pv_uci=[],pv_san=[])])
    # Fresh hash/search state per position; same independent engine and fixed caps.
    infos=e.analyse(b,chess.engine.Limit(depth=a.depth,nodes=a.nodes),
                    multipv=min(2,b.legal_moves.count()),game=object())
    pvs=[pv_line(b,i,j+1) for j,i in enumerate(infos)]
    good=(len(pvs)==min(2,b.legal_moves.count()) and all(
        p["depth"]==a.depth and not p["lowerbound"] and not p["upperbound"] and p["uci"] for p in pvs))
    ns=max((p["nodes"] or 0 for p in pvs),default=0)
    return dict(fen=fen,qualified=bool(good),status="exact_depth" if good else "unqualified",
                depth=min((p["depth"] or 0 for p in pvs),default=0),nodes=ns,pvs=pvs)


def report(a,data,positions,out):
    payload=dict(data,positions=positions)
    result=subprocess.run([a.node,str(HERE/"review.js"),str(a.chess_js.resolve())],
                          input=json.dumps(payload),text=True,encoding="utf-8",
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,check=True)
    review=json.loads(result.stdout)
    save(out/"review.json",dict(payload,**review))
    for i,r in enumerate(review["grades"]):
        if not r: continue
        m=data["moves"][i]
        raw=r["rawCpChange"]
        say(f"{m['move_number']}{'.' if m['side']=='white' else '...'} {m['san']:8} "
            f"{r['displayGrade']:12} raw delta={raw if raw is not None else 'mate'} "
            f"best={r['bestUci']}")
    for side,s in review["stats"].items():
        say(f"{side.upper()} {s['graded']} graded | avg clipped CPL {s['avgCpl']} | "
            f"mistakes {s['mistake']} | blunders {s['blunder']}")
    say("Accuracy: "+json.dumps(review["accuracy"]))
    return review


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pgn",type=Path,required=True)
    p.add_argument("--game",type=int,default=1)
    p.add_argument("--referee",type=Path,default=ARENA/"quantum-four-build/Stockfish19/stockfish/src/stockfish.exe")
    p.add_argument("--nnue",type=Path,default=ARENA/"quantum-four-build/Stockfish19/stockfish/src/nn-1a298aa575a0.nnue")
    p.add_argument("--chess-js",type=Path,default=ROOT.parent/"lobbychess/static/js/chess.min.js")
    p.add_argument("--node",default="node")
    p.add_argument("--depth",type=int,default=16)
    p.add_argument("--nodes",type=int,default=1000000)
    p.add_argument("--positions",type=int,default=12,help="maximum new positions in this invocation")
    p.add_argument("--out",type=Path)
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    if not(1<=a.game and 1<=a.depth<=30 and 1000<=a.nodes<=50000000 and 1<=a.positions<=40):
        p.error("game>=1, depth 1..30, nodes 1000..50M, positions 1..40")
    say("LOBBYCHESS REVIEW | reading PGN and checking referee assets")
    data,boards=game_data(a.pgn,a.game)
    net=ident(a.nnue)
    if net["sha256"]!=NET_SHA:
        raise ValueError("wrong frozen NNUE")
    ref=ident(a.referee)
    # Require evidence from the matched, unmodified baseline build rather
    # than trusting the executable name.
    evidence=a.referee.resolve().parents[2]/"validated.json"
    build=load(evidence)
    if build.get("id")!="Stockfish19" or build.get("binary_sha256")!=ref["sha256"]:
        raise ValueError("referee must have matching clean Stockfish19 build evidence")
    plan=dict(schema="lobbychess-review-v1",pgn=ident(a.pgn),game=a.game,
              referee=ref,referee_evidence=ident(evidence),network=net,
              chess_js=ident(a.chess_js),source={x.name:sha(x) for x in [Path(__file__),HERE/"review.js",HERE/"provenance.json"]},
              depth=a.depth,node_cap=a.nodes,threads=1,hash_mib=512,multipv=2)
    out=(a.out or ARENA/"game-reviews"/(plan["pgn"]["sha256"][:12]+f"-g{a.game}-d{a.depth}-n{a.nodes}")).resolve()
    if out==ROOT or ROOT in out.parents:
        raise ValueError("output must be outside checkout")
    say(f"{data['headers'].get('White')} vs {data['headers'].get('Black')} | {len(boards)-1} played plies")
    say(f"D{a.depth}, MultiPV2, {a.nodes:,} nodes/position, up to {a.positions} new positions | {out}")
    if not a.run:
        say("Preview only. No referee launched.")
        return
    with lock():
        out.mkdir(parents=True,exist_ok=True)
        manifest=out/"plan.json"
        if manifest.exists():
            if load(manifest)!=plan:
                raise ValueError("frozen review inputs changed")
        else:
            if any(out.iterdir()):
                raise ValueError("nonempty unplanned directory")
            save(manifest,plan)
        positions=[None]*len(boards)
        for i,b in enumerate(boards):
            f=out/f"position-{i:04d}.json"
            if f.exists():
                r=load(f)
                if r["fen"]!=b.fen(en_passant="fen"):
                    raise ValueError("checkpoint FEN mismatch")
                positions[i]=r
        missing=[i for i,r in enumerate(positions) if r is None][:a.positions]
        if missing:
            with chess.engine.SimpleEngine.popen_uci(str(a.referee.resolve()),cwd=str(a.referee.resolve().parent),timeout=120) as e:
                if e.id.get("name")!="Stockfish 19":
                    raise ValueError("unexpected referee")
                e.configure(dict(Threads=1,Hash=512,EvalFile=net["path"],SyzygyProbeLimit=0,UCI_LimitStrength=False))
                for i in missing:
                    say(f"SEARCH position {i}/{len(boards)-1} | D{a.depth} | node cap {a.nodes:,}")
                    start=time.monotonic()
                    r=analyze(e,boards[i],a)
                    r["elapsed_seconds"]=time.monotonic()-start
                    save(out/f"position-{i:04d}.json",r)
                    positions[i]=r
                    say(f"  {r['status']} depth={r['depth']} nodes={r['nodes']:,} time={r['elapsed_seconds']:.2f}s")
        review=report(a,data,positions,out)
        stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        bundle=out.parent/(out.name+"-"+stamp+".zip")
        with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.glob("*.json")):
                z.write(f,f.name)
        say(f"Checkpoint: {sum(r is not None for r in positions)}/{len(boards)} positions; qualified {sum(bool(r and r['qualified']) for r in positions)}")
        say("Upload: "+str(bundle))


if __name__=="__main__":
    main()
