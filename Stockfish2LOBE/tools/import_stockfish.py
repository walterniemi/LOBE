#!/usr/bin/env python3
"""Materialize or verify the exact pinned Stockfish tree without modifying upstream."""
import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile

PIN = "edb0d9db6731067ec50ce619ff372b463bc4dd5d"
PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
UPSTREAM = ROOT / "research" / "engine" / "upstream" / "stockfish"
DEST = PROJECT / "engine"


def git(*args):
    return subprocess.check_output(["git", "-C", str(UPSTREAM), *args])


def blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def entries():
    top = Path(os.fsdecode(git("rev-parse", "--show-toplevel").strip())).resolve()
    if top != UPSTREAM.resolve():
        raise RuntimeError("Initialize the pinned Stockfish submodule first.")
    if git("rev-parse", "HEAD").decode().strip() != PIN:
        raise RuntimeError("The upstream checkout is not at the pinned revision.")
    result = {}
    for item in git("ls-tree", "-rz", "--full-tree", PIN).split(b"\0"):
        if not item:
            continue
        header, raw_path = item.split(b"\t", 1)
        mode, kind, sha = header.decode("ascii").split()
        path = PurePosixPath(raw_path.decode("utf-8"))
        if (kind != "blob" or mode not in ("100644", "100755")
                or path.is_absolute() or ".." in path.parts
                or any(p in ("", ".", ".git") or "\\" in p for p in path.parts)):
            raise RuntimeError(f"Unsupported upstream tree entry: {item!r}")
        result[path.as_posix()] = (mode, sha)
    if not result or "src/Makefile" not in result or "Copying.txt" not in result:
        raise RuntimeError("Unexpected upstream source tree.")
    return result


def verify(directory, expected):
    if not directory.is_dir() or directory.is_symlink():
        raise RuntimeError(f"Missing or unsafe source directory: {directory}")
    actual = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Unexpected symlink: {path}")
        if path.is_file():
            actual[path.relative_to(directory).as_posix()] = path
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = []
    for name in sorted(set(expected) & set(actual)):
        mode, sha = expected[name]
        path = actual[name]
        executable = bool(path.stat().st_mode & 0o111)
        if blob_sha(path.read_bytes()) != sha or (
            os.name != "nt" and executable != (mode == "100755")
        ):
            changed.append(name)
    if missing or extra or changed:
        raise RuntimeError(f"Source mismatch: missing={missing}, extra={extra}, changed={changed}")
    print(f"Verified {len(expected)} exact upstream file blobs at {PIN}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true",
                        help="Check an existing clean mirror without writing.")
    args = parser.parse_args()
    expected = entries()
    if args.verify:
        verify(DEST, expected)
        return
    if DEST.exists() or DEST.is_symlink():
        raise RuntimeError("engine/ already exists. Refusing to overwrite; use --verify.")
    temp = Path(tempfile.mkdtemp(prefix=".stockfish-import-", dir=PROJECT))
    try:
        for name, (mode, sha) in expected.items():
            data = git("cat-file", "blob", sha)
            if blob_sha(data) != sha:
                raise RuntimeError(f"Blob identity mismatch: {name}")
            target = temp / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(0o755 if mode == "100755" else 0o644)
        verify(temp, expected)
        if DEST.exists() or DEST.is_symlink():
            raise RuntimeError("Destination appeared during import; refusing overwrite.")
        temp.rename(DEST)
        print(f"Imported editable source into {DEST}")
        print("No engine build, network download, match or Git commit was performed.")
    finally:
        if temp.exists():
            shutil.rmtree(temp)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Import failed: {error}")
