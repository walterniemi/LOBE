"""Five isolated smoke suites; standard-library supervisor, no engine launches."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

HERE=Path(__file__).resolve().parent
SANI=HERE.parent
REPO=HERE.parents[4]
NAMES=("ISA","QUANT","GEO_POL","ACQ_VOC","NX")
TIMEOUT=50  # per child, <=250 seconds of suite time


def child(name,result):
    import unittest
    sys.path.insert(0,str(SANI))
    from checks import SUITES
    start=time.perf_counter()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SUITES[name])
    r=unittest.TextTestRunner(verbosity=2).run(suite)
    data=dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
              skipped=len(r.skipped),seconds=time.perf_counter()-start,
              status="PASS" if r.wasSuccessful() and r.testsRun and not r.skipped else "FAIL")
    result.write_text(json.dumps(data,indent=2),encoding="utf-8")
    return 0 if data["status"]=="PASS" else 1


def git(*args):
    return subprocess.check_output(["git","-C",str(REPO),*args],text=True).strip()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--child",choices=NAMES)
    p.add_argument("--result",type=Path)
    p.add_argument("--out",type=Path,default=REPO.parent/"LOBE-Arena"/"runs")
    a=p.parse_args()
    if a.child:
        if a.result is None:
            p.error("--child needs --result")
        return child(a.child,a.result)
    a.out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run=Path(tempfile.mkdtemp(prefix="sani-smoke-"+stamp+"-",dir=a.out))
    env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
             PYTHONUNBUFFERED="1",PYTHONUTF8="1")
    sources=sorted([*SANI.joinpath("drafts").glob("*.py"),*HERE.glob("*.py")])
    meta=dict(schema="sani-smoke-v1",git_head=git("rev-parse","HEAD"),
              git_status=git("status","--porcelain"),python=sys.version,
              interpreter=sys.executable,timeout_per_suite=TIMEOUT,
              source_sha256={str(f.relative_to(REPO)).replace("\\","/"):
                             hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
    (run/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    report={}
    for name in NAMES:
        print("Running",name,flush=True)
        result=run/(name+".json")
        log=run/(name+".log")
        command=[sys.executable,"-u",str(HERE/"run.py"),"--child",name,"--result",str(result)]
        t=time.perf_counter()
        with log.open("wb") as f:
            try:
                r=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,env=env,
                                 cwd=REPO,timeout=TIMEOUT)
                data=json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
                data["exit_code"]=r.returncode
                if r.returncode or data.get("status")!="PASS":
                    data["status"]="FAIL"
            except subprocess.TimeoutExpired:
                data=dict(status="TIMEOUT",timeout_seconds=TIMEOUT)
        data["process_seconds"]=time.perf_counter()-t
        report[name]=data
        print(name,data["status"],"%.2fs"%data["process_seconds"],flush=True)
        if data["status"]!="PASS":
            print(log.read_text(encoding="utf-8",errors="replace")[-3500:],flush=True)
    summary=dict(suites=report,elapsed_seconds=time.perf_counter()-start,
                 all_pass=all(r["status"]=="PASS" for r in report.values()),
                 limitation="Correctness smoke only; no native timing, chess strength, label calibration or training.")
    (run/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    archive=run.with_suffix(".zip")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(run.iterdir()):
            if f.is_file():
                z.write(f,f.name)
    print("\nUpload this ZIP:\n"+str(archive),flush=True)
    return 0 if summary["all_pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())
