"""Fast regressions for sidecar research. No native engine starts."""
import unittest
import numpy as np
import chess
from common import exact, stable_preference
from n010 import quiet_leaf
from e050 import nominate, choose, summarize
from n011 import replay_weights, preservation_loss, drift_report


def cp(value,**kw):
    return dict(cp=value,score_reported=True,**kw)


class Tests(unittest.TestCase):
    def test_bounds_and_preference(self):
        self.assertEqual(exact(cp(0)),0)
        self.assertIsNone(exact(cp(20,lowerbound=True)))
        self.assertIsNone(exact(cp(20,mate=2)))
        self.assertEqual(stable_preference({"200000":cp(40),"1000000":cp(50)},
                         {"200000":cp(0),"1000000":cp(0)}),50)
        self.assertIsNone(stable_preference({"200000":cp(40),"1000000":cp(-50)},
                         {"200000":cp(0),"1000000":cp(0)}))

    def test_tactical_leaf(self):
        # Nonchecking first move cannot nominate a tactical leaf.
        b=chess.Board("4k3/7p/8/8/8/8/3Q4/4K3 w - - 0 1")
        self.assertIsNone(quiet_leaf(b,["d2h6","e8e7","h6g5"]))
        # Qd7+ Kf8, Qc6 is quiet and leaves material on the board.
        b=chess.Board("4k3/7p/8/8/8/8/3Q4/4K3 w - - 0 1")
        hit=quiet_leaf(b,["d2d7","e8f8","d7c6"])
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0],2)
        self.assertFalse(hit[1].is_check())
        with self.assertRaises(ValueError):
            quiet_leaf(b,["d2d7","e8f8","d7d8","a1a2"])

    def test_opportunity(self):
        p={"move":"b","uci_lines":[{"pv":["a"],"cp":20},{"pv":["c"],"cp":30,"lowerbound":True},{"pv":["b"],"cp":22}]}
        self.assertEqual(nominate(p),"a")
        self.assertEqual(choose("b","a",{"a":cp(60),"b":cp(20)}),("a","switch"))
        self.assertEqual(choose("b","a",{"a":cp(60,upperbound=True),"b":cp(20)}),("b","unresolved"))
        self.assertEqual(nominate({"move":"a","uci_lines":[{"pv":["a"],"cp":0}]}),None)

    def test_weights(self):
        np.testing.assert_allclose(replay_weights([0,0,1],["a","a","b"]),[.25,.25,.5])
        np.testing.assert_allclose(replay_weights([0,0,0,1],["a","b","c","a"],uniform_fraction=1),
                                   [1/6,1/6,1/6,.5])
        with self.assertRaises(ValueError):
            replay_weights([8],["a"])

    def test_anchor_gradient(self):
        x=np.zeros((2,1024))
        x[0,0]=20
        x[1,0]=40
        d=np.zeros(1024)
        w=np.array([.5,.5])
        self.assertEqual(preservation_loss(x,[0,0],d,w)[0],0)
        d[0]=1
        loss,grad=preservation_loss(x,[0,0],d,w)
        d[0]+=1e-5
        plus,_=preservation_loss(x,[0,0],d,w)
        self.assertAlmostEqual((plus-loss)/1e-5,grad[0],places=5)
        self.assertEqual(drift_report([0,100],[60,100],[0,1],["a","b"])["over_50cp"],1)


if __name__=="__main__":
    unittest.main()
