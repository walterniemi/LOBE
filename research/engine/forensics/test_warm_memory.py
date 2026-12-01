"""E025 pure analytics, sequence and game-token regression tests (no engines)."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from warm_memory_runner import CONDITIONS, gate, ordered_conditions, select_sequences, timed_sequence
from analyze_warm_memory import compare, latency, score_at


def grade(values):
    return {"checkpoints": {str(d): {"status": "cp", "report": {
        "depth": d, "cp": v, "mate": None, "lowerbound": False, "upperbound": False}}
        for d, v in zip((26, 28, 30), values)}}


class AnalyticsTests(unittest.TestCase):
    def test_grade_direction_and_missingness(self):
        scores = {("p", "a"): grade([0, 0, 0]), ("p", "b"): grade([30, 40, 50])}
        self.assertEqual(compare("p", "a", "b", scores)["verdict"], "second_better")
        self.assertEqual(compare("p", "b", "a", scores)["verdict"], "first_better")
        self.assertEqual(compare("p", "a", "a", {})["delta_cp"], 0)
        self.assertEqual(compare("p", "a", "b", {})["verdict"], "unresolved")
        scores["p", "b"] = grade([30, -40, 50])
        self.assertEqual(compare("p", "a", "b", scores)["verdict"], "unresolved")
        scores["p", "b"] = grade([1, -2, 3])
        self.assertEqual(compare("p", "a", "b", scores)["verdict"], "small_difference")
        scores["p", "b"]["checkpoints"]["30"]["status"] = "node_cap_unconfirmed"
        self.assertIsNone(score_at(scores["p", "b"], 30))

    def test_latency_uses_host_time(self):
        report = latency([dict(elapsed_seconds=.19, nodes=100),
                          dict(elapsed_seconds=.23, nodes=200)], 200)
        self.assertAlmostEqual(report["median_ms"], 210)
        self.assertEqual(report["p95_ms"], 230)
        self.assertEqual(report["over_budget"], 1)
        self.assertEqual(report["over_budget_plus_20ms"], 1)

    def test_rotation(self):
        for i in range(4):
            self.assertEqual(set(ordered_conditions(i, 0)), set(CONDITIONS))
        self.assertEqual(len({ordered_conditions(i, 0)[0] for i in range(4)}), 4)

    def test_tokens_are_local_to_one_condition_and_game(self):
        calls = []
        def search(engine, board, limit, **kw):
            calls.append((engine, board, kw["game_token"]))
            return {"move": "x"}
        engines = {name: name for name in CONDITIONS}
        seq = [({"id": "r1"}, 1), ({"id": "r2"}, 2)]
        list(timed_sequence(engines, seq, 0, search, None))
        list(timed_sequence(engines, seq, 1, search, None))
        for name in CONDITIONS:
            tokens = [t for e, _, t in calls if e == name]
            if name.endswith("warm"):
                self.assertIs(tokens[0], tokens[1])
                self.assertIs(tokens[2], tokens[3])
                self.assertIsNot(tokens[0], tokens[2])
            else:
                self.assertEqual(tokens, [None]*4)
        self.assertIsNot(next(t for e, _, t in calls if e == "A-warm"),
                         next(t for e, _, t in calls if e == "F-warm"))

    def test_gate_ignores_time_but_rejects_behavior(self):
        def search(engine, board, limit, **kw):
            return dict(move="a", nodes=100025, cp=10, uci_lines=[
                dict(cp=10, nodes=100025, engine_seconds=engine, nps=engine)])
        engines = {name: i for i, name in enumerate(CONDITIONS)}
        self.assertEqual(gate(engines, None, search, None, CONDITIONS)[1], {"A": True, "F": True})
        def bad(engine, board, limit, **kw):
            result = search(engine, board, limit, **kw)
            if engine == 1:
                result["move"] = "b"
            return result
        self.assertEqual(gate(engines, None, bad, None, CONDITIONS)[1], {"A": False, "F": True})


class ChessTests(unittest.TestCase):
    def test_balanced_consecutive_history(self):
        import chess
        moves = ["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6"]
        rows = []
        for n in (5, 6):
            board = chess.Board()
            for move in moves[:n]:
                board.push_uci(move)
            rows.append(dict(id=str(n), root_fen=chess.STARTING_FEN, history=moves[:n],
                             fen=board.fen(), provenance={"game_sha256": str(n)}))
        seqs = select_sequences(rows, 2, 2)
        self.assertEqual(len(seqs), 2)
        for _, seq in seqs:
            self.assertEqual(seq[1][0]["history"][:-2], seq[0][0]["history"])
            self.assertEqual(seq[0][1].turn, seq[1][1].turn)
        with self.assertRaises(ValueError):
            select_sequences(rows, 4, 2)

    def test_analyse_cold_default_and_warm_tokens(self):
        import chess
        import chess.engine
        from contextlib import nullcontext
        from types import SimpleNamespace
        from benchmark_runner import analyse
        calls = []
        board = chess.Board()
        class Stream:
            def __iter__(self):
                return iter([])
            def wait(self):
                return SimpleNamespace(move=chess.Move.from_uci("e2e4"))
        def analysis(*args, **kw):
            calls.append(kw["game"])
            return nullcontext(Stream())
        engine = SimpleNamespace(analysis=analysis)
        token = object()
        for value in (None, None, token, token):
            analyse(engine, board, chess.engine.Limit(nodes=10), game_token=value)
        self.assertIsNot(calls[0], calls[1])
        self.assertIs(calls[2], token)
        self.assertIs(calls[3], token)


if __name__ == "__main__":
    unittest.main()
