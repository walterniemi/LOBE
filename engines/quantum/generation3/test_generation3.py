"""Synthetic tests; no native engines started."""
import unittest
import run_generation3 as r

class Tests(unittest.TestCase):
    def test_schedule(self):
        tasks=r.schedule([str(i) for i in range(20)],list(r.DESCENDANTS))
        self.assertEqual(len(tasks),160)
        self.assertEqual(len({t["id"] for t in tasks}),160)
        self.assertEqual({t["variant"] for t in tasks},set(r.DESCENDANTS))
        for i in range(0,160,4):
            self.assertEqual(len({t["variant"] for t in tasks[i:i+4]}),4)

    def test_one_slot_per_candidate(self):
        tasks=r.schedule([str(i) for i in range(20)],list(r.DESCENDANTS))
        busy={r.DESCENDANTS[0]}
        chosen=r.take_games(tasks,busy,3)
        self.assertEqual(len(chosen),3)
        self.assertEqual({t["variant"] for t in chosen},set(r.DESCENDANTS)-busy)
        self.assertEqual(len(r.take_games(tasks,set(),0)),0)

    def test_mask(self):
        self.assertEqual(r.mask_of("0,2,4,6"),85)
        with self.assertRaises(ValueError):
            r.mask_of("0,1,1,2")

    def test_report(self):
        plan=dict(inputs=dict(variants=list(r.DESCENDANTS)),tasks=[0]*160)
        result=r.game_report({},plan)
        self.assertEqual(result["accepted_games"],0)
        self.assertEqual(result["planned_games"],160)
        self.assertEqual(result["common_openings"],[])
if __name__=="__main__":
    unittest.main()
