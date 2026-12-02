"""Bounded opening-pair admission; each task owns exactly two game slots."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from time import monotonic


def schedule(tasks, *, start, accept, stopped, max_pairs, seconds=0,
             workers=6, clock=monotonic):
    if workers not in (2,4,6,8) or max_pairs<1 or seconds<0:
        raise ValueError('Invalid scheduler limits')
    tasks=list(tasks); active={}; admitted=completed=0
    begin=clock(); reason='batch_limit'; failure=None
    with ThreadPoolExecutor(max_workers=workers//2) as pool:
        while active or admitted<len(tasks):
            while not failure and len(active)<workers//2 and admitted<len(tasks):
                if stopped(): reason='stop_requested'; break
                if admitted>=max_pairs: reason='batch_limit'; break
                if seconds and clock()-begin>=seconds: reason='soft_deadline'; break
                task=tasks[admitted]
                active[pool.submit(start,task)]=task
                admitted+=1
            if not active: break
            finished,_=wait(active,timeout=.25,return_when=FIRST_COMPLETED)
            for future in finished:
                task=active.pop(future)
                try:
                    result=future.result()
                    accept(task,result)
                    completed+=1
                except Exception as exc:
                    if failure is None: failure=exc
            # Stop admitting after a failure; allow every already running pair
            # to finish and persist its receipt before raising.
            if failure and not active: break
    if failure is not None: raise failure
    if admitted==len(tasks): reason='complete'
    return dict(reason=reason,admitted=admitted,completed=completed)


def compatible_inputs(old,new):
    """Allow provenance changes to only the scheduler and tournament runner."""
    def science(d):
        d=dict(d)
        d.pop('source_commit',None)
        sources=dict(d.pop('sources'))
        for name in ('run_forge_tournament.py','forge_scheduler.py','forge_dashboard.py'):
            sources.pop('research/engine/experiments/N004/'+name,None)
        d['sources']=sources
        return d
    return science(old)==science(new)
