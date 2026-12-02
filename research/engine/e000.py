"""Bounded E000 native baseline runner. No network or production access."""
import argparse
import hashlib
import json
import platform
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "upstream" / "stockfish"
PIN = "edb0d9db6731067ec50ce619ff372b463bc4dd5d"
CASES = [
    ("startpos", "position startpos", 1, 20),
    ("startpos", "position startpos", 2, 400),
    ("startpos", "position startpos", 3, 8902),
    ("startpos", "position startpos", 4, 197281),
    ("kiwipete", "position fen r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 3, 97862),
]

def run(args, *, cwd=None, data=None, timeout=30):
    p = subprocess.run([str(a) for a in args], cwd=cwd, input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if p.returncode != 0 or "CRITICAL ERROR" in p.stdout:
        raise RuntimeError(f"Command failed ({p.returncode}): {args}\n{p.stdout}")
    return p.stdout

def number(pattern, output):
    matches = re.findall(pattern, output, re.MULTILINE)
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one match for {pattern}:\n{output}")
    return int(matches[0])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--build-command", required=True, help="Actual build command used, recorded verbatim")
    parser.add_argument("--output", type=Path, default=HERE / "results" / "e000.json")
    args = parser.parse_args()
    engine = args.engine.resolve(strict=True)
    head = run(["git", "-C", SOURCE, "rev-parse", "HEAD"]).strip()
    dirty = run(["git", "-C", SOURCE, "status", "--porcelain", "--untracked-files=no"]).strip()
    if head != PIN or dirty:
        raise SystemExit("E000 requires the exact pinned, tracked-clean upstream checkout.")
    report = {
        "experiment": "E000", "source_commit": head,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "machine": platform.machine(),
        "python": platform.python_version(), "binary": str(engine),
        "binary_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
        "build_command_user_reported": args.build_command,
        "perft": [],
    }
    def engine_run(commands):
        return run([engine], cwd=engine.parent, data=commands+"\nquit\n")
    report["uci"] = engine_run("uci\nisready")
    if not re.search(r"^uciok\s*$",report["uci"],re.MULTILINE) or not re.search(r"^readyok\s*$",report["uci"],re.MULTILINE):
        raise RuntimeError("UCI handshake failed")
    report["compiler"] = engine_run("compiler")
    for name, position, depth, expected in CASES:
        output = engine_run(f"{position}\ngo perft {depth}")
        actual = number(r"^Nodes searched:\s*(\d+)\s*$", output)
        report["perft"].append(dict(name=name,depth=depth,expected=expected,actual=actual,passed=actual==expected,output=output))
        print(f"{name} depth {depth}: {actual} / {expected}", flush=True)
    report["perft_passed"] = all(c["passed"] for c in report["perft"])
    if report["perft_passed"]:
        output = run([engine,"bench","32","1","8","default","depth"],cwd=engine.parent,timeout=60)
        report["bench"] = {
            "hash_mib":32,"threads":1,"depth":8,
            "nodes":number(r"^Nodes searched\s*:\s*(\d+)\s*$",output),
            "time_ms":number(r"^Total time \(ms\)\s*:\s*(\d+)\s*$",output),
            "nodes_per_second":number(r"^Nodes/second\s*:\s*(\d+)\s*$",output),
            "output":output,
        }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"Report: {args.output}")
    if not report["perft_passed"]:
        raise SystemExit("Perft mismatch; no benchmark run.")

if __name__ == "__main__":
    main()
