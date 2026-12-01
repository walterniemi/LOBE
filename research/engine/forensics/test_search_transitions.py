import unittest
from summarize_search_transitions import summarize_view, magnitude_bounds, paired_summary


def transition(lo,hi,verdict):
    return dict(lower_cp=lo,upper_cp=hi,delta_cp=lo if lo is not None and lo==hi else None,verdict=verdict)


def view(transitions):
    return dict(transitions=transitions,preferred_candidates=['b'],discovery_nodes=10,
                retention_after_discovery=0.5,recoveries=[],open_regression_nodes=None,
                final_bestmove='b',last_report='a',regret_lower_cp=0,regret_upper_cp=None,
                observed_nodes=90,graded_current_nodes=80,finite_bound_nodes=0)


class TransitionTests(unittest.TestCase):
    def test_exact(self):
        r=summarize_view(view([transition(30,30,'f_better'),transition(-10,-10,'a_better')]))
        self.assertEqual((r['beneficial'],r['harmful'],r['eta_exact']),(1,1,0.5))

    def test_one_sided(self):
        r=summarize_view(view([transition(27,None,'f_better'),transition(None,-27,'a_better')]))
        self.assertEqual(r['gain_cp_bounds'],(27,None))
        self.assertEqual(r['loss_cp_bounds'],(27,None))
        self.assertIsNone(r['eta_exact'])

    def test_unknown(self):
        r=summarize_view(view([transition(-10,20,'unresolved'),transition(None,None,'unresolved')]))
        self.assertEqual(r['unresolved'],2)
        self.assertEqual(r['gain_cp_bounds'],(0,None))
        self.assertIsNone(r['eta_exact'])

    def test_no_changes(self):
        r=summarize_view(view([]))
        self.assertIsNone(r['eta_exact'])
        self.assertIsNone(r['classified_fraction'])

    def test_equal(self):
        self.assertEqual(summarize_view(view([transition(0,0,'equal_score')]))['equal'],1)

    def test_reversed(self):
        with self.assertRaises(ValueError):
            summarize_view(view([transition(1,0,'unresolved')]))

    def test_pair(self):
        a=summarize_view(view([]))
        f=summarize_view(view([transition(10,10,'f_better')]))
        rows=[dict(position_id='p',budget=100,view='all_reports',variant=v,metrics=m) for v,m in [('a',a),('f',f)]]
        r=paired_summary(rows)[0]['statistics']
        self.assertEqual(r['beneficial']['median'],1)
        self.assertEqual(r['regret_delta_lower_cp']['n'],0)
        with self.assertRaises(ValueError):
            paired_summary(rows[:1])


if __name__=='__main__':
    unittest.main()
