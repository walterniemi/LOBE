"""Bounded deterministic random-access opening sampling (no full-book parsing)."""
import random
import time

def sample_roots(path, excluded, count, seed, validate, progress,
                 cancelled=lambda: False, max_attempts=2000, seconds=20):
    if count < 1 or max_attempts < count or seconds <= 0:
        raise ValueError("Invalid opening sample limits")
    size=path.stat().st_size
    if not size:raise ValueError("Empty opening book")
    rng=random.Random(seed)
    chosen=[];seen=set(excluded);offsets=set()
    deadline=time.monotonic()+seconds
    with path.open("rb") as f:
        for attempt in range(1,max_attempts+1):
            if cancelled():raise InterruptedError("Stopped during opening selection")
            if time.monotonic()>=deadline:break
            offset=rng.randrange(size)
            if offset:
                f.seek(offset-1)
                if f.read(1)!=b"\n":
                    if not f.readline(65537).endswith(b"\n"):continue
            else:f.seek(0)
            start=f.tell()
            if start in offsets:continue
            offsets.add(start)
            raw=f.readline(65537)
            if not raw or len(raw)>65536:continue
            try:
                line=raw.decode("utf-8-sig").strip()
                if not line or line.startswith("#"):continue
                root=validate(line)
            except (UnicodeError,ValueError):
                continue
            if root is None or root in seen:continue
            seen.add(root);chosen.append(root)
            progress(f"[Setup] Opening {len(chosen)}/{count} selected (attempt {attempt}).")
            if len(chosen)==count:
                return chosen,dict(method="seeded byte-offset sampling; next full line",attempts=attempt,
                                   distinct_lines=len(offsets),max_attempts=max_attempts,
                                   selection_seconds_limit=seconds,book_bytes=size)
    raise ValueError(f"Opening sampling stopped: {len(chosen)}/{count} eligible roots; no games started")
