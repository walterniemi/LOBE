"""Offline H4B5 case audit. Python 3.9+, standard library only."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

CASE = 'h4b-060-18'
FROZEN = 'a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def records(raw, tag):
    rows = []
    for line in raw.splitlines():
        if line.startswith(tag + ' '):
            row = {}
            for token in line.split()[1:]:
                k, v = token.split('=', 1)
                require(k not in row, 'duplicate field: ' + k)
                row[k] = int(v) if re.fullmatch(r'-?\d+', v) else v
            rows.append(row)
    return rows


def one(raw, tag):
    rows = records(raw, tag)
    require(len(rows) == 1, 'expected one ' + tag)
    return rows[0]


def update(value, bonus, limit=30000):
    require(limit > 0 and abs(value) <= limit, 'invalid history value')
    bonus = max(-limit, min(limit, bonus))
    product = value * abs(bonus)
    decay = abs(product) // limit * (-1 if product < 0 else 1)
    return value + bonus - decay


def scored(raw):
    # Only remove timing fields before PV; keep score, bounds, nodes and PV.
    rows = []
    for line in raw.splitlines():
        if line.startswith('info depth ') and ' score ' in line:
            head, sep, pv = line.partition(' pv ')
            head = re.sub(r'\s(?:time|nps) \d+(?=\s|$)', '', head)
            rows.append(head + sep + pv)
    require(rows, 'no scored UCI reports')
    return rows


def best(raw):
    rows = [line for line in raw.splitlines() if line.startswith('bestmove ')]
    require(len(rows) == 1, 'expected one bestmove')
    return rows[0]


def metric(line, key):
    m = re.search(r'\b' + key + r' (\d+)\b', line)
    require(m is not None, 'missing UCI field: ' + key)
    return int(m.group(1))


def analyze(off, obs, active, off_uci, obs_uci, active_uci):
    baseline = one(off, 'LOBE_H4B_BASELINE')
    ro, ra = (one(x, 'LOBE_REPLAY') for x in (obs, active))
    for r in (ro, ra):
        require((r['action'], r['reached'], r['matched'], r['fired']) == (8, 1, 1, 0), 'replay mismatch')
    for tag in ('LOBE_REPLAY_PROV', 'LOBE_H4A2'):
        require(one(obs, tag) == one(active, tag), 'witness mismatch: ' + tag)
    plan = records(obs, 'LOBE_H4A_PLAN')
    require(plan == records(active, 'LOBE_H4A_PLAN') and [p['table'] for p in plan] == [1, 2, 3, 4], 'plan mismatch')
    require(not records(obs, 'LOBE_H1_MUT'), 'OBS mutated history')
    mutations = records(active, 'LOBE_H1_MUT')
    require(mutations == [plan[2]], 'unexpected mutation')
    cell = mutations[0]
    require(tuple(cell[k] for k in ('table', 'context', 'a', 'b')) == (3, 85, 11, 58), 'wrong cell')
    require(update(cell['before'], cell['bonus']) == cell['after'], 'native arithmetic mismatch')
    for raw, mask, count in ((obs, 0, 0), (active, 4, 1)):
        tx = one(raw, 'LOBE_H1')
        require((tx['mask'], tx['count'], tx['parsed'], tx['attempted'], tx['validated'], tx['applied'], tx['changed']) == (mask, 4, 1, 1, 1, count, count), 'transaction mismatch')
        require(tx['nodes_before'] == tx['nodes_after'] == 7268 and tx['stop_before'] == tx['stop_after'] == 96 and tx['score'] == -1649, 'transaction invariants')
    for r, raw in ((baseline, off_uci), (ro, obs_uci), (ra, active_uci)):
        require(best(raw).split()[1] == r['best'], 'native/UCI bestmove mismatch')
    x, y, z = map(scored, (off_uci, obs_uci, active_uci))
    require(x == y and best(off_uci) == best(obs_uci) and baseline == {'nodes': ro['nodes'], 'best': ro['best']}, 'OFF/OBS parity failure')
    prefix = 0
    for a, b in zip(x, z):
        if a != b:
            break
        prefix += 1
    require(0 < prefix < min(len(x), len(z)), 'no comparable divergence')
    last = metric(x[prefix-1], 'nodes')
    off_interval = metric(x[prefix], 'nodes') - last
    active_interval = metric(z[prefix], 'nodes') - last
    cert = one(active, 'LOBE_H4A2')
    return {'case': CASE, 'mutation': cell, 'delta': cell['after']-cell['before'],
            'key': str(cert['key']), 'successor_key': str(cert['successor_key']),
            'common_scored_reports': prefix, 'last_common_depth': metric(x[prefix-1], 'depth'),
            'last_common_nodes': last, 'first_different_reports': [x[prefix], z[prefix]],
            'report_interval_nodes': [off_interval, active_interval],
            'report_interval_delta': active_interval-off_interval,
            'actual_worker_nodes': [baseline['nodes'], ra['nodes']],
            'moves': [baseline['best'], ra['best']], 'internal_cause': 'unobserved'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(hashlib.sha256(args.archive.read_bytes()).hexdigest() == FROZEN, 'archive SHA-256 mismatch')
    with ZipFile(args.archive) as z:
        def read(arm, suffix):
            name = CASE + '-' + arm + '.' + suffix + '.txt'
            require(z.namelist().count(name) == 1, 'missing or duplicate member: ' + name)
            return z.read(name).decode('utf-8')
        arms = ('OFF', 'e0001-OBS', 'e0001-C100')
        result = analyze(*(read(a, s) for s in ('stderr', 'uci') for a in arms))
    rows = [r for r in json.loads(args.report.read_text(encoding='utf-8-sig'))['outcomes']['GAP'] if r['id'] == CASE]
    require(len(rows) == 1, 'missing or duplicate GAP result')
    row = rows[0]
    require(row['ordinal'] == 1 and [row['baseline'], row['move']] == result['moves'], 'report mismatch')
    result['archived_referee_gaps_cp'] = row['gaps_cp']
    result['archived_referee_verdict'] = row['verdict']
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
