"""Summarize evidence-sensitive PV transitions without running an engine."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import statistics


def magnitude_bounds(lower, upper):
    """Bounds on max(0, delta) and max(0, -delta); None means unbounded."""
    gain = (max(0, lower) if lower is not None else 0,
            max(0, upper) if upper is not None else None)
    loss = (max(0, -upper) if upper is not None else 0,
            max(0, -lower) if lower is not None else None)
    return gain, loss


def add_bounds(a, b):
    return (a[0] + b[0], None if a[1] is None or b[1] is None else a[1] + b[1])


def summarize_view(view):
    counts = Counter()
    gain = loss = (0, 0)
    exact_n = 0
    for t in view['transitions']:
        lo, hi, exact = t['lower_cp'], t['upper_cp'], t['delta_cp']
        if lo is not None and hi is not None and lo > hi:
            raise ValueError('Reversed score interval')
        if exact is not None and (lo != exact or hi != exact):
            raise ValueError('Inconsistent exact score')
        if lo is not None and lo > 0:
            label = 'beneficial'
        elif hi is not None and hi < 0:
            label = 'harmful'
        elif lo == hi == 0:
            label = 'equal'
        else:
            label = 'unresolved'
        expected = {'beneficial':'f_better','harmful':'a_better',
                    'equal':'equal_score','unresolved':'unresolved'}[label]
        if t['verdict'] != expected:
            raise ValueError('Transition verdict does not match score bounds')
        counts[label] += 1
        exact_n += exact is not None
        g, l = magnitude_bounds(lo, hi)
        gain, loss = add_bounds(gain, g), add_bounds(loss, l)
    n = len(view['transitions'])
    eta = None
    if exact_n == n and gain[0] + loss[0] > 0:
        eta = (gain[0] - loss[0]) / (gain[0] + loss[0])
    preferred = view['preferred_candidates']
    return dict(transitions=n, beneficial=counts['beneficial'], harmful=counts['harmful'],
                equal=counts['equal'], unresolved=counts['unresolved'], exact_n=exact_n,
                classified_fraction=(n-counts['unresolved'])/n if n else None,
                gain_cp_bounds=gain, loss_cp_bounds=loss, eta_exact=eta,
                discovery_nodes=view['discovery_nodes'],
                retention=view['retention_after_discovery'],
                recovery_count=len(view['recoveries']) if preferred else None,
                recovery_latencies=[r['recovery_latency'] for r in view['recoveries']],
                open_regression=(view['open_regression_nodes'] is not None) if preferred else None,
                preferred_final=(view['final_bestmove'] in preferred) if preferred else None,
                last_report_matches_final=(view['last_report']==view['final_bestmove']) if view['last_report'] else None,
                regret_lower_cp=view['regret_lower_cp'], regret_upper_cp=view['regret_upper_cp'],
                observed_nodes=view['observed_nodes'], graded_current_nodes=view['graded_current_nodes'],
                finite_bound_nodes=view['finite_bound_nodes'])


def paired_summary(rows):
    """Paired descriptive differences by budget/view; no pooling correlated events."""
    groups = defaultdict(dict)
    for row in rows:
        key = (row['position_id'], row['budget'], row['view'])
        v = row['variant']
        if v not in ('a','f') or v in groups[key]:
            raise ValueError('Duplicate or unknown variant')
        groups[key][v] = row['metrics']
    by_budget = defaultdict(list)
    for (pid,budget,view), pair in groups.items():
        if set(pair) != {'a','f'}:
            raise ValueError('Unpaired trajectory')
        a,f = pair['a'],pair['f']
        # Counts with unknown transitions are observed classified counts, not full counts.
        fields = ('transitions','beneficial','harmful','unresolved','discovery_nodes',
                  'retention','recovery_count','eta_exact','preferred_final')
        diff = {k: f[k]-a[k] if f[k] is not None and a[k] is not None else None for k in fields}
        # Do not subtract one-sided regret bounds and call the result improvement.
        if a['regret_upper_cp'] is not None and f['regret_upper_cp'] is not None:
            diff['regret_delta_lower_cp'] = f['regret_lower_cp']-a['regret_upper_cp']
            diff['regret_delta_upper_cp'] = f['regret_upper_cp']-a['regret_lower_cp']
        else:
            diff['regret_delta_lower_cp'] = diff['regret_delta_upper_cp'] = None
        by_budget[(budget,view)].append(dict(position_id=pid,delta=diff))
    result = []
    for (budget,view), pairs in sorted(by_budget.items()):
        stats = {}
        for k in pairs[0]['delta']:
            values = [p['delta'][k] for p in pairs if p['delta'][k] is not None]
            stats[k] = dict(n=len(values), median=statistics.median(values) if values else None,
                            positive=sum(x>0 for x in values), negative=sum(x<0 for x in values),
                            ties=sum(x==0 for x in values))
        result.append(dict(budget=budget,view=view,pairs=len(pairs),statistics=stats,position_deltas=pairs))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trajectories',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    raw=a.trajectories.read_bytes()
    records=[json.loads(l) for l in raw.splitlines() if l.strip()]
    if len(records)<3 or records[0]['type']!='manifest' or records[-1]['type']!='summary':
        raise ValueError('Incomplete trajectory archive')
    if records[-1]['trajectories']!=len(records)-2:
        raise ValueError('Trajectory count mismatch')
    rows=[]
    for r in records[1:-1]:
        if r['type']!='trajectory' or set(r['views'])!={'all_reports','unbounded_reports'}:
            raise ValueError('Unexpected trajectory record')
        for name,view in r['views'].items():
            rows.append(dict(position_id=r['position_id'],budget=r['budget'],variant=r['variant'],
                             view=name,metrics=summarize_view(view)))
    summaries=paired_summary(rows)
    result=dict(source_sha256=hashlib.sha256(raw).hexdigest(),source_manifest=records[0],
                trajectories=len(records)-2,views=rows,paired_by_budget=summaries,
                caveat='Retrospective referee labels; PV reports are not hidden search state. Counts are correlated within roots and across budgets.')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    print(f'Analyzed {len(records)-2} trajectories, {len(rows)} views: {a.out}')


if __name__=='__main__':
    main()
