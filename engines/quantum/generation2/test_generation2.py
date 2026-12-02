"""Synthetic scheduler/validation tests. No native engine or match runs."""
import io
import unittest
import chess
import chess.pgn
import run_generation2 as r

class Tests(unittest.TestCase):
    def test_schedule(self):
        roots=[str(i) for i in range(20)]
        tasks=r.schedule(roots,list(r.DESCENDANTS))
        self.assertEqual(len(tasks),160)
        self.assertEqual(len({t["id"] for t in tasks}),160)
        self.assertEqual(len({(t["round"],t["variant"],t["color"]) for t in tasks}),160)
        self.assertEqual({t["variant"] for t in tasks},set(r.DESCENDANTS))
        self.assertEqual(len(r.schedule(roots,list(r.b.VARIANTS))),200)

    def test_cpu_mask(self):
        self.assertEqual(r.mask_of("0,2,4,6"),85)
        for x in ("0,1,2","0,1,2,2","-1,0,1,2","0,1,2,64"):
            with self.assertRaises(ValueError):
                r.mask_of(x)

    def test_single_game(self):
        v=r.DESCENDANTS[0]
        g=chess.pgn.Game()
        g.headers.update(White=v,Black=r.BASELINE,Result="0-1",Termination="normal",TimeControl=r.TC)
        node=g
        for u in ("f2f3","e7e5","g2g4","d8h4"):
            node=node.add_variation(chess.Move.from_uci(u))
        raw=(str(g)+"\n\n").encode()
        task=dict(variant=v,opening=chess.Board().epd(),color="white")
        out=r.read_one(raw,task)
        self.assertEqual(out["points"],0)
        self.assertEqual(out["plies"],4)
        self.assertEqual(out["cause"],"board_supported")
        with self.assertRaises(ValueError):
            r.read_one(raw,dict(task,color="black"))
        with self.assertRaises(ValueError):
            r.read_one(raw+raw,task)
        with self.assertRaises(ValueError):
            r.read_one(raw.replace(b"0-1\n",b"1-0\n"),task)

    def test_partial_opening_pair(self):
        v=r.DESCENDANTS[0]
        plan=dict(inputs=dict(variants=[v]),tasks=[1,2])
        job=dict(variant=v,round=1,points=1,cause="board_supported")
        s=r.game_report({"a":job},plan)
        self.assertEqual(s["variants"][v]["games"],1)
        self.assertEqual(s["common_openings"],[])
        s=r.game_report({"a":job,"b":dict(job,points=.5)},plan)
        self.assertEqual(s["variants"][v]["score"],.75)
        self.assertEqual(s["common_openings"],[1])

if __name__=="__main__":
    unittest.main()
