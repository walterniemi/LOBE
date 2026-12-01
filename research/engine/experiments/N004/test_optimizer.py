import unittest
import numpy as np
from optimizer import fit,root_weights

class OptimizerTests(unittest.TestCase):
    def test_root_balance(self):
        np.testing.assert_allclose(root_weights(["a","a","b"],[1,3,1]),[.125,.375,.5])
    def test_matched(self):
        x=np.zeros((3,1024))
        x[0,0]=10
        x[2,1]=10
        d=dict(x=x,base=[0,0,0],y=[20,0,-20],pairs=[[0,1],[1,2]],sign=[1,1],
               value_roots=["a"]*3,pair_roots=["a"]*2,efficiency_weights=[1,1])
        initial=np.zeros(1024)
        np.testing.assert_allclose(fit(d,"rank",initial),fit(d,"efficiency",initial))
        self.assertLessEqual(np.max(abs(fit(d,"value",initial))),4.)
        d["efficiency_weights"]=[1,None]
        with self.assertRaises(ValueError):
            fit(d,"value",initial)

if __name__=="__main__":
    unittest.main()
