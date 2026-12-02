import unittest
import numpy as np
from forge_fit import assemble,fit_all

def row(k,b,base,target):
    return dict(id=k,root='r',board_key=k,hidden=[1]*128,bucket=b,scale=.5,base=base,target=target)

class Checks(unittest.TestCase):
    def test_corrective(self):
        rows=[row('a',0,0,100),row('b',1,20,0),row('c',2,-20,-100)]
        pairs=[dict(ids=['a','b'],sign=1,root='r',selected_ids=['c']),dict(ids=['b','c'],sign=1,root='r',selected_ids=['b'])]
        d,r,e=assemble(rows,pairs)
        self.assertEqual(d['efficiency_weights'].tolist(),[4,1]);self.assertFalse(e[0]['wrong_search'])
        self.assertEqual(d['x'].shape,(3,1024));self.assertAlmostEqual(d['x'][0,0],-.5*600/16384)
        self.assertEqual(list(fit_all(d,np.zeros(1024),lambda d,s,i:s).values()),['value','rank','efficiency'])
    def test_duplicate_board(self):
        rows=[row('a',0,10,100),row('b',1,20,0),row('c',2,-20,-100),dict(row('d',0,0,0),board_key='c')]
        d,r,e=assemble(rows,[dict(ids=['a','b'],sign=1,root='r',selected_ids=['b'])])
        self.assertEqual(len(r),2);self.assertTrue(e[0]['wrong_search'])

if __name__=='__main__': unittest.main()
