"""Freeze ten distinct games per stratum with no model scores in the selection."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import chess
import chess.pgn

GROUPS = ("ordinary", "advanced-pawn", "quiet-defense", "tactical")


def advanced(board):
    return bool((board.pieces(chess.PAWN, chess.WHITE) & (chess.BB_RANK_6 | chess.BB_RANK_7)) or
                (board.pieces(chess.PAWN, chess.BLACK) & (chess.BB_RANK_2 | chess.BB_RANK_3)))


def case(board, game, group, move):
    return dict(game=game, group=group, fen=board.fen(), root_fen=board.root().fen(),
                history=[m.uci() for m in board.move_stack], source_move=move.uci())


def eligible(board):
    return not board.is_check() and not board.is_game_over() and board.legal_moves.count() >= 3


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--twic", type=Path, required=True)
    p.add_argument("--puzzles", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--exclude", type=Path, action="append", default=[])
    a = p.parse_args()
    pool = {g: [] for g in GROUPS}
    with zipfile.ZipFile(a.twic) as z, z.open("twic1600.pgn") as f:
        src = io.TextIOWrapper(f, encoding="latin-1")
        for ordinal in range(400):
            game = chess.pgn.read_game(src)
            if game is None:
                break
            if game.errors:
                continue
            board = game.board()
            seen = set()
            for ply, move in enumerate(game.mainline_moves()):
                group = "advanced-pawn" if advanced(board) else "ordinary"
                if ply >= 24 and group not in seen and (group != "ordinary" or ply == 32) and eligible(board):
                    pool[group].append(case(board, f"twic1600/{ordinal+1}", group, move))
                    seen.add(group)
                board.push(move)
    with a.puzzles.open(encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f)):
            if i >= 8000:
                break
            board = chess.Board(r["FEN"])
            lead, solution, *_ = r["Moves"].split()
            board.push_uci(lead)
            best = board.parse_uci(solution)
            tags = set(r["Themes"].split())
            if not eligible(board) or any(t.startswith("mate") for t in tags):
                continue
            if "defensiveMove" in tags and not board.is_capture(best) and not board.gives_check(best):
                group = "quiet-defense"
            elif tags & {"fork", "pin", "skewer", "discoveredAttack", "deflection"}:
                group = "tactical"
            else:
                continue
            game_id = r["GameUrl"].split("/game/")[-1].split("/")[0].split("#")[0]
            row = case(board, "lichess/" + game_id, group, best)
            row["puzzle_id"] = r["PuzzleId"]
            pool[group].append(row)
    forbidden = set()
    excluded_games = set()
    for path in a.exclude:
        for line in path.read_text().splitlines():
            if line.strip():
                prior=json.loads(line)
                forbidden.add(" ".join(prior["fen"].split()[:4]))
                if prior.get("game"):
                    excluded_games.add(prior["game"])
    games = set(excluded_games)
    selected = []
    for group in GROUPS:
        def order(row):
            return hashlib.sha256(("N002-v1/" + row["game"] + "/" + row["fen"]).encode()).digest()
        count = 0
        for row in sorted(pool[group], key=order):
            fen_key = " ".join(row["fen"].split()[:4])
            if row["game"] in games or fen_key in forbidden:
                continue
            count += 1
            row.update(id=f"{group}-{count:02}", split="train" if count <= 7 else "holdout")
            selected.append(row)
            games.add(row["game"])
            forbidden.add(fen_key)
            if count == 10:
                break
        if count != 10:
            raise ValueError(f"Insufficient {group} roots")
    with a.out.open("x", encoding="utf-8") as f:
        for row in selected:
            print(json.dumps(row), file=f)


if __name__ == "__main__":
    main()
