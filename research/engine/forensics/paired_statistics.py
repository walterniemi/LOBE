"""Audit Fastchess PGNs and report opening-paired descriptive statistics."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re

TAG = re.compile(r'^\[(\w+) "((?:\\.|[^"\\])*)"\]\s*$')
RESULT = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}


def read_games(path):
    # Deliberately limited to Fastchess's exported, annotated mainline PGNs.
    raw = path.read_text(encoding="utf-8-sig")
    chunks = re.split(r'(?m)(?=^\[Event ")', raw)
    if chunks[0].strip():
        raise ValueError("Unexpected text before first Event header")
    for chunk in chunks[1:]:
        headers = {}
        lines = iter(chunk.splitlines())
        for line in lines:
            if not line.strip():
                break
            m = TAG.fullmatch(line)
            if not m or m[1] in headers:
                raise ValueError(f"Invalid or duplicate PGN tag: {line}")
            headers[m[1]] = m[2]
        body = "\n".join(lines)
        clean = re.sub(r'\{[^}]*\}|;[^\n]*', ' ', body)
        if any(c in clean for c in '{}()'):
            raise ValueError("Unsupported comments or variations")
        markers = re.findall(r'(?<!\S)(?:1-0|0-1|1/2-1/2|\*)(?!\S)', clean)
        result = headers.get("Result")
        if result not in RESULT or markers != [result] or clean.split()[-1] != result:
            raise ValueError(f"Incomplete or inconsistent result in round {headers.get('Round')}")
        if headers.get("Termination") != "normal":
            raise ValueError(f"Abnormal termination in round {headers.get('Round')}")
        for key in ("Round", "White", "Black", "FEN", "TimeControl"):
            if not headers.get(key):
                raise ValueError(f"Missing {key}")
        yield headers


def summarize(path, candidate, opponent, expected_games):
    games = list(read_games(path))
    if expected_games <= 0 or expected_games % 2 or len(games) != expected_games:
        raise ValueError(f"Expected {expected_games} games; found {len(games)}")
    pairs = defaultdict(list)
    scores = Counter()
    for h in games:
        if {h['White'], h['Black']} != {candidate, opponent} or candidate == opponent:
            raise ValueError("Unexpected engine names")
        points = RESULT[h['Result']]
        if h['Black'] == candidate:
            points = 1 - points
        scores[points] += 1
        pairs[int(h['Round'])].append((h, points))
    if set(pairs) != set(range(1, expected_games // 2 + 1)):
        raise ValueError("Missing or unexpected round numbers")
    if len({h['TimeControl'] for h in games}) != 1:
        raise ValueError("Mixed time controls")
    penta = [0] * 5
    rounds = []
    for number, pair in sorted(pairs.items()):
        if len(pair) != 2:
            raise ValueError(f"Round {number}: expected two games")
        (a, x), (b, y) = pair
        if a['FEN'] != b['FEN'] or a['White'] != b['Black'] or a['Black'] != b['White']:
            raise ValueError(f"Round {number}: mismatched reversed opening")
        penta[round(2 * (x + y))] += 1
        rounds.append({'round': number, 'fen': a['FEN'], 'points': x + y})
    points = scores[1.0] + scores[0.5] / 2
    rate = points / len(games)
    elo = 400 * math.log10(rate / (1 - rate)) if 0 < rate < 1 else None
    won, lost = sum(penta[3:]), sum(penta[:2])
    n = won + lost
    sign_p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(won, lost) + 1)) / 2**n) if n else 1.0
    return dict(candidate=candidate, opponent=opponent, games=len(games), wins=scores[1.0], draws=scores[0.5], losses=scores[0.0], points=points, score=rate, descriptive_elo=elo, pentanomial=penta, pair_sign_p=sign_p, time_control=games[0]['TimeControl'], sha256=hashlib.sha256(path.read_bytes()).hexdigest(), legal_replay=False, rounds=rounds)


def legal_replay(path, expected_games):
    import chess.pgn
    count = 0
    with path.open(encoding='utf-8-sig') as stream:
        while (game := chess.pgn.read_game(stream)) is not None:
            if game.errors:
                raise ValueError(f"PGN parser errors: {game.errors}")
            board = game.board()
            if not board.is_valid():
                raise ValueError("Invalid starting position")
            plies = 0
            for move in game.mainline_moves():
                if move not in board.legal_moves:
                    raise ValueError(f"Illegal move: {move}")
                board.push(move)
                plies += 1
            if 'PlyCount' in game.headers and plies != int(game.headers['PlyCount']):
                raise ValueError("PlyCount mismatch")
            if board.result(claim_draw=True) != game.headers['Result']:
                raise ValueError("Final board does not support reported result")
            count += 1
    if count != expected_games:
        raise ValueError("Legal replay game count mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pgn', type=Path)
    p.add_argument('--candidate', required=True)
    p.add_argument('--opponent', required=True)
    p.add_argument('--games', type=int, required=True)
    p.add_argument('--legal', action='store_true', help='Require python-chess legal replay and final-board result')
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    report = summarize(a.pgn, a.candidate, a.opponent, a.games)
    if a.legal:
        legal_replay(a.pgn, a.games)
        report['legal_replay'] = True
    output = json.dumps(report, indent=2, allow_nan=False) + '\n'
    if a.out:
        with a.out.open('x', encoding='utf-8') as f:
            f.write(output)
    print(output)


if __name__ == '__main__':
    main()
