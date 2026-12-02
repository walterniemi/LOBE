"""Synthetic tests only. No engine launch."""
import unittest
import run_flow_confirmation as r
import flow_matched_diagnostics as d
import chess

class ConfirmationTests(unittest.TestCase):
    def test_schedule(self):
        tasks=r.schedule([str(x) for x in range(r.PAIRS)],list(r.DESCENDANTS))
        self.assertEqual(len(tasks),400)
        self.assertEqual(len({t["id"] for t in tasks}),400)
        self.assertEqual(set(t["variant"] for t in tasks),{"QREL-1","QREL-FLOW"})

    def test_phase(self):
        self.assertEqual(d.phase(chess.Board()),"high-material-knight")
        self.assertEqual(d.phase(chess.Board("8/8/8/8/8/2k5/1n6/K7 b - - 0 1")),"low-material-knight")
        self.assertEqual(d.phase(chess.Board("8/8/8/8/8/2k5/1p6/K7 b - - 0 1")),"low-material-no-knight")

    def test_gate_requires_full_cohort(self):
        plan=dict(inputs=dict(variants=list(r.DESCENDANTS)),tasks=[0]*400)
        done={}
        for v in r.DESCENDANTS:
            for color in ("white","black"):
                done[v+color]=dict(variant=v,round=1,color=color,points=1 if v=="QREL-FLOW" else 0,cause="board_supported")
        report=r.game_report(done,plan)
        self.assertFalse(report["passes_prespecified_gate"])
        self.assertEqual(report["common_opening_score_differences"]["QREL-FLOW"]["QREL-1"],1)
if __name__=="__main__":
    unittest.main()
