#!/usr/bin/env python3
"""Isolated SF20 builds; no edits to upstream worktree or existing tournaments."""
import argparse, hashlib, json, os, re, shutil, subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
REG=json.loads((D/"registry.json").read_text())
BASE=REG["source"]; NET=REG["network"]; ARMS=["CONTROL"]+REG["arms"]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()
def call(cmd,cwd=None,log=None):
    p=subprocess.run([str(x) for x in cmd],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace",check=False)
    if log:Path(log).write_text(p.stdout,encoding="utf8")
    if p.returncode:raise RuntimeError(f"Failed {cmd}: {p.stdout[-5000:]}")
    return p.stdout
def tree(src):
    names=call(["git","ls-files"],src).splitlines()
    return {n:sha(src/n) for n in names if (src/n).is_file()}
def bench(exe,args=()):
    t=call([exe,"bench",*args],exe.parent)
    m=re.findall(r"Nodes searched\s*:\s*(\d+)",t)
    if not m:raise RuntimeError("No bench result: "+t[-2000:])
    return int(m[-1]),t
def perft(exe):
    t=call([exe,"go","perft","4"],exe.parent)
    if not re.search(r"Nodes searched\s*:\s*197281\b",t):raise RuntimeError("Perft mismatch: "+t[-2000:])
def checked_manifest(build):
    p=build/"build-manifest.json";m=json.loads(p.read_text())
    if m["status"]!="verified_builds" or m["source"]!=BASE:raise RuntimeError("Invalid build manifest")
    expected={"CONTROL"}|{arm+suffix for arm in ARMS[1:] for suffix in ("","-OFF","-COUNT")}
    if set(m["builds"])!=expected or m["registry_sha256"]!=sha(D/"registry.json") or not m["network_sha256"].startswith("cffaa7088d7d"):
        raise RuntimeError("Incomplete or inconsistent build manifest")
    for name,a in m["builds"].items():
        exe=build/a["executable"]
        if sha(exe)!=a["sha256"] or sha(exe.parent/NET)!=m["network_sha256"]:
            raise RuntimeError("Asset changed: "+name)
    return m
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("source","net","out"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--make",default="make");p.add_argument("--cxx",default="g++")
    p.add_argument("--network-sha256",required=True,help="Full trusted SHA-256 from verified S020 build manifest")
    p.add_argument("--arch",default="native");p.add_argument("--jobs",type=int,default=8)
    a=p.parse_args();source=a.source.resolve();net=a.net.resolve();out=a.out.resolve()
    if a.jobs<1:p.error("jobs must be positive")
    if call(["git","rev-parse","HEAD"],source).strip()!=BASE:raise RuntimeError("Wrong source revision")
    ns=sha(net)
    if not re.fullmatch(r"[0-9a-f]{64}",a.network_sha256) or ns!=a.network_sha256 or not ns.startswith("cffaa7088d7d"):raise RuntimeError("Wrong NNUE or missing trusted full hash")
    out.mkdir(parents=True,exist_ok=False)
    test=out/("test_policy.exe" if os.name=="nt" else "test_policy")
    call([a.cxx,"-std=c++17","-Wall","-Wextra","-Werror",D/"test_policy.cpp","-o",test])
    call([test])
    for mode in ("OFF","COUNT"):
        call([a.cxx,"-std=c++17","-Wall","-Wextra","-Werror","-DLOBE20_"+mode,D/"test_policy.cpp","-o",test])
        call([test])
    manifest={"schema":"lobe20-build-v1","status":"incomplete","source":BASE,
              "network":NET,"network_sha256":ns,"architecture":a.arch,
              "compiler":call([a.cxx,"--version"]).splitlines()[0],
              "registry_sha256":sha(D/"registry.json"),"builds":{}}
    parent=None
    for arm in ARMS:
        for mode in (["COMP"] if arm=="CONTROL" else REG["modes"]):
            label=arm if mode=="COMP" else arm+"-"+mode
            dest=out/label
            call(["git","clone","--no-hardlinks","--no-checkout",source,dest])
            call(["git","config","core.autocrlf","false"],dest)
            call(["git","checkout","--detach",BASE],dest)
            before=tree(dest);patch=None
            if arm!="CONTROL":
                patch=D/arm/"engine.patch"
                call(["git","apply","--check",patch],dest)
                call(["git","apply",patch],dest);after=tree(dest)
                call(["git","apply","-R",patch],dest)
                if tree(dest)!=before:raise RuntimeError("Reverse mismatch "+label)
                call(["git","apply",patch],dest)
                if tree(dest)!=after:raise RuntimeError("Reapply mismatch "+label)
                shutil.copyfile(D/"lobe_calibration.h",dest/"src/lobe_calibration.h")
            else:after=before
            src=dest/"src";shutil.copyfile(net,src/NET)
            flags="" if mode=="COMP" else "-DLOBE20_"+mode
            cmd=[a.make,"-j"+str(a.jobs),"build","ARCH="+a.arch,"CXX="+a.cxx,"EXTRACXXFLAGS="+flags]
            print("BUILD",label,flush=True)
            call(cmd,src,dest/"build.log")
            if tree(dest)!=after:raise RuntimeError("Tracked source changed during build")
            if arm!="CONTROL" and sha(src/"lobe_calibration.h")!=sha(D/"lobe_calibration.h"):raise RuntimeError("Header changed")
            exe=src/("stockfish.exe" if os.name=="nt" else "stockfish")
            perft(exe);n,log=bench(exe);(dest/"bench.log").write_text(log,encoding="utf8")
            if label=="CONTROL":
                parent=n
                if n!=REG["bench"]:raise RuntimeError("Parent bench mismatch")
            if mode=="OFF" and n!=parent:raise RuntimeError("OFF bench mismatch "+label)
            if mode=="COUNT" and n!=manifest["builds"][arm]["bench"]:raise RuntimeError("COUNT bench mismatch "+label)
            manifest["builds"][label]={"executable":str(exe.relative_to(out)),"sha256":sha(exe),
                "bench":n,"perft4":197281,"patch_sha256":sha(patch) if patch else None,
                "header_sha256":sha(D/"lobe_calibration.h") if patch else None,
                "changed_sources":{k:after[k] for k in after if after[k]!=before[k]},"command":cmd}
            (out/"build-manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    manifest["status"]="verified_builds"
    (out/"build-manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    print("Build and bench gates complete; activation audit still required.")
if __name__=="__main__":main()
