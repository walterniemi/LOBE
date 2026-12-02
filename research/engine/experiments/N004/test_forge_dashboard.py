import io
import json
import tempfile
import unittest
from pathlib import Path
from forge_dashboard import Pair,Dashboard,N0

V='LOBE-N004-VALUE'
ROOT='8/8/8/8/8/8/4K3/6k1 w - -'
TASK=dict(variant=V,round=1,opening=ROOT)
REPORT=dict(completed_games=0,planned_games=120,variants={V:dict(games=0,wins=0,draws=0,losses=0,score=None,descriptive_elo=None)})

class Tests(unittest.TestCase):
    def test_manager_results_pending(self):
        p=Pair(TASK,'.')
        p.manager(f'Started game 1 of 2 ({V} vs {N0})')
        self.assertEqual(p.games['W']['state'],'Playing')
        p.manager(f'Finished game 1 ({V} vs {N0}): 1-0 {{White wins}}')
        self.assertEqual(p.games['W']['state'],'Reported')
        self.assertEqual(p.games['B']['state'],'Preparing')
    def test_trace(self):
        p=Pair(TASK,'.')
        def send(t,n,d,s):p.trace_line(f'[TRACE] [time] < {t}> Engine {n} {d} {s}')
        send(1,V,'<---','position fen '+ROOT+' 0 1')
        send(1,V,'<---','go wtime 10000 btime 10000')
        send(1,V,'--->','info depth 12 score cp 43 pv e2e3')
        send(1,V,'--->','bestmove e2e3')
        self.assertEqual(p.games['W']['eval'],'+0.43')
        send(2,N0,'<---','position fen '+ROOT+' 0 1')
        send(2,N0,'<---','go wtime 8000 btime 9000')
        send(2,N0,'--->','info depth 13 score cp 20 pv e2e3')
        send(2,N0,'--->','bestmove e2e3')
        self.assertEqual(p.games['B']['eval'],'-0.20')
        self.assertEqual(p.games['W']['wtime'],10000)
    def test_no_misattributed_or_bound_score(self):
        p=Pair(TASK,'.')
        p.trace_line(f'< 1> Engine {V} ---> bestmove e2e3')
        self.assertIsNone(p.games['W']['move'])
        p.trace_line(f'< 1> Engine {V} <--- position fen {ROOT} 0 1')
        p.trace_line(f'< 1> Engine {V} <--- go wtime 1000 btime 1000')
        p.trace_line(f'< 1> Engine {V} ---> info depth 12 score cp 43 lowerbound pv e2e3')
        p.trace_line(f'< 1> Engine {V} ---> bestmove e2e3')
        self.assertIsNone(p.games['W']['eval'])
    def test_standings_accepted_only(self):
        with tempfile.TemporaryDirectory() as d:
            s=io.StringIO();a=Dashboard(d,6,REPORT,False,s)
            a.add(TASK,d);a.line(TASK,f'Started game 1 of 2 ({V} vs {N0})')
            a.line(TASK,f'Finished game 1 ({V} vs {N0}): 1-0')
            a.render();j=json.loads((Path(d)/'live.json').read_text())
            self.assertEqual(j['report']['completed_games'],0)
            self.assertIn('pending',s.getvalue())
            a.accepted(TASK,[dict(points=1,white=True,plies=80,cause='board_supported')],dict(REPORT,completed_games=2))
            a.render();self.assertIn('2/120 accepted',s.getvalue())
    def test_ambiguous_thread_disables(self):
        p=Pair(TASK,'.')
        p.trace_line(f'< 1> Engine {V} <--- position fen {ROOT} 0 1')
        p.trace_line(f'< 2> Engine {V} <--- position fen {ROOT} 0 1')
        self.assertIn('W',p.invalid)

if __name__=='__main__':unittest.main()
