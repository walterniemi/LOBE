"""Matched-board discovery diagnostics; no games or D30 runs.

Uses only archived FLOW discovery games, not confirmation roots. Selects
a deterministic, phase-stratified cohort before evaluating any engine.
All three frozen binaries search identical boards at identical budgets.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import random
import sys
from types import SimpleNamespace
import chess
import chess.pgn
import chess.engine
import build_generation2 as b
import run_generation2 as discovery
import run_flow_confirmation as confirmation
sys.path.insert(0,str(b.ROOT/"research/engine/benchmarks"))
from benchmark_runner import analyse,replay,open_engine

SEED=20261230
BUDGETS=(("nodes",200_000),("nodes",1_000_000),("ms",250))
STRATA=("high-material-knight","low-material-knight","low-material-no-knight")
PER_STRATUM=8


def phase(board):
    # Standard 24-unit material phase proxy; not LobbyChess phase labels.
    material=sum(len(board.pieces(pt,c))*w for c in chess.COLORS
                 for pt,w in ((chess.KNIGHT,1),(chess.BISHOP,1),(chess.ROOK,2),(chess.QUEEN,4)))
    knight=bool(board.pieces(chess.KNIGHT,board.turn))
    if material<=8:
        return STRATA[1] if knight else STRATA[2]
    if material>=14 and knight:
        return STRATA[0]
    return None


def cohort(study):
    plan=b.load(study/"plan.json")
    done=discovery.scan(SimpleNamespace(out=study),plan)
    if len(done)!=160:
        raise ValueError("complete discovery study required")
    pool=defaultdict(lambda:defaultdict(list))
    for j in sorted(done.values(),key=lambda x:x["id"]):
        if j["variant"]!="QREL-FLOW":
            continue
        with Path(j["pgn"]).open(encoding="utf-8-sig") as f:
            g=chess.pgn.read_game(f)
        if g is None or g.errors:
            raise ValueError("invalid accepted PGN")
        board=g.board()
        root=board.fen()
        history=[]
        for ply,m in enumerate(g.mainline_moves(),1):
            st=phase(board)
            # Select actual FLOW-to-move positions only, but no conditioning
            # on game result, evaluation, observed error, or engine choice.
            if (st and len(history)>=8 and
                    board.turn==(j["color"]=="white") and
                    not board.is_game_over() and board.legal_moves.count()>=2):
                pool[st][j["round"]].append(dict(id=f"{j['id']}-p{ply:04d}",
                    root_fen=root,history=list(history),fen=board.fen(),stratum=st,
                    source_game=j["id"],source_pgn_sha256=j["sha256"],round=j["round"],
                    actual_move=m.uci()))
            board.push(m)
            history.append(m.uci())
    rng=random.Random(SEED)
    rows=[]
    for st in STRATA:
        groups=pool[st]
        roots=sorted(groups)
        rng.shuffle(roots)
        chosen=[]
        seen=set()
        for k in roots:
            options=sorted(groups[k],key=lambda x:x["id"])
            rng.shuffle(options)
            for row in options:
                key=" ".join(row["fen"].split()[:4])
                if key not in seen:
                    seen.add(key)
                    chosen.append(row)
                    break
            if len(chosen)==PER_STRATUM:
                break
        if len(chosen)!=PER_STRATUM:
            raise ValueError("insufficient discovery roots for "+st)
        rows.extend(chosen)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path,default=b.ARENA/"qrel-generation2-study-v1")
    p.add_argument("--builds",type=Path,default=b.DEFAULT_BUILD)
    p.add_argument("--out",type=Path,default=b.ARENA/"flow-matched-discovery-v1")
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    study=a.study.resolve(strict=True)
    builds=a.builds.resolve(strict=True)
    out=a.out.resolve()
    for protected in (study,builds,b.ROOT,b.ARENA/"qrel-flow-confirmation-v1"):
        b.outside(out,protected)
        if out in protected.parents:
            p.error("output cannot contain protected evidence or source")
    bp,bins=b.verify_builds(builds)
    names=("Stockfish19","QREL-1","QREL-FLOW")
    for name in names:
        if bins[name]["sha256"]!=confirmation.PINNED_BINARIES[name]:
            raise ValueError("wrong frozen binary "+name)
    rows=cohort(study)
    manifest=dict(schema="flow-matched-discovery-v1",study_plan_sha256=b.sha(study/"plan.json"),
                  binary_identities={n:bins[n] for n in names},
                  network=confirmation.identity(bp["net"],b.NET_SHA),
                  source_sha256=b.sha(Path(__file__)),seed=SEED,rows=rows,
                  budgets=[list(x) for x in BUDGETS],threads=1,hash_mib=32,
                  selection="8 distinct opening roots per stratum; discovery only; no result-based selection")
    print(f"MATCHED BOARD PILOT | {len(rows)} boards | {len(rows)*len(names)*len(BUDGETS)} searches",flush=True)
    if not a.run:
        print("Preview only; no engines started.",flush=True)
        return
    with b.lab_lock():
        out.mkdir(parents=True,exist_ok=True)
        mp=out/"manifest.json"
        if mp.exists():
            if b.load(mp)!=manifest:
                raise ValueError("frozen diagnostic inputs changed")
        else:
            if any(out.iterdir()):
                raise ValueError("unplanned nonempty diagnostic output")
            b.dump(mp,manifest)
        # Sequential execution prevents parallel workload distortion.
        with ExitStack() as stack:
            engines={}
            for name in names:
                e=open_engine(stack,Path(bins[name]["path"]))
                if e.id.get("name")!="Stockfish 19":
                    raise ValueError("unexpected UCI engine")
                e.configure(dict(Threads=1,Hash=32,EvalFile=bp["net"],
                                 SyzygyProbeLimit=0,UCI_LimitStrength=False))
                engines[name]=e
            for i,row in enumerate(rows):
                board=replay(row)
                for k,(unit,budget) in enumerate(BUDGETS):
                    # Rotate engine order deterministically to limit thermal order bias.
                    shift=(i+k)%len(names)
                    for name in names[shift:]+names[:shift]:
                        path=out/f"{row['id']}-{unit}{budget}-{name}.json"
                        identity=dict(position_id=row["id"],engine=name,unit=unit,budget=budget)
                        if path.exists():
                            if b.load(path)["identity"]!=identity:
                                raise ValueError("checkpoint mismatch")
                            continue
                        limit=chess.engine.Limit(nodes=budget) if unit=="nodes" else chess.engine.Limit(time=budget/1000)
                        result=analyse(engines[name],board,limit,iterations=True)
                        b.dump(path,dict(identity=identity,result=result))
                        print(f"{row['id']} | {unit} {budget} | {name} | {result['move']} D{result['depth']} | {result['nodes']} nodes",flush=True)
        candidates=[]
        summary=defaultdict(lambda:dict(positions=0,flow_qrel1_disagree=0,flow_stock_disagree=0))
        for row in rows:
            selected=set()
            differences=[]
            for unit,budget in BUDGETS:
                moves={n:b.load(out/f"{row['id']}-{unit}{budget}-{n}.json")["result"]["move"] for n in names}
                s=summary[f"{row['stratum']}:{unit}{budget}"]
                s["positions"]+=1
                s["flow_qrel1_disagree"]+=int(moves["QREL-FLOW"]!=moves["QREL-1"])
                s["flow_stock_disagree"]+=int(moves["QREL-FLOW"]!=moves["Stockfish19"])
                if len(set(moves.values()))>1:
                    selected.update(moves.values())
                    differences.append(dict(unit=unit,budget=budget,moves=moves))
            if selected:
                candidates.append(dict(row,candidates=sorted(selected),matched_choices=differences))
        corpus=out/"d30-candidates.jsonl"
        tmp=corpus.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(row,allow_nan=False)+"\n" for row in candidates),encoding="utf-8")
        tmp.replace(corpus)
        b.dump(out/"summary.json",dict(positions=len(rows),searches=len(rows)*len(names)*len(BUDGETS),
                                     strata=dict(summary),d30_positions=len(candidates),
                                     d30_candidate_sha256=b.sha(corpus),
                                     note="Move disagreement only; no quality claim before independently qualified F004 D30."))
        print("D30 candidates exported. No D30 search launched.",flush=True)

if __name__=="__main__":
    main()
