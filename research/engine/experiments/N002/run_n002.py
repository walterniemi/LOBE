"""One-click native N002 pilot. No app changes, no GPU or large data downloads."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.request
import zipfile

import chess
import numpy as np

HERE = Path(__file__).resolve().parent
R = HERE.parents[1]
ROOT = R.parents[1]
RESULTS = R/"results"
sys.path.insert(0,str(HERE.parent/"N001"))
from networks import SMALL, NATIVE, file_hash, require_net, engine_batch, static_eval
from smallnet import SmallNet
from recover import dump
FULL_SHA = "5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
PATCH_BLOB = "f5ae9ee9bfbaaa7bba00060a2b829b3e6dd5f5db"
PATCH_URL = "https://raw.githubusercontent.com/lichess-org/stockfish-web/v0.5.0/patches/sf_19_smallnet/0001-simple-mirrored-piece-square-features.patch"
NET_URL = "https://tests.stockfishchess.org/api/nn/nn-61e7af4bb97d.nnue"


def fetch(url, path, check):
    if path.exists():
        check(path)
        return
    req = urllib.request.Request(url,headers={"User-Agent":"lobe-research/1.0"})
    with urllib.request.urlopen(req,timeout=120) as r:
        data=r.read(4_000_001)
    if len(data)>4_000_000:
        raise ValueError("Unexpected download size")
    temp=path.with_suffix(".part")
    temp.write_bytes(data)
    check(temp)
    os.replace(temp,path)


def patch_check(path):
    raw=path.read_bytes()
    oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if oid!=PATCH_BLOB:
        raise ValueError("Smallnet source patch hash mismatch")


def build(cache, net):
    patch=cache/"lichess-smallnet.patch"
    fetch(PATCH_URL,patch,patch_check)
    key=hashlib.sha256((file_hash(HERE/"build_smallnet.sh")+PATCH_BLOB+SMALL["sha256"]).encode()).hexdigest()[:16]
    for work in sorted(cache.glob(key+"-*"),reverse=True):
        exe=work/"src"/"stockfish.exe"
        marker=work/"lobe-build.json"
        if exe.is_file() and marker.is_file() and json.loads(marker.read_text()).get("binary_sha256")==file_hash(exe):
            return exe
    work=cache/(key+"-"+stamp())
    bash=Path(os.environ.get("MSYS2_ROOT",r"C:\msys64"))/"usr"/"bin"/"bash.exe"
    env={**os.environ,"MSYSTEM":"UCRT64","CHERE_INVOKING":"1","LOBE_ROOT":str(ROOT),
         "LOBE_N002_BUILD":str(work),"LOBE_N002_PATCH":str(patch),"LOBE_N002_NET":str(net)}
    logfile=cache/(work.name+".log")
    print("Building isolated smallnet. Log:",logfile,flush=True)
    with logfile.open("x",encoding="utf8") as f:
        # MSYS login shell uses the same UCRT64 setup as the existing research builds.
        proc=subprocess.Popen([str(bash),"-lc",'cd "$(cygpath -u "$LOBE_ROOT")" && bash research/engine/experiments/N002/build_smallnet.sh'],
                              cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:
            if proc.wait(timeout=900):
                raise RuntimeError("Smallnet build failed: "+str(logfile))
        except BaseException:
            if proc.poll() is None:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
                proc.wait()
            raise
    exe=work/"src"/"stockfish.exe"
    dump(work/"lobe-build.json",dict(binary_sha256=file_hash(exe),patch_blob=PATCH_BLOB,
                                      build_script_sha256=file_hash(HERE/"build_smallnet.sh")))
    return exe


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def gate(full, small, fullnet, smallnet, out):
    model=SmallNet(smallnet.read_bytes())
    rows=[json.loads(l) for l in (HERE/"roots.jsonl").read_text().splitlines() if l.strip()]
    checks=[]
    for exe,net in ((full,fullnet),(small,smallnet)):
        trace=engine_batch(exe,net,["position startpos","go perft 4"])
        if not re.search(r"Nodes searched:\s*197281\b",trace):
            raise ValueError("Perft4 failed for "+str(exe))
    # Pre-training parity on all root positions and one legal recorded child each.
    for row in rows:
        board=chess.Board(row["fen"])
        child=board.copy()
        child.push_uci(row["source_move"])
        for b in (board,child):
            if b.is_check() or b.is_game_over():
                continue
            result=static_eval(small,smallnet,b)
            bucket,_,raw=model.features(b)
            if result["raw_stm_units"]!=raw:
                raise ValueError("Python/native raw parity failed at "+b.fen())
            checks.append(dict(id=row["id"],fen=b.fen(),bucket=bucket,raw=raw))
    if not checks:
        raise ValueError("No parity cases")
    if model.export(np.zeros((8,128)))!=model.data:
        raise ValueError("Zero-update export changed N0")
    dump(out,dict(perft4=197281,parity=checks,zero_export=True,
                  full_sha256=file_hash(full),small_sha256=file_hash(small),
                  roots_sha256=file_hash(HERE/"roots.jsonl")))


def run(script,*args):
    cmd=[sys.executable,"-u",str(HERE/script),*map(str,args)]
    print("Stage:",script,flush=True)
    subprocess.run(cmd,cwd=ROOT,check=True)


def archive(study, include):
    dst=RESULTS/("n002-"+stamp()+".zip")
    with zipfile.ZipFile(dst,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for folder in include:
            if folder.is_file():
                z.write(folder,folder.name)
            elif folder.is_dir():
                for p in sorted(folder.rglob("*")):
                    if p.is_file() and p.name!=".running" and p.suffix!=".tmp":
                        z.write(p,str(Path(folder.name)/p.relative_to(folder)))
        z.write(HERE/"roots.jsonl","roots.jsonl")
    print("Upload:",dst,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare",action="store_true",help="Build, check perft and NNUE parity only")
    mode.add_argument("--batch",action="store_true",help="Run screen and grade at most four new roots")
    mode.add_argument("--all",action="store_true",help="Complete remaining 40-root study and fit original pair")
    mode.add_argument("--guarded",action="store_true",help="Train optional second matched pair from completed study")
    p.add_argument("--small",type=Path,help="Use existing compatible native smallnet executable")
    p.add_argument("--study",type=Path,default=RESULTS/"n002-study")
    a=p.parse_args()
    if sys.version_info<(3,11):
        p.error("N002 requires Python 3.11+ with numpy and python-chess")
    RESULTS.mkdir(parents=True,exist_ok=True)
    for n in ("e018.lock","e025-auto.lock","magnitude.lock","referee.lock"):
        if (RESULTS/n).exists():
            p.error("Another research job is active: "+n)
    lock=RESULTS/"n002.lock"
    study=a.study.resolve()
    cache=RESULTS/"n002-builds"
    cache.mkdir(exist_ok=True)
    study.mkdir(parents=True,exist_ok=True)
    gatefile=study/"preflight.json"
    models=study/"models"
    guarded=study/"guarded-models"
    err=study/"last-error.json"
    lock.mkdir()
    try:
        full=ROOT.parent/"LOBE-Arena"/"stockfish-e000.exe"
        fullnet=R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        if file_hash(full)!=FULL_SHA:
            raise ValueError("Frozen full binary mismatch")
        require_net(fullnet,NATIVE)
        smallnet=cache/"nn-61e7af4bb97d.nnue"
        fetch(NET_URL,smallnet,lambda f:require_net(f,SMALL))
        small=a.small.resolve(strict=True) if a.small else build(cache,smallnet)
        # Existing archive must be checked before overwriting its preflight evidence.
        run("test_n002.py")
        if (study/"manifest.json").exists():
            m=json.loads((study/"manifest.json").read_text())
            if (m["small_sha256"]!=file_hash(small)
                    or m["roots_sha256"]!=file_hash(HERE/"roots.jsonl")):
                raise ValueError("Existing study uses another smallnet executable")
        if not gatefile.exists():
            gate(full,small,fullnet,smallnet,gatefile)
        else:
            g=json.loads(gatefile.read_text())
            if (g["small_sha256"]!=file_hash(small) or g["full_sha256"]!=FULL_SHA
                    or g.get("roots_sha256")!=file_hash(HERE/"roots.jsonl")):
                raise ValueError("Preflight identity changed; use a fresh study")
        if err.exists():
            err.unlink()
        if a.prepare:
            print("Preparation passed. No teacher grading or training executed.")
            return
        if not a.guarded:
            run("recover.py","--roots",HERE/"roots.jsonl","--out",study,"--full",full,
                "--small",small,"--full-net",fullnet,"--small-net",smallnet,
                "--full-sha256",FULL_SHA,"--max-new-groups",4 if a.batch else 40)
            complete=sum((study/f"group-{i:02}.json").exists() for i in range(40))
            print(f"Teacher groups: {complete}/40",flush=True)
            if complete!=40:
                return
            if not (study/"recovery.json").exists():
                run("report.py",study,study/"recovery.json")
        elif not all((study/f"group-{i:02}.json").is_file() for i in range(40)):
            raise ValueError("Finish the original 40-root study first")
        dest=guarded if a.guarded else models
        common=("--study",study,"--small-net",smallnet,"--small",small)
        if not (dest/"fit.json").is_file():
            if dest.exists():
                raise ValueError("Partial model folder; preserve/rename it before retrying")
            run("fit.py",*common,"--out",dest,*(["--guarded"] if a.guarded else []))
        if not (dest/"corrections.json").is_file():
            run("corrections.py",*common,"--models",dest,"--out",dest/"corrections.json")
        if not (dest/"candidate-search.json").is_file():
            run("search_candidates.py",*common,"--models",dest,"--full",full,
                "--full-net",fullnet,"--out",dest/"candidate-search.json")
        if err.exists():
            err.unlink()
        print("Completed exploratory pilot. No automatic promotion or further runs.")
    except BaseException as exc:
        dump(err,dict(type=type(exc).__name__,message=str(exc)))
        raise
    finally:
        try:
            archive(study,[study])
        finally:
            lock.rmdir()


if __name__=="__main__":
    main()
