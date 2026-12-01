"""E025: bounded serial four-condition replay, with fixed-node equivalence gates."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path

A_SHA = "5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746"
F_SHA = "0c6b013d0f257ad25a4060a861a17186e86208adebe82e4282040a6bf5585b99"
NET_SHA = "1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
CONDITIONS = ("A-cold", "A-warm", "F-cold", "F-warm")
GATE_NODES = 100_000


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()


def select_sequences(rows, games, replies):
    """Balanced by final side to move; deterministic sorted IDs, one game each."""
    import chess
    from benchmark_runner import replay
    if games <= 0 or games % 2 or replies < 2:
        raise ValueError("Use a positive even game count and at least two replies")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate position ID")
    selected = []
    counts = {chess.WHITE: 0, chess.BLACK: 0}
    seen = set()
    for row in sorted(rows, key=lambda r: r["id"]):
        provenance = row.get("provenance", {})
        game_id = provenance.get("game_sha256")
        if not game_id or row["root_fen"] != chess.STARTING_FEN:
            raise ValueError("E025 needs source-game IDs and complete startpos histories")
        full = replay(row)
        side = full.turn
        if counts[side] >= games // 2 or game_id in seen:
            continue
        end = len(row["history"])
        start = end - 2 * (replies - 1)
        if start < 0:
            continue
        board = chess.Board(row["root_fen"])
        sequence = []
        for ply in range(end + 1):
            if board.is_game_over(claim_draw=False):
                raise ValueError("Terminal board in recorded sequence")
            if ply >= start and (ply - start) % 2 == 0:
                n = len(sequence) + 1
                position = dict(id=f"{row['id']}-r{n:02d}", root_fen=row["root_fen"],
                                history=row["history"][:ply], fen=board.fen(),
                                source_position_id=row["id"], game_sha256=game_id,
                                reply=n, source_ply=ply)
                sequence.append((position, board.copy(stack=True)))
            if ply < end:
                board.push_uci(row["history"][ply])
        if len(sequence) != replies or any(b.turn != side for _, b in sequence):
            raise ValueError("Invalid same-side sequence")
        if board.fen() != row["fen"]:
            raise ValueError("History replay mismatch")
        selected.append((row["id"], sequence))
        counts[side] += 1
        seen.add(game_id)
        if len(selected) == games:
            break
    if len(selected) != games or any(n != games // 2 for n in counts.values()):
        raise ValueError("Insufficient distinct games with balanced colors and history")
    return selected


def signature(result):
    """Compare fixed-node behavior, excluding wall-clock/NPS fields."""
    keys = ("move", "cp", "mate", "lowerbound", "upperbound", "depth", "seldepth",
            "pv", "score_reported", "score_nodes", "nodes")
    return ({k: result.get(k) for k in keys},
            [{k: v for k, v in line.items() if k not in ("nps", "engine_seconds")}
             for line in result["uci_lines"]])


def ordered_conditions(game_index, reply_index):
    k = (game_index + reply_index) % len(CONDITIONS)
    return CONDITIONS[k:] + CONDITIONS[:k]


def gate(engines, board, search, limit, order):
    results = {name: search(engines[name], board, limit, iterations=True)
               for name in order}
    passed = {}
    for variant in ("A", "F"):
        cold, warm = (results[f"{variant}-{mode}"] for mode in ("cold", "warm"))
        # Require both to reach the fixed-node gate. No time equality required.
        passed[variant] = (cold.get("nodes") is not None and cold["nodes"] >= GATE_NODES
                           and signature(cold) == signature(warm))
    return results, passed


def timed_sequence(engines, sequence, game_index, search, limit):
    """Fresh tokens per game and process; only warm conditions reuse a token."""
    tokens = {name: object() for name in CONDITIONS if name.endswith("-warm")}
    for i, (position, board) in enumerate(sequence):
        order = ordered_conditions(game_index, i)
        results = {}
        for name in order:
            results[name] = search(engines[name], board, limit, iterations=True,
                                   game_token=tokens.get(name))
        yield position, order, results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--magnitude", type=Path, required=True)
    p.add_argument("--nnue", type=Path, required=True)
    p.add_argument("--positions", type=Path, required=True)
    p.add_argument("--expected-a-sha256", default=A_SHA)
    p.add_argument("--expected-f-sha256", default=F_SHA)
    p.add_argument("--games", type=int, default=10)
    p.add_argument("--replies", type=int, default=6)
    p.add_argument("--movetime-ms", type=int, default=200)
    p.add_argument("--max-searches", type=int, default=280)
    p.add_argument("--plan-only", action="store_true")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if not 50 <= a.movetime_ms <= 2000 or a.max_searches <= 0 or (not a.plan_only and a.out is None):
        p.error("Use 50–2000 ms, positive search cap and output unless planning")
    import chess.engine
    from benchmark_runner import analyse, open_engine
    paths = {k: getattr(a, k).resolve(strict=True) for k in ("baseline", "magnitude", "nnue")}
    hashes = {k: sha(v) for k, v in paths.items()}
    if (hashes["baseline"] != a.expected_a_sha256.lower() or
            hashes["magnitude"] != a.expected_f_sha256.lower() or
            hashes["nnue"] != NET_SHA or hashes["baseline"] == hashes["magnitude"]):
        p.error("Frozen executable or full NNUE hash mismatch")
    raw = a.positions.read_bytes()
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    sequences = select_sequences(rows, a.games, a.replies)
    workload = 4 * a.games * (a.replies + 1)
    manifest = dict(type="manifest", schema="e025-v1", hashes=hashes,
                    corpus_sha256=hashlib.sha256(raw).hexdigest(), threads=1,
                    hash_mib=32, multipv=1, ponder=False, syzygy_probe_limit=0,
                    games=a.games, replies=a.replies, movetime_ms=a.movetime_ms,
                    gate_nodes=GATE_NODES, conditions=CONDITIONS,
                    selected=[pid for pid, _ in sequences], planned_searches=workload)
    print(json.dumps(manifest, indent=2), flush=True)
    if a.plan_only:
        return
    if workload > a.max_searches:
        p.error("Search cap exceeded; explicitly increase --max-searches")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as out, ExitStack() as stack:
        def emit(row):
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()
        emit(manifest)
        engines = {}
        for name in CONDITIONS:
            exe = paths["baseline" if name.startswith("A") else "magnitude"]
            engine = open_engine(stack, exe)
            engine.configure({"EvalFile": str(paths["nnue"]), "SyzygyProbeLimit": 0,
                              "UCI_LimitStrength": False})
            engine.ping()
            engines[name] = engine
        # Finish every fixed-node gate before any timed measurement.
        for i, (pid, seq) in enumerate(sequences):
            results, passed = gate(engines, seq[0][1], analyse,
                                   chess.engine.Limit(nodes=GATE_NODES), ordered_conditions(i, 0))
            emit(dict(type="gate", game=pid, position=seq[0][0], results=results, passed=passed))
            if not all(passed.values()):
                raise SystemExit("Fresh-state equivalence failed; inspect partial archive")
        for i, (pid, seq) in enumerate(sequences):
            for position, order, results in timed_sequence(
                    engines, seq, i, analyse, chess.engine.Limit(time=a.movetime_ms / 1000)):
                emit(dict(type="reply", game=pid, position=position, order=order, results=results))
            print(f"{i+1}/{len(sequences)} games completed", flush=True)
        emit(dict(type="summary", gate_searches=4*a.games, timed_searches=4*a.games*a.replies))
    print(f"Completed: {a.out}", flush=True)


if __name__ == "__main__":
    main()
