"""Offline UCI-report discovery, retention, recovery and interval-regret analysis."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from grade_search_metrics import load_screen, compare, interval


def read_grades(path, screen_hash, manifest, positions, nodes):
    rows = [json.loads(line) for line in Path(path).read_bytes().splitlines() if line.strip()]
    m = rows[0]
    if (m['type'] != 'manifest' or m['screen_sha256'] != screen_hash
            or m['referee_sha256'] != manifest['hashes']['frozen_a']
            or m['threads'] != 1 or m['hash_mib'] != 32 or m['nodes_budget'] != nodes):
        raise ValueError(f'Incompatible grade archive: {path}')
    result = {}
    for row in rows[1:]:
        if row['type'] != 'grade':
            continue
        pid, move = row['position']['id'], row['move']
        if row['position'] != positions[pid] or row['result']['move'] != move:
            raise ValueError('Grade position/move mismatch')
        key = (pid, move)
        if key in result:
            raise ValueError('Duplicate grade in archive')
        result[key] = row['result']
    return result


def merge_grades(target, source):
    for key, value in source.items():
        if key in target and target[key] != value:
            raise ValueError(f'Conflicting cached grade: {key}')
        target[key] = value


def reports(signature, budget, unbounded_only=False):
    """Observed reports only; last report at a node wins, not a completed-iteration guarantee."""
    out = []
    previous = -1
    for line in signature['lines']:
        n = line['nodes']
        if n is None or n < previous or n < 0:
            raise ValueError('Non-monotone or missing UCI node counter')
        previous = n
        if n > budget or not line['pv']:
            continue
        if unbounded_only and (line['lowerbound'] or line['upperbound']):
            continue
        event = dict(nodes=n, depth=line['depth'], move=line['pv'][0],
                     bounded=bool(line['lowerbound'] or line['upperbound']))
        if out and out[-1]['nodes'] == n:
            out[-1] = event
        else:
            out.append(event)
    return out


def preference(moves, grades):
    """Identify moves demonstrably >= every observed candidate at same referee cap."""
    if not moves or any(m not in grades or interval(grades[m]) is None for m in moves):
        return []
    winners = []
    for m in sorted(moves):
        if all(other == m or compare(other, m, grades[other], grades[m])['verdict']
               in ('f_better', 'equal_score') for other in moves):
            winners.append(m)
    return winners


def regret_bounds(move, moves, grades):
    """Regret relative to best observed candidate, not unknown optimal chess move."""
    if move not in grades or interval(grades[move]) is None:
        return None
    current = interval(grades[move])
    lower, upper = 0, 0
    for other in moves:
        if other == move:
            continue
        if other not in grades or interval(grades[other]) is None:
            upper = None
            continue
        rival = interval(grades[other])
        if rival[0] is not None and current[1] is not None:
            lower = max(lower, rival[0] - current[1])
        if upper is not None:
            upper = (None if rival[1] is None or current[0] is None
                     else max(upper, rival[1] - current[0]))
    return lower, upper


def analyze(signature, budget, grades, candidates, unbounded_only=False):
    events = reports(signature, budget, unbounded_only)
    winners = preference(candidates, grades)
    transitions, recoveries = [], []
    first = next((e['nodes'] for e in events if e['move'] in winners), None)
    pending = None
    previous = None
    for e in events:
        if previous is not None and e['move'] != previous['move']:
            old, new = previous['move'], e['move']
            judgement = compare(old, new, grades.get(old, {}), grades.get(new, {}))
            transitions.append(dict(previous=old, **e, **judgement))
            if old in winners and new not in winners and judgement['verdict'] == 'a_better':
                pending = e['nodes']
            if new in winners and pending is not None:
                recoveries.append(dict(regression_nodes=pending, recovery_nodes=e['nodes'],
                                       recovery_latency=e['nodes'] - pending))
                pending = None
        previous = e
    observed = known = bounded = preferred_nodes = lower_area = upper_area = 0
    all_upper = True
    for i, e in enumerate(events):
        width = (events[i+1]['nodes'] if i+1 < len(events) else budget) - e['nodes']
        observed += width
        if e['move'] in winners:
            preferred_nodes += width
        rb = regret_bounds(e['move'], candidates, grades)
        if rb is not None:
            known += width
            lower_area += width * rb[0]
            if rb[1] is not None:
                bounded += width
                upper_area += width * rb[1]
            elif width:
                all_upper = False
        elif width:
            all_upper = False
    after_discovery = budget - first if first is not None else 0
    return dict(events=events, transitions=transitions, preferred_candidates=winners,
                discovery_nodes=first, recoveries=recoveries, open_regression_nodes=pending,
                retention_after_discovery=preferred_nodes / after_discovery if after_discovery else None,
                observed_nodes=observed, graded_current_nodes=known, finite_bound_nodes=bounded,
                regret_lower_cp=lower_area / budget,
                regret_upper_cp=upper_area / budget if all_upper and observed == budget else None,
                observed_regret_lower_cp=lower_area / observed if observed else None,
                observed_regret_upper_cp=upper_area / observed if observed and all_upper else None,
                final_bestmove=signature['move'], last_report=events[-1]['move'] if events else None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--screen', type=Path, required=True)
    p.add_argument('--grades', type=Path, nargs='+', required=True)
    p.add_argument('--grade-nodes', type=int, default=2000000)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--position', action='append', help='Filter position ID; default all')
    p.add_argument('--budget', type=int, action='append', help='Filter node budget; default all')
    a = p.parse_args()
    raw = a.screen.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    manifest, pairs, positions, _ = load_screen(raw)
    if set(a.position or []) - set(positions) or set(a.budget or []) - set(manifest['budgets']):
        p.error('Unknown position or budget')
    grades = {}
    for path in a.grades:
        merge_grades(grades, read_grades(path, digest, manifest, positions, a.grade_nodes))
    # Same candidate universe per position across all archived budgets and engines.
    candidates = defaultdict(set)
    for pair in pairs:
        for result in pair['results'].values():
            sig = result['signature']
            candidates[pair['position']['id']].update([sig['move'], *(l['pv'][0] for l in sig['lines'] if l['pv'])])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as out:
        def emit(row):
            out.write(json.dumps(row, allow_nan=False) + '\n')
            out.flush()
        emit(dict(type='manifest', screen_sha256=digest, grade_sha256=[hashlib.sha256(p.read_bytes()).hexdigest() for p in a.grades],
                  referee_sha256=manifest['hashes']['frozen_a'], grade_nodes=a.grade_nodes))
        count = 0
        for pair in pairs:
            pid, budget = pair['position']['id'], pair['budget']
            if (a.position and pid not in a.position) or (a.budget and budget not in a.budget):
                continue
            scores = {m: grades[pid, m] for m in candidates[pid] if (pid, m) in grades}
            for v, result in pair['results'].items():
                views = {name: analyze(result['signature'], budget, scores, candidates[pid], flag)
                         for name, flag in (('all_reports', False), ('unbounded_reports', True))}
                emit(dict(type='trajectory', position_id=pid, budget=budget, variant=v,
                          candidates=sorted(candidates[pid]), ungraded=sorted(candidates[pid] - scores.keys()), views=views))
                count += 1
        emit(dict(type='summary', trajectories=count))
    print(f'Analyzed {count} trajectories offline: {a.out}')


if __name__ == '__main__':
    main()
