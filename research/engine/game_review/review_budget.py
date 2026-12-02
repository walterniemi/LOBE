"""Deterministic diagnostic review budget; never expands an existing sample implicitly."""
from collections import Counter, defaultdict


def select_jobs(jobs, started, per_variant):
    """Return at most per_variant jobs per challenger, counting prior starts.

    Preserve existing jobs before selecting new ones. Prefer losses over draws
    and wins; balance colors within each result class. Historical excess is
    retained in reports but never authorizes another new review.
    """
    if per_variant < 1:
        raise ValueError('review cap must be positive')
    groups = defaultdict(list)
    ids = set()
    for j in jobs:
        if j['id'] in ids:
            raise ValueError('duplicate review job')
        ids.add(j['id'])
        groups[j['variant']].append(j)
    if not set(started) <= ids:
        raise ValueError('existing review job is absent from accepted matches')
    out = []
    for v, group in sorted(groups.items()):
        old = sorted((j for j in group if j['id'] in started), key=lambda j: (not started[j['id']], j['round'], j['id']))
        chosen = old[:per_variant]
        colors = Counter(j['color'] for j in chosen)
        fresh = [j for j in group if j['id'] not in started and j['cause'] != 'time_forfeit']
        while fresh and len(chosen) < per_variant:
            j = min(fresh, key=lambda j: (j['points'], colors[j['color']], j['round'], j['id']))
            fresh.remove(j)
            chosen.append(j)
            colors[j['color']] += 1
        out.extend(chosen)
    return out
