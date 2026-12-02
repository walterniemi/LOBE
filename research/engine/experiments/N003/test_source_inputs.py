import io
from pathlib import Path
import tempfile
import unittest
import zipfile
from source_inputs import pgn_member,validate_puzzles


class SourceTests(unittest.TestCase):
    def choose(self,names):
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:
            for name in names:
                z.writestr(name,"test")
        with zipfile.ZipFile(data) as z:
            return pgn_member(z)

    def test_pgn_variants(self):
        self.assertEqual(self.choose(["twic1600.pgn"]),"twic1600.pgn")
        self.assertEqual(self.choose(["folder/TWIC1600G.PGN","readme.txt"]),"folder/TWIC1600G.PGN")
        self.assertEqual(self.choose(["games.pgn","readme.txt"]),"games.pgn")

    def test_reject_ambiguous_or_non_pgn(self):
        for names in (["data.cbv"],["a.pgn","b.pgn"],["twic1600.pgn","twic1600g.pgn"]):
            with self.subTest(names=names),self.assertRaises(ValueError):
                self.choose(names)

    def test_csv_schema_and_bom(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"puzzles.csv"
            f.write_text("FEN,Moves,Themes,GameUrl,PuzzleId\n",encoding="utf-8-sig")
            validate_puzzles(f)
            f.write_text("FEN,Moves\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_puzzles(f)


if __name__=="__main__":
    unittest.main()
