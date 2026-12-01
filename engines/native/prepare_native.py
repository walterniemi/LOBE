"""Prepare one genuinely distinct native engine. Preview default; no builds."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = "edb0d9db6731067ec50ce619ff372b463bc4dd5d"
NAMES = ("quantum", "kraken", "sentinel")


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *map(str,args)], check=True,
                       stdout=subprocess.PIPE, timeout=120)
    return r.stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("engine", choices=NAMES, nargs="?")
    p.add_argument("--upstream", type=Path,
                   default=ROOT/"research/engine/upstream/stockfish")
    p.add_argument("--out", type=Path, default=ROOT.parent/"LOBE-Arena/octet-native-sources")
    p.add_argument("--prepare", action="store_true")
    a=p.parse_args()
    if not a.engine:
        if a.prepare:
            p.error("choose one engine")
        for name in NAMES:
            cfg=json.loads((ROOT/"engines"/name/"native/engine.json").read_text())
            print(name, cfg["id"], cfg["mechanism"])
        return
    directory=ROOT/"engines"/a.engine/"native"
    cfg=json.loads((directory/"engine.json").read_text(encoding="utf-8"))
    if cfg["upstream"]!=PIN:
        raise ValueError("unexpected upstream")
    # Read the immutable committed patch rather than a CRLF-converted checkout.
    path=str((directory/cfg["patch"]).relative_to(ROOT)).replace("\\","/")
    head=git(ROOT,"rev-parse","HEAD").decode().strip()
    raw=git(ROOT,"show",head+":"+path)
    if (directory/cfg["patch"]).read_bytes().replace(b"\r\n",b"\n")!=raw:
        raise ValueError("dirty patch")
    config_path=str((directory/"engine.json").relative_to(ROOT)).replace("\\","/")
    if json.loads(git(ROOT,"show",head+":"+config_path))!=cfg:
        raise ValueError("dirty configuration")
    upstream=a.upstream.resolve()
    if Path(git(upstream,"rev-parse","--show-toplevel").decode().strip()).resolve()!=upstream:
        raise ValueError("upstream must be an initialized independent Git repository")
    if blob(git(upstream,"show",PIN+":"+cfg["source_file"]))!=cfg["source_blob"]:
        raise ValueError("upstream source blob mismatch")
    out=a.out.resolve()
    if out==ROOT or ROOT in out.parents or out==upstream or upstream in out.parents:
        raise ValueError("output must be outside both source checkouts")
    target=out/cfg["id"]
    plan=dict(engine=cfg["id"],source_commit=head,upstream=PIN,
              patch_sha256=sha(raw),source_blob=cfg["source_blob"],
              worktree=str(target/"stockfish"),status="not_built")
    print(json.dumps(plan,indent=2),flush=True)
    if not a.prepare:
        print("Preview only. No worktree or build.")
        return
    target.mkdir(parents=True,exist_ok=False)
    patch=target/"engine.patch"
    patch.write_bytes(raw)
    (target/"plan.json").write_text(json.dumps(plan,indent=2)+"\n",encoding="utf-8")
    work=target/"stockfish"
    try:
        git(upstream,"worktree","add","--detach",work,PIN)
        if git(work,"status","--porcelain"):
            raise ValueError("new worktree not clean")
        git(work,"apply","--check","--index",patch)
        git(work,"apply","--index",patch)
        changed=set(git(work,"diff","--cached","--name-only","-z").decode().split("\0"))-{""}
        if changed!={cfg["source_file"],"src/lobe_native_policy.h"}:
            raise ValueError("unexpected changed files")
        plan.update(status="source_prepared_not_built",
                    staged_tree=git(work,"write-tree").decode().strip())
        (target/"prepared.json").write_text(json.dumps(plan,indent=2)+"\n",encoding="utf-8")
        print("Prepared:",work,flush=True)
    except BaseException as exc:
        (target/"failure.json").write_text(json.dumps({"error":str(exc)},indent=2)+"\n")
        raise


if __name__=="__main__":
    main()
