"""Magnitude-P: same 100K fixed-node match loop as E018; independent frozen plan."""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import threading

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"E018"))
import run_fixed_match as m
from run_e018 import perft

def build(variant="P"):
    here=Path(__file__).parent
    patch={"P":"E047-P-promotion-ready.patch","Attack":"E047-A-attack-filter.patch","PA":"E047-PA-combined.patch",
           "M320":"E048-M320.patch","M448":"E048-M448.patch","M512":"E048-M512.patch"}[variant]
    script="build.sh" if variant=="P" else "build_variant.sh"
    inputs=[here/script,m.R/"patches"/patch]
    hashes={p.name:m.sha(p) for p in inputs}
    key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()+m.NET_SHA.encode()+m.PIN.encode()).hexdigest()[:16]
    builds=m.RESULTS/"e047-builds";builds.mkdir(parents=True,exist_ok=True)
    for work in sorted(builds.glob(key+"-*"),reverse=True):
        marker=work/"lobe-build.json";exe=work/"src"/"stockfish.exe"
        if marker.is_file() and exe.is_file():
            meta=json.loads(marker.read_bytes())
            if meta.get("key")==key and meta.get("binary_sha256")==m.sha(exe):
                print(f"Reusing verified Magnitude-{variant} build:",work,flush=True)
                return exe
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    work=builds/(key+"-"+stamp)
    logfile=builds/(work.name+".log")
    bash=Path(os.environ.get("MSYS2_ROOT",r"C:\msys64"))/"usr"/"bin"/"bash.exe"
    env={**os.environ,"MSYSTEM":"UCRT64","CHERE_INVOKING":"1",
         "LOBE_ROOT":str(m.ROOT),"LOBE_E047_BUILD":str(work),"LOBE_E047_PATCH":patch}
    cmd='cd "$(cygpath -u "$LOBE_ROOT")" && bash research/engine/experiments/E047/'+script
    print(f"Building Magnitude-{variant} in isolated worktree. Build log:",logfile,flush=True)
    with logfile.open("x",encoding="utf8") as log:
        proc=subprocess.Popen([str(bash),"-lc",cmd],cwd=m.ROOT,env=env,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,encoding="utf8",errors="replace")
        def stop():
            if proc.poll() is None:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
        timer=threading.Timer(600,stop);timer.daemon=True;timer.start()
        try:
            for line in proc.stdout:
                print(line,end="",flush=True);log.write(line);log.flush()
            if proc.wait():raise RuntimeError(f"Magnitude-{variant} build failed; see "+str(logfile))
        except BaseException:
            stop();proc.wait();raise
        finally:timer.cancel()
    exe=work/"src"/"stockfish.exe"
    m.dump(work/"lobe-build.json",dict(key=key,binary_sha256=m.sha(exe),inputs=hashes))
    return exe

def main():
    args=sys.argv[1:]
    if args not in ([],["--stockfish"],["--intensity"]):raise SystemExit("Unknown argument")
    intensity=args==["--intensity"]
    against_sf=bool(args)
    m.RESULTS.mkdir(parents=True,exist_ok=True)
    if any((m.RESULTS/n).exists() for n in ("e018.lock","e025-auto.lock","magnitude.lock","referee.lock")):
        raise SystemExit("Another research experiment is active")
    lock=m.RESULTS/"e018.lock"
    try:lock.mkdir()
    except FileExistsError:raise SystemExit("Another research experiment is active")
    try:
        arena=m.ROOT.parent/"LOBE-Arena"
        net=m.R/"upstream"/"stockfish"/"src"/"nn-1a298aa575a0.nnue"
        if m.sha(arena/"lobe-magnitude.exe")!=m.F_SHA or m.sha(net)!=m.NET_SHA:
            raise ValueError("Frozen Magnitude or NNUE hash mismatch")
        if against_sf and m.sha(arena/"stockfish-e000.exe")!=m.A_SHA:
            raise ValueError("Frozen Stockfish hash mismatch")
        candidates={}
        variants=("M320","M448","M512") if intensity else ("P","Attack","PA") if against_sf else ("P",)
        for variant in variants:
            candidate=build(variant);candidates[variant]=candidate
            print(f"Checking Magnitude-{variant} legal move generation...",flush=True)
            gate_log=perft(candidate,net,{**os.environ,"LOBE_E018":"0"})
            print(gate_log,flush=True)
            (candidate.parent.parent/"perft.log").write_text(gate_log,encoding="utf8")
    finally:lock.rmdir()

    def inputs(arena,net,book):
        control="M384" if intensity else "F0"
        paths=({"A":arena/"stockfish-e000.exe",control:arena/"lobe-magnitude.exe",**candidates}
               if against_sf else {"A":arena/"lobe-magnitude.exe",**candidates})
        hashes={name:m.sha(p) for name,p in paths.items()}
        hashes.update(nnue=m.sha(net),book=m.sha(book))
        if (hashes["A"]!=(m.A_SHA if against_sf else m.F_SHA) or hashes["nnue"]!=m.NET_SHA
                or (against_sf and hashes[control]!=m.F_SHA)):
            raise ValueError("Frozen inputs mismatch")
        return paths,hashes

    def gate(paths,net):
        # No E018 code in this candidate. Check legal fixed-node searches on
        # known development roots; identical moves are allowed.
        rows=[json.loads(l) for l in (m.R/"experiments"/"E010"/"discovery.jsonl").read_bytes().splitlines() if l.strip()]
        results=[]
        with ExitStack() as stack:
            engines={n:m.configure(stack,p,net,"0") for n,p in paths.items()}
            for row in rows[:3]:
                b=m.replay(row);r={}
                for n,e in engines.items():
                    m.check_stop()
                    with m.search_deadline(e):r[n]=m.search(e,b,m.NODES)
                    if r[n]["events"]:raise ValueError("Unexpected E018 events")
                    if m.chess.Move.from_uci(r[n]["move"]) not in b.legal_moves:raise ValueError("Illegal gate move")
                m.log(f"[Gate] {row['id']}: "+" | ".join(f"{n} {v['move']}" for n,v in r.items()))
                results.append(dict(position=row["id"],results=r))
        return results

    m.MODES={"P":"0"};m.ROUNDS=50;m.SEED=20261205;m.BLOCK_ROUNDS=2
    m.SCHEMA="e047-promotion-readiness-v1";m.MATCH_PREFIX="e047-match-"
    m.FROZEN_FOLDER="e047-fixed-match-frozen";m.OPPONENT="Magnitude";m.MENU_KEY="P"
    if against_sf:
        m.MODES={"F0":"0","P":"0","Attack":"0","PA":"0"}
        m.ROUNDS=20;m.SEED=20261206;m.BLOCK_ROUNDS=1
        m.SCHEMA="e047-stockfish-factorial-v1";m.MATCH_PREFIX="e047-sf-match-"
        m.FROZEN_FOLDER="e047-sf-fixed-match-frozen";m.OPPONENT="Stockfish19";m.MENU_KEY="S"
    if intensity:
        m.MODES={"M320":"0","M384":"0","M448":"0","M512":"0"}
        m.ROUNDS=20;m.SEED=20261207;m.BLOCK_ROUNDS=1
        m.SCHEMA="e048-intensity-v1";m.MATCH_PREFIX="e048-match-"
        m.FROZEN_FOLDER="e048-fixed-match-frozen";m.OPPONENT="Stockfish19";m.MENU_KEY="I"
    m.main(inputs=inputs,gate=gate)

if __name__=="__main__":main()
