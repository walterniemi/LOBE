#!/usr/bin/env python3
"""Paired, serial SCP-QUARTET matches against the pinned S000 control."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import time
import chess
import chess.engine
import chess.pgn
from build import ARMS as NATIVE_ARMS, BASE, NET, NET_SHA, sha, git
from protocol import decide

ARMS = (*NATIVE_ARMS, "LOBE-07-PRESERVE", "LOBE-08-PRESSURE")
MATCH = dict(zip(ARMS[1:], ("MATCH-05","MATCH-06","MATCH-07","MATCH-08")))

def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2), encoding="utf8")

def read_openings(path):
    rows = []
    with path.open(encoding="utf-8-sig") as f:
        while (game := chess.pgn.read_game(f)) is not None:
            if game.errors:
                raise ValueError("Invalid PGN opening: " + str(game.errors))
            if game.board().chess960 or game.board().fen() != chess.Board().fen():
                raise ValueError("Opening PGNs must begin at the standard initial position")
            board = game.end().board()
            if board.is_game_over(claim_draw=True):
                raise ValueError("Terminal opening")
            moves = tuple(m.uci() for m in game.mainline_moves())
            if not moves:
                raise ValueError("Opening requires at least one move")
            rows.append(moves)
    if not rows or len(set(rows)) != len(rows):
        raise ValueError("Opening file empty or contains duplicate lines")
    return rows

def play(white, black, engines, opening, game_id, mode, budget, max_plies, trace, pgn, meta):
    board = chess.Board()
    game = chess.pgn.Game()
    game.headers.update(Event="SCP-QUARTET", Round=str(game_id), White=white, Black=black)
    node = game
    last_capture = False
    for uci in opening:
        move = chess.Move.from_uci(uci)
        last_capture = board.is_capture(move)
        board.push(move)
        node = node.add_variation(move)
    tokens = {name: object() for name in (white, black)}
    for engine in engines.values():
        engine.configure({"Clear Hash": None})
        engine.ping()
    searched_plies = 0
    while not board.is_game_over(claim_draw=True) and searched_plies < max_plies:
        name = white if board.turn else black
        decision = decide(engines[name], board, name, mode, budget, tokens[name])
        move = chess.Move.from_uci(decision["move"])
        info = next((row for p in reversed(decision["probes"]) if p["fen"]==board.fen()
                     for row in (p["pair"] or ([p["latest"]] if p["latest"] else []))
                     if row["move"]==decision["move"]), {})
        cp, mate = info.get("cp"), info.get("mate")
        sign = 1 if board.turn else -1
        row = dict(game_id=game_id, pair=meta["pair"], arm=meta["arm"], opponent=meta["opponent"],
                   engine=name, color="white" if board.turn else "black", ply=board.ply()+1,
                   fen=board.fen(), uci=move.uci(), san=board.san(move),
                   capture=board.is_capture(move), recapture=bool(last_capture and board.move_stack
                       and board.is_capture(move) and move.to_square == board.peek().to_square),
                   depth=info.get("depth"), seldepth=info.get("seldepth"),
                   nodes=decision["total_nodes"], nps=info.get("nps"),
                   engine_seconds=sum((p["latest"] or {}).get("engine_seconds") or 0 for p in decision["probes"]),
                   wall_seconds=decision["wall_seconds"], score_cp_white=sign*cp if cp is not None else None,
                   mate_white=sign*mate if mate is not None else None, pv=info.get("pv", []),
                   decision=decision)
        trace.write(json.dumps(row) + "\n")
        trace.flush()
        last_capture = row["capture"]
        board.push(move)
        node = node.add_variation(move)
        node.comment = " ".join(f"{k}={row[k]}" for k in ("depth", "nodes", "nps", "score_cp_white", "mate_white"))
        searched_plies += 1
    outcome = board.outcome(claim_draw=True)
    # A cap is explicitly censored, not scored as a draw.
    result = outcome.result() if outcome is not None else "*"
    game.headers["Result"] = result
    game.headers["Termination"] = outcome.termination.name if outcome else "PLY_CAP_CENSORED"
    print(game, file=pgn, end="\n\n", flush=True)
    return dict(game_id=game_id, **meta, white=white, black=black, result=result,
                termination=game.headers["Termination"], searched_plies=searched_plies)

def summarize(rows):
    out = {}
    for arm, opponent in [(a,o) for a in ARMS[1:] for o in ("CONTROL",MATCH[a])]:
        selected = [r for r in rows if r["arm"] == arm and r["opponent"] == opponent]
        pairs = {}
        for r in selected:
            pairs.setdefault(r["pair"], []).append(r)
        complete = [p for p in pairs.values() if len(p) == 2 and all(r["result"] != "*" for r in p)]
        valid = [r for p in complete for r in p]
        w = d = l = 0
        pair_scores = [0]*5
        for p in complete:
            points2 = 0
            for r in p:
                if r["result"] == "1/2-1/2":
                    d += 1
                    points2 += 1
                elif (r["result"] == "1-0") == (r["white"] == arm):
                    w += 1
                    points2 += 2
                else:
                    l += 1
            pair_scores[points2] += 1
        score = (w + 0.5*d) / len(valid) if valid else None
        elo = 400*math.log10(score/(1-score)) if score is not None and 0 < score < 1 else None
        # Opening-pair cluster bootstrap. Descriptive only, conditional on complete pairs.
        ci = None
        if len(complete) >= 2:
            values = [k/4 for k, count in enumerate(pair_scores) for _ in range(count)]
            rng = random.Random(781)
            means = sorted(sum(rng.choices(values, k=len(values)))/len(values) for _ in range(2000))
            ci = [means[49], means[1949]]
        out[arm + " vs " + opponent] = dict(games_recorded=len(selected), complete_pairs=len(complete),
                        incomplete_or_censored_pairs=len(pairs)-len(complete),
                        wins=w, draws=d, losses=l, score=score, elo=elo,
                        paired_score_ci95=ci, pentanomial=pair_scores)
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--openings", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--mode", choices=["nodes","time"], required=True)
    p.add_argument("--opponents", choices=["vanilla","matched","both"], default="both")
    p.add_argument("--pairs", type=int, default=20)
    p.add_argument("--nodes", type=int, default=100000)
    p.add_argument("--ms", type=int, default=200)
    p.add_argument("--hash", type=int, default=32)
    p.add_argument("--max-plies", type=int, default=400)
    p.add_argument("--seed", type=int, default=20261203)
    p.add_argument("--timeout", type=float, default=60)
    a = p.parse_args()
    if min(a.pairs,a.nodes,a.ms,a.hash,a.max_plies,a.timeout) <= 0 or a.out.exists():
        p.error("Positive limits and a new output directory required")
    build, out = a.build.resolve(), a.out.resolve()
    manifest = json.loads((build/"build-manifest.json").read_text())
    if manifest.get("schema") != "scp-quartet-build-v1" or manifest["status"] != "verified_builds" or manifest["source"] != BASE or manifest["network_sha256"] != NET_SHA:
        raise RuntimeError("Build gate not satisfied")
    if manifest.get("patch_verification") != "isolated-content-roundtrip-v1":
        raise RuntimeError("Obsolete build: rebuild using corrected patch verifier")
    paths = {}
    for arm in NATIVE_ARMS:
        row = manifest["builds"][arm]
        evidence = row.get("source_verification", {})
        targets = evidence.get("targets", {})
        if evidence.get("roundtrip_verified") is not True or (arm == "CONTROL") != (not targets):
            raise RuntimeError("Missing source verification: " + arm)
        for rel, proof in targets.items():
            source = (build / arm / rel).resolve(strict=True)
            if (build / arm).resolve() not in source.parents or proof.get("before") == proof.get("after") or sha(source) != proof.get("after"):
                raise RuntimeError("Source identity mismatch: " + arm + " " + rel)
        exe = (build / row["executable"]).resolve(strict=True)
        if sha(exe) != manifest["builds"][arm]["sha256"] or sha(exe.parent/NET) != NET_SHA:
            raise RuntimeError("Asset identity changed: " + arm)
        paths[arm] = exe
    for arm in (*ARMS[3:], *MATCH.values()):
        paths[arm] = paths["CONTROL"]
    # Pin the policy and protocol source, independently of native build provenance.
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    head = git("rev-parse", "HEAD").decode().strip()
    policy_hashes = {}
    for path in (Path(__file__).resolve(), here/"protocol.py",
                 here/ARMS[3]/"policy.py", here/ARMS[4]/"policy.py"):
        rel = path.relative_to(repo).as_posix()
        if path.read_bytes().replace(b"\r\n",b"\n") != git("show",head+":"+rel):
            raise RuntimeError("Uncommitted match source: "+rel)
        policy_hashes[rel] = sha(path)
    openings = read_openings(a.openings)
    if a.pairs > len(openings):
        p.error("Not enough unique openings for requested pairs")
    random.Random(a.seed).shuffle(openings)
    openings = openings[:a.pairs]
    schedule = [(arm, opponent, i, arm_white) for i in range(len(openings)) for arm in ARMS[1:]
                for opponent in (("CONTROL",MATCH[arm]) if a.opponents=="both" else
                                 ("CONTROL",) if a.opponents=="vanilla" else (MATCH[arm],))
                for arm_white in (True,False)]
    # Shuffle games but retain each reversed-color pair and the same opening set for all arms.
    random.Random(a.seed+1).shuffle(schedule)
    budget = a.nodes if a.mode=="nodes" else a.ms
    out.mkdir(parents=True)
    config = dict(schema="scp-quartet-match-v1", status="running", build=manifest,
                  experiment_commit=head, policy_hashes=policy_hashes, opponents=a.opponents,
                  openings_sha256=sha(a.openings), openings=openings, schedule=schedule,
                  mode=a.mode, nodes=a.nodes if a.mode=="nodes" else None,
                  ms=a.ms if a.mode=="time" else None, hash_mib=a.hash, threads=1,
                  max_plies=a.max_plies, seed=a.seed, planned_games=len(schedule), games=[])
    write_json(out/"manifest.json",config)
    try:
        with (out/"games.pgn").open("w",encoding="utf8") as pgn, (out/"moves.jsonl").open("w",encoding="utf8") as trace:
            for game_id,(arm,opponent,i,arm_white) in enumerate(schedule,1):
                white, black = (arm,opponent) if arm_white else (opponent,arm)
                engines = {}
                try:
                    # Fresh processes per game avoid cross-game history leakage.
                    for name in (white,black):
                        exe=paths[name]
                        engine=chess.engine.SimpleEngine.popen_uci(str(exe),cwd=str(exe.parent),timeout=a.timeout)
                        engines[name]=engine
                        engine.configure({"Threads":1,"Hash":a.hash,"EvalFile":str(exe.parent/NET)})
                        engine.ping()
                    row=play(white,black,engines,openings[i],game_id,a.mode,budget,a.max_plies,
                             trace,pgn,dict(pair=i,arm=arm,opponent=opponent))
                    config["games"].append(row)
                    print(game_id,white,black,row["result"],flush=True)
                finally:
                    for engine in engines.values():
                        try:
                            engine.quit()
                        except Exception:
                            engine.close()
                config["summary"]=summarize(config["games"])
                write_json(out/"manifest.json",config)
        config["status"]="completed"
    except Exception as exc:
        config["status"]="failed"
        config["error"]=str(exc)
        raise
    finally:
        config["summary"]=summarize(config["games"])
        write_json(out/"manifest.json",config)
        write_json(out/"summary.json",config["summary"])

if __name__ == "__main__":
    main()
