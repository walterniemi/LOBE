"""Pinned historical evidence and conservative student diagnostic metrics."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import math
import zipfile

SOURCES = {
 'c': ('n003c-20261201T213744223335Z.zip','f0f252dfe196467a3ad27b4365c79235d1cf674e47ddce284a408360f4eed185'),
 'd': ('n003d-20261201T220100573789Z.zip','5d1cfaa02edae5614cc671ebd053e628941893f7bbe4f0539d7601cd5a77ae63'),
 'a': ('acq002a-20261201T222242633156Z.zip','7645b9b52ad201d2f3e3c882dc380f73339ec696b87fb63c504ad1cf517e45d3'),
 'b': ('acq002b-20261201T223439437721Z.zip','f5b5a34e40fd0dd978c54e4aa0f125d0b30e492148bdc53be30bf047d7975fdc'),
 'three': ('acq003-20261201T225146365128Z.zip','549d8415f4e1c1aea4aa2ae2fab8faa16ab3b4aef05c3c5873574a8342151f55'),
}
DEPTHS=(26,28,30)
BUDGETS=(25000,50000,100000,200000)
FULL='5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746'
NET='1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'


def checkpoints(r,m):
    if r['move']!=m: raise ValueError('Forced move mismatch')
    out=[]
    for d in DEPTHS:
        ck=r.get('checkpoints',{}).get(str(d),{}); v=ck.get('report') or {}
        if ck.get('status')!='cp': out.append(None); continue
        if (type(v.get('cp')) is not int or v.get('depth')!=d or (v.get('pv') or [None])[0]!=m
                or v.get('mate') is not None or v.get('lowerbound') or v.get('upperbound')):
            raise ValueError('Invalid exact checkpoint')
        out.append(v['cp'])
    return out


def key(fen): return ' '.join(fen.split()[:4])


def load(directory):
    from contextlib import ExitStack
    with ExitStack() as stack:
        zs={}
        for k,(name,h) in SOURCES.items():
            p=Path(directory)/name
            if sha256(p.read_bytes()).hexdigest()!=h: raise ValueError('Archive identity mismatch: '+name)
            z=stack.enter_context(zipfile.ZipFile(p)); zs[k]=z
            if z.testzip() or len(z.namelist())!=len(set(z.namelist())): raise ValueError('ZIP integrity')
        def read(k,n): return json.loads(zs[k].read(n))
        cm=read('c','n003c-study-v1/manifest.json'); dp=read('d','n003d-study-v1/plan.json')
        if dp['archive_sha256']!=SOURCES['c'][1] or cm['full_sha256']!=FULL or cm['nets'][0]!=NET: raise ValueError('Teacher identity')
        cgroups={r['id']:read('c',f'n003c-study-v1/root-{i:02}.json') for i,r in enumerate(cm['roots'])}
        if any(cgroups[r['id']]['root']!=r for r in cm['roots']): raise ValueError('N003C root identity')
        dr={}
        for i,k in enumerate(dp['targets']):
            rec=read('d',f'n003d-study-v1/deep-{i:03}.json')
            if rec['target']!=k or rec['stage']!='deep': raise ValueError('Target identity')
            dr[k]=rec['report']
        groups=[]
        def add(g,primary,pairs,cohort,repeats):
            rows={}
            for m,r in sorted(primary.items()):
                child=g['children'][m]; cp=checkpoints(r,m)
                other=[dict(source=s,cap=cap,cp=checkpoints(v,m)) for s,cap,v in repeats.get(m,[])]
                same=[x['cp'][-1] for x in other if x['cap']==30000000 and x['cp'][-1] is not None]
                rows[m]=dict(child=child,board_key=key(child['fen']),parent_cp=cp,
                    within_range_cp=max(cp)-min(cp) if None not in cp else None,
                    same_cap_range_cp=max(same)-min(same) if len(same)>1 else None,repeats=other,
                    eligible=not child['terminal'] and not child['in_check'] and cp[-1] is not None)
            contrasts=[]
            for a,b in pairs:
                x,y=rows[a]['parent_cp'],rows[b]['parent_cp']
                gaps=[u-v if u is not None and v is not None else None for u,v in zip(x,y)]
                sign=1 if None not in gaps and min(gaps)>=25 else -1 if None not in gaps and max(gaps)<=-25 else 0
                contrasts.append(dict(moves=[a,b],gaps=gaps,sign=sign))
            groups.append(dict(root=g['root'],cohort=cohort,children=rows,pairs=contrasts))
        for rid in sorted({p['root'] for p in dp['selected']}):
            primary={k.split('/')[1]:r for k,r in dr.items() if k.split('/')[0]==rid}
            add(cgroups[rid],primary,[p['moves'] for p in dp['selected'] if p['root']==rid],'d',{})
        for k,prefix in [('a','acq002a-study-v1'),('b','acq002b-study-v1'),('three','acq003-study-v1')]:
            p=read(k,prefix+'/plan.json')
            if p['full_sha256']!=FULL or p['net_sha256']!=NET: raise ValueError('Teacher identity')
            for field,src in [('archive_sha256','c'),('c_archive_sha256','c'),('a_archive_sha256','a'),('b_archive_sha256','b')]:
                if field in p and p[field]!=SOURCES[src][1]: raise ValueError('Historical link')
            for i,root in enumerate(p['roots']):
                g=read(k,f'{prefix}/root-{i:02}.json')
                if g['root']!=root: raise ValueError('Root mismatch')
                if len(g['moves'])!=2: continue
                repeats={m:[] for m in g['moves']}
                if k=='a':
                    primary=g['deep']['30000000']
                    for cap,rs in g['deep'].items():
                        for m,r in rs.items(): repeats[m].append((cap,int(cap),r))
                else:
                    primary=g['arms']['fixed']['grades']
                    for arm,v in g['arms'].items():
                        parent={'hard_audit':'hard_first','depth_audit':'depth_select'}.get(arm)
                        start=0
                        if parent:
                            old=g['arms'][parent]['attempts']; start=len(old)
                            if v['attempts'][:start]!=old: raise ValueError('Nested audit mismatch')
                        for j,a in enumerate(v['attempts'][start:],start):
                            repeats[a['move']].append((arm+'/'+str(j),a['cap'],a['report']))
                add(g,primary,[g['moves']],k,repeats)
    if len({g['root']['game'] for g in groups})!=len(groups) or len({key(g['root']['fen']) for g in groups})!=len(groups): raise ValueError('Duplicate game/root')
    count=Counter(c['board_key'] for g in groups for c in g['children'].values())
    for g in groups:
        for c in g['children'].values(): c['duplicate']=count[c['board_key']]>1
    return groups


def consequence(pair,choices):
    if not pair['sign']: return None
    a,b=pair['moves']; preferred,inferior=(a,b) if pair['sign']>0 else (b,a)
    states={str(n):'preferred' if choices[str(n)]==preferred else 'inferior' if choices[str(n)]==inferior else 'unknown' for n in BUDGETS}
    c=max((n for n in BUDGETS if states[str(n)]=='inferior'),default=0)
    # Strict common frame: a third move cannot be scored using a two-move reference.
    w=None if 'unknown' in states.values() else 1+math.log2(1+c/25000)*min(1,abs(pair['gaps'][-1])/100)
    return dict(preferred=preferred,inferior=inferior,states=states,observed_inferior_budget=c if c or w is not None else None,weight=w)


def inventory(groups):
    return dict(roots=len(groups),children=sum(len(g['children']) for g in groups),
        eligible_unique_values=sum(c['eligible'] and not c['duplicate'] for g in groups for c in g['children'].values()),
        qualified_pairs=sum(bool(p['sign']) for g in groups for p in g['pairs']))
