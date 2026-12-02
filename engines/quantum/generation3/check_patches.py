"""Read-only verification that each complete patch applies to exact upstream.
No worktree mutation, build, chess engine run or tournament.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
import build_generation3 as b

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",type=Path,default=b.ROOT.parent/"LOBE/research/engine/upstream/stockfish")
    a=p.parse_args()
    head=b.git(b.ROOT,"rev-parse","HEAD").decode().strip()
    # Temporary minimal Git checkout populated from pinned upstream blobs.
    with tempfile.TemporaryDirectory(prefix="qrel-patch-check-") as temp:
        t=Path(temp)
        b.git(t,"init","-q")
        for path in ("src/movepick.cpp","src/search.cpp"):
            f=t/path
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(b.git(a.upstream,"show",b.PIN+":"+path))
        b.git(t,"add","src")
        for v in b.CONFIG["variants"]:
            raw,_=b.patch_identity(v,head)
            patch=t/"candidate.patch"
            patch.write_bytes(raw)
            b.git(t,"apply","--check","--index",patch)
            print(v["id"]+" PATCH CHECK PASS",flush=True)
if __name__=="__main__":
    main()
