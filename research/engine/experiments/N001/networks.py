"""Frozen LOBE networks, their matching serializers and Stockfish's static trace."""
from decimal import Decimal
import hashlib
import re
import struct
import subprocess

NATIVE = {
    "sha256": "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2",
    "features": "Full_Threats+PP_3Wide+HalfKAv2_hm^",
    "input_dimensions": {"FullThreats": 59808, "PP_3Wide": 4560, "HalfKAv2_hm": 22528},
    "trainer": "official-stockfish/nnue-pytorch",
    "revision": "9f72946529c4187d3679014036cd22c3be419716",
}
SMALL = {
    "sha256": "61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b",
    "features": "P_hm",
    "input_dimensions": {"P_hm": 768},
    "trainer": "sscg13/nnue-pytorch",
    "revision": "1a81735b332898ad0ffc73021b1842a729fc2973",
}
PROFILES = {"native": NATIVE, "smallnet": SMALL}


def digest(stream):
    # Stream from the current offset (header() also hashes only the payload).
    hasher = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        hasher.update(block)
    return hasher.hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return digest(stream)


def header(path):
    with path.open("rb") as f:
        version, architecture, length = struct.unpack("<III", f.read(12))
        if length > path.stat().st_size - 12:
            raise ValueError(f"Truncated network header in {path}")
        description = f.read(length).decode("utf-8", errors="replace")
        payload_hash = digest(f)
    return dict(version=hex(version), architecture_hash=hex(architecture),
                description=description, parameter_payload_sha256=payload_hash)


def require_net(path, profile):
    if file_hash(path) != profile["sha256"]:
        raise ValueError(f"Network does not match {profile['features']}: {path}")


def engine_batch(exe, net, commands, cwd=None):
    # eval is a synchronous SF debug command. Sending quit after it requires no search.
    lines = ["uci", f"setoption name EvalFile value {net.resolve()}", "isready",
             *commands, "quit"]
    if any("\n" in line or "\r" in line for line in lines):
        raise ValueError("Invalid multiline UCI command")
    result = subprocess.run([str(exe.resolve())], cwd=cwd, input="\n".join(lines) + "\n",
                            text=True, encoding="utf-8", errors="replace",
                            capture_output=True, timeout=120)
    if result.returncode or "uciok" not in result.stdout.splitlines():
        detail = (result.stdout + "\n" + result.stderr).strip()[-1600:]
        raise RuntimeError(f"Engine failed to load network or process commands: {detail}")
    return result.stdout


def static_eval(exe, net, board):
    if board.is_check():
        return {"status": "in_check"}
    trace = engine_batch(exe, net, ["position fen " + board.fen(), "eval"])
    def value(label, suffix, numeric):
        match = re.search(r"^" + label + r"\s+(" + numeric + r")\s+\(" + suffix + r"\)",
                          trace, re.MULTILINE)
        if not match:
            raise ValueError(f"Unrecognized SF19 eval trace for {label} ({suffix})")
        return Decimal(match[1])
    sign = 1 if board.turn else -1
    pawn = r"[+-]?\d+\.\d{2}"
    return dict(status="ok",
                raw_stm_units=int(value("NNUE evaluation", "side to move, internal units", r"[+-]?\d+")),
                raw_cp=sign * int(100 * value("NNUE evaluation", "white side", pawn)),
                adjusted_cp=sign * int(100 * value("Final evaluation", "white side", pawn)))
