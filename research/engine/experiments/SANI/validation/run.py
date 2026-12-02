"""Five isolated, time-boxed correctness suites against the frozen SANI sources."""
import argparse
import datetime as dt
import hashlib
import importlib.metadata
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
FROZEN="d0abfd73d465ea06fcedbc312b24d3dbd0c1fd97"
DRAFT_PATH="research/engine/experiments/SANI/drafts"
NAMES=("ISA","QUANT","GEO_POL","ACQ_VOC","NX")
TIMEOUT=50


def dump(path,data):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(data,indent=2,allow_nan=False),encoding="utf-8")
    temp.replace(path)


def child(name,result,draft_root):
    import unittest
    sys.path.insert(0,str(draft_root))
    import checks
    import drafts
    if Path(drafts.__file__).resolve().parent!=draft_root.resolve()/"drafts":
        raise RuntimeError("wrong draft import location")
    journal=result.with_suffix(".jsonl")
    class TimedResult(unittest.TextTestResult):
        def startTest(self,test):
            super().startTest(test)
            self.started=time.perf_counter()
            self.status="PASS"
        def addError(self,test,err):
            self.status="ERROR"
            super().addError(test,err)
        def addFailure(self,test,err):
            self.status="FAIL"
            super().addFailure(test,err)
        def addSkip(self,test,reason):
            self.status="SKIP"
            super().addSkip(test,reason)
        def addSubTest(self,test,subtest,err):
            if err is not None:
                self.status="FAIL"
            super().addSubTest(test,subtest,err)
        def stopTest(self,test):
            with journal.open("a",encoding="utf-8") as f:
                f.write(json.dumps(dict(test=test.id(),status=self.status,
                              seconds=time.perf_counter()-self.started))+"\n")
            super().stopTest(test)
    start=time.perf_counter()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(checks.SUITES[name])
    r=unittest.TextTestRunner(verbosity=2,resultclass=TimedResult).run(suite)
    data=dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
              skipped=len(r.skipped),seconds=time.perf_counter()-start,
              status="PASS" if r.wasSuccessful() and r.testsRun and not r.skipped else "FAIL",
              diagnostics=checks.DIAGNOSTICS,seeds=checks.SEEDS,fixture_plan=checks.FIXTURE_PLAN,
              limitations=checks.LIMITATIONS)
    dump(result,data)
    return 0 if data["status"]=="PASS" else 1


def git(*args):
    return subprocess.check_output(["git","-C",str(REPO),*args],text=True).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze_sources(root):
    # Read raw Git blobs, never archive/checkout-filtered bytes. In particular,
    # Windows line-ending conversion must not alter the frozen source.
    target=root/"drafts"
    target.mkdir(parents=True)
    listing=git("ls-tree","-r",FROZEN,"--",DRAFT_PATH)
    expected={}
    for line in listing.splitlines():
        attrs,name=line.split("\t",1)
        mode,kind,oid=attrs.split()
        if kind=="blob" and Path(name).parent.as_posix()==DRAFT_PATH and name.endswith(".py"):
            if mode!="100644" and mode!="100755":
                raise RuntimeError("unexpected frozen source mode: "+name)
            expected[name]=oid
    if DRAFT_PATH+"/__init__.py" not in expected:
        raise RuntimeError("frozen draft package missing")
    hashes={}
    for name,expected_oid in sorted(expected.items()):
        data=subprocess.check_output(["git","-C",str(REPO),"cat-file","blob",expected_oid])
        oid=hashlib.sha1(("blob %d\0"%len(data)).encode("ascii")+data).hexdigest()
        if expected_oid!=oid:
            raise RuntimeError("frozen source blob mismatch: "+name+
                               " expected="+expected_oid+" actual="+oid)
        dest=target/Path(name).name
        dest.write_bytes(data)
        hashes[name]=sha(dest)
    return hashes


def versions():
    out={}
    for name in ("numpy","python-chess","chess"):
        try:
            out[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name]=None
    return out


def collect_result(result,exit_code):
    if not result.exists():
        return dict(status="MISSING_RESULT",exit_code=exit_code)
    try:
        data=json.loads(result.read_text(encoding="utf-8"))
        if not isinstance(data,dict) or data.get("status") not in ("PASS","FAIL"):
            raise ValueError("invalid result status")
        for key in ("tests","failures","errors","skipped"):
            if type(data.get(key)) is not int or data[key]<0:
                raise ValueError("invalid count: "+key)
        if data["status"]=="PASS" and (not data["tests"] or any(data[k] for k in ("failures","errors","skipped"))):
            raise ValueError("inconsistent pass counts")
        json.dumps(data,allow_nan=False)
        data["exit_code"]=exit_code
        if exit_code:
            data["status"]="FAIL"
        return data
    except (ValueError,TypeError,OSError) as exc:
        return dict(status="MALFORMED_RESULT",exit_code=exit_code,error=repr(exc))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--child",choices=NAMES)
    p.add_argument("--result",type=Path)
    p.add_argument("--draft-root",type=Path)
    p.add_argument("--out",type=Path,default=REPO.parent/"LOBE-Arena"/"runs")
    a=p.parse_args()
    if a.child:
        if a.result is None or a.draft_root is None:
            p.error("--child needs --result and --draft-root")
        return child(a.child,a.result,a.draft_root)
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run=Path(tempfile.mkdtemp(prefix="sani-strength-"+stamp+"-",dir=out))
    env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
             PYTHONUNBUFFERED="1",PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1")
    report={}
    meta=dict(schema="sani-strength-v2",frozen_draft_commit=FROZEN,python=sys.version,
              interpreter=sys.executable,dependency_versions=versions(),timeout_per_suite=TIMEOUT)
    try:
        meta["git_head"]=git("rev-parse","HEAD")
        meta["git_status"]=git("status","--porcelain")
        meta["validation_sha256"]={f.name:sha(f) for f in
                                   (HERE/"checks.py",HERE/"run.py",HERE/"README.md")}
        with tempfile.TemporaryDirectory(prefix="sani-frozen-") as tmp:
            root=Path(tmp)
            hashes=freeze_sources(root)
            meta["frozen_source_sha256"]=hashes
            meta["frozen_source_extraction"]="git cat-file blob (raw bytes)"
            meta["checkout_draft_differences"]=[name for name,h in hashes.items()
                if not (REPO/name).is_file() or sha(REPO/name)!=h]
            meta["checkout_extra_draft_files"]=[str(p.relative_to(REPO)).replace("\\","/")
                for p in sorted((REPO/DRAFT_PATH).glob("*.py"))
                if str(p.relative_to(REPO)).replace("\\","/") not in hashes]
            dump(run/"manifest.json",meta)
            for name in NAMES:
                print("Running",name,flush=True)
                result=run/(name+".json")
                log=run/(name+".log")
                command=[sys.executable,"-u",str(HERE/"run.py"),"--child",name,
                         "--result",str(result),"--draft-root",str(root)]
                t=time.perf_counter()
                with log.open("wb") as f:
                    try:
                        r=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,env=env,
                                         cwd=REPO,timeout=TIMEOUT)
                        data=collect_result(result,r.returncode)
                    except subprocess.TimeoutExpired:
                        data=dict(status="TIMEOUT",timeout_seconds=TIMEOUT)
                    except OSError as exc:
                        data=dict(status="PROCESS_ERROR",error=repr(exc))
                data["process_seconds"]=time.perf_counter()-t
                report[name]=data
                print(name,data["status"],"%.2fs"%data["process_seconds"],flush=True)
                if data["status"]!="PASS":
                    print(log.read_text(encoding="utf-8",errors="replace")[-3500:],flush=True)
    except Exception as exc:
        meta["supervisor_error"]=repr(exc)
        print("Supervisor error:",repr(exc),flush=True)
    finally:
        dump(run/"manifest.json",meta)
        for name in NAMES:
            report.setdefault(name,dict(status="NOT_RUN"))
        summary=dict(suites=report,elapsed_seconds=time.perf_counter()-start,
                     all_pass=all(r["status"]=="PASS" for r in report.values()),
                     limitation="Synthetic correctness only. No engine searches, training, native performance or Elo.")
        dump(run/"summary.json",summary)
        archive=run.with_suffix(".zip")
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(run.iterdir()):
                if f.is_file():
                    z.write(f,f.name)
        print("\nUpload this ZIP:\n"+str(archive),flush=True)
    return 0 if summary["all_pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())
