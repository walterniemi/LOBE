"""Grade saved F003 choices with one frozen referee; no diagnostic re-search."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import statistics
import sys

BUDGETS = (50000, 100000, 250000, 500000)


def load_screen(raw):
    records = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if len(records) < 5 or records[0]['type'] != 'manifest' or records[-1]['type'] != 'summary':
        raise ValueError('Expected complete F003 screen')
    manifest = records[0]
    budgets = tuple(manifest['budgets'])
    count = manifest.get('position_count', 10)
    if (manifest['threads'] != 1 or manifest['hash_mib'] != 32 or not budgets
            or len(set(budgets)) != len(budgets) or any(b <= 0 for b in budgets)
            or count <= 0 or manifest['gate_only']):
        raise ValueError('Unexpected screen settings')
    gates = [r for r in records[1:-1] if r['type'] == 'gate']
    pairs = [r for r in records[1:-1] if r['type'] == 'pair']
    gate_keys = {(g['position']['id'], g['variant']) for g in gates}
    if (len(gates) != len(gate_keys) or len(gates) != (2 * count if manifest.get('gate_all') else 2)
            or any(g['variant'] not in ('a', 'f') or not g['passed']
                   or g['frozen']['signature'] != g['diagnostic']['signature'] for g in gates)
            or len(gates) + len(pairs) != len(records) - 2):
        raise ValueError('Equivalence gate not passed')
    positions, choices, seen = {}, defaultdict(set), set()
    for pair in pairs:
        if pair['type'] != 'pair':
            raise ValueError('Unexpected record')
        row = pair['position']
        pid, budget = row['id'], pair['budget']
        if budget not in budgets or (pid, budget) in seen:
            raise ValueError('Unexpected or duplicate position/budget')
        seen.add((pid, budget))
        if positions.setdefault(pid, row) != row:
            raise ValueError('Inconsistent position history')
        if set(pair['results']) != {'a', 'f'}:
            raise ValueError('Missing variant')
        for result in pair['results'].values():
            signature = result['signature']
            if signature['nodes'] < budget or not signature['move']:
                raise ValueError('Incomplete search')
            choices[pid].add(signature['move'])
    if len(positions) != count or seen != {(pid, b) for pid in positions for b in budgets}:
        raise ValueError('Incomplete position/budget grid')
    gate_ids = set(positions) if manifest.get('gate_all') else {pairs[0]['position']['id']}
    if gate_keys != {(pid, v) for pid in gate_ids for v in ('a', 'f')} or any(
            g['position'] != positions[g['position']['id']] for g in gates):
        raise ValueError('Gate roots do not match screen')
    return manifest, pairs, positions, choices


def interval(score):
    """Centipawn interval, None endpoint means unbounded. Mate is separate."""
    cp = score.get('cp')
    lo, hi = score.get('lowerbound'), score.get('upperbound')
    if not score.get('score_reported') or cp is None or score.get('mate') is not None or (lo and hi):
        return None
    return (None if hi else cp, None if lo else cp)


def compare(move_a, move_f, score_a, score_f):
    """F minus A from original root side; bounds are not exact scores."""
    if move_a == move_f:
        return dict(verdict='same_move', delta_cp=0, lower_cp=0, upper_cp=0)
    a, f = interval(score_a), interval(score_f)
    if a is None or f is None:
        return dict(verdict='unresolved', delta_cp=None, lower_cp=None, upper_cp=None)
    lower = f[0] - a[1] if f[0] is not None and a[1] is not None else None
    upper = f[1] - a[0] if f[1] is not None and a[0] is not None else None
    exact = lower if lower is not None and lower == upper else None
    if lower is not None and lower > 0:
        verdict = 'f_better'
    elif upper is not None and upper < 0:
        verdict = 'a_better'
    elif exact == 0:
        verdict = 'equal_score'
    else:
        verdict = 'unresolved'
    return dict(verdict=verdict, delta_cp=exact, lower_cp=lower, upper_cp=upper)


def summarize(rows):
    counts = Counter(r['verdict'] for r in rows)
    exact = [r['delta_cp'] for r in rows if r['delta_cp'] is not None]
    return dict(pairs=len(rows), verdicts={k: counts[k] for k in
                ('same_move', 'f_better', 'a_better', 'equal_score', 'unresolved')},
                exact_n=len(exact), median_delta_cp=statistics.median(exact) if exact else None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--screen', type=Path, required=True)
    p.add_argument('--referee', type=Path, required=True)
    p.add_argument('--nodes', type=int, default=2000000)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.nodes <= 0:
        p.error('Node budget must be positive')
    raw = a.screen.read_bytes()
    manifest, pairs, positions, choices = load_screen(raw)
    referee = a.referee.resolve(strict=True)
    digest = hashlib.sha256(referee.read_bytes()).hexdigest()
    if digest != manifest['hashes']['frozen_a']:
        p.error('Referee hash does not match frozen A in screen')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
    import chess
    import chess.engine
    from benchmark_runner import analyse, open_engine, replay
    boards = {pid: replay(row) for pid, row in positions.items()}
    for pid, moves in choices.items():
        if any(chess.Move.from_uci(m) not in boards[pid].legal_moves for m in moves):
            raise ValueError(f'Illegal archived move: {pid}')
    count = sum(map(len, choices.values()))
    print(f'Grading {count} distinct position-move choices at {a.nodes} nodes', flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as out, ExitStack() as stack:
        def emit(record):
            out.write(json.dumps(record, allow_nan=False) + '\n')
            out.flush()
        emit(dict(type='manifest', screen_sha256=hashlib.sha256(raw).hexdigest(),
                  referee_sha256=digest, nodes_budget=a.nodes, threads=1, hash_mib=32,
                  distinct_choices=count, source_manifest=manifest))
        engine = open_engine(stack, referee)
        grades = {}
        done = 0
        for pid, board in boards.items():
            for move in sorted(choices[pid]):
                result = analyse(engine, board, chess.engine.Limit(nodes=a.nodes),
                                 [chess.Move.from_uci(move)], iterations=True)
                if result['move'] != move:
                    raise ValueError('Unexpected referee move')
                # A forced search can finish naturally before its node cap.
                # Preserve actual nodes and score_nodes; budget is a cap.
                grades[pid, move] = result
                emit(dict(type='grade', position=positions[pid], move=move, result=result))
                done += 1
                print(f'{done}/{count} {pid} {move}: cp={result["cp"]} mate={result["mate"]}', flush=True)
        comparisons = []
        for pair in pairs:
            pid, budget = pair['position']['id'], pair['budget']
            ma, mf = (pair['results'][v]['signature']['move'] for v in ('a', 'f'))
            verdict = compare(ma, mf, grades[pid, ma], grades[pid, mf])
            row = dict(type='comparison', position_id=pid, budget=budget, move_a=ma, move_f=mf,
                       telemetry_delta=pair['delta'], **verdict)
            comparisons.append(row)
            emit(row)
        # Repeated budgets reuse the same evaluations and are not independent.
        summary = {str(b): summarize([r for r in comparisons if r['budget'] == b]) for b in manifest['budgets']}
        unique = {}
        for row in comparisons:
            unique.setdefault((row['position_id'], row['move_a'], row['move_f']), row)
        emit(dict(type='summary', distinct_grades=len(grades), by_budget=summary,
                  all_pairs=summarize(comparisons), distinct_ordered_comparisons=summarize(list(unique.values()))))
        print(json.dumps(summary, indent=2))
        print(f'Completed: {a.out}', flush=True)


if __name__ == '__main__':
    main()
