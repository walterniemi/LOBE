"""Windows-friendly bounded N003 launcher using the completed N002 cache."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
ROOT=R.parents[1]
RESULTS=R/"results"
sys.path.insert(0,str(HERE.parent/"N001"))
from networks import file_hash, require_net, SMALL
from hashlib import sha256


def run(script,*args):
    subprocess.run([sys.executable,"-u",str(HERE/script),*map(str,args)],cwd=ROOT,check=True)


def choose_source(value,label):
    if value is None:
        value=Path(input(label+" (existing file path): ").strip().strip('"'))
    return value.resolve(strict=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--twic",type=Path)
    p.add_argument("--puzzles",type=Path)
    p.add_argument("--exclude",type=Path,action="append",default=[])
    p.add_argument("--small",type=Path)
    p.add_argument("--n002-study",type=Path,default=RESULTS/"n002-study")
    p.add_argument("--batch",type=int,choices=(1,4),default=1)
    p.add_argument("--plan-only",action="store_true")
    a=p.parse_args()
    RESULTS.mkdir(parents=True,exist_ok=True)
    for name in ("n002.lock","e018.lock","e025-auto.lock","magnitude.lock","referee.lock"):
        if (RESULTS/name).exists():
            p.error("Another research job may be active: "+name)
    lock=RESULTS/"n003.lock"
    lock.mkdir()
    corpus=RESULTS/"n003-corpus"
    study=RESULTS/"n003-study-v2"
    diagnostic={}
    try:
        subprocess.run([sys.executable,"-m","unittest","discover","-s",str(HERE),
                        "-p","test_*.py"],check=True,cwd=ROOT)
        previous=json.loads((a.n002_study/"manifest.json").read_text())
        cache=RESULTS/"n002-builds"
        net=cache/"nn-61e7af4bb97d.nnue"
        require_net(net,SMALL)
        choices=[a.small.resolve()] if a.small else [ROOT.parent/"LOBE-Arena"/"stockfish-smallnet.exe",
                                                    *sorted(cache.glob("*/src/stockfish.exe"))]
        small=next((f for f in choices if f.is_file() and
                     file_hash(f)==previous["small_sha256"]),None)
        if small is None:
            raise ValueError("Exact N002 smallnet binary not found; supply --small PATH")
        if not corpus.exists():
            twic=choose_source(a.twic,"TWIC1600 ZIP")
            puzzles=choose_source(a.puzzles,"Decompressed Lichess puzzle CSV")
            prior=[R/"experiments/E010/discovery.jsonl",RESULTS/"f003-holdout20.jsonl",
                   RESULTS/"e025-referee-positions.jsonl"]
            exclusions=list(dict.fromkeys([*(x for x in prior if x.is_file()),*a.exclude]))
            run("freeze_roots.py","--twic",twic,"--puzzles",puzzles,"--out",corpus,
                *(v for x in exclusions for v in ("--exclude",x)))
        elif a.twic or a.puzzles or a.exclude:
            raise ValueError("Corpus already frozen; source/exclusion options cannot change it")
        run("calibrate.py","--corpus",corpus,"--out",study,
            "--full",ROOT.parent/"LOBE-Arena"/"stockfish-e000.exe","--small",small,
            "--full-net",R/"upstream/stockfish/src/nn-1a298aa575a0.nnue",
            "--small-net",net,"--n002-study",a.n002_study,"--max-new-groups",a.batch,
            *(["--plan-only"] if a.plan_only else []))
        diagnostic["status"]="ok"
    except BaseException as e:
        diagnostic.update(status="error",error_type=type(e).__name__,message=str(e))
        raise
    finally:
        try:
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            dst=RESULTS/("n003-"+stamp+".zip")
            with zipfile.ZipFile(dst,"x",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("run-status.json",json.dumps(diagnostic,indent=2))
                for folder in (corpus,study):
                    for f in sorted(folder.glob("*")):
                        if f.is_file() and f.suffix in (".json",".jsonl"):
                            z.write(f,str(Path(folder.name)/f.name))
            print("Upload:",dst,flush=True)
        finally:
            lock.rmdir()

if __name__=="__main__":
    main()
