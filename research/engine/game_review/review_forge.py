"""Review existing accepted Forge games; no new matches or native builds."""
import argparse
from contextlib import nullcontext
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import zipfile
from review_budget import select_jobs

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARENA=ROOT.parent/'LOBE-Arena'
FULL_SHA='5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746'
NET_SHA='1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2'


def jobs(done,sha):
    out=[]
    for (rnd,variant),(attempt,games) in sorted(done.items()):
        if len(games)!=2 or {g['white'] for g in games}!={True,False}:
            raise ValueError('Invalid accepted pair')
        p=attempt/'games.pgn'; h=sha(p)
        for n,g in enumerate(games,1):
            color='white' if g['white'] else 'black'
            out.append(dict(id=f'{rnd:02d}-{variant}-{color}',pgn=str(p),sha256=h,game=n,variant=variant,round=rnd,color=color,plies=g['plies'],result=g['result'],points=g['points'],cause=g['cause']))
    if len({j['id'] for j in out})!=len(out): raise ValueError('Duplicate game')
    return out


def run(a):
    import review_queue as review
    ag=review.ag
    sys.path.insert(0,str(ROOT/'research/engine/experiments/N004'))
    import run_forge_tournament as forge
    from forge_dashboard import terminal_vt
    from review_dashboard import ReviewDashboard
    a.study=a.study.resolve(strict=True);a.out=a.out.resolve()
    for forbidden in (ROOT,a.study):
        if a.out==forbidden or forbidden in a.out.parents or a.out in forbidden.parents:
            raise ValueError('Review output must be separate from source and match study')
    a.chess_js=a.chess_js.resolve(strict=True)
    a.node=str(Path(shutil.which(a.node) or a.node).resolve(strict=True))
    a.offline_owned=True;a.chunk_positions=1000
    plan=ag.load(a.study/'plan.json');base=plan['inputs']
    if base['schema']!=forge.SCHEMA or base['engine']['sha256']!=forge.ENGINE_SHA or base['opponent']!=forge.BASELINE:
        raise ValueError('Expected original frozen Forge tournament')
    if {v:n['sha256'] for v,n in base['nets'].items()}!={v:forge.NETS[m] for v,m in forge.MODELS.items()}:
        raise ValueError('Unexpected Forge model identities')
    ref=ag.ident(a.referee);net=ag.ident(a.network)
    if ref['sha256']!=FULL_SHA or net['sha256']!=NET_SHA: raise ValueError('Frozen independent referee mismatch')
    s=dict(schema='forge-existing-review-v1',study=str(a.study),tournament_plan_sha256=ag.sha(a.study/'plan.json'),referee=ref,network=net,chess_js=ag.ident(a.chess_js),book=ag.ident(a.chess_js.parent/'opening_book.8fa1135a.js'),node=ag.ident(Path(a.node)),depth=15,node_cap=None,great_verify_depth=20,threads=1,hash_mib=16,multipv=2,sources={p.name:ag.sha(p) for p in [Path(__file__),Path(review.__file__),ag.HERE/'analyze_game.py',ag.HERE/'review.js',ag.HERE/'provenance.json',*sorted((ag.HERE/'vendor').glob('*.js'))]})
    subprocess.run([a.node,str(ag.HERE/'review.js'),str(a.chess_js)],input='{"positions":[],"moves":[]}',text=True,encoding='utf-8',stdout=subprocess.PIPE,check=True,timeout=60)
    def known(): return jobs(forge.scan(a.study,plan),ag.sha)
    def selection(all_jobs):
        existing={}
        for j in all_jobs:
            folder=a.out/j['id']
            if (folder/'job.json').is_file() or (folder/'status.json').is_file():
                existing[j['id']]=review.checkpoint(a.out,j)[1]
        chosen=select_jobs(all_jobs,existing,a.review_per_variant)
        return chosen,[j for j in chosen if not existing.get(j['id'],False)]
    print(f'FORGE REVIEW | {a.workers} offline reviewers | D15/D20 | no new games',flush=True)
    if not a.run:
        all_jobs=known();chosen,pending=selection(all_jobs)
        print(f'Preview: {len(all_jobs)} accepted games; {len(chosen)} selected within cap; {len(pending)} unfinished; output {a.out}',flush=True);return
    with forge.lab_lock(),review.queue_lock(a.out):
        if ag.sha(a.study/'plan.json')!=s['tournament_plan_sha256']:raise ValueError('Plan changed')
        mp=a.out/'session.json'
        if mp.exists() and ag.load(mp)!=s:
            old=ag.load(mp)
            def scientific(x):
                x=dict(x);x['sources']={k:v for k,v in x['sources'].items() if k!='review_forge.py'}
                return x
            if not a.resume_dashboard_upgrade or scientific(old)!=scientific(s):
                raise ValueError('Review session changed; --resume-dashboard-upgrade allows UI-only runner upgrade')
            s=old
        if not mp.exists():
            if any(a.out.iterdir()):raise ValueError('Unplanned output')
            ag.save(mp,s)
        if a.resume_stop and (a.out/'STOP').exists():
            (a.out/'STOP').unlink()
            print('Cleared previous review STOP under Arena lock.',flush=True)
        all_jobs=known();chosen,pending=selection(all_jobs)
        print(f'Review budget: {a.review_per_variant}/variant including existing starts; {len(chosen)} selected; {len(pending)} unfinished',flush=True)
        if not pending:
            print('Review sample satisfied. No evaluator launched. Resume gameplay instead.',flush=True)
            return
        completed={}
        for j in all_jobs:
            cp=a.out/j['id']/'status.json'
            if cp.is_file():
                state=ag.load(cp)
                if state.get('job')==j:completed[j['id']]=state
        ag.save(a.out/('review-ui-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json'),
                dict(runner=ag.sha(Path(__file__)),dashboard=ag.sha(HERE/'review_dashboard.py'),budget_source=ag.sha(HERE/'review_budget.py'),review_per_variant=a.review_per_variant,selected_jobs=[j['id'] for j in chosen],workers=a.workers,plain=a.plain))
        deadline=time.monotonic()+a.batch_seconds; errors={}
        # Ctrl+C prevents further batches; existing workers finish their current
        # bounded review or stop after the soft deadline. STOP is checked by workers.
        def stop(*_): (a.out/'STOP').touch()
        previous=signal.signal(signal.SIGINT,stop)
        dash=None if a.plain else ReviewDashboard(a.out,all_jobs,completed,a.workers,terminal_vt)
        old_say=ag.say
        try:
            with (dash if dash else nullcontext()):
                if dash:ag.say=dash.record
                with ThreadPoolExecutor(max_workers=a.workers) as pool:
                    for start in range(0,len(pending),a.workers):
                        if time.monotonic()>=deadline or (a.out/'STOP').exists():break
                        active={}
                        for j in pending[start:start+a.workers]:
                            if dash:dash.launch(j)
                            active[pool.submit(review.worker,a,s,j,0,deadline)]=j
                        for f in as_completed(active):
                            j=active[f]
                            try:
                                r=f.result()
                                if dash:dash.finish(j,r)
                                else:print('REVIEW',j['id'],r['positions'],'/',r['total'],'complete',r['complete'],flush=True)
                            except Exception as e:
                                errors[j['id']]=repr(e)
                                if dash:dash.finish(j,error=e)
                                else:print('FAILED',j['id'],repr(e),flush=True)
        finally:
            ag.say=old_say
            signal.signal(signal.SIGINT,previous)
            summary=review.snapshot(a,all_jobs,s)
            for v in summary['variants'].values():
                for field in ('rating','accuracy'):v['opponent_mean_'+field]=v.pop('stockfish_mean_'+field)
            summary.update(opponent=forge.BASELINE,errors=errors)
            ag.save(a.out/'summary.json',summary)
            dst=ARENA/'runs'/('forge-review-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.zip')
            with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
                for p in sorted(a.out.rglob('*')):
                    if p.is_file() and not p.name.endswith('.tmp') and p.name!='STOP':z.write(p,p.relative_to(a.out).as_posix())
            print('Upload:',dst,flush=True)
        if errors:raise RuntimeError('Review failures recorded in summary.json')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study',type=Path,default=ARENA/'forge-tournament-study-v1')
    p.add_argument('--out',type=Path,default=ARENA/'forge-existing-review-v1')
    p.add_argument('--referee',type=Path,default=ARENA/'stockfish-e000.exe')
    p.add_argument('--network',type=Path,default=ROOT.parent/'LOBE/research/engine/upstream/stockfish/src/nn-1a298aa575a0.nnue')
    p.add_argument('--chess-js',type=Path,default=ROOT.parent/'LobbyChess-Review-Source/static/js/chess.min.js')
    p.add_argument('--node',default='node');p.add_argument('--workers',type=int,choices=range(1,7),default=6)
    p.add_argument('--batch-seconds',type=int,choices=range(1,3601),default=240,metavar='1-3600')
    p.add_argument('--review-per-variant',type=int,choices=range(1,41),default=4,metavar='1-40',help='lifetime distinct game budget per variant, including previously started reviews')
    p.add_argument('--plain',action='store_true',help='show raw evaluator logs instead of dashboard')
    p.add_argument('--resume-stop',action='store_true',help='clear only this review STOP after acquiring both locks')
    p.add_argument('--resume-dashboard-upgrade',action='store_true',help='allow runner UI/budget change for existing review session')
    p.add_argument('--run',action='store_true');run(p.parse_args())

if __name__=='__main__':main()
