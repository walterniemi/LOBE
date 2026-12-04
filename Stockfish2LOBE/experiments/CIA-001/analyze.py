# CIA-001 descriptive analysis. Usage: python -I analyze.py <run directory> <absolute path of this folder>
import json,sys,random,collections
sys.path.insert(0,sys.argv[2]); sys.path.insert(0,sys.argv[2]+'/../CMRA-QUARTET'); sys.dont_write_bytecode=True
from cia001 import *
O=sys.argv[1]
s=json.load(open(O+'/summary.json'));rec=load_records(__import__('pathlib').Path(O+'/records.jsonl'))
rows=json.load(open(sys.argv[2]+'/cohort-124.json'))['positions']
print(s['stages'],s['records'],len(s['diag_vs_competitive_moves']['mismatches']),s['diag_vs_competitive_moves']['compared'])
ref=[x for x in rec.values() if x['stage']=='referee']
for n in REFEREE:
    g=[x for x in ref if x['nodes']==n]
    print('ref',n,len(g),'bounded',sum(bool(x['final']['bound']) for x in g),'mate',sum(x['final']['mate'] is not None for x in g))
print('nodes',sum(x['final']['nodes'] for x in rec.values()))
rng=random.Random(1)
def ci(v):
    b=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(4000));return round(b[100],1),round(b[3899],1)
for refn in REFEREE:
  for n in (LOW,HIGH):
    data=collections.defaultdict(dict)
    for r in rows:
        p=r['position']
        se={x['forced']:x for x in ref if x['position']==p and x['nodes']==refn}
        com=common_depth_scores(se); fin={m:x['final'] for m,x in se.items()}
        clean=all(f['cp'] is not None and not f['bound'] for f in fin.values())
        best=max(fin.values(),key=lambda f:f['cp']) if clean else None
        for e in ENGINES:
            m=rec[f's|{e}|{p}|{n}']['move'];c=rec[f's|{CONTROL}|{p}|{n}']['move']
            d=data[e]
            d[p]=dict(cls=r['class'],diff=m!=c,com=None if not com else max(com.values())-com[m],comd=None if not com else com[m]-com[c],
              strict=fin[m]['cp'] is not None and best is not None and fin[m]['depth']==best['depth'] and best['cp']-fin[m]['cp'], sq=bool(best and fin[m]['depth']==best['depth']),
              delta=0 if m==c else (fin[m]['cp']-fin[c]['cp'] if all(fin[k]['cp'] is not None and not fin[k]['bound'] for k in (m,c)) and fin[m]['depth']==fin[c]['depth'] else None))
    print(f'\n== search {n} referee {refn}')
    for e,d in data.items():
        v=list(d.values())
        com=[x['com'] for x in v if x['com'] is not None]; cd=[x['comd'] for x in v if x['comd'] is not None]
        sq=[x['strict'] for x in v if x['sq']]
        dd=[x['delta'] for x in v if x['diff'] and x['delta'] is not None]
        med=sorted(com)[len(com)//2]
        print(f"{e:16} diff {sum(x['diff'] for x in v)} | strict q{len(sq)} {sum(sq)/len(sq):.1f} | common q{len(com)} mean {sum(com)/len(com):.1f} med {med} >=50:{sum(x>=50 for x in com)} | delta_vs_S000 {sum(cd)/len(cd):+.2f} ci {ci(cd)} better {sum(x>0 for x in cd)} worse {sum(x<0 for x in cd)} | strictdiff q{len(dd)} {sum(dd)/len(dd) if dd else 0:+.1f}")
    if refn==REFEREE[1]:
        for cl in ('persistent_disagreement','emerging_disagreement','unanimous_reversal'):
            print(' ',cl,' '.join(f"{e.split('-')[-1]} {sum(x['com'] for x in d.values() if x['cls']==cl and x['com'] is not None)/max(1,sum(1 for x in d.values() if x['cls']==cl and x['com'] is not None)):.1f}" for e,d in data.items()))
for e in ENGINES:
    for n in (LOW,HIGH):
        g=[rec[f"s|{e}|{r['position']}|{n}"] for r in rows]
        print(e,n,round(sum(x['final']['nodes'] for x in g)/124),round(sum(x['final']['depth'] for x in g)/124,2))
# referee stability
same=tot=0
for r in rows:
    tops=[]
    for refn in REFEREE:
        se={x['forced']:x for x in ref if x['position']==r['position'] and x['nodes']==refn}
        c=common_depth_scores(se)
        if c and len(c)>1: tops.append({m for m in c if c[m]==max(c.values())})
    if len(tops)==2: tot+=1; same+=bool(tops[0]&tops[1])
print('referee top move agreement 1M vs 5M',same,tot)
for e in ENGINES:
    ch=sum(rec[f"s|{e}|{r['position']}|{LOW}"]['move']!=rec[f"s|{e}|{r['position']}|{HIGH}"]['move'] for r in rows); print(e,'changed 100k->1M',ch)
