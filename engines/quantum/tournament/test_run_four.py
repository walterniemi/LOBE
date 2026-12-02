"""Pure tournament bookkeeping tests. No native builds/searches or match launch."""
import unittest
import tempfile
from pathlib import Path
import chess
import chess.pgn
import io
from run_four import (VARIANTS,BASELINE,PAIRS,TOTAL,read_pair,summarize,validate_plan,
                      command,elo,bootstrap)


def fixture(v):
    b=chess.Board()
    pgn=[]
    for white in (True,False):
        g=chess.pgn.Game()
        g.headers.update(Event="Synthetic test",White=v if white else BASELINE,
                         Black=BASELINE if white else v,Result="0-1",
                         TimeControl="10+0.1",Termination="normal")
        node=g
        board=b.copy()
        for san in ("f3","e5","g4","Qh4#"):
            move=board.parse_san(san)
            node=node.add_variation(move)
            board.push(move)
        pgn.append(str(g))
    task=dict(round=1,variant=v,opening=b.epd())
    return task,("\n\n".join(pgn)+"\n").encode()


class TournamentTests(unittest.TestCase):
    def test_pair_color_and_board(self):
        for v in VARIANTS:
            task,raw=fixture(v)
            games=read_pair(raw,task)
            self.assertEqual([g["points"] for g in games],[0,1])
            self.assertEqual({g["cause"] for g in games},{"board_supported"})

    def test_wrong_opponent_and_unfinished(self):
        task,raw=fixture(VARIANTS[0])
        with self.assertRaises(ValueError):
            read_pair(raw.replace(BASELINE.encode(),b"Other"),task)
        with self.assertRaises(ValueError):
            read_pair(raw.replace(b"0-1",b"*"),task)

    def test_wrong_opening(self):
        task,raw=fixture(VARIANTS[0])
        board=chess.Board()
        board.push_san("e4")
        task["opening"]=board.epd()
        with self.assertRaises(ValueError):
            read_pair(raw,task)

    def test_separate_variant_reports(self):
        done={}
        for v in VARIANTS:
            task,raw=fixture(v)
            done[1,v]=(None,read_pair(raw,task))
        report=summarize(done)
        self.assertEqual(report["planned_games"],160)
        self.assertEqual(report["completed_games"],8)
        self.assertFalse(report["complete"])
        self.assertEqual(report["common_completed_openings"],[1])
        for v in VARIANTS:
            self.assertEqual(report["variants"][v]["score"],.5)
            self.assertEqual(report["variants"][v]["pentanomial"],[0,0,1,0,0])
            self.assertEqual(report["variants"][v]["target_games"],40)
        self.assertEqual(elo(.5),0)
        self.assertIsNone(bootstrap([.5]))

    def test_frozen_schedule(self):
        openings=[str(i) for i in range(PAIRS)]
        tasks=[]
        for i,opening in enumerate(openings,1):
            k=(i-1)%len(VARIANTS)
            order=list(VARIANTS[k:]+VARIANTS[:k])
            if ((i-1)//len(VARIANTS))%2:
                order.reverse()
            tasks.extend(dict(round=i,variant=v,opening=opening) for v in order)
        plan=dict(openings=openings,tasks=tasks)
        validate_plan(plan)
        self.assertEqual(len(tasks),TOTAL)
        tasks.pop()
        with self.assertRaises(ValueError):
            validate_plan(plan)

    def test_command_single_net(self):
        task,_=fixture(VARIANTS[0])
        base=dict(fastchess={"path":"fastchess.exe"},net={"path":"full.nnue"},
                  binaries={v:{"path":v+".exe"} for v in (*VARIANTS,BASELINE)})
        cmd=command(base,task,Path("root.epd"),Path("games.pgn"))
        self.assertIn("option.EvalFile=full.nnue",cmd)
        self.assertNotIn("option.EvalFileSmall", " ".join(cmd))
        self.assertEqual(cmd[cmd.index("-concurrency")+1],"2")
        self.assertIn("name="+BASELINE,cmd)
        self.assertIn("name="+task["variant"],cmd)


if __name__=="__main__":
    unittest.main()
