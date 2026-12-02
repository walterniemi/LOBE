"""Freeze a deterministic 24-root E018 holdout from the already downloaded TWIC source."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import chess

SOURCE_SHA="7540c3430a4124b513f46338a2d3a8f964ab22b774fb438da04921bc7385f03d"
SEED=20261202

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare_holdout(R,ROOT,RESULTS):
    sys.path.insert(0,str(R/"forensics"))
    from build_holdout import candidates, select, exclusion_keys, key
    arena=ROOT.parent/"LOBE-Arena"
    source=arena/"twic1671g.zip"
    if not source.is_file() or sha(source)!=SOURCE_SHA:
        raise ValueError("Expected original pinned TWIC source: "+str(source))
    # Freeze once before any engine search. Reruns use the identical corpus.
    folder=RESULTS/"e018-holdout24-frozen"
    corpus=folder/"positions.jsonl";manifest=folder/"selection.json"
    if folder.exists():
        if not corpus.is_file() or not manifest.is_file():
            raise ValueError("Incomplete frozen holdout; inspect rather than silently resample")
        m=json.loads(manifest.read_bytes())
        if m["source_sha256"]!=SOURCE_SHA or m["seed"]!=SEED or m["corpus_sha256"]!=sha(corpus):
            raise ValueError("Frozen holdout identity mismatch")
        pp=[json.loads(x) for x in corpus.read_bytes().splitlines() if x.strip()]
        if len(pp)!=24 or len({p["id"] for p in pp})!=24:
            raise ValueError("Invalid frozen holdout count")
        return pp,m
    old=[R/"experiments"/"E010"/"discovery.jsonl",RESULTS/"f003-holdout20.jsonl",
         RESULTS/"e025-referee-positions.jsonl"]
    epd=arena/"UHO_Lichess_4852_v1.epd"
    pgns=sorted(set((R/"evidence").glob("*.pgn")) |
                set(arena.glob("E*.pgn")) |
                set(RESULTS.glob("magnitude*/**/*.pgn")))
    required=[*old,epd,R/"evidence"/"E001-control.pgn",arena/"E020-Magnitude-vs-SF19.pgn"]
    for p in required:
        if not p.is_file():raise ValueError("Required prior evidence missing: "+str(p))
    excluded=exclusion_keys([], [epd], pgns,"latin-1")
    # Universal opening prefixes should not make every standard-start game ineligible.
    # For full standard-start histories exclude every board from ply 16 onward.
    # For arbitrary starting FENs exclude the entire recorded path.
    initial=chess.Board().fen()
    for path in old:
        for line in path.read_bytes().splitlines():
            if not line.strip():continue
            row=json.loads(line);board=chess.Board(row["root_fen"])
            standard=board.fen()==initial
            if not standard:excluded.add(key(board))
            for i,move in enumerate(row["history"],1):
                board.push_uci(move)
                if not standard or i>=16:excluded.add(key(board))
            if board.fen()!=row["fen"]:raise ValueError("Prior replay mismatch: "+str(path))
    pool,counts=candidates(source,"latin-1",SEED,excluded,SOURCE_SHA)
    pp=select(pool,6)
    for i,row in enumerate(pp,1):row["id"]=f"e018-h24-{i:03d}"
    payload="".join(json.dumps(r,sort_keys=True,allow_nan=False)+"\n" for r in pp).encode("utf8")
    m=dict(schema="e018-holdout24-v1",source_sha256=SOURCE_SHA,source=str(source),seed=SEED,
           corpus_sha256=hashlib.sha256(payload).hexdigest(),counts=dict(counts),
           selected_by_stage=dict(Counter(r["group"] for r in pp)),excluded_board_keys=len(excluded),
           exclusions={str(p):sha(p) for p in [*old,epd,*pgns]},
           limitation="Same TWIC issue as prior pilot, different known game paths and roots; excludes prior standard-start paths from ply16; no claim of independent opening families or unrecorded prior games.")
    folder.mkdir()
    with corpus.open("xb") as f:f.write(payload)
    with manifest.open("x",encoding="utf8") as f:json.dump(m,f,indent=2,allow_nan=False)
    print("Frozen 24-position holdout:",corpus,flush=True)
    return pp,m
