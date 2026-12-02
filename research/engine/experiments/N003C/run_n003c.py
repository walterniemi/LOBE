"""N003-C: fresh-cohort restricted candidate discovery, bounded pilot, no training."""
import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile

from candidate_metrics import ALT_BUDGETS,TIERS,summarize,nodes

HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]
ROOT=ENGINE.parents[1]
RESULTS=ENGINE/"results"
ARENA=ROOT.parent/"LOBE-Arena"
N003=HERE.parent/"N003"
GROUPS=("ordinary","advanced-pawn","quiet-defense","tactical")
ROOT_SHA="411ce06550bd3a6165d427cc1d4b69c4fdf04af54dd0ea6bf14231a24ba0b091"
SEL_SHA="6fa4b8d341543d4cb59276060a4c7ee7eae7a5117371b726212ac1b850ac1764"
FULL_SHA="5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
SMALL_SHA="7ad764f99fb7bac6b948ee1881b11c8528088d625dcef43ec3ca5887733f66fa"
FULL_NET="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
SMALL_NET="61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b"
BUDGETS=(25000,50000,100000,200000)


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def read_rows(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def key(fen):
    return " ".join(fen.split()[:4])


def dump(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)


def verified_prior(a):
    original=RESULTS/"n003-corpus"
    roots=original/"roots.jsonl"
    selection=original/"selection.json"
    if not roots.is_file() or not selection.is_file() or sha(roots)!=ROOT_SHA or sha(selection)!=SEL_SHA:
        raise ValueError("Expected completed original N003 corpus in research/engine/results/n003-corpus; use the original research checkout.")
    sources=json.loads(selection.read_text(encoding="utf-8"))["source_hashes"]
    by_name={Path(p.replace("\\","/")).name:h for p,h in sources.items()}
    prior=[HERE.parent/"N002"/"roots.jsonl",
           HERE.parent/"E010"/"discovery.jsonl",
           RESULTS/"f003-holdout20.jsonl",RESULTS/"e025-referee-positions.jsonl"]
    paths=[a.twic,a.puzzles,*prior]
    # Match source identity, not just filenames; explicit alternate paths allowed.
    expected=[by_name["twic1600g.zip"],by_name["puzzles.csv"],
              *[by_name[p.name] for p in prior]]
    for p,h in zip(paths,expected):
        if not p.is_file() or sha(p)!=h:
            raise ValueError("Original N003 source/exclusion missing or changed: "+str(p)+" expected SHA256 "+h)
    return roots,prior,expected


def cohort(a,corpus):
    original,prior,expected=verified_prior(a)
    if not corpus.exists():
        print("Freezing separate 100-root N003-C pool; no engine searches",flush=True)
        subprocess.run([sys.executable,"-u",str(N003/"freeze_roots.py"),
                        "--twic",str(a.twic),"--puzzles",str(a.puzzles),"--out",str(corpus),
                        *[v for p in [original,*prior[1:]] for v in ("--exclude",str(p))]],
                       cwd=ROOT,check=True)
    rows=read_rows(corpus/"roots.jsonl")
    sel=json.loads((corpus/"selection.json").read_text(encoding="utf-8"))
    if (sel["roots_sha256"]!=sha(corpus/"roots.jsonl") or len(rows)!=100
            or not set([ROOT_SHA,*expected])<=set(sel["source_hashes"].values())
            or len({r["game"] for r in rows})!=100 or len({key(r["fen"]) for r in rows})!=100
            or Counter(r["group"] for r in rows)!=dict.fromkeys(GROUPS,25)):
        raise ValueError("New cohort integrity mismatch")
    old=[r for f in [original,*prior] for r in read_rows(f)]
    if ({r["game"] for r in rows}&{r.get("game") for r in old}
            or {key(r["fen"]) for r in rows}&{key(r["fen"]) for r in old}):
        raise ValueError("New cohort overlaps prior game/board")
    # Existing selector's preassigned five-per-stratum audit flag used only
    # for deterministic pilot membership, never to request deep searches.
    buckets={g:[r for r in rows if r["group"]==g and r["deep_audit"]] for g in GROUPS}
    if any(len(v)!=5 for v in buckets.values()):
        raise ValueError("Expected five preselected pilot members per stratum")
    return [dict(buckets[g][i],id="n003c-"+g+"-"+str(i+1).zfill(2),
                 source_pool_id=buckets[g][i]["id"]) for i in range(5) for g in GROUPS]


def assets(a):
    sys.path.insert(0,str(N003))
    from asset_resolver import resolve_exact
    cache=RESULTS/"n002-builds"
    smallname="nn-61e7af4bb97d.nnue"
    fullname="nn-1a298aa575a0.nnue"
    choices=[
        (a.full,[ARENA/"stockfish-e000.exe"],FULL_SHA,"frozen full executable"),
        (a.small,[ARENA/"stockfish-smallnet.exe",*sorted(cache.glob("*/src/stockfish.exe")),
                  *sorted(ARENA.glob("*small*.exe")),*sorted(RESULTS.glob("*/src/stockfish.exe"))],
         SMALL_SHA,"frozen N002 small executable"),
        (a.full_net,[ENGINE/"upstream/stockfish/src"/fullname,ARENA/fullname],FULL_NET,"frozen full NNUE"),
        (a.small_net,[cache/smallname,ROOT/"app/engine"/smallname,ARENA/smallname,
                      ENGINE/"upstream/stockfish/src"/smallname,*sorted(cache.glob("*/src/"+smallname)),
                      *sorted((ROOT/"app").rglob(smallname)),*sorted(RESULTS.glob("*/"+smallname)),
                      *sorted(ARENA.glob("*/"+smallname))],SMALL_NET,"frozen small NNUE")]
    return [resolve_exact(explicit,candidates,h,label,prompt=lambda _:"")
            for explicit,candidates,h,label in choices]


def grade(row,small,full):
    import chess
    import chess.engine
    from recover import replay,analyse
    board=replay(row)
    if not board.is_valid() or board.is_game_over() or board.parse_uci(row["source_move"]) not in board.legal_moves:
        raise ValueError("Invalid root: "+row["id"])
    legal={m.uci():m for m in board.legal_moves}
    def search(engine,limit,roots=None):
        r=analyse(engine,board,limit,roots,iterations=True)
        nodes(r)
        if r["move"] not in legal or (roots is not None and legal[r["move"]] not in roots):
            raise ValueError("Illegal or excluded bestmove")
        if roots is not None and any(legal.get(line["pv"][0]) not in roots for line in r["uci_lines"]):
            raise ValueError("Restricted UCI PV outside allowed roots")
        return r
    screen={str(b):search(small,chess.engine.Limit(nodes=b)) for b in BUDGETS}
    screen["200ms"]=search(small,chess.engine.Limit(time=.2))
    reference=search(full,chess.engine.Limit(nodes=TIERS[0]))
    base={row["source_move"],reference["move"],*(r["move"] for r in screen.values())}
    allowed=[legal[m] for m in sorted(set(legal)-base)]
    alternatives={str(b):search(full,chess.engine.Limit(nodes=b),allowed) if allowed else None
                  for b in ALT_BUDGETS}
    union=base|{r["move"] for r in alternatives.values() if r is not None}
    children={}
    for m in sorted(union):
        child=board.copy(stack=True)
        child.push(legal[m])
        children[m]=dict(fen=child.fen(),board_key=key(child.fen()),
                         terminal=child.is_game_over(),in_check=child.is_check(),
                         static_candidate=not child.is_game_over() and not child.is_check())
    grades={str(t):{m:search(full,chess.engine.Limit(nodes=t),[legal[m]])
                     for m in sorted(union) if children[m]["static_candidate"]} for t in TIERS}
    return dict(root=row,screen=screen,reference=reference,baseline_candidates=sorted(base),
                allowed_alternatives=[m.uci() for m in allowed],alternatives=alternatives,
                children=children,grades=grades)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",action="store_true",help="Explicitly permit cohort selection and engine searches")
    p.add_argument("--roots",type=int,choices=range(1,21),default=4,metavar="1-20",
                   help="Maximum NEW roots; default four, one per stratum on first run")
    p.add_argument("--twic",type=Path,default=ARENA/"twic1600g.zip")
    p.add_argument("--puzzles",type=Path,default=ROOT.parent/"visual-why"/"puzzles.csv")
    for n in ("full","small","full-net","small-net"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--stop-file",type=Path)
    a=p.parse_args()
    corpus=RESULTS/"n003c-corpus"
    study=RESULTS/"n003c-study-v1"
    if not a.run:
        print("Preview only; no file writes or engines.")
        print("Fresh cohort:",corpus,"exists:",corpus.exists())
        print("Completed roots:",len(list(study.glob("root-*.json"))))
        print("New-root allowance:",a.roots,"; 20-root pilot maximum")
        print("Per root: 5 small screens, 1 free full search, up to 3 restricted searches, up to 20 forced searches.")
        print("Nominal node allowance per root <= 3,010,000 plus one 200ms screen; actual overshoot reported.")
        print("No D30, training or production labels. Run again with --run to execute.")
        return
    if sys.version_info<(3,10):
        p.error("Python 3.10+ required")
    import chess
    import numpy
    RESULTS.mkdir(parents=True,exist_ok=True)
    for name in ("n003.lock","n002.lock","n003c.lock","e018.lock","e025-auto.lock",
                 "magnitude.lock","referee.lock","sani-sidecar.lock"):
        if (RESULTS/name).exists():
            p.error("Research lock present: "+name)
    if (ARENA/"runs"/".active.lock").exists():
        p.error("Dedicated runner active; do not run concurrently")
    lock=RESULTS/"n003c.lock"
    lock.mkdir()
    diagnostic={}
    try:
        rows=cohort(a,corpus)
        full,small,fnet,snet=assets(a)
        sys.path.insert(0,str(HERE.parent/"N002"))
        from recover import configure
        study.mkdir(parents=True,exist_ok=True)
        manifest=dict(schema="n003c-v1",pool_sha256=sha(corpus/"roots.jsonl"),
                      selection_sha256=sha(corpus/"selection.json"),prior_roots_sha256=ROOT_SHA,
                      roots=rows,full_sha256=FULL_SHA,small_sha256=SMALL_SHA,nets=[FULL_NET,SMALL_NET],
                      screen=list(BUDGETS)+["200ms"],alternative_budgets=list(ALT_BUDGETS),
                      tiers=list(TIERS),threads=1,hash_mib=32,
                      source_sha256={f.name:sha(f) for f in (HERE/"run_n003c.py",HERE/"candidate_metrics.py")},
                      label_status="provisional_only",python=sys.version.split()[0],
                      chess_version=chess.__version__,numpy_version=numpy.__version__)
        mp=study/"manifest.json"
        if mp.exists() and json.loads(mp.read_text(encoding="utf-8"))!=manifest:
            raise ValueError("Study manifest differs; do not mix experiments")
        if not mp.exists() and list(study.glob("root-*.json")):
            raise ValueError("Existing root records without manifest")
        dump(mp,manifest)
        pending=[]
        for i,row in enumerate(rows):
            dst=study/f"root-{i:02}.json"
            if dst.exists():
                if json.loads(dst.read_text(encoding="utf-8"))["root"]!=row:
                    raise ValueError("Cached root identity mismatch")
            else:
                pending.append((i,row))
        print("Pending:",len(pending),"running up to",a.roots,flush=True)
        with ExitStack() as stack:
            if pending:
                es=configure(stack,small,snet)
                ef=configure(stack,full,fnet)
                for i,row in pending[:a.roots]:
                    if a.stop_file and a.stop_file.exists():
                        print("STOP requested between roots",flush=True)
                        break
                    print("N003-C",i+1,"/20",row["id"],flush=True)
                    start=time.perf_counter()
                    g=grade(row,es,ef)
                    g["elapsed_seconds"]=time.perf_counter()-start
                    dump(study/f"root-{i:02}.json",g)
                    print("Saved",row["id"],"%.2fs"%g["elapsed_seconds"],flush=True)
        groups=[json.loads(f.read_text(encoding="utf-8")) for f in sorted(study.glob("root-*.json"))]
        report=summarize(groups)
        dump(study/"summary.json",report)
        for name,r in report["arms"].items():
            print(name,"eligible roots with pair",r["roots_with_stable_pair"],
                  "distinct provisional pairs",r["distinct_provisional_board_pairs"],
                  "standalone nodes",r["standalone_total_nodes"],flush=True)
        diagnostic.update(status="ok",completed_roots=len(groups))
    except BaseException as e:
        diagnostic.update(status="error",error_type=type(e).__name__,error=str(e))
        raise
    finally:
        try:
            output=ARENA/"runs"
            output.mkdir(parents=True,exist_ok=True)
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            dst=output/("n003c-"+stamp+".zip")
            with zipfile.ZipFile(dst,"x",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("run-status.json",json.dumps(diagnostic,indent=2))
                for folder in (corpus,study):
                    for f in sorted(folder.glob("*")):
                        if f.is_file() and f.suffix in (".json",".jsonl"):
                            z.write(f,folder.name+"/"+f.name)
            print("Upload:",dst,flush=True)
        finally:
            lock.rmdir()


if __name__=="__main__":
    main()
