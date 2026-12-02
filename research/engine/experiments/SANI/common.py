"""Shared sidecar utilities. Read frozen N003 archives without extracting them."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1]
ROOT = ENGINE.parents[1]
for folder in (HERE.parent/"N002", HERE.parent/"N001",
               ENGINE/"benchmarks", ENGINE/"forensics"):
    sys.path.insert(0, str(folder))

FULL_SHA = "5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
FULL_NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
SMALL_NET_SHA = "61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b"


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,allow_nan=False,indent=2)+"\n",encoding="utf8")
    os.replace(tmp,path)


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf8").splitlines()
            if line.strip()]


def archive_groups(path):
    with zipfile.ZipFile(path) as z:
        if len(set(z.namelist()))!=len(z.namelist()) or z.testzip() is not None:
            raise ValueError("Corrupt or duplicate ZIP members")
        raw=z.read("n003-corpus/roots.jsonl")
        selraw=z.read("n003-corpus/selection.json")
        selection=json.loads(selraw)
        manifest=json.loads(z.read("n003-study-v2/manifest.json"))
        rows=[json.loads(l) for l in raw.splitlines() if l.strip()]
        if (manifest["schema"]!="n003-calibration-v2"
                or len(rows)!=100 or len({r["id"] for r in rows})!=100
                or sha_bytes(raw)!=selection["roots_sha256"]
                or sha_bytes(raw)!=manifest["roots_sha256"]
                or sha_bytes(selraw)!=manifest["selection_sha256"]
                or manifest["full_sha256"]!=FULL_SHA
                or manifest["nets"]!=[FULL_NET_SHA,SMALL_NET_SHA]):
            raise ValueError("Unexpected N003 archive identity")
        groups=[]
        for i,row in enumerate(rows):
            key=f"n003-study-v2/group-{i:03}.json"
            if key not in z.namelist():
                continue
            g=json.loads(z.read(key))
            if g["root"]!=row or ("deep" in g)!=row["deep_audit"] or "children" not in g:
                raise ValueError("Root/group mismatch: "+key)
            groups.append(g)
    return manifest,rows,groups


def exact(report):
    cp=report.get("cp")
    if (not report.get("score_reported") or report.get("lowerbound")
            or report.get("upperbound") or report.get("mate") is not None
            or not isinstance(cp,int) or isinstance(cp,bool)):
        return None
    return cp


def stable_preference(a,b,margin=25):
    """Two independent cheap tiers; provisional direction, not D30 qualification."""
    diffs=[]
    for tier in ("200000","1000000"):
        x,y=exact(a.get(tier,{})),exact(b.get(tier,{}))
        if x is None or y is None:
            return None
        diffs.append(x-y)
    return diffs[-1] if min(diffs)>=margin or max(diffs)<=-margin else None


def require_assets(full,fullnet,small=None,smallnet=None,small_sha=None):
    if sha(full)!=FULL_SHA or sha(fullnet)!=FULL_NET_SHA:
        raise ValueError("Frozen full engine/network mismatch")
    if small is not None:
        if not small_sha or sha(small)!=small_sha or sha(smallnet)!=SMALL_NET_SHA:
            raise ValueError("Frozen small engine/network mismatch")


def board_key(fen):
    # Deliberately conservative: exact first four FEN fields, not opening independence.
    return " ".join(fen.split()[:4])


def lock_results():
    """Cooperative lock; legacy launchers are not guaranteed to recognize it."""
    results=ENGINE/"results"
    results.mkdir(parents=True,exist_ok=True)
    for name in ("n002.lock","n003.lock","e018.lock","e025-auto.lock",
                 "magnitude.lock","referee.lock"):
        if (results/name).exists():
            raise RuntimeError("Another research job may be active: "+name)
    if (ROOT.parent/"LOBE-Arena/runs/.active.lock").exists() and not os.getenv("LOBE_RUN_DIR"):
        raise RuntimeError("Dedicated runner is active")
    lock=results/"sani-sidecar.lock"
    lock.mkdir()
    return lock
