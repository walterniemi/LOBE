"""Regression tests: deterministic fixtures, no native engine launch."""
import unittest
from pathlib import Path
from unittest.mock import patch
import chess
import chess.engine
import run_ota as ota


class FakeAnalysis:
    def __init__(self, rows, move):
        self.rows=rows
        self.move=chess.Move.from_uci(move)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        return False

    def __iter__(self):
        return iter(self.rows)

    def wait(self):
        return chess.engine.BestMove(self.move,None)


class FakeEngine:
    def __init__(self, rows, move):
        self.rows=rows
        self.move=move
        self.args=None

    def analysis(self,b,limit,**kwargs):
        self.args=(b,limit,kwargs)
        return FakeAnalysis(self.rows,self.move)


def info(depth, move, nodes, cp=40, **kw):
    return dict(depth=depth,score=chess.engine.PovScore(chess.engine.Cp(cp),chess.WHITE),
                pv=[chess.Move.from_uci(move)],nodes=nodes,**kw)


class OTAProtocolTests(unittest.TestCase):
    def test_frozen_cohort(self):
        self.assertEqual(len(ota.COHORT),8)
        self.assertEqual(sum(n for _,n in ota.COHORT),1200)
        self.assertEqual(len(ota.CORE),9)
        self.assertEqual(sum(len(c) for _,_,_,c in ota.CORE),21)

    def test_multipv1_discovery_and_fresh_fen(self):
        b=chess.Board()
        b.push_san("Nf3")
        b.push_san("Nf6")
        e=FakeEngine([info(15,"d2d4",100),
                      info(18,"e2e4",200),
                      info(20,"d2d4",300),
                      info(26,"e2e4",400),
                      info(28,"e2e4",500),
                      info(30,"e2e4",600)],"e2e4")
        r=ota.search(e,b)
        self.assertTrue(r["qualified"])
        self.assertEqual(len(r["pvs"]),1)
        self.assertEqual(r["discovery"]["first"]["depth"],18)
        self.assertEqual(r["discovery"]["stable"]["depth"],26)
        self.assertEqual(r["nodes"],600)
        self.assertEqual(e.args[1].depth,30)
        self.assertIsNone(e.args[1].nodes)
        self.assertEqual(e.args[2]["multipv"],1)
        self.assertEqual(len(e.args[0].move_stack),0)
        self.assertIsNotNone(e.args[2]["game"])

    def test_bound_at_target_is_unqualified(self):
        e=FakeEngine([info(30,"e2e4",100),
                      info(30,"e2e4",200,lowerbound=True)],"e2e4")
        r=ota.search(e,chess.Board())
        self.assertFalse(r["qualified"])
        self.assertIsNone(r["depth_checkpoints"]["30"])
        self.assertEqual(r["nodes"],200)

    def test_returned_move_must_match_final_pv(self):
        e=FakeEngine([info(30,"e2e4",100)],"d2d4")
        self.assertFalse(ota.search(e,chess.Board())["qualified"])

    def test_interrupted_depth_is_unqualified(self):
        e=FakeEngine([info(29,"e2e4",100)],"e2e4")
        self.assertFalse(ota.search(e,chess.Board())["qualified"])

    def test_terminal_does_not_launch_search(self):
        b=chess.Board()
        for san in ("f3","e5","g4","Qh4#"):
            b.push_san(san)
        e=FakeEngine([],"e2e4")
        r=ota.search(e,b)
        self.assertTrue(r["qualified"])
        self.assertEqual(r["status"],"terminal")
        self.assertEqual(r["nodes"],0)
        self.assertEqual(r["pvs"][0]["mate"],0)
        self.assertIsNone(e.args)

    def test_historical_comment(self):
        r=ota.parsed_comment("+0.87/14 0.264s, n=84484")
        self.assertEqual(r["historical_nodes"],84484)
        self.assertEqual(r["historical_depth"],14)

if __name__=="__main__":
    unittest.main()
