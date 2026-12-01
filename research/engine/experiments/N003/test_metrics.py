import unittest
from metrics import exact_cp, stable_gap, trajectory, pair_weight, summarize, BUDGETS, TIERS


def deep(*scores):
    return {"checkpoints": {d: {"status": "cp" if s is not None else "missing",
                                 "report": {"cp": s}}
                            for d, s in zip(("26", "28", "30"), scores)}}


def cheap(cp, nodes=50, **kw):
    return dict(cp=cp, nodes=nodes, score_reported=True, **kw)


class MetricsTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(exact_cp(cheap(0)), 0)
        self.assertIsNone(exact_cp(cheap(50, lowerbound=True)))
        self.assertIsNone(exact_cp(cheap(50, mate=3)))
        self.assertIsNone(exact_cp({"cp": 50}))

    def test_direction(self):
        self.assertEqual(stable_gap(deep(50, 80, 100), deep(0, 0, 0)), 100)
        self.assertIsNone(stable_gap(deep(50, -80, 100), deep(0, 0, 0)))
        self.assertIsNone(stable_gap(deep(50, None, 100), deep(0, 0, 0)))

    def test_regression(self):
        runs = {str(b): {"move": m} for b, m in zip(BUDGETS, ["bad", "good", "bad", "good"])}
        ref = dict(deep(100,100,100), move="good")
        t = trajectory(runs, ref, {"good": deep(100,100,100), "bad": deep(0,0,0)})
        self.assertEqual(t["cumulative_regret_cp"], 50)
        self.assertEqual(t["first_sampled_supported"], 50000)
        self.assertEqual(t["sustained_sampled_supported"], 200000)
        self.assertTrue(t["later_known_loss"])
        self.assertAlmostEqual(pair_weight(runs, "good", "bad", 75)["weight"],
                               1 + .75 * __import__("math").log2(5))

    def test_unknown_and_censored(self):
        ref = dict(deep(100,100,100), move="good")
        runs = {str(b): {"move": "bad"} for b in BUDGETS}
        self.assertIsNone(trajectory(runs, ref, {"good": deep(100,100,100)})["cumulative_regret_cp"])
        self.assertEqual(trajectory(runs, ref, {"good": deep(100,100,100),
                         "bad": deep(0,0,0)})["first_status"], "right_censored")
        self.assertIsNone(pair_weight({}, "good", "bad", 100))
        self.assertEqual(pair_weight(runs, "good", "never", 100)["cost_nodes_proxy"], 0)

    def test_missing_deep_only_sibling(self):
        group = dict(screen={}, candidate_reference={"nodes": 5},
                     tiers={str(t): {"a": cheap(100), "b": cheap(0)} for t in TIERS},
                     deep=dict(reference={"nodes": 10},
                               forced={m: dict(deep(s,s,s),nodes=10)
                                       for m,s in [("a",100),("b",0),("c",50)]}))
        report = summarize([group])["tiers"]["50000"]
        self.assertEqual(report["matched_value_count"], 2)
        self.assertEqual(report["missing_cheap_values"], 1)
        self.assertEqual(report["correct_direction"], 1)
        self.assertEqual(report["undecided"], 2)


if __name__ == "__main__":
    unittest.main()
