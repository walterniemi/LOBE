"""Build and validate the four QREL descendants, original QREL-1 and a matching clean SF19.

Explicit --build only. No tournament, no package installation. Existing local
Stockfish git checkout, verified full NNUE and MSYS2 UCRT64 are prerequisites.
Every binary is built in a separate worktree; never overwrite prior builds.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
R=ROOT/"research/engine"
ARENA=ROOT.parent/"LOBE-Arena"
PIN="edb0d9db6731067ec50ce619ff372b463bc4dd5d"
NET_NAME="nn-1a298aa575a0.nnue"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
DEFAULT_BUILD=ARENA/"qrel-generation2-build"
BASELINE="Stockfish19"
CONFIG=json.loads((HERE/"variants.json").read_text(encoding="utf-8"))
VARIANTS=tuple(v["id"] for v in CONFIG["variants"])
ALL=(BASELINE,*VARIANTS)
sys.path.insert(0,str(R))
from e000 import CASES, number


def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def dump(path,data):
    path=Path(path)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def git(cwd,*args):
    return subprocess.run(["git","-C",str(cwd),*map(str,args)],check=True,
                          stdout=subprocess.PIPE,timeout=120).stdout


def log(message):
    print(message,flush=True)


def outside(path,root):
    path,root=path.resolve(),root.resolve()
    if path==root or root in path.parents:
        raise ValueError("output must not be inside "+str(root))


@contextmanager
def lab_lock():
    if list((R/"results").glob("*.lock")):
        raise RuntimeError("another local research lock exists")
    shared=ARENA/"runs"
    shared.mkdir(parents=True,exist_ok=True)
    if (shared/".review-queue.lock").exists():
        raise RuntimeError("review queue is active; finish its batch first")
    lock=shared/".active.lock"
    with lock.open("x",encoding="utf-8") as f:
        f.write("QREL generation2 "+str(os.getpid())+"\n")
    try:
        yield
    finally:
        lock.unlink()


def patch_identity(v,head):
    p=(HERE/v["patch"]).resolve()
    rel=p.relative_to(ROOT).as_posix()
    raw=git(ROOT,"show",head+":"+rel)
    if raw!=p.read_bytes().replace(b"\r\n",b"\n"):
        raise ValueError("uncommitted patch: "+rel)
    return raw,hashlib.sha256(raw).hexdigest()


def options(upstream,net,bash,out):
    upstream=upstream.resolve(strict=True)
    net=net.resolve(strict=True)
    bash=bash.resolve(strict=True)
    outside(out,ROOT)
    outside(out,upstream)
    if Path(git(upstream,"rev-parse","--show-toplevel").decode().strip()).resolve()!=upstream:
        raise ValueError("upstream must be an independent initialized Stockfish repository")
    if git(upstream,"cat-file","-t",PIN).strip()!=b"commit":
        raise ValueError("pinned upstream commit missing")
    if sha(net)!=NET_SHA:
        raise ValueError("full NNUE hash mismatch")
    head=git(ROOT,"rev-parse","HEAD").decode().strip()
    if json.loads(git(ROOT,"show",head+":"+str((HERE/"variants.json").relative_to(ROOT)).replace("\\","/")))!=CONFIG:
        raise ValueError("uncommitted variant registry")
    if CONFIG["upstream"]!=PIN or len(set(VARIANTS))!=5:
        raise ValueError("variant registry mismatch")
    patches={v["id"]:patch_identity(v,head)[1] for v in CONFIG["variants"]}
    return dict(schema="qrel-generation2-build-v1",upstream=PIN,source_commit=head,
                upstream_dir=str(upstream),net=str(net),net_sha256=NET_SHA,
                bash=str(bash),bash_sha256=sha(bash),patches=patches,
                command="make -j2 build ARCH=native COMP=mingw",
                builder_sha256=sha(__file__),registry_sha256=sha(HERE/"variants.json"),
                platform=sys.platform)


def uci(exe,text):
    r=subprocess.run([str(exe)],cwd=exe.parent,input=text+"\nquit\n",
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,encoding="utf-8",errors="replace",timeout=60)
    if r.returncode or "CRITICAL ERROR" in r.stdout:
        raise RuntimeError("UCI smoke failed: "+r.stdout)
    return r.stdout


def smoke(exe,net):
    import chess
    import chess.engine
    handshake=uci(exe,"uci\nisready")
    if not re.search(r"^uciok\s*$",handshake,re.M) or not re.search(r"^readyok\s*$",handshake,re.M):
        raise RuntimeError("UCI handshake failed")
    compiler=uci(exe,"compiler")
    perft=[]
    for name,pos,depth,expected in CASES:
        output=uci(exe,f"{pos}\ngo perft {depth}")
        n=number(r"^Nodes searched:\s*(\d+)\s*$",output)
        if n!=expected:
            raise RuntimeError(f"perft mismatch {name} {depth}: {n} != {expected}")
        log(f"  perft {name} D{depth} PASS ({n:,})")
        perft.append(dict(name=name,depth=depth,nodes=n))
    with chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=30) as e:
        if e.id.get("name")!="Stockfish 19":
            raise ValueError("unexpected native UCI engine name")
        e.configure({"Threads":1,"Hash":32,"EvalFile":str(net),
                     "SyzygyProbeLimit":0,"UCI_LimitStrength":False})
        e.ping()
        board=chess.Board()
        for limit in (chess.engine.Limit(nodes=1000),chess.engine.Limit(time=.05)):
            r=e.play(board,limit,game=object())
            if r.move not in board.legal_moves:
                raise RuntimeError("illegal smoke move")
        with e.analysis(board,chess.engine.Limit(nodes=1000000),game=object()) as running:
            running.stop()
            if running.wait().move not in board.legal_moves:
                raise RuntimeError("stop smoke failed")
    return dict(perft=perft,uci=handshake,compiler=compiler,legal_stop_smoke=True)


def verify_builds(folder,base=None):
    plan=load(folder/"build-plan.json")
    if base is not None and plan!=base:
        raise ValueError("build plan changed")
    if (plan["upstream"]!=PIN or plan["net_sha256"]!=NET_SHA or
            plan["registry_sha256"]!=sha(HERE/"variants.json")):
        raise ValueError("wrong build family")
    builds={}
    for name in ALL:
        d=folder/name
        data=load(d/"validated.json")
        exe=d/"stockfish/src/stockfish.exe"
        if (data["id"]!=name or data["plan"]!=plan or sha(exe)!=data["binary_sha256"]
                or not data["smoke"]["legal_stop_smoke"]
                or len(data["smoke"]["perft"])!=len(CASES)):
            raise ValueError("invalid build evidence "+name)
        for case,record in zip(CASES,data["smoke"]["perft"]):
            if (record["name"],record["depth"],record["nodes"])!=(case[0],case[2],case[3]):
                raise ValueError("invalid perft evidence "+name)
        builds[name]=dict(path=str(exe.resolve()),sha256=data["binary_sha256"],
                          evidence_sha256=sha(d/"validated.json"),
                          staged_tree=data["staged_tree"])
    if len({x["sha256"] for x in builds.values()})!=len(ALL):
        raise ValueError("duplicate executable identities")
    if len({load(folder/n/"validated.json")["smoke"]["compiler"] for n in ALL})!=1:
        raise ValueError("compiler identity differs across builds")
    if sha(Path(plan["net"]))!=NET_SHA:
        raise ValueError("network changed")
    return plan,builds


def build_one(folder,base,name):
    d=folder/name
    work=d/"stockfish"
    if (d/"validated.json").exists():
        data=load(d/"validated.json")
        if data["plan"]!=base or sha(work/"src/stockfish.exe")!=data["binary_sha256"]:
            raise ValueError("cached build identity mismatch")
        log("REUSE "+name)
        return
    if d.exists():
        raise ValueError("incomplete build directory: "+str(d)+"; inspect and use a new build folder")
    d.mkdir()
    upstream=Path(base["upstream_dir"])
    git(upstream,"worktree","add","--detach",work,PIN)
    if git(work,"status","--porcelain"):
        raise ValueError("new worktree not clean")
    if name!=BASELINE:
        v=next(v for v in CONFIG["variants"] if v["id"]==name)
        raw,h=patch_identity(v,base["source_commit"])
        if h!=base["patches"][name]:
            raise ValueError("patch changed")
        patch=d/"variant.patch"
        patch.write_bytes(raw)
        git(work,"apply","--check","--index",patch)
        git(work,"apply","--index",patch)
        changed=set(git(work,"diff","--cached","--name-only","-z").decode().split("\0"))-{""}
        if changed!={v["file"],*v["extra"]}:
            raise ValueError("unexpected native patch surface")
    staged=git(work,"write-tree").decode().strip()
    shutil.copyfile(base["net"],work/"src"/NET_NAME)
    env=dict(os.environ,MSYSTEM="UCRT64",CHERE_INVOKING="1",QBUILD_SRC=str(work/"src"))
    cmd=[base["bash"],"-lc",'set -e; export PATH=/ucrt64/bin:/usr/bin:$PATH; cd "$(cygpath -u "$QBUILD_SRC")"; g++ --version; make -j2 build ARCH=native COMP=mingw']
    log("BUILD "+name+" (two compiler workers)")
    with (d/"build.log").open("x",encoding="utf-8") as f:
        proc=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,encoding="utf-8",errors="replace")
        try:
            for line in proc.stdout:
                print(line,end="",flush=True)
                f.write(line);f.flush()
            if proc.wait():
                raise RuntimeError("build failed "+name)
        except BaseException:
            if proc.poll() is None:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
                proc.wait(timeout=30)
            raise
    if sha(work/"src"/NET_NAME)!=NET_SHA:
        raise ValueError("build NNUE changed")
    exe=work/"src/stockfish.exe"
    report=smoke(exe,Path(base["net"]))
    dump(d/"validated.json",dict(id=name,plan=base,staged_tree=staged,
                                 binary_sha256=sha(exe),smoke=report))
    log("VALIDATED "+name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sibling=ROOT.parent/"LOBE/research/engine/upstream/stockfish"
    default_up=sibling if (sibling/".git").exists() else R/"upstream/stockfish"
    p.add_argument("--upstream",type=Path,default=default_up)
    p.add_argument("--nnue",type=Path)
    p.add_argument("--bash",type=Path,default=Path(r"C:\msys64\usr\bin\bash.exe"))
    p.add_argument("--out",type=Path,default=DEFAULT_BUILD)
    p.add_argument("--build",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32":
        p.error("Windows UCRT64 build workflow")
    folder=a.out.resolve()
    base=options(a.upstream,a.nnue or a.upstream/"src"/NET_NAME,a.bash,folder)
    log(json.dumps(base,indent=2))
    log("Native builds: "+", ".join(ALL))
    if not a.build:
        log("Preview only; no worktree, compiler or engine launched.")
        return
    with lab_lock():
        folder.mkdir(parents=True,exist_ok=True)
        m=folder/"build-plan.json"
        if m.exists():
            if load(m)!=base:
                raise ValueError("build plan changed; choose new output")
        else:
            if any(folder.iterdir()):
                raise ValueError("nonempty unplanned build directory")
            dump(m,base)
        for name in ALL:
            build_one(folder,base,name)
        verify_builds(folder,base)
        log("All six native binaries passed smoke gates. No tournament launched.")


if __name__=="__main__":
    main()
