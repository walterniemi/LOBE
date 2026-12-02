"""Opt-in unresolved or intermediate PV grading, with strict same-budget cache."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
from grade_search_metrics import load_screen, compare
from analyze_search_trajectory import read_grades, merge_grades


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--screen', type=Path, required=True)
    p.add_argument('--grades', type=Path, nargs='+', required=True, help='Original same-screen grades used to identify unresolved choices')
    p.add_argument('--base-nodes', type=int, default=2000000)
    p.add_argument('--cache', type=Path, action='append', default=[], help='Additional archives at target node cap')
    p.add_argument('--referee', type=Path, required=True)
    p.add_argument('--mode', choices=['unresolved', 'trajectory'], required=True)
    p.add_argument('--nodes', type=int, required=True)
    p.add_argument('--position', action='append')
    p.add_argument('--max-new-searches', type=int, default=20)
    p.add_argument('--plan-only', action='store_true')
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    if min(a.nodes, a.base_nodes) <= 0 or a.max_new_searches < 0 or (not a.plan_only and not a.out):
        p.error('Positive budgets, nonnegative cap and output required unless planning')
    raw = a.screen.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    manifest, pairs, positions, _ = load_screen(raw)
    if set(a.position or []) - set(positions):
        p.error('Unknown position ID')
    ref = a.referee.resolve(strict=True)
    ref_hash = hashlib.sha256(ref.read_bytes()).hexdigest()
    if ref_hash != manifest['hashes']['frozen_a']:
        p.error('Referee hash mismatch')
    base, cached = {}, {}
    for path in a.grades:
        merge_grades(base, read_grades(path, digest, manifest, positions, a.base_nodes))
    if a.nodes == a.base_nodes:
        cached.update(base)
    for path in a.cache:
        merge_grades(cached, read_grades(path, digest, manifest, positions, a.nodes))
    targets, selected = defaultdict(set), []
    for pair in pairs:
        pid = pair['position']['id']
        if a.position and pid not in a.position:
            continue
        ma, mf = (pair['results'][v]['signature']['move'] for v in ('a', 'f'))
        if a.mode == 'unresolved':
            if ma == mf:
                continue
            if (pid, ma) not in base or (pid, mf) not in base:
                raise ValueError('Base archive lacks final decision grade')
            if compare(ma, mf, base[pid, ma], base[pid, mf])['verdict'] == 'unresolved':
                targets[pid].update((ma, mf))
                selected.append((pid, pair['budget'], ma, mf))
        else:
            for r in pair['results'].values():
                sig = r['signature']
                targets[pid].update([sig['move'], *(l['pv'][0] for l in sig['lines'] if l['pv'])])
    keys = [(pid, m) for pid in sorted(targets) for m in sorted(targets[pid])]
    new = [key for key in keys if key not in cached]
    print(json.dumps(dict(mode=a.mode, nodes=a.nodes, total=len(keys), reused=len(keys)-len(new),
                          new_searches=len(new), nominal_nodes=len(new)*a.nodes, new_choices=new), indent=2), flush=True)
    if a.plan_only:
        return
    if len(new) > a.max_new_searches:
        p.error('Search cap exceeded; narrow positions or explicitly increase cap')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
    import chess
    import chess.engine
    from benchmark_runner import analyse, open_engine, replay
    boards = {pid: replay(positions[pid]) for pid in targets}
    for pid, move in keys:
        if chess.Move.from_uci(move) not in boards[pid].legal_moves:
            raise ValueError('Illegal archived move')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as out, ExitStack() as stack:
        def emit(row):
            out.write(json.dumps(row, allow_nan=False) + '\n')
            out.flush()
        emit(dict(type='manifest', screen_sha256=digest, referee_sha256=ref_hash,
                  nodes_budget=a.nodes, threads=1, hash_mib=32, mode=a.mode, distinct_choices=len(keys)))
        engine = open_engine(stack, ref) if new else None
        for i, (pid, move) in enumerate(keys, 1):
            reused = (pid, move) in cached
            if not reused:
                cached[pid, move] = analyse(engine, boards[pid], chess.engine.Limit(nodes=a.nodes),
                                            [chess.Move.from_uci(move)], iterations=True)
            result = cached[pid, move]
            if result['move'] != move:
                raise ValueError('Unexpected referee move')
            emit(dict(type='grade', position=positions[pid], move=move, result=result, reused=reused))
            print(f'{i}/{len(keys)} {pid} {move} {"cached" if reused else "graded"}', flush=True)
        for pid, budget, ma, mf in selected:
            emit(dict(type='comparison', position_id=pid, budget=budget, move_a=ma, move_f=mf,
                      **compare(ma, mf, cached[pid, ma], cached[pid, mf])))
        emit(dict(type='summary', new_searches=len(new), distinct_grades=len(keys), comparisons=len(selected)))


if __name__ == '__main__':
    main()
