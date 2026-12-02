import unittest
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent

class TestAblation(unittest.TestCase):
    def test_weights_only(self):
        raw=(HERE/"M448-ORIGINAL.patch").read_bytes().replace(b"\r\n",b"\n")
        token=b"constexpr Qimo::Weights weights{448, 448, 0};"
        self.assertEqual(raw.count(token),1)
        for name,repl in (("M448-SEVENTH",b"constexpr Qimo::Weights weights{448, 0, 0};"),("M448-ATTACK",b"constexpr Qimo::Weights weights{0, 448, 0};"),("M384-REFERENCE",b"constexpr Qimo::Weights weights{384, 384, 0};")):
            self.assertEqual((HERE/(name+".patch")).read_bytes().replace(b"\r\n",b"\n"),raw.replace(token,repl))
    def test_registry(self):
        d=json.loads((HERE/"variants.json").read_text())
        self.assertEqual(len(d["variants"]),4)
        self.assertEqual(len({x["id"] for x in d["variants"]}),4)
        self.assertTrue(all(x["file"]=="src/movepick.cpp" and x["extra"]==["src/qimo.h"] for x in d["variants"]))

if __name__=="__main__":
    unittest.main()
