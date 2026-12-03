"""Budgeted native UCI probes, shared by active and matched-control policies."""
import importlib.util
from pathlib import Path
import time
import chess
import chess.engine

HERE = Path(__file__).resolve().parent
def load_policy(arm):
    spec = importlib.util.spec_from_file_location(arm, HERE / arm / "policy.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

PRESERVE = load_policy("LOBE-07-PRESERVE")
PRESSURE = load_policy("LOBE-08-PRESSURE")

def probe(engine, board, limit, count, token):
    """Require complete same-depth exact lines; don't equate fail-lows with scores."""
    start = time.perf_counter()
    first = None
    pair = None
    nodes = 0
    latest = None
    with engine.analysis(board, limit, multipv=min(count, board.legal_moves.count()),
                         game=token, info=chess.engine.INFO_ALL) as search:
        for info in search:
            nodes = max(nodes, info.get("nodes", 0))
            if "pv" not in info or not info["pv"] or "score" not in info:
                continue
            pv = info["pv"]
            if pv[0] not in board.legal_moves:
                raise RuntimeError("Illegal PV root move")
            rank = info.get("multipv", 1)
            row = dict(move=pv[0].uci(), pv=[m.uci() for m in pv],
                       depth=info.get("depth", 0), seldepth=info.get("seldepth"),
                       cp=info["score"].pov(board.turn).score(),
                       mate=info["score"].pov(board.turn).mate(),
                       nodes=info.get("nodes"), nps=info.get("nps"),
                       engine_seconds=info.get("time"),
                       bound=bool(info.get("upperbound") or info.get("lowerbound")))
            if rank == 1:
                latest = row
                first = row if row["cp"] is not None and not row["bound"] else None
            elif (rank == 2 and first and row["cp"] is not None and not row["bound"]
                  and row["depth"] == first["depth"] and row["move"] != first["move"]
                  and first["cp"] >= row["cp"]):
                pair = [first, row]
                first = None
        result = search.wait()
    if result.move not in board.legal_moves:
        raise RuntimeError("Illegal or absent native bestmove")
    best = result.move.uci()
    if pair and (pair[0]["move"] != best or pair[0]["depth"] < 5
                 or (latest and (latest["bound"] or latest["cp"] is None
                     or abs(latest["cp"]-pair[0]["cp"]) > 5))):
        pair = None
    if nodes <= 0:
        raise RuntimeError("Missing native node accounting")
    return dict(best=best, pair=pair, latest=latest, nodes=nodes,
                wall_seconds=time.perf_counter()-start)

def decide(engine, board, arm, mode, budget, token):
    """One move; total nominal node budget or wall-deadline-derived movetime."""
    started = time.perf_counter()
    deadline = started + budget/1000 if mode == "time" else None
    probes = []
    def remaining():
        if mode == "nodes":
            return max(0, budget-sum(p["nodes"] for p in probes))
        return max(0, int((deadline-time.perf_counter())*1000))
    def run(pos, amount, count):
        amount = min(int(amount), remaining())
        if amount < (200 if mode == "nodes" else 5):
            return None
        limit = chess.engine.Limit(nodes=amount) if mode == "nodes" else chess.engine.Limit(time=amount/1000)
        result = probe(engine, pos, limit, count, token)
        result["requested"] = amount
        result["fen"] = pos.fen()
        probes.append(result)
        return result

    pressure = arm in ("LOBE-08-PRESSURE", "MATCH-08")
    count = 1 if arm == "CONTROL" else 2
    initial = run(board, budget*0.70 if pressure else budget, count)
    if initial is None:
        raise RuntimeError("Budget too small to search")
    chosen = initial["best"]
    reason = "native"
    gaps = None
    pair = initial["pair"]
    if arm in ("LOBE-07-PRESERVE","MATCH-07") and pair:
        candidate, reason = PRESERVE.choose(board, pair)
        if arm == "LOBE-07-PRESERVE":
            chosen = candidate
    elif pressure:
        if pair and PRESSURE.eligible(board, pair):
            replies = []
            for i, row in enumerate(pair):
                child = board.copy(stack=True)
                child.push(chess.Move.from_uci(row["move"]))
                if child.is_game_over(claim_draw=True) or child.legal_moves.count() < 2:
                    replies.append(None)
                    continue
                report = run(child, remaining()//(2-i), 2)
                replies.append(report["pair"] if report else None)
            candidate, reason, gaps = PRESSURE.choose(pair, replies)
            if arm == "LOBE-08-PRESSURE":
                chosen = candidate
        else:
            # No eligible pair: spend the rest of the nominal budget on native search.
            report = run(board, remaining(), 1)
            if report:
                chosen = report["best"]
            reason = "no_equivalence_native_continuation"
    if chess.Move.from_uci(chosen) not in board.legal_moves:
        raise RuntimeError("Illegal selected move")
    return dict(move=chosen, native=initial["best"], reason=reason, reply_gaps=gaps,
                probes=probes, total_nodes=sum(p["nodes"] for p in probes),
                wall_seconds=time.perf_counter()-started)
