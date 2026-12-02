"""E018 policy family: short development ablation, no automatic referee."""
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

import chess.engine
from run_e018 import R, ROOT, RESULTS, F_SHA, NET_SHA, PIN, sha, dump, perft, signature, search
from benchmark_runner import open_engine, replay

FROZEN="134b7ea246615c6201960f1567c3b2244da8e8fe5ffd4fd6f734a7de8fe67509"
MODES={"F0":"0","F1":"1","F2":"2","F3":"3","C":"4"}
BUDGETS=(100000,250000)
HOLDOUT_IDS=(2,15,1,3,4,5,6)

def corpus():
    # Both cohorts have already been observed; this is development, not confirmation.
    pilot=RESULTS/"e018-20261201T064308223984Z.zip"
    if not pilot.is_file():raise ValueError("Original pilot archive missing: "+str(pilot))
    with zipfile.ZipFile(pilot) as z:
        raw=z.read("positions.jsonl")
        m=json.loads(z.read("manifest.json"))
        if hashlib.sha256(raw).hexdigest()!=m["corpus_sha256"] or m["candidate_sha256"]!=FROZEN:
            raise ValueError("Original pilot identity mismatch")
        pp=[json.loads(l) for l in raw.splitlines() if l.strip()]
    hold=RESULTS/"e018-holdout24-frozen"/"positions.jsonl"
    hm=json.loads((hold.parent/"selection.json").read_bytes())
    if sha(hold)!=hm["corpus_sha256"]:raise ValueError("Holdout source hash mismatch")
    hh={r["id"]:r for l in hold.read_bytes().splitlines() if l.strip() for r in [json.loads(l)]}
    pp.extend(hh[f"e018-h24-{i:03d}"] for i in HOLDOUT_IDS)
    if len(pp)!=20 or len({r["id"] for r in pp})!=20:raise ValueError("Expected 20 unique development roots")
    return pp,dict(pilot_sha256=sha(pilot),observed_holdout_sha256=sha(hold))

def build(run,net):
    here=Path(__file__).parent
    inputs=[here/"build_family.sh",here/"test_family.cpp",here/"family_policy.h",
            *(R/"patches"/(p+".patch") for p in ("E020-F-magnitude","E018-root-relief","E018-family"))]
    hashes={p.name:sha(p) for p in inputs}
    key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()+NET_SHA.encode()+PIN.encode()).hexdigest()[:16]
    builds=RESULTS/"e018-family-builds";builds.mkdir(exist_ok=True)
    for work in sorted(builds.glob(key+"-*"),reverse=True):
        marker=work/"lobe-build.json";exe=work/"src"/"stockfish.exe"
        if marker.is_file() and exe.is_file():
            m=json.loads(marker.read_bytes())
            if m.get("key")==key and m.get("binary_sha256")==sha(exe):
                print("Reusing verified family build:",work,flush=True)
                return exe,hashes
    work=builds/(key+"-"+run.name[-15:])
    bash=Path(os.environ.get("MSYS2_ROOT",r"C:\msys64"))/"usr"/"bin"/"bash.exe"
    env={**os.environ,"MSYSTEM":"UCRT64","CHERE_INVOKING":"1",
         "LOBE_ROOT":str(ROOT),"LOBE_E018_BUILD":str(work)}
    cmd='cd "$(cygpath -u "$LOBE_ROOT")" && bash research/engine/experiments/E018/build_family.sh'
    with (run/"build.log").open("x",encoding="utf8") as log:
        proc=subprocess.Popen([str(bash),"-lc",cmd],cwd=ROOT,env=env,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,encoding="utf8",errors="replace")
        try:
            for line in proc.stdout:print(line,end="",flush=True);log.write(line);log.flush()
            if proc.wait():raise RuntimeError("Family build failed")
        except BaseException:
            if proc.poll() is None:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False);proc.wait()
            raise
    exe=work/"src"/"stockfish.exe"
    dump(work/"lobe-build.json",dict(key=key,binary_sha256=sha(exe)))
    return exe,hashes

def evidence(r):
    return [e for e in r["events"] if not e.startswith("LOBE_E018 telemetry")]

def telemetry(r):
    lines=[e for e in r["events"] if e.startswith("LOBE_E018 telemetry ")]
    if len(lines)!=1:raise ValueError("Missing or duplicate telemetry")
    tokens=lines[0].split()[2:]
    if len(tokens)%2:raise ValueError("Malformed telemetry")
    data=dict(zip(tokens[::2],map(int,tokens[1::2])))
    if set(data)!={"arms","expired","recovered","invalidated","visits","unreduced","budgetRejected","pending"} or min(data.values())<0:
        raise ValueError("Invalid telemetry")
    return data

def main():
    RESULTS.mkdir(parents=True,exist_ok=True)
    if any((RESULTS/n).exists() for n in ("e025-auto.lock","magnitude.lock","referee.lock")):
        raise SystemExit("Another research experiment is active")
    lock=RESULTS/"e018.lock"
    try:lock.mkdir()
    except FileExistsError:raise SystemExit("E018 lock exists; inspect active processes")
    run=RESULTS/("e018-family-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir()
    try:
        f0=ROOT.parent/"LOBE-Arena"/"lobe-magnitude.exe"
        net=R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        if sha(f0)!=F_SHA or sha(net)!=NET_SHA:raise ValueError("Frozen input hash mismatch")
        old=[p for p in sorted((RESULTS/"e018-builds").glob("*/src/stockfish.exe")) if sha(p)==FROZEN]
        if not old:raise ValueError("Original E018 executable not found")
        pp,source=corpus()
        cp=run/"positions.jsonl";cp.write_bytes("".join(json.dumps(r,sort_keys=True)+"\n" for r in pp).encode())
        family,inputs=build(run,net)
        dump(run/"manifest.json",dict(schema="e018-family-v1",cohort="development-observed",
             source_pin=PIN,baseline_sha256=F_SHA,frozen_e018_sha256=FROZEN,family_sha256=sha(family),
             nnue_sha256=NET_SHA,build_inputs=inputs,source=source,corpus_sha256=sha(cp),
             positions=[r["id"] for r in pp],budgets=list(BUDGETS),modes=MODES,
             threads=1,hash_mib=32,notes="At most one intervention; control is not frequency-matched. No timed activation."))
        env=lambda m:{**os.environ,"LOBE_E018":m}
        (run/"perft.log").write_text(perft(family,net,env("0")),encoding="utf8")
        counts={m:Counter() for m in MODES if m!="F0"}
        stats={m:Counter() for m in counts}
        with ExitStack() as stack:
            engines={m:open_engine(stack,(f0 if m=="F0" else family).resolve(),env(v)) for m,v in MODES.items()}
            engines["off"]=open_engine(stack,family.resolve(),env("0"))
            engines["old"]=open_engine(stack,old[0].resolve(),env("1"))
            for e in engines.values():
                e.configure({"EvalFile":str(net.resolve()),"Hash":32,"SyzygyProbeLimit":0});e.ping()
            with (run/"screen.jsonl").open("x",encoding="utf8") as out:
                def emit(r):out.write(json.dumps(r,allow_nan=False)+"\n");out.flush()
                for i,row in enumerate(pp):
                    board=replay(row)
                    for j,budget in enumerate(BUDGETS):
                        names=list(MODES);k=(i+j)%len(names);names=names[k:]+names[:k]
                        # Check baseline and frozen E018 equivalence BEFORE testing new policies.
                        base=search(engines["F0"],board,budget)
                        prior=search(engines["old"],board,budget)
                        orig=search(engines["F1"],board,budget)
                        off=search(engines["off"],board,budget)
                        passed=(signature(base)==signature(off) and not base["events"] and not off["events"]
                                and signature(prior)==signature(orig) and evidence(prior)==evidence(orig))
                        emit(dict(type="gate",position_id=row["id"],nodes_budget=budget,passed=passed,
                                  baseline=base,disabled=off,original=prior,family_f1=orig))
                        if not passed:raise ValueError("Equivalence gate failed "+row["id"])
                        res={"F0":base,"F1":orig}
                        for name in names:
                            if name not in res:res[name]=search(engines[name],board,budget)
                        for name in counts:
                            r=res[name];t=sum(e.startswith("LOBE_E018 trigger ") for e in r["events"])
                            v=sum(e.startswith("LOBE_E018 visit ") for e in r["events"])
                            if t>1 or t!=v:raise ValueError("Intervention accounting mismatch")
                            if not t and signature(r)!=signature(base):raise ValueError("Non-triggered search divergence")
                            counts[name].update(searches=1,triggered=t,
                                changed_vs_F0=int(r["move"]!=base["move"]),
                                changed_vs_F1=int(r["move"]!=orig["move"]))
                            stats[name].update(telemetry(r))
                        emit(dict(type="family",position=row,nodes_budget=budget,results=res))
                        print(row["id"],budget," ".join(f"{m}:{res[m]['move']}" for m in MODES),flush=True)
        summary=dict(status="complete",positions=len(pp),paired_roots=len(pp)*len(BUDGETS),
                     distinct_policy_searches=len(pp)*len(BUDGETS)*len(MODES),
                     additional_gate_searches=len(pp)*len(BUDGETS)*2,
                     results={m:dict(c) for m,c in counts.items()},
                     telemetry={m:dict(c) for m,c in stats.items()})
        dump(run/"summary.json",summary);print(json.dumps(summary,indent=2),flush=True)
    except BaseException as exc:
        dump(run/"error.json",dict(type=type(exc).__name__,message=str(exc)));raise
    finally:
        try:
            bundle=run.with_suffix(".zip")
            with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
                for f in sorted(run.iterdir()):
                    if f.is_file():z.write(f,f.name)
            print("Upload:",bundle,flush=True)
        finally:lock.rmdir()

if __name__=="__main__":main()
