"""Freeze 100 engine-blind calibration roots and a 20-root deep audit subset."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
import zipfile

import chess
import chess.pgn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "N002"))
from select_roots import GROUPS, advanced, case, eligible
from source_inputs import pgn_member, validate_twic, validate_puzzles


def digest(path):
    with path.open("rb") as f:
        hasher = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(block)
        return hasher.hexdigest()


def key(row):
    return " ".join(row["fen"].split()[:4])


def rank(seed, row):
    return hashlib.sha256((seed + "/" + row["game"] + "/" + row["fen"]).encode()).digest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--twic", type=Path, required=True, help="Original TWIC1600 PGN ZIP")
    p.add_argument("--puzzles", type=Path, required=True, help="Decompressed Lichess puzzle CSV")
    p.add_argument("--out", type=Path, required=True, help="New frozen corpus directory")
    p.add_argument("--exclude", type=Path, action="append", default=[])
    a = p.parse_args()
    member = validate_twic(a.twic)
    validate_puzzles(a.puzzles)
    print("TWIC PGN member:", member, flush=True)
    exclusions = [HERE.parent / "N002" / "roots.jsonl", *a.exclude]
    # The N002 exclusions use game ordinals, so verify the actual game prefixes.
    known = {}
    for line in exclusions[0].read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row["game"].startswith("twic1600/"):
                known[int(row["game"].split("/")[1])] = row
    if len(known) != 20:
        raise ValueError("Expected 20 committed N002 TWIC game identities")
    hashes = {}
    for f in [a.twic, a.puzzles, *exclusions]:
        print("Hashing:", f, flush=True)
        hashes[str(f)] = digest(f)
    boards, games = set(), set()
    for f in exclusions:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                boards.add(key(r))
                if r.get("game"):
                    games.add(r["game"])
    pool = {g: [] for g in GROUPS}
    verified = set()
    with zipfile.ZipFile(a.twic) as z, z.open(pgn_member(z)) as f:
        src = io.TextIOWrapper(f, encoding="latin-1")
        for ordinal in range(2000):
            game = chess.pgn.read_game(src)
            if game is None:
                break
            if ordinal + 1 in known:
                expected = known[ordinal + 1]
                board = game.board()
                history = list(game.mainline_moves())
                n = len(expected["history"])
                if (game.errors or board.fen() != expected["root_fen"]
                        or [m.uci() for m in history[:n]] != expected["history"]
                        or len(history) <= n or history[n].uci() != expected["source_move"]):
                    raise ValueError("TWIC source does not match N002 game " + expected["game"]
                                     + "; use the same PGN collection and ordering as N002")
                for m in history[:n]:
                    board.push(m)
                if board.fen() != expected["fen"]:
                    raise ValueError("TWIC N002 position mismatch: " + expected["game"])
                verified.add(ordinal + 1)
            if game.errors:
                continue
            board, seen = game.board(), set()
            for ply, move in enumerate(game.mainline_moves()):
                group = "advanced-pawn" if advanced(board) else "ordinary"
                if (ply >= 24 and group not in seen and
                        (group != "ordinary" or ply == 32) and eligible(board)):
                    pool[group].append(case(board, f"twic1600/{ordinal+1}", group, move))
                    seen.add(group)
                board.push(move)
    if verified != set(known):
        raise ValueError("TWIC archive missing original N002 game identities")
    print("TWIC candidates collected; verified all 20 N002 source games", flush=True)
    print("Collecting Lichess puzzle candidates", flush=True)
    with a.puzzles.open(encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f)):
            if i >= 50000:
                break
            tags = set(r["Themes"].split())
            if any(t.startswith("mate") for t in tags):
                continue
            if not (tags & {"defensiveMove", "fork", "pin", "skewer", "discoveredAttack", "deflection"}):
                continue
            board = chess.Board(r["FEN"])
            lead, solution, *_ = r["Moves"].split()
            board.push_uci(lead)
            best = board.parse_uci(solution)
            if not eligible(board):
                continue
            if "defensiveMove" in tags and not board.is_capture(best) and not board.gives_check(best):
                group = "quiet-defense"
            elif tags & {"fork", "pin", "skewer", "discoveredAttack", "deflection"}:
                group = "tactical"
            else:
                continue
            parts = urlparse(r["GameUrl"]).path.strip("/").split("/")
            gid = parts[1] if len(parts) > 1 and parts[0] == "game" else parts[0]
            if len(gid) not in (8, 12) or not gid.isalnum():
                continue
            row = case(board, "lichess/" + gid[:8], group, best)
            row["puzzle_id"] = r["PuzzleId"]
            pool[group].append(row)
    selected = []
    for group in GROUPS:
        rows = []
        for r in sorted(pool[group], key=lambda r: rank("N003-select-v1", r)):
            if r["game"] in games or key(r) in boards:
                continue
            rows.append(r)
            games.add(r["game"])
            boards.add(key(r))
            if len(rows) == 25:
                break
        if len(rows) != 25:
            raise ValueError(f"Insufficient eligible {group} roots: {len(rows)}")
        audit = {r["game"] for r in sorted(rows, key=lambda r: rank("N003-audit-v1", r))[:5]}
        for i, r in enumerate(rows, 1):
            r.update(id=f"n003-{group}-{i:02}", deep_audit=r["game"] in audit,
                     root_material_bucket=(len(chess.Board(r["fen"]).piece_map())-1)//4)
            selected.append(r)
    # Interleave strata and deep audit membership in a fixed hash order.
    selected.sort(key=lambda r: rank("N003-execution-v1", r))
    print("Rechecking source hashes before freezing corpus", flush=True)
    if any(digest(Path(f)) != h for f, h in hashes.items()):
        raise ValueError("Source changed during selection")
    a.out.mkdir(parents=True, exist_ok=False)
    roots = a.out / "roots.jsonl"
    roots.write_text("".join(json.dumps(r, sort_keys=True)+"\n" for r in selected), encoding="utf-8")
    manifest = dict(schema="n003-selection-v1", source_hashes=hashes, roots_sha256=digest(roots),
                    twic_pgn_member=member, n002_twic_game_prefixes_verified=len(verified),
                    roots=100, deep_audit_roots=20, candidates={g:len(v) for g,v in pool.items()},
                    limitation="Distinct source game IDs and normalized root boards; not opening-family independence. Same source collections as N002; exclude all supplied prior roots. Puzzle history starts at setup FEN.")
    (a.out / "selection.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    print("Frozen 100 roots, 20 preselected deep audits:", roots, flush=True)


if __name__ == "__main__":
    main()
