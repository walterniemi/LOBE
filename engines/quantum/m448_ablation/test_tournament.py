import unittest
from run_m448 import (PLY_CAP,PAIRS,BASELINE,SELF_PLAY,DESCENDANTS,
                       schedule,termination_cause,command,QUANTUM,GAME_WORKERS,REVIEW_WORKERS,mask_of,take_games)

class TestTournament(unittest.TestCase):
    def test_cap(self):
        self.assertEqual(PLY_CAP,300)
        self.assertEqual(termination_cause(300,"*","*","1/2-1/2","adjudication","Draw by adjudication"),"ply_cap_draw")
        self.assertEqual(termination_cause(300,"1-0","1-0","1-0","normal",""),"board_supported")
        self.assertEqual(termination_cause(299,"*","1/2-1/2","1/2-1/2","normal",""),"board_supported")
        for n in (299,301):
            with self.assertRaises(ValueError):
                termination_cause(n,"*","*","1/2-1/2","adjudication","")
        with self.assertRaises(ValueError):
            termination_cause(300,"*","*","1-0","adjudication","")
        with self.assertRaises(ValueError):
            termination_cause(300,"*","*","1/2-1/2","time forfeit","")
    def test_shared_schedule(self):
        roots=[str(i) for i in range(PAIRS)]
        tasks=schedule(roots,list(DESCENDANTS))
        self.assertEqual(len(tasks),480)
        self.assertIn(QUANTUM,DESCENDANTS)
        self.assertEqual((GAME_WORKERS,REVIEW_WORKERS),(6,4))
        self.assertEqual(len(take_games(tasks,set(),GAME_WORKERS)),6)
        self.assertEqual(mask_of("0,1,2,3,4,5",GAME_WORKERS),63)
        with self.assertRaises(ValueError):
            mask_of("0,1,2,3",GAME_WORKERS)
        for i,r in enumerate(roots,1):
            self.assertEqual({(t["variant"],t["color"]) for t in tasks if t["round"]==i},
                             {(v,c) for v in DESCENDANTS for c in ("white","black")})
            self.assertTrue(all(t["opening"]==r for t in tasks if t["round"]==i))
    def test_alias_command(self):
        b={"fastchess":{"path":"fastchess.exe"},"binaries":{BASELINE:{"path":"stockfish.exe"},SELF_PLAY:{"path":"stockfish.exe"}},"net":{"path":"net.nnue"}}
        cmd=command(b,{"variant":SELF_PLAY,"color":"white"},"root.epd","game.pgn")
        self.assertEqual(cmd.count("cmd=stockfish.exe"),2)
        self.assertIn("name="+SELF_PLAY,cmd)
        self.assertEqual(cmd[cmd.index("-maxmoves")+1],"150")
        self.assertIn("nodes=100000",cmd)

if __name__=="__main__":
    unittest.main()
