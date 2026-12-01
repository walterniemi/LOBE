import json
import unittest
from unittest.mock import patch

import chess

from deep_referee import grade_position, limited_search, read_positions


def example():
    board = chess.Board()
    root = board.fen()
    board.push_uci("g1f3")
    return dict(id="p", root_fen=root, fen=board.fen(), history=["g1f3"])


class DeepRefereeTests(unittest.TestCase):
    def test_depth_ceiling_and_positive_budgets_apply_before_engine_call(self):
        for depth, nodes in ((31, 100), (0, 100), (30, 0)):
            with self.subTest(depth=depth, nodes=nodes), self.assertRaises(ValueError):
                limited_search(None, chess.Board(), None, depth, nodes)

    def test_full_history_and_duplicate_candidate(self):
        raw = json.dumps(example())
        _, board, moves = read_positions(raw, [("p", "g8f6"), ("p", "g8f6")])["p"]
        self.assertEqual([m.uci() for m in board.move_stack], ["g1f3"])
        self.assertEqual(moves, ["g8f6"])
        for data, move in ((raw, "g1f3"), (raw + "\n" + raw, "g8f6"),
                           (json.dumps(dict(example(), fen=chess.STARTING_FEN)), "g8f6")):
            with self.assertRaises(ValueError):
                read_positions(data, [("p", move)])

    def test_combined_limit_and_forced_root(self):
        empty = {"nodes": 10, "move": "e2e4", "uci_lines": []}
        with patch("deep_referee.analyse", return_value=empty) as run:
            result = limited_search(None, chess.Board(), "e2e4", 30, 123)
        _, _, limit, moves = run.call_args.args
        self.assertEqual((limit.depth, limit.nodes, moves), (30, 123, [chess.Move.from_uci("e2e4")]))
        self.assertEqual(result["target_status"], "missing")

    def test_only_unique_choices_forced_including_new_reference_choice(self):
        def run(engine, board, candidate, depth, cap):
            move = candidate or "g1f3"
            cp = 100 if move == "g1f3" else 80
            return dict(move=move, target_status="cp", checkpoints={"30": dict(
                status="cp", report=dict(cp=cp, mate=None, lowerbound=False, upperbound=False))})
        for candidates in (["a2a4"], ["a2a4", "g1f3"]):
            with patch("deep_referee.limited_search", side_effect=run) as calls:
                result = grade_position(None, chess.Board(), candidates, 30, 1000)
            self.assertEqual([c.args[2] for c in calls.call_args_list], [None, "a2a4", "g1f3"])
            self.assertEqual(result["reference_loss_cp"]["a2a4"], 20)
            self.assertEqual(len(result["comparisons"]), 1)

    def test_unqualified_free_search_withholds_referee_loss(self):
        def run(engine, board, candidate, depth, cap):
            return dict(move=candidate or "e2e4", target_status="cp" if candidate else "bounded",
                        checkpoints={"30": dict(status="cp", report=dict(cp=0))})
        with patch("deep_referee.limited_search", side_effect=run):
            result = grade_position(None, chess.Board(), ["e2e4"], 30, 10)
        self.assertIsNone(result["reference_loss_cp"]["e2e4"])


if __name__ == "__main__":
    unittest.main()
