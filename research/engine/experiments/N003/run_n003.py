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
from asset_resolver import resolve_exact
from source_inputs import validate_twic, validate_puzzles


def run(script,*args):
    subprocess.run([sys.executable,"-u",str(HERE/script),*map(str,args)],cwd=ROOT,check=True)


def choose_source(value,label,candidates,validate):
    if value is not None:
        path=value.resolve(strict=True)
        validate(path)
        return path
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            validate(candidate)
        except (ValueError, OSError, zipfile.BadZipFile) as e:
            print("Skipping source:",candidate,"-",e,flush=True)
            continue
        print("Using",label+":",candidate,flush=True)
        return candidate.resolve()
    while True:
        raw=input(label+" (existing file path, blank to stop): ").strip().strip('"')
        if not raw:
            raise ValueError("No source selected: "+label)
        try:
            path=Path(raw).resolve(strict=True)
            validate(path)
            return path
        except (ValueError, OSError, zipfile.BadZipFile) as e:
            print("Invalid source:",e,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--twic",type=Path)
    p.add_argument("--puzzles",type=Path)
    p.add_argument("--exclude",type=Path,action="append",default=[])
    p.add_argument("--small",type=Path)
    p.add_argument("--small-net",type=Path,help="Existing original N002 NNUE (exact SHA-256 required)")
    p.add_argument("--n002-study",type=Path,default=RESULTS/"n002-study")
    p.add_argument("--batch",type=int,default=1,choices=range(1,101),metavar="1-100")
    p.add_argument("--non-interactive",action="store_true",help="Require existing frozen corpus and assets; never prompt")
    p.add_argument("--archive-dir",type=Path,default=RESULTS)
    p.add_argument("--stop-file",type=Path,help="Stop between completed roots when this file exists")
    p.add_argument("--plan-only",action="store_true")
    a=p.parse_args()
    print("Python:",sys.executable,sys.version.split()[0],flush=True)
    if sys.version_info < (3,10):
        p.error("N003 requires Python 3.10+ with python-chess and numpy")
    try:
        import chess
        import numpy
    except ImportError as e:
        p.error(f"Use the existing N002 Python environment: {e}")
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
        if a.non_interactive and not corpus.is_dir():
            raise ValueError("Unattended mode requires a frozen N003 corpus. Run preview first.")
        subprocess.run([sys.executable,"-m","unittest","discover","-s",str(HERE),
                        "-p","test_*.py"],check=True,cwd=ROOT)
        previous=json.loads((a.n002_study/"manifest.json").read_text())
        cache=RESULTS/"n002-builds"
        filename="nn-61e7af4bb97d.nnue"
        arena=ROOT.parent/"LOBE-Arena"
        net_choices=[cache/filename,ROOT/"app/engine"/filename,
                     arena/filename,R/"upstream/stockfish/src"/filename,
                     *sorted(cache.glob("*/src/"+filename)),
                     *sorted((ROOT/"app").rglob(filename)),
                     *sorted(RESULTS.glob("*/"+filename)),
                     *sorted(arena.glob("*/"+filename))]
        exe_choices=[arena/"stockfish-smallnet.exe",
                     *sorted(cache.glob("*/src/stockfish.exe")),
                     *sorted(arena.glob("*small*.exe")),
                     *sorted(RESULTS.glob("*/src/stockfish.exe"))]
        no_prompt = (lambda _: "") if a.non_interactive else None
        net=resolve_exact(a.small_net,net_choices,SMALL["sha256"],"original N002 NNUE",prompt=no_prompt)
        small=resolve_exact(a.small,exe_choices,previous["small_sha256"],"N002 smallnet executable",prompt=no_prompt)
        require_net(net,SMALL)
        print("Verified original NNUE:",net,flush=True)
        print("Verified N002 executable:",small,flush=True)
        diagnostic.update(small_net=str(net),small_executable=str(small),
                          small_net_sha256=SMALL["sha256"],small_sha256=previous["small_sha256"])
        if not corpus.exists():
            twic=choose_source(a.twic,"TWIC1600 ZIP",
                               [arena/"twic1600g.zip",arena/"twic1600.zip"],validate_twic)
            puzzles=choose_source(a.puzzles,"Decompressed Lichess puzzle CSV",
                                  [ROOT.parent/"visual-why"/"puzzles.csv"],validate_puzzles)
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
            *(["--plan-only"] if a.plan_only else []),
            *(["--stop-file",a.stop_file.resolve()] if a.stop_file else []))
        diagnostic["status"]="ok"
    except BaseException as e:
        diagnostic.update(status="error",error_type=type(e).__name__,message=str(e))
        raise
    finally:
        try:
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            a.archive_dir.mkdir(parents=True,exist_ok=True)
            dst=a.archive_dir/("n003-"+stamp+".zip")
            diagnostic["completed_roots"]=sum((study/f"group-{i:03}.json").is_file() for i in range(100))
            diagnostic["stop_requested"]=bool(a.stop_file and a.stop_file.exists())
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
