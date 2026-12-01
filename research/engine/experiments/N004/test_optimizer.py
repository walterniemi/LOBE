import unittest
import numpy as np
from optimizer import fit,root_weights

class OptimizerTests(unittest.TestCase):
    def test_root_balance(self):
        np.testing.assert_allclose(root_weights(["a","a","b"],[1,1,1]),[.25,.25,.5])
        np.testing.assert_allclose(root_weights(["a","a","b"],[1,3,1]),[1/6,1/2,1/3])
    def test_single_pair_roots(self):
        np.testing.assert_allclose(root_weights(["a","b"],[1,4]),[.2,.8])
    def test_multiplicity_and_scale(self):
        np.testing.assert_allclose(root_weights(["a","a","a","b"],[4,4,4,1]),[4/15,4/15,4/15,1/5])
        np.testing.assert_allclose(root_weights(["a","a","b"],[7,7,7]),root_weights(["a","a","b"],[1,1,1]))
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
    def test_efficiency_changes_update(self):
        # Conflicting siblings on the same feature: uniform ranking cancels;
        # greater burden on root b must tilt the actual optimizer update.
        x=np.zeros((4,1024))
        x[0,0]=10
        x[3,0]=10
        d=dict(x=x,base=[0]*4,y=[0]*4,pairs=[[0,1],[2,3]],sign=[1,1],
               value_roots=["a","a","b","b"],pair_roots=["a","b"],efficiency_weights=[1,4])
        initial=np.zeros(1024)
        r=fit(d,"rank",initial)
        e=fit(d,"efficiency",initial)
        np.testing.assert_allclose(r,0)
        self.assertLess(e[0,0],-0.5)
        np.testing.assert_allclose(fit(d,"value",initial),0)

if __name__=="__main__":
    unittest.main()
