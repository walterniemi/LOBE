"""Reject root/position overlaps with explicitly supplied prior JSONL and EPD corpora."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True, help='Replayable root_fen/history/fen JSONL')
    p.add_argument('--exclude-jsonl', type=Path, action='append', required=True)
    p.add_argument('--exclude-epd', type=Path, action='append', default=[])
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    import chess
    def key(board):
        return ' '.join(board.fen().split()[:4])
    def rows(path):
        return [json.loads(l) for l in path.read_bytes().splitlines() if l.strip()]
    def keys(row):
        board = chess.Board(row['root_fen'])
        root = key(board)
        anchor = row.get('opening_fen')
        if anchor is not None and (board.fen() != chess.Board().fen() or len(row['history']) < 16):
            raise ValueError('Full-history anchor requires standard start and >=16 plies')
        for ply, move in enumerate(row['history'], 1):
            board.push_uci(move)
            if anchor is not None and ply == 16:
                if board.fen() != anchor:
                    raise ValueError('Opening anchor mismatch')
                root = key(board)
        if not board.is_valid() or board.fen() != row['fen'] or board.is_game_over():
            raise ValueError(f'Invalid/terminal replay: {row["id"]}')
        return root, key(board)
    excluded = set()
    for path in a.exclude_jsonl:
        for row in rows(path):
            excluded.update(keys(row))
    for path in a.exclude_epd:
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if line.strip() and not line.lstrip().startswith('#'):
                excluded.add(key(chess.Board(' '.join(line.split()[:4])+' 0 1')))
    candidates = rows(a.candidate)
    ids, seen_roots, seen_final = set(), set(), set()
    failures = []
    for row in candidates:
        root, final = keys(row)
        pid = row['id']
        reasons = []
        if pid in ids:
            reasons.append('duplicate_id')
        if root in excluded or final in excluded:
            reasons.append('prior_corpus_overlap')
        if root in seen_roots or final in seen_final or root in seen_final or final in seen_roots:
            reasons.append('within_candidate_overlap')
        if reasons:
            failures.append(dict(id=pid, reasons=reasons))
        ids.add(pid)
        seen_roots.add(root)
        seen_final.add(final)
    result = dict(passed=bool(candidates) and not failures, candidates=len(candidates), failures=failures,
                  hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                          [a.candidate,*a.exclude_jsonl,*a.exclude_epd]},
                  limitation='Exact root (verified ply-16 anchor for full-history rows) / final normalized board keys only; not proof of independent game provenance or transposition-free histories')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2)
    print(json.dumps(result,indent=2))
    if not result['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
