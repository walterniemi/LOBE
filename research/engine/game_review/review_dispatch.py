"""Refill review slots independently; the coordinator owns all UI updates."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED


def dispatch(jobs, workers, stopped, start, finish, launch=lambda job: None):
    if not 1 <= workers <= 6:
        raise ValueError('review workers must be 1..6')
    pending = iter(jobs)
    active = {}
    exhausted = False
    failed = False
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while True:
            while not exhausted and not failed and len(active) < workers and not stopped():
                try:
                    job = next(pending)
                except StopIteration:
                    exhausted = True
                    break
                launch(job)
                active[pool.submit(start, job)] = job
            if not active:
                break
            done, _ = wait(active, timeout=.25, return_when=FIRST_COMPLETED)
            for future in done:
                job = active.pop(future)
                try:
                    result = future.result()
                except Exception as error:
                    failed = True
                    finish(job, None, error)
                else:
                    finish(job, result, None)
