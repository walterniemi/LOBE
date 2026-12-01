"""Validate F003 v1 counters and run a gated, bounded A/F discovery screen."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import statistics
import sys

PREFIX = 'LOBE_METRICS '
FEATURES = ('neither', 'promotion_proxy', 'attack', 'both')
FIELDS = ({'v', 'threads', 'nodes', 'lmr', 'lmr_research'}
          | {f'{k}{i}' for k in ('scored', 'ordered', 'completed', 'cutoff') for i in range(4)}
          | {f'{k}{i}' for k in ('beta', 'first', 'moves_at_cutoff') for i in range(3)})


def parse_metrics(line):
    if line.startswith('info string '):
        line = line[len('info string '):]
    if not line.startswith(PREFIX):
        raise ValueError('Not an F003 metrics line')
    m = {}
    for token in line[len(PREFIX):].split():
        key, value = token.split('=', 1)
        if key in m:
            raise ValueError(f'Duplicate field: {key}')
        m[key] = int(value)
    if set(m) != FIELDS or m['v'] != 1 or m['threads'] != 1 or m['nodes'] <= 0 or min(m.values()) < 0:
        raise ValueError('Invalid F003 schema, version, thread count or counters')
    for i in range(4):
        if not m[f'cutoff{i}'] <= m[f'completed{i}'] <= m[f'ordered{i}']:
            raise ValueError(f'Feature invariant failed: {i}')
    for i in range(3):
        if not m[f'first{i}'] <= m[f'beta{i}'] <= m[f'moves_at_cutoff{i}']:
            raise ValueError(f'Cutoff invariant failed: {i}')
    if m['lmr_research'] > m['lmr'] or sum(m[f'cutoff{i}'] for i in range(4)) > sum(m[f'beta{i}'] for i in range(3)):
        raise ValueError('LMR or total cutoff invariant failed')
    return m


def ratio(a, b):
    return a / b if b else None


def summarize(m):
    beta = sum(m[f'beta{i}'] for i in range(3))
    result = dict(first_rate=ratio(sum(m[f'first{i}'] for i in range(3)), beta),
                  moves_before_cutoff=ratio(sum(m[f'moves_at_cutoff{i}'] for i in range(3)), beta),
                  beta_per_100k=100000 * beta / m['nodes'],
                  lmr_research_rate=ratio(m['lmr_research'], m['lmr']))
    for i, name in enumerate(FEATURES):
        o, s, c = (m[f'{k}{i}'] for k in ('ordered', 'completed', 'cutoff'))
        result[name + '_completion'] = ratio(s, o)
        result[name + '_cutoff'] = ratio(c, s)
        result[name + '_cutoffs_per_100k'] = 100000 * c / m['nodes']
    return result


def run(engine, board, budget, diagnostic):
    import chess.engine
    from benchmark_runner import scored_line
    lines, metrics = [], []
    nodes = None
    with engine.analysis(board, chess.engine.Limit(nodes=budget), game=object()) as analysis:
        for info in analysis:
            if 'nodes' in info:
                nodes = info['nodes']
            if info.get('string', '').startswith(PREFIX):
                metrics.append(parse_metrics(info['string']))
            if 'score' in info and info.get('pv') and info.get('multipv', 1) == 1:
                line = scored_line(info, board.turn)
                for key in ('nps', 'engine_seconds'):
                    line.pop(key, None)
                lines.append(line)
        best = analysis.wait()
    if not best.move or best.move not in board.legal_moves or not lines or nodes is None or nodes < budget:
        raise ValueError('Missing, illegal or incomplete search result')
    if len(metrics) != int(diagnostic) or (diagnostic and metrics[0]['nodes'] != nodes):
        raise ValueError('Missing/extra telemetry or inconsistent node count')
    return dict(signature=dict(move=best.move.uci(), ponder=best.ponder.uci() if best.ponder else None,
                               nodes=nodes, lines=lines), metrics=metrics[0] if diagnostic else None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frozen-a', type=Path, required=True)
    p.add_argument('--frozen-f', type=Path, required=True)
    p.add_argument('--diag-a', type=Path, required=True)
    p.add_argument('--diag-f', type=Path, required=True)
    p.add_argument('--positions', type=Path, default=Path(__file__).resolve().parents[1] / 'experiments/E010/discovery.jsonl')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--gate-only', action='store_true')
    p.add_argument('--gate-all', action='store_true', help='Check both frozen engines on every selected root at 100K')
    p.add_argument('--limit', type=int, default=10)
    p.add_argument('--budgets', type=int, nargs='+', default=[50000, 100000, 250000, 500000])
    a = p.parse_args()
    if a.limit <= 0 or any(b <= 0 for b in a.budgets) or len(set(a.budgets)) != len(a.budgets):
        p.error('Positive limit and unique positive budgets required')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
    from benchmark_runner import open_engine, replay
    paths = {k: getattr(a, k).resolve(strict=True) for k in ('frozen_a', 'frozen_f', 'diag_a', 'diag_f')}
    hashes = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}
    if len(set(hashes.values())) != 4:
        p.error('Expected four distinct executable hashes')
    raw = a.positions.read_bytes()
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()][:a.limit]
    if len(rows) != a.limit or len({r['id'] for r in rows}) != a.limit:
        p.error('Expected requested number of distinct position IDs')
    boards = [replay(row) for row in rows]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as out, ExitStack() as stack:
        def emit(record):
            out.write(json.dumps(record, allow_nan=False) + '\n')
            out.flush()
        emit(dict(type='manifest', hashes=hashes, corpus_sha256=hashlib.sha256(raw).hexdigest(), threads=1, hash_mib=32, budgets=a.budgets, gate_only=a.gate_only, position_count=len(rows), gate_all=a.gate_all, gate_budget=100000))
        engines = {k: open_engine(stack, path) for k, path in paths.items()}
        cached = {}
        gate_indices = range(len(rows)) if a.gate_all else range(1)
        for i in gate_indices:
            for v in ('a', 'f'):
                frozen = run(engines['frozen_' + v], boards[i], 100000, False)
                diag = run(engines['diag_' + v], boards[i], 100000, True)
                passed = frozen['signature'] == diag['signature']
                emit(dict(type='gate', variant=v, position=rows[i], passed=passed, frozen=frozen, diagnostic=diag))
                print(f'Equivalence {rows[i]["id"]} {v.upper()}: {"PASS" if passed else "FAIL"}', flush=True)
                if not passed:
                    raise SystemExit('Equivalence failed: inspect gate record; screen not started')
                cached[i, v] = diag
        if a.gate_only:
            return
        by_budget = {}
        for budget in a.budgets:
            differences = []
            for i, (row, board) in enumerate(zip(rows, boards)):
                results = {}
                for v in ('a', 'f') if i % 2 == 0 else ('f', 'a'):
                    results[v] = cached[i, v] if (i, v) in cached and budget == 100000 else run(engines['diag_' + v], board, budget, True)
                sa, sf = (summarize(results[v]['metrics']) for v in ('a', 'f'))
                diff = {k: sf[k] - sa[k] if sf[k] is not None and sa[k] is not None else None for k in sa}
                differences.append(diff)
                emit(dict(type='pair', position=row, budget=budget, results=results, summary_a=sa, summary_f=sf, delta=diff))
            summary = {}
            for k in differences[0]:
                vals = [d[k] for d in differences if d[k] is not None]
                summary[k] = dict(n=len(vals), median_delta=statistics.median(vals) if vals else None,
                                  positive=sum(v > 0 for v in vals), negative=sum(v < 0 for v in vals), ties=sum(v == 0 for v in vals))
            by_budget[str(budget)] = summary
            print(f'{budget}: {len(rows)} pairs completed', flush=True)
        diagnostic_count = 2 * len(rows) * len(a.budgets) + (len(cached) if 100000 not in a.budgets else 0)
        emit(dict(type='summary', diagnostic_searches=diagnostic_count, frozen_searches=len(cached), by_budget=by_budget))
        print(f'Completed {diagnostic_count} diagnostic searches + {len(cached)} frozen checks: {a.out}', flush=True)


if __name__ == '__main__':
    main()
