"""ACQ-002A: frozen fresh-root selection and paired cap accounting."""
from collections import Counter
from hashlib import sha256
import json
import zipfile

ARCHIVE_SHA = 'f0f252dfe196467a3ad27b4365c79235d1cf674e47ddce284a408360f4eed185'
GROUPS = ('ordinary', 'advanced-pawn', 'quiet-defense', 'tactical')
CAPS = (30_000_000, 50_000_000)
DEPTHS = (26, 28, 30)
SEED = 'ACQ-002A-v1'


def digest(data):
    return sha256(data).hexdigest()


def rank(s):
    return digest((SEED + '/' + s).encode())


def board_key(row):
    return ' '.join(row['fen'].split()[:4])


def select(path):
    if digest(path.read_bytes()) != ARCHIVE_SHA:
        raise ValueError('Expected exact completed N003-C ZIP: ' + ARCHIVE_SHA)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('Archive integrity failure')
        m = json.loads(z.read('n003c-study-v1/manifest.json'))
        raw = z.read('n003c-corpus/roots.jsonl')
        sel = z.read('n003c-corpus/selection.json')
        if m['schema'] != 'n003c-v1' or digest(raw) != m['pool_sha256'] or digest(sel) != m['selection_sha256']:
            raise ValueError('Pool identity mismatch')
        pool = [json.loads(l) for l in raw.splitlines() if l.strip()]
        used = m['roots']
        if len(used) != 20 or any(json.loads(z.read(f'n003c-study-v1/root-{i:02}.json'))['root'] != r for i,r in enumerate(used)):
            raise ValueError('Expected complete original pilot')
    if (len(pool) != 100 or len({r['game'] for r in pool}) != 100 or len({board_key(r) for r in pool}) != 100
            or Counter(r['group'] for r in pool) != dict.fromkeys(GROUPS,25)):
        raise ValueError('Invalid frozen pool')
    prior_games = {r['game'] for r in used}; prior_boards = {board_key(r) for r in used}
    fresh = [r for r in pool if r['game'] not in prior_games and board_key(r) not in prior_boards]
    if len(fresh) != 80 or Counter(r['group'] for r in fresh) != dict.fromkeys(GROUPS,20):
        raise ValueError('Expected 80 fresh roots')
    buckets = {g: sorted((r for r in fresh if r['group'] == g), key=lambda r: rank(r['game']+'/'+r['fen']))[:2] for g in GROUPS}
    rows = [dict(buckets[g][i], source_pool_id=buckets[g][i]['id'], id=f'acq002a-{g}-{i+1:02}') for i in range(2) for g in GROUPS]
    return m, rows


def nodes(r):
    n = r.get('nodes')
    if type(n) is not int or n < 0:
        raise ValueError('Missing actual node count')
    return n


def qualified(grades, moves):
    if len(moves) != 2 or len(set(moves)) != 2 or set(grades) != set(moves):
        raise ValueError('Expected identical two-move candidate frame')
    gaps = []
    for d in DEPTHS:
        vals = []
        for move in moves:
            r = grades[move]; ck = r.get('checkpoints', {}).get(str(d), {}); v = ck.get('report') or {}
            if (r.get('move') != move or ck.get('status') != 'cp' or type(v.get('cp')) is not int
                    or v.get('depth') != d or (v.get('pv') or [None])[0] != move
                    or v.get('mate') is not None or v.get('lowerbound') or v.get('upperbound')):
                return dict(direction=0, gap=None, status='missing_or_bounded')
            vals.append(v['cp'])
        gaps.append(vals[0]-vals[1])
    sign = 1 if min(gaps) >= 25 else -1 if max(gaps) <= -25 else 0
    return dict(direction=sign, gap=gaps[-1], gaps=gaps, status='stable' if sign else 'no_stable_margin')


def summarize(groups):
    outcomes = Counter(); arms = {str(c): Counter() for c in CAPS}; rows = []
    shared = 0
    for g in groups:
        moves = g['moves']; pair = {}
        cost = sum(nodes(r) for r in g['discovery'].values()) + sum(nodes(r) for r in g['cheap'].values())
        shared += cost
        if len(moves) < 2:
            outcomes['no_pair'] += 1
            rows.append(dict(root=g['root']['id'], outcome='no_pair', shared_nodes=cost)); continue
        for cap in CAPS:
            k = str(cap); grades = g['deep'][k]; q = qualified(grades,moves); pair[k] = q
            a = arms[k]; a['deep_nodes'] += sum(nodes(r) for r in grades.values()); a['moves'] += len(grades)
            a['exact_d30'] += sum(r.get('checkpoints',{}).get('30',{}).get('status') == 'cp' for r in grades.values())
            a['qualified_pairs'] += bool(q['direction'])
            a['small_margin_pairs'] += bool(q['direction'] and abs(q['gap']) < 100)
        x,y = (pair[str(c)]['direction'] for c in CAPS)
        outcome = ('same' if x == y else 'opposite') if x and y else '30m_only' if x else '50m_only' if y else 'both_unresolved'
        outcomes[outcome] += 1
        rows.append(dict(root=g['root']['id'], moves=moves, shared_nodes=cost, caps=pair, outcome=outcome))
    for a in arms.values():
        a['standalone_nodes'] = shared + a['deep_nodes']
    return dict(roots=len(groups), shared_nodes=shared, arms={k:dict(a) for k,a in arms.items()}, outcomes=dict(outcomes),
                actual_experiment_nodes=shared+sum(a['deep_nodes'] for a in arms.values()), rows=rows,
                limitation='Paired fresh cold searches; 4-thread trajectories can differ. Neither cap is ground truth. Small margin is not measured difficulty. No training acceptance.')
