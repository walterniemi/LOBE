import unittest

from referee_convergence import checkpoints, compare_pair


def score(move, cp, depth, **fields):
    return dict(dict(depth=depth, seldepth=46, nodes=1000, pv=[move], cp=cp, mate=None,
                     lowerbound=False, upperbound=False), **fields)


def grades(move, values, **fields):
    lines = [score(move, value, depth, **fields) for value, depth in zip(values, (26, 28, 30))]
    return checkpoints(dict(uci_lines=lines, nodes=1000, move=move), 30, 2000)


class ConvergenceTests(unittest.TestCase):
    def test_last_score_at_depth_keeps_own_bound_and_pv(self):
        lines = [score("a2a4", 50, 28), score("a2a4", 30, 28, upperbound=True),
                 score("c2c4", 30, 30)]
        r = checkpoints(dict(move="a2a4", uci_lines=lines, nodes=1500), 30, 2000)
        self.assertEqual(r["checkpoints"]["28"]["status"], "bounded")
        self.assertEqual(r["target_status"], "different_bestmove")
        self.assertEqual(r["checkpoints"]["26"]["status"], "missing")

    def test_node_cutoff_never_substitutes_for_depth(self):
        for depth, expected in ((28, "missing"), (30, "node_cap_unconfirmed")):
            r = checkpoints(dict(move="a2a4", uci_lines=[score("a2a4", 4, depth)], nodes=1003), 30, 1000)
            self.assertEqual(r["target_status"], expected)
            self.assertEqual(r["achieved_depth"], depth)
        with self.assertRaises(ValueError):
            checkpoints(dict(move="a2a4", uci_lines=[score("a2a4", 4, 31)], nodes=10), 30, 100)

    def test_stability_drift_magnitude_and_sign(self):
        for values, stable, meaningful, major in (
            ([80, 90, 85], True, True, True), ([-1, -3, -5], True, False, False),
            ([30, 46, 45], False, True, False), ([-5, 3, 9], False, False, False),
            ([0, 0, 0], False, False, False)):
            pair = compare_pair("a", "b", {"a": grades("a", values), "b": grades("b", [0]*3)}, 30)
            self.assertEqual((pair["stable_preference"], pair["meaningful_at_target"],
                              pair["major_at_target"]), (stable, meaningful, major))

    def test_mate_and_bound_keep_uncertainty(self):
        for flags in ({"mate": 3}, {"lowerbound": True}):
            a = grades("a", [None]*3 if "mate" in flags else [90]*3, **flags)
            p = compare_pair("a", "b", {"a": a, "b": grades("b", [30]*3)}, 30)
            self.assertIsNone(p["stable_preference"])
            self.assertIsNone(p["by_depth"][-1]["delta_cp"])
            if "mate" in flags:
                self.assertEqual(a["target_status"], "mate")
            else:
                self.assertEqual(p["by_depth"][-1]["lower_cp"], 60)


if __name__ == "__main__":
    unittest.main()
