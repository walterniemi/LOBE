import unittest
from depth_policy import execute,high,stability,summarize,PRIMARY,ARMS,LONG

MOVES=['a','b']
CHEAP={'a':{'depth':24,'nodes':10},'b':{'depth':23,'nodes':10}}


def result(m,c):
    return dict(move=m,nodes=c,checkpoints={str(d):dict(status='cp',report=dict(depth=d,cp=(100 if m=='a' else 0)+d,pv=[m])) for d in (26,28,30)})


class Checks(unittest.TestCase):
    def test_threshold(self):
        self.assertTrue(high({'depth':24})); self.assertFalse(high({'depth':23})); self.assertFalse(high({})); self.assertFalse(high({'depth':True}))

    def test_nested_audit(self):
        calls=[]
        def search(m,c):
            calls.append((m,c)); return result(m,c)
        s=execute('depth_select',MOVES,CHEAP,search)
        self.assertEqual(calls,[('a',LONG)])
        d=execute('depth_audit',MOVES,CHEAP,search,audit=True,hard_result=s)
        self.assertEqual(calls,[('a',LONG),('b',LONG)])
        self.assertEqual(s['deferred'],['b']); self.assertEqual(d['deferred'],[])
        self.assertEqual(stability(d['grades']['b'],'b')['range_cp'],4)
        self.assertEqual(execute('depth_audit',MOVES,CHEAP,search,hard_result=s)['deferred'],['b'])

    def test_accounting(self):
        arms={a:execute(a,MOVES,CHEAP,result) for a in PRIMARY}
        for p,c in [('hard_first','hard_audit'),('depth_select','depth_audit')]:
            arms[c]=execute(c,MOVES,CHEAP,result,audit=True,hard_result=arms[p])
        g=dict(root=dict(id='r',group='ordinary'),moves=MOVES,cheap=CHEAP,discovery={},arms=arms,
               children={m:dict(terminal=False,in_check=False,board_key=m) for m in MOVES})
        r=summarize([g]); self.assertEqual(r['actual_experiment_nodes'],6*LONG+20)
        self.assertEqual(r['arms']['depth_select']['qualified_pairs'],0)
        self.assertEqual(r['arms']['depth_audit']['qualified_pairs'],1)
        self.assertEqual(r['arms']['depth_audit']['fixed_value_boards_retained'],2)
        self.assertEqual(r['fixed_depth_confusion'],{'high_exact':1,'low_exact':1})


if __name__=='__main__': unittest.main()
