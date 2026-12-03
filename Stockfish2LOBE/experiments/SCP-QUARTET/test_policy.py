"""Pure policy tests, no search or tournament required. python test_policy.py"""
import unittest
import chess
from protocol import PRESERVE, PRESSURE

def line(move, cp, pv=None, depth=9):
    return dict(move=move, cp=cp, pv=pv or [move], depth=depth)

class Policies(unittest.TestCase):
    def test_preserve(self):
        # Equal material, a bishop-for-bishop capture, with legal recapture.
        board = chess.Board("4k3/8/2p5/3b4/4B3/8/8/4K3 w - - 0 1")
        # Equalize pawn count without changing the exchange.
        board.set_piece_at(chess.A2, chess.Piece(chess.PAWN,chess.WHITE))
        pair = [line("e4d5",10,["e4d5","c6d5"]),line("a2a3",8)]
        self.assertTrue(all(chess.Move.from_uci(r["move"]) in board.legal_moves for r in pair))
        self.assertEqual(PRESERVE.choose(board,pair)[0],"a2a3")
        pair[1]["cp"]=4
        self.assertEqual(PRESERVE.choose(board,pair)[0],"e4d5")
        pair[1]["cp"]=8
        pair[0]["pv"]=["e4d5"]
        self.assertEqual(PRESERVE.choose(board,pair)[0],"e4d5")

    def test_pressure(self):
        pair=[line("e2e4",10),line("d2d4",8)]
        a=[line("e7e5",-10),line("c7c5",-20)]
        b=[line("d7d5",-8),line("g8f6",-60)]
        self.assertEqual(PRESSURE.choose(pair,[a,b])[0],"d2d4")
        self.assertEqual(PRESSURE.choose(pair,[a,None])[0],"e2e4")
        b[0]["depth"]=8
        self.assertEqual(PRESSURE.choose(pair,[a,b])[0],"e2e4")
        b[0]["depth"]=9
        b[0]["cp"]=-100
        self.assertEqual(PRESSURE.choose(pair,[a,b])[0],"e2e4")

if __name__ == "__main__":
    unittest.main()
