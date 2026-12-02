"""Read the two pinned development archives; no engines or competitor data."""
import hashlib
from pathlib import Path
import json
import zipfile
from collections import Counter

DIAG_SHA='454ba225aabe9e1143c5e1633062a36c5d521f8820413d8e7d4a486c8d8a420b'
N002_SHA='83ee04f40b564b3a07626d2555bb335428064f52daad674a5de48100f7162c2b'
SMALL_SHA='7ad764f99fb7bac6b948ee1881b11c8528088d625dcef43ec3ca5887733f66fa'
NET_SHA='61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b'
FULL_SHA='5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746'
FULL_NET='1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'
BUDGETS=('25000','50000','100000','200000')


def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def exact(r,m,d):
    c=r.get('checkpoints',{}).get(str(d),{}); v=c.get('report') or {}
    if c.get('status')!='cp': return None
    if r.get('move')!=m or type(v.get('cp')) is not int or v.get('depth')!=d or (v.get('pv') or [None])[0]!=m or v.get('mate') is not None or v.get('lowerbound') or v.get('upperbound'):
        raise ValueError('Invalid exact reference')
    return v['cp']


def normalized(fen): return ' '.join(fen.split()[:4])


def source(directory,pattern,h):
    matches=[p for p in sorted(Path(directory).glob(pattern)) if digest(p)==h]
    if not matches: raise FileNotFoundError('Missing exact archive: '+pattern+' SHA256 '+h)
    return matches[0]


def load(diag,n002):
    rows=[];pairs=[];roots={};holdout=set();holdout_boards=set()
    def add(root,children,contrasts,choices,cohort):
        rid=cohort+'/'+root['id']
        if rid in roots or root['game'] in {x['game'] for x in roots.values()} or normalized(root['fen']) in {normalized(x['fen']) for x in roots.values()}:
            raise ValueError('Overlapping development roots')
        roots[rid]=root
        for m,c in children.items():
            rows.append(dict(c,id=rid+'/'+m,root=rid,move=m,root_record=root,cohort=cohort,board_key=normalized(c['fen'])))
        for a,b,sign in contrasts:
            if sign: pairs.append(dict(ids=[rid+'/'+a,rid+'/'+b],root=rid,sign=sign,selected_ids=[rid+'/'+m for m in choices]))
    for path,h in ((diag,DIAG_SHA),(n002,N002_SHA)):
        if digest(path)!=h: raise ValueError('Archive SHA mismatch '+str(path))
    with zipfile.ZipFile(diag) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())): raise ValueError('Bad diagnostic ZIP')
        def read(n): return json.loads(z.read('n004-diagnostic-v1/'+n))
        plan=read('plan.json')
        if (plan['small_sha256'],plan['small_net_sha256'])!=(SMALL_SHA,NET_SHA) or len(plan['roots'])!=43: raise ValueError('Diagnostic identity')
        for i,g in enumerate(plan['roots']):
            r=read(f'root-{i:02}.json'); children={}
            if g['root']!=r['root'] or set(r['searches'])!=set(BUDGETS): raise ValueError('Incomplete diagnostic')
            for m,c in g['children'].items():
                if not c['eligible'] or c['duplicate']: continue
                v=r['children'][m]
                if c['parent_cp'][-1]!=v['teacher_parent_cp'] or v['native']['status']!='ok': raise ValueError('Value mismatch')
                children[m]=dict(fen=c['child']['fen'],target=v['teacher_parent_cp'],archived_raw=v['native']['raw_stm_units'],archived_hidden=v['hidden'],within=c['within_range_cp'],between=c['same_cap_range_cp'])
            if set(children)!=set(r['children']): raise ValueError('Feature mismatch')
            contrasts=[]
            for p in g['pairs']:
                a,b=p['moves']; x=g['children'][a]['parent_cp']; y=g['children'][b]['parent_cp']
                gaps=[u-v if u is not None and v is not None else None for u,v in zip(x,y)]
                s=1 if None not in gaps and min(gaps)>=25 else -1 if None not in gaps and max(gaps)<=-25 else 0
                if s!=p['sign']: raise ValueError('Pair mismatch')
                contrasts.append((a,b,s))
            add(g['root'],children,contrasts,[r['searches'][n]['move'] for n in BUDGETS],'diag')
    with zipfile.ZipFile(n002) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())): raise ValueError('Bad N002 ZIP')
        def read(n): return json.loads(z.read('n002-study/'+n))
        p=read('manifest.json')
        if (p['small_sha256'],p['full_sha256'],p['nets'])!=(SMALL_SHA,FULL_SHA,[FULL_NET,NET_SHA]): raise ValueError('N002 asset identity')
        from itertools import combinations
        for i in range(40):
            g=read(f'group-{i:02}.json');root=g['root'];children={};cps={}
            if root['split']=='holdout':
                holdout.add(root['game']); holdout_boards.update(normalized(c['child_fen']) for c in g['siblings'].values()); continue
            if root['split']!='train': raise ValueError('Unknown split')
            for m,c in g['siblings'].items():
                cp=[exact(c['teacher'],m,d) for d in (26,28,30)];v=c['small_static_child_stm']
                if cp[-1]!=c['teacher_parent_cp']: raise ValueError('N002 score mismatch')
                if cp[-1] is None or c['terminal'] or v['status']!='ok': continue
                children[m]=dict(fen=c['child_fen'],target=cp[-1],archived_raw=v['raw_stm_units'],archived_hidden=None,within=max(cp)-min(cp) if None not in cp else None,between=None);cps[m]=cp
            contrasts=[]
            for a,b in combinations(sorted(children),2):
                gaps=[u-v if u is not None and v is not None else None for u,v in zip(cps[a],cps[b])]
                s=1 if None not in gaps and min(gaps)>=25 else -1 if None not in gaps and max(gaps)<=-25 else 0
                contrasts.append((a,b,s))
            add(root,children,contrasts,[g['runs']['small'][n]['move'] for n in BUDGETS],'n002')
    if holdout & {r['game'] for r in roots.values()}: raise ValueError('N002 holdout game overlap')
    rows=[r for r in rows if r['board_key'] not in holdout_boards]
    counts=Counter(r['board_key'] for r in rows); unique={r['id'] for r in rows if counts[r['board_key']]==1}
    return rows,pairs,dict(roots=len(roots),rows=len(rows),unique_rows=len(unique),eligible_pairs=sum(all(k in unique for k in p['ids']) for p in pairs),excluded_n002_holdout_games=len(holdout))
