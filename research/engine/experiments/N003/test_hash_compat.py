"""Hash the same bytes on Python 3.10 and later, including NNUE payload offsets."""
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"N001"))
from networks import digest as stream_digest, file_hash
from asset_resolver import digest as asset_digest


class HashCompatibilityTests(unittest.TestCase):
    def test_hashes_without_file_digest(self):
        data=b"original frozen bytes" * 100000
        expected=hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"asset"
            path.write_bytes(data)
            with patch.object(hashlib,"file_digest",side_effect=AssertionError("3.11-only API"),create=True):
                self.assertEqual(asset_digest(path),expected)
                self.assertEqual(file_hash(path),expected)
                self.assertEqual(stream_digest(io.BytesIO(data)),expected)
    def test_payload_offset(self):
        stream=io.BytesIO(b"headerpayload")
        stream.seek(6)
        self.assertEqual(stream_digest(stream),hashlib.sha256(b"payload").hexdigest())


if __name__=="__main__":
    unittest.main()
