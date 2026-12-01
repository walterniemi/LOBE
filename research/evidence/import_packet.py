"""Verify and import the exact research evidence packet; no engine execution.

Run from the separate evidence branch worktree. Default is verification only.
--import-files copies the packet, unchanged, into the tracked evidence folder.
Commit and push explicitly with git after reviewing status. Never force-push.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
EXPECTED_PACK = "4be022098128492bc47a32d04d4817f358abc830118b295004cda240f2cdb637"
DEST = HERE / "2026-12-01" / "files"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("packet", type=Path)
    ap.add_argument("--import-files", action="store_true")
    a = ap.parse_args()
    if hashlib.sha256(a.packet.read_bytes()).hexdigest() != EXPECTED_PACK:
        raise SystemExit("packet SHA-256 mismatch")
    expected = {}
    for row in (HERE / "2026-12-01.sha256").read_text().splitlines():
        h, size, name = row.split(" ", 2)
        if Path(name).name != name or name in expected:
            raise SystemExit("invalid inventory entry")
        expected[name] = (h, int(size))
    with zipfile.ZipFile(a.packet) as z:
        names = ["files/" + n for n in expected]
        if sorted(z.namelist()) != sorted(names + ["manifest.json"]):
            raise SystemExit("unexpected or duplicated archive members")
        if z.testzip() is not None:
            raise SystemExit("CRC failure")
        for n, (h, size) in expected.items():
            b = z.read("files/" + n)
            if len(b) != size or hashlib.sha256(b).hexdigest() != h:
                raise SystemExit("file mismatch: " + n)
            existing = DEST / n
            if existing.exists() and hashlib.sha256(existing.read_bytes()).hexdigest() != h:
                raise SystemExit("refusing overwrite: " + str(existing))
        print("Verified", len(expected), "files;", sum(s for _,s in expected.values()), "bytes")
        if a.import_files:
            branch = subprocess.check_output(["git","branch","--show-current"], cwd=HERE, text=True).strip()
            if branch != "research/evidence-archive":
                raise SystemExit("import only from research/evidence-archive branch")
            DEST.mkdir(parents=True, exist_ok=True)
            for n in expected:
                dest = DEST / n
                if not dest.exists():
                    with z.open("files/" + n) as src, dest.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
            print("Imported verified files into", DEST)
            print("Review git status, then commit/push explicitly. No push performed.")

if __name__ == "__main__":
    main()
