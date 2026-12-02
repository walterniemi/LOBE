"""Deterministic, engine-blind game-derived holdout sampler (PGN or zipped PGN)."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import zipfile

import chess
import chess.pgn


def sha(data):
    return hashlib.sha256(data).hexdigest()


def key(board):
    return ' '.join(board.fen().split()[:4])


@contextmanager
def pgn_streams(path, encoding):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            names = sorted(n for n in archive.namelist() if n.lower().endswith('.pgn'))
            if not names:
                raise ValueError('No PGN in ZIP')
            def streams():
                for name in names:
                    with archive.open(name) as raw, io.TextIOWrapper(raw, encoding=encoding) as handle:
                        yield name, handle
            yield streams()
    else:
        with path.open(encoding=encoding) as handle:
            yield [(path.name, handle)]


def read_games(path, encoding):
    with pgn_streams(path, encoding) as streams:
        for member, handle in streams:
            ordinal = 0
            while True:
                game = chess.pgn.read_game(handle)
                if game is None:
                    break
                ordinal += 1
                if game.errors:
                    raise ValueError(f'Malformed PGN: {path}:{member}:{ordinal}: {game.errors}')
                yield member, ordinal, game


def exclusion_keys(jsonls, epds, pgns, encoding):
    excluded = set()
    initial = key(chess.Board())
    for path in jsonls:
        for line in path.read_bytes().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            board = chess.Board(row['root_fen'])
            excluded.add(key(board))
            for move in row['history']:
                board.push_uci(move)
                excluded.add(key(board))
            if board.fen() != row['fen']:
                raise ValueError(f'Prior replay mismatch: {path}')
    for path in epds:
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if line.strip() and not line.lstrip().startswith('#'):
                board = chess.Board(' '.join(line.split()[:4]) + ' 0 1')
                if not board.is_valid():
                    raise ValueError(f'Invalid opening root: {path}')
                excluded.add(key(board))
    for path in pgns:
        for _, _, game in read_games(path, encoding):
            board = game.board()
            # For standard-start prior games exclude positions after the
            # opening anchor, not universal early opening positions.
            if key(board) != initial:
                excluded.add(key(board))
            for ply, move in enumerate(game.mainline_moves(), 1):
                board.push(move)
                if game.headers.get('FEN') or ply >= 16:
                    excluded.add(key(board))
    excluded.discard(initial)
    return excluded


def candidates(source, encoding, seed, excluded, source_digest):
    initial = chess.Board()
    stats = Counter()
    pool = {p: [] for p in (40,41,60,61)}
    for member, ordinal, game in read_games(source, encoding):
        stats['games_read'] += 1
        board = game.board()
        if type(board) is not chess.Board or board.chess960 or board.fen() != initial.fen():
            stats['nonstandard_start'] += 1
            continue
        moves = list(game.mainline_moves())
        if len(moves) < 62:
            stats['short_game'] += 1
            continue
        ucis = [m.uci() for m in moves]
        game_id = sha(' '.join(ucis).encode())
        # One deterministic candidate stage per game; no evaluation or result selection.
        stage = (40,41,60,61)[int(sha(f'{seed}:stage:{game_id}'.encode()),16)%4]
        history = []
        prefix_keys = set()
        anchor = None
        for ply, move in enumerate(moves[:stage],1):
            board.push(move)
            history.append(move.uci())
            prefix_keys.add(key(board))
            if ply == 16:
                anchor = board.fen()
        if prefix_keys & excluded:
            stats['prior_overlap'] += 1
            continue
        if not board.is_valid() or board.is_game_over(claim_draw=True):
            stats['terminal_or_invalid'] += 1
            continue
        row = dict(root_fen=initial.fen(),history=history,fen=board.fen(),opening_fen=anchor,
                   group=f'ply-{stage}',provenance=dict(source_sha256=source_digest,
                   member=member,game_ordinal=ordinal,game_sha256=game_id,ply=stage,
                   headers={k:game.headers.get(k,'?') for k in ('Event','Site','Date','Round','White','Black','ECO')}))
        rank = sha(f'{seed}:rank:{game_id}'.encode())
        pool[stage].append((rank, row, prefix_keys))
        stats['eligible'] += 1
    return pool, stats


def select(pool, per_stratum):
    seen_games, seen_anchors, seen_final = set(), set(), set()
    selected = []
    for stage in (40,41,60,61):
        count = 0
        for _, row, path in sorted(pool[stage],key=lambda t:t[0]):
            gid = row['provenance']['game_sha256']
            anchor = key(chess.Board(row['opening_fen']))
            final = key(chess.Board(row['fen']))
            if (gid in seen_games or anchor in seen_anchors or anchor in seen_final
                    or final in seen_final or final in seen_anchors
                    or path & (seen_anchors | seen_final)):
                continue
            selected.append(dict(id=f'holdout-{len(selected)+1:03d}',**row))
            seen_games.add(gid)
            seen_anchors.add(anchor)
            seen_final.add(final)
            count += 1
            if count == per_stratum:
                break
        if count != per_stratum:
            raise ValueError(f'Insufficient eligible games at ply {stage}: {count}/{per_stratum}')
    return selected


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--source-url',required=True)
    p.add_argument('--exclude-jsonl',type=Path,action='append',required=True)
    p.add_argument('--exclude-epd',type=Path,action='append',required=True)
    p.add_argument('--exclude-pgn',type=Path,action='append',required=True)
    p.add_argument('--seed',type=int,default=20261201)
    p.add_argument('--per-stratum',type=int,default=5)
    p.add_argument('--encoding',default='latin-1')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    a=p.parse_args()
    if a.per_stratum<=0 or a.out.resolve()==a.manifest.resolve():
        p.error('Positive quota and separate outputs required')
    if a.out.exists() or a.manifest.exists():
        p.error('Output already exists; preserve prior corpus')
    digest=sha(a.source.read_bytes())
    exclusions=[*a.exclude_jsonl,*a.exclude_epd,*a.exclude_pgn]
    excluded=exclusion_keys(a.exclude_jsonl,a.exclude_epd,a.exclude_pgn,a.encoding)
    pool,stats=candidates(a.source,a.encoding,a.seed,excluded,digest)
    selected=select(pool,a.per_stratum)
    payload=''.join(json.dumps(r,ensure_ascii=True,allow_nan=False)+'\n' for r in selected).encode()
    manifest=dict(source_url=a.source_url,source_sha256=digest,
                  corpus_sha256=sha(payload),seed=a.seed,encoding=a.encoding,
                  exclusion_sha256={str(p):sha(p.read_bytes()) for p in exclusions},
                  excluded_board_keys=len(excluded),counts=dict(stats),
                  selected_by_stage=dict(Counter(r['group'] for r in selected)),
                  selection='sha256 ranked game moves, deterministic one candidate per game, equal quotas at plies 40/41/60/61',
                  limitation='Known root/path overlap excluded; no guarantee of independent opening families or all prior games unless inputs complete. No engine balance/tactics stratification.')
    for path in (a.out,a.manifest):
        path.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('xb') as handle:
        handle.write(payload)
    with a.manifest.open('x',encoding='utf-8') as handle:
        json.dump(manifest,handle,indent=2,allow_nan=False)
    print(json.dumps(manifest,indent=2))
    print(f'Wrote {len(selected)} engine-blind positions: {a.out}')


if __name__=='__main__':
    main()
