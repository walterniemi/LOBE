import hashlib
import io
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from asset_resolver import resolve_exact

class AssetTests(unittest.TestCase):
    def setUp(self):
        capture=redirect_stdout(io.StringIO())
        capture.__enter__()
        self.addCleanup(capture.__exit__,None,None,None)

    def test_fallback_and_strict_override(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            wrong=d/"wrong";wrong.write_bytes(b"wrong")
            good=d/"good";good.write_bytes(b"original")
            expected=hashlib.sha256(b"original").hexdigest()
            self.assertEqual(resolve_exact(None,[d/"missing",wrong,good],expected,"net"),good.resolve())
            with self.assertRaises(ValueError):
                resolve_exact(wrong,[good],expected,"net")
    def test_prompt_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);good=d/"good";good.write_bytes(b"original")
            expected=hashlib.sha256(b"original").hexdigest()
            self.assertEqual(resolve_exact(None,[],expected,"net",prompt=lambda _:str(good)),good.resolve())
            with self.assertRaises(FileNotFoundError):
                resolve_exact(None,[],expected,"net",prompt=lambda _:"")

if __name__=="__main__":
    unittest.main()
