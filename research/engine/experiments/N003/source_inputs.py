"""Resolve PGN ZIP members and validate CSV schema without extracting archives."""
import csv
from pathlib import PurePosixPath
import zipfile

PUZZLE_COLUMNS = {"FEN", "Moves", "Themes", "GameUrl", "PuzzleId"}


def pgn_member(archive):
    members = [i.filename for i in archive.infolist() if not i.is_dir()]
    pgns = [m for m in members if m.lower().endswith(".pgn")]
    preferred = [m for m in pgns if PurePosixPath(m.replace("\\", "/")).name.lower()
                 in ("twic1600.pgn", "twic1600g.pgn")]
    if len(preferred) == 1:
        chosen = preferred[0]
    elif not preferred and len(pgns) == 1:
        chosen = pgns[0]
    else:
        raise ValueError("Expected one unambiguous TWIC1600 PGN; archive members: "
                         + repr(members[:20])
                         + ". Use the original TWIC1600 PGN ZIP, not a ChessBase archive.")
    if members.count(chosen) != 1:
        raise ValueError("Duplicate PGN ZIP member: " + chosen)
    return chosen


def validate_twic(path):
    with zipfile.ZipFile(path) as z:
        return pgn_member(z)


def validate_puzzles(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        fields = set(csv.DictReader(f).fieldnames or [])
    missing = PUZZLE_COLUMNS - fields
    if missing:
        raise ValueError("Expected decompressed Lichess puzzle CSV; missing columns: "
                         + ", ".join(sorted(missing)))
