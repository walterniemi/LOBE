#!/usr/bin/env python3
"""Freeze 120 engine-blind, path-disjoint game families; 24-root development pilot."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import chess
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"research/engine/forensics"))
from build_holdout import read_games

H4A2_SHA="20bc705471d672ea2c3a82b7e6f1c330093247e3fc5c06dcba90e38d6428bf88"
SEED=19081
STAGES=(40,41,60,61)
INITIAL=chess.Board().fen()
PARTS={"development":72,"validation":24,"holdout":24,"pilot":24}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def file_sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()

def board_key(board):return " ".join(board.fen().split()[:4])

def jsonl(raw):return [json.loads(x) for x in raw.splitlines() if x.strip()]

def replay(row):
    board=chess.Board(row["root_fen"])
    require(board.is_valid(),"Invalid start")
    keys=set()
    standard=board.fen()==INITIAL
    if not standard:keys.add(board_key(board))
    anchor=None
    for i,m in enumerate(row["history"],1):
        board.push_uci(m)
        if not standard or i>=16:keys.add(board_key(board))
        if i==16:anchor=board_key(board)
    require(board.fen()==row["fen"],"Prior/selected history mismatch")
    # Short standard-start rows still contribute their final position.
    if board.fen()!=INITIAL:keys.add(board_key(board))
    return board,keys,anchor

def archive_rows(path):
    require(file_sha(path)==H4A2_SHA,"Wrong H4-A2 archive")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"H4A2 CRC")
        m=json.loads(z.read("manifest.json"))
        require(m["status"]=="completed" and m["base_equivalent"] and m["strength_complete"],"Incomplete H4-A2")
        return jsonl(z.read("positions.jsonl"))

def exclusions(a):
    excluded=set();games=set();hashes={}
    for row in archive_rows(a.h4a2):excluded.update(replay(row)[1])
    paths=[ROOT/"research/engine/experiments/E010/discovery.jsonl",*a.exclude_jsonl]
    pgns=sorted(set(a.exclude_pgn)|set((ROOT/"research/engine/evidence").glob("*.pgn")))
    for path in paths:
        hashes[str(path.resolve())]=file_sha(path)
        for row in jsonl(path.read_bytes()):excluded.update(replay(row)[1])
    for path in a.exclude_epd:
        hashes[str(path.resolve())]=file_sha(path)
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                board=chess.Board(" ".join(line.split()[:4])+" 0 1")
                require(board.is_valid(),"Invalid prior EPD")
                excluded.add(board_key(board))
    for path in pgns:
        hashes[str(path.resolve())]=file_sha(path)
        for _,_,game in read_games(path,a.encoding):
            board=game.board();standard=board.fen()==INITIAL;ucis=[]
            if not standard:excluded.add(board_key(board))
            for i,m in enumerate(game.mainline_moves(),1):
                ucis.append(m.uci());board.push(m)
                if not standard or i>=16:excluded.add(board_key(board))
            if board.fen()!=INITIAL:excluded.add(board_key(board))
            if standard:games.add(digest(" ".join(ucis).encode()))
    excluded.discard(board_key(chess.Board()))
    return excluded,games,hashes

def collect(source,encoding,excluded,old_games,source_sha):
    pool={s:[] for s in STAGES};counts=Counter()
    seen=set()
    for member,ordinal,game in read_games(source,encoding):
        counts["read"]+=1;board=game.board()
        if type(board) is not chess.Board or board.chess960 or board.fen()!=INITIAL:
            counts["nonstandard"]+=1;continue
        moves=list(game.mainline_moves())
        if len(moves)<62:counts["short"]+=1;continue
        gid=digest(" ".join(m.uci() for m in moves).encode())
        if gid in seen or gid in old_games:counts["duplicate_game"]+=1;continue
        seen.add(gid)
        stage=STAGES[int(digest(f"{SEED}:stage:{gid}".encode()),16)%4]
        path=set();history=[];anchor=None
        for i,m in enumerate(moves[:stage],1):
            history.append(m.uci());board.push(m)
            if i>=16:path.add(board_key(board))
            if i==16:anchor=board_key(board)
        if path&excluded:counts["prior_overlap"]+=1;continue
        if not board.is_valid() or board.is_game_over(claim_draw=True):
            counts["terminal"]+=1;continue
        family=digest(("anchor:"+anchor).encode())
        row=dict(root_fen=INITIAL,history=history,fen=board.fen(),group=f"ply-{stage}",
                 family=family,anchor=anchor,provenance=dict(source_sha256=source_sha,member=member,
                 game_ordinal=ordinal,game_sha256=gid,ply=stage))
        pool[stage].append((digest(f"{SEED}:rank:{gid}".encode()),row,path));counts["eligible"]+=1
    return pool,counts

def select(pool):
    seen=set();families=set();parts={k:[] for k in PARTS}
    for stage in STAGES:
        n=0
        for _,row,path in sorted(pool[stage],key=lambda x:x[0]):
            if path&seen or row["family"] in families:continue
            n+=1;seen.update(path);families.add(row["family"])
            part="development" if n<=18 else "validation" if n<=24 else "holdout"
            row=dict(row,id=f"h4b-{stage:03}-{n:02}",partition=part)
            parts[part].append(row)
            if n<=6:parts["pilot"].append(row)
            if n==30:break
        require(n==30,f"Insufficient path-disjoint candidates at ply {stage}: {n}/30; use a larger fresh source")
    return parts

def validate(folder):
    manifest=json.loads((folder/"manifest.json").read_bytes())
    require(manifest["schema"]=="h4b-corpus-v1" and manifest["seed"]==SEED
            and manifest["h4a2_sha256"]==H4A2_SHA,"Corpus schema")
    data={}
    for name,size in PARTS.items():
        raw=(folder/(name+".jsonl")).read_bytes()
        require(digest(raw)==manifest["partitions"][name]["sha256"],"Corpus hash: "+name)
        rows=jsonl(raw);require(len(rows)==size,"Corpus count: "+name)
        require(Counter(x["group"] for x in rows)=={f"ply-{s}":size//4 for s in STAGES},"Stratum quota")
        data[name]=rows
    allrows=[r for name in ("development","validation","holdout") for r in data[name]]
    require(len({r["id"] for r in allrows})==len({r["family"] for r in allrows})
            ==len({r["provenance"]["game_sha256"] for r in allrows})==120,"Family identity")
    dev={r["id"]:r for r in data["development"]}
    require(len({r["id"] for r in data["pilot"]})==24 and all(dev.get(r["id"])==r for r in data["pilot"]),"Pilot subset")
    seen=set()
    for name in ("development","validation","holdout"):
        for r in data[name]:
            board,path,anchor=replay(r)
            require(r["partition"]==name and r["root_fen"]==INITIAL and not board.is_game_over(claim_draw=True)
                    and anchor==r["anchor"] and r["family"]==digest(("anchor:"+anchor).encode())
                    and len(r["history"])==r["provenance"]["ply"] and r["provenance"]["source_sha256"]==manifest["source_sha256"]
                    and not(path&seen),"Cross-family path overlap or invalid row")
            seen.update(path)
    return manifest,data["pilot"]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source","h4a2","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("jsonl","pgn","epd"):p.add_argument("--exclude-"+k,type=Path,nargs="+",required=True)
    p.add_argument("--encoding",default="latin-1")
    a=p.parse_args();require(not a.out.exists(),"New corpus directory required")
    source_sha=file_sha(a.source)
    excluded,games,hashes=exclusions(a)
    require(source_sha not in hashes.values() and source_sha!="7540c3430a4124b513f46338a2d3a8f964ab22b774fb438da04921bc7385f03d","Use a fresh PGN source, not prior TWIC1671")
    pool,counts=collect(a.source,a.encoding,excluded,games,source_sha)
    parts=select(pool);a.out.mkdir(parents=True)
    manifest=dict(schema="h4b-corpus-v1",seed=SEED,source_sha256=source_sha,source=str(a.source),
        h4a2_sha256=H4A2_SHA,encoding=a.encoding,exclusion_sha256=hashes,excluded_keys=len(excluded),
        excluded_games=len(games),counts=dict(counts),partitions={},
        limitation="Distinct games and mutually disjoint sampled paths from ply16, unique anchors; no guarantee against unknown prior games or broader opening correlations. Caller must supply complete known prior exclusions.")
    for name,rows in parts.items():
        raw="".join(json.dumps(x,sort_keys=True,allow_nan=False)+"\n" for x in rows).encode()
        (a.out/(name+".jsonl")).write_bytes(raw)
        manifest["partitions"][name]=dict(count=len(rows),sha256=digest(raw))
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    validate(a.out);print(json.dumps(manifest,indent=2))

if __name__=="__main__":main()
