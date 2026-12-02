"""Regression tests for mixed EPD/FEN opening books."""
import tempfile
import unittest
from pathlib import Path

import chess
from run_magnitude import key, parse_opening_root, select_book

ROOT = chess.Board().epd()
SECOND = chess.Board()
SECOND.push_uci("e2e4")

class OpeningBookTests(unittest.TestCase):
    def test_formats(self):
        for line in (ROOT, ROOT + " 2 17", ROOT + ' bm e4; id "test";',
                     ROOT + ' 2 17 id "test";'):
            with self.subTest(line=line):
                board = parse_opening_root(line)
                self.assertEqual(board.fen(), chess.Board().fen())

    def test_invalid_position(self):
        with self.assertRaises(ValueError):
            parse_opening_root("8/8/8/8/8/8/8/8 w - - 2 17")
        with self.assertRaises(ValueError):
            parse_opening_root("not a position")

    def test_select_and_deduplicate(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "mixed.epd"
            p.write_text("# comment\n\n" + ROOT + " 2 17\n" + ROOT +
                         ' id "duplicate";\n' + SECOND.fen() + "\n", encoding="utf8")
            chosen, count = select_book(p, {key(chess.Board())}, 1, 42)
            self.assertEqual(count, 1)
            self.assertEqual(chosen, [SECOND.epd(en_passant="legal")])
            self.assertEqual(key(chess.Board.from_epd(chosen[0])[0]), key(SECOND))

if __name__ == "__main__":
    unittest.main()
