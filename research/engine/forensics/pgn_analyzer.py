"""Extract replayable positions and exploratory own-score changes from Fastchess PGN."""
import argparse
import json
import re
from pathlib import Path
import chess.pgn

ANNOT = re.compile(r"^([+-]?(?:\d+(?:\.\d+)?|M\d+|#\d+))\/(\d+)\s+([\d.]+)s", re.I)

def extract(path):
    rows = []
    with path.open(encoding="utf-8-sig") as f:
        while (game := chess.pgn.read_game(f)) is not None:
            if game.errors:
                raise ValueError(str(game.errors))
            board = game.board()
            root = board.fen()
            history = []
            prior = {}
            result = game.headers.get("Result", "*")
            for node in game.mainline():
                move = node.move
                if move not in board.legal_moves:
                    raise ValueError("Illegal game move")
                color = "White" if board.turn else "Black"
                outcome = "draw" if result == "1/2-1/2" else ("win" if result == ("1-0" if board.turn else "0-1") else "loss") if result in ("1-0", "0-1") else "unknown"
                match = ANNOT.match(node.comment.strip())
                raw, depth, seconds = match.groups() if match else (None, None, None)
                try:
                    cp = round(float(raw) * 100)
                except (TypeError, ValueError):
                    cp = None
                row = dict(round=game.headers.get("Round"), engine=game.headers.get(color), color=color, outcome=outcome, root_fen=root, history=history.copy(), fen=board.fen(), move=move.uci(), san=board.san(move), raw_score=raw, cp=cp, depth=int(depth) if depth else None, seconds=float(seconds) if seconds else None, next_own_drop_cp=None)
                prev = prior.get(color)
                if prev is not None and prev["cp"] is not None and cp is not None:
                    prev["next_own_drop_cp"] = prev["cp"] - cp
                prior[color] = row
                rows.append(row)
                history.append(move.uci())
                board.push(move)
    return rows

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pgn", type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    rows = extract(a.pgn)
    rows.sort(key=lambda x: x["next_own_drop_cp"] if x["next_own_drop_cp"] is not None else -10**9, reverse=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print(f"Wrote {len(rows)} positions to {a.out}")

if __name__ == "__main__":
    main()
