#!/usr/bin/env python3
"""CONTINUUM: offline repetition census. Optional equal-depth root-move probes.
No game-policy modification, draw penalty, or competitive engine.
"""
import argparse, hashlib, json, random, re
from collections import Counter
from pathlib import Path
import chess
import chess.engine
import chess.pgn

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()

def score_from_comment(comment):
    m=re.search(r"(?:^|\s)score_cp_white=(-?\d+)(?=\s|$)",comment)
    return int(m.group(1)) if m else None

def candidate_moves(board):
    rows=[]
    for move in list(board.legal_moves):
        san=board.san(move)
        board.push(move)
        third=board.is_repetition(3)
        outcome=board.outcome(claim_draw=False)
        fifty=board.is_fifty_moves()
        board.pop()
        rows.append({"uci":move.uci(),"san":san,"third_repetition":third,
            "immediate_outcome":outcome.result() if outcome else None,
            "fifty_moves":fifty})
    return rows

def collect_case(board,game,index,kind,played,recent):
    moves=candidate_moves(board)
    repeated=[m["uci"] for m in moves if m["third_repetition"]]
    if not repeated:raise RuntimeError("Repetition witness missing")
    if played and played not in repeated:raise RuntimeError("Played move is not a repetition witness")
    return {"game_index":index,"round":game.headers.get("Round"),
        "white":game.headers.get("White"),"black":game.headers.get("Black"),
        "result":game.headers.get("Result"),"termination":game.headers.get("Termination"),
        "kind":kind,"history_start_fen":board.root().fen(),
        "history_moves":[m.uci() for m in board.move_stack],"fen":board.fen(),
        "turn":"white" if board.turn else "black","played":played,
        "repeating_moves":repeated,
        "alternatives":[m["uci"] for m in moves if not m["third_repetition"]
            and m["immediate_outcome"] is None and not m["fifty_moves"]],
        "legal_moves":moves,"recent_score_cp_white":recent[-8:]}

def reconstruct(case):
    b=chess.Board(case["history_start_fen"])
    for u in case["history_moves"]:b.push_uci(u)
    if b.fen()!=case["fen"]:raise RuntimeError("History reconstruction mismatch")
    return b

def probe(engine,case,depths):
    board=reconstruct(case);results=[]
    # All candidate moves, identical requested depth, one root move per fresh search.
    # A move's score is from the original side-to-move perspective.
    for depth in depths:
        for item in case["legal_moves"]:
            move=chess.Move.from_uci(item["uci"])
            info=engine.analyse(board,chess.engine.Limit(depth=depth),root_moves=[move],game=object())
            sc=info.get("score")
            relative=sc.pov(board.turn) if sc is not None else None
            exact=bool(relative is not None and info.get("depth")==depth
                       and not info.get("lowerbound") and not info.get("upperbound")
                       and info.get("pv") and info["pv"][0]==move)
            results.append({"depth":depth,"actual_depth":info.get("depth"),"uci":move.uci(),
                "exact_report":exact,"cp":relative.score() if relative is not None else None,
                "mate":relative.mate() if relative is not None else None,"nodes":info.get("nodes"),
                "pv":[m.uci() for m in info.get("pv",[])]})
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pgn",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--engine",type=Path,help="Optional fixed-depth UCI referee")
    p.add_argument("--depths",type=int,nargs="+",default=[20,24])
    p.add_argument("--max-probes",type=int,default=0)
    p.add_argument("--seed",type=int,default=20261205)
    a=p.parse_args()
    if a.max_probes<0 or min(a.depths)<=0 or bool(a.engine)!=bool(a.max_probes):
        p.error("Supply --engine and positive --max-probes together, or neither")
    a.out.mkdir(parents=True,exist_ok=False)
    cases=[];totals=Counter();terminations=Counter();matchups=Counter()
    with a.pgn.open(encoding="utf-8-sig",errors="strict") as f:
        while True:
            game=chess.pgn.read_game(f)
            if game is None:break
            totals["games"]+=1;idx=totals["games"]
            if game.errors:raise RuntimeError(f"PGN parse errors in game {idx}: {game.errors}")
            b=game.board();recent=[];case=None
            if not b.is_valid():raise RuntimeError("Invalid initial board")
            for node in game.mainline():
                move=node.move
                if move not in b.legal_moves:raise RuntimeError(f"Illegal move in game {idx}")
                b.push(move)
                is_third=b.is_repetition(3)
                if is_third and case is None:
                    b.pop()
                    case=collect_case(b,game,idx,"actual_third",move.uci(),recent)
                    b.push(move)
                recent.append(score_from_comment(node.comment))
            result=game.headers.get("Result","*")
            term=game.headers.get("Termination","unspecified")
            terminations[term]+=1
            if result=="1/2-1/2":totals["draws"]+=1
            if case is not None:
                totals["actual_third_games"]+=1
            elif result=="1/2-1/2" and not b.is_repetition(3) and b.can_claim_threefold_repetition():
                case=collect_case(b,game,idx,"prospective_claim",None,recent)
                totals["prospective_claim_games"]+=1
            if case:
                cases.append(case);totals["cases"]+=1
                if case["alternatives"]:totals["with_nonterminal_nonrepeating_alternative"]+=1
                matchups[(case["white"],case["black"],case["kind"])]+=1
    with (a.out/"cases.jsonl").open("w",encoding="utf8") as f:
        for case in cases:f.write(json.dumps(case)+"\n")
    report={"schema":"lobe20-continuum-v1","pgn_sha256":sha(a.pgn),
        "totals":dict(totals),"terminations":dict(terminations),
        "matchups":[{"white":k[0],"black":k[1],"kind":k[2],"cases":v} for k,v in matchups.items()],
        "history_scope":"PGN initial FEN plus played moves only",
        "limitations":["Legal alternatives are not necessarily safe or advantageous.",
            "Actual repetition need not be the recorded game ending.",
            "The available PGN history may omit pre-opening repetitions.",
            "Fixed-depth UCI scores are not calibrated win/draw/loss probabilities."]}
    if a.engine:
        exe=a.engine.resolve()
        rng=random.Random(a.seed)
        pool=[c for c in cases if c["alternatives"]]
        chosen=rng.sample(pool,min(a.max_probes,len(pool)))
        report["referee"]={"sha256":sha(exe),"depths":a.depths,"seed":a.seed,
            "case_ids":[c["game_index"] for c in chosen]}
        with chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=300) as engine:
            engine.configure({"Threads":1,"Hash":32,"SyzygyProbeLimit":0})
            with (a.out/"referee.jsonl").open("w",encoding="utf8") as f:
                for case in chosen:
                    f.write(json.dumps({"game_index":case["game_index"],"probes":probe(engine,case,a.depths)})+"\n")
                    f.flush()
        if sha(exe)!=report["referee"]["sha256"]:raise RuntimeError("Referee binary changed")
    (a.out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report["totals"],indent=2))
if __name__=="__main__":main()
