import tempfile
import unittest
from pathlib import Path
from opening_sampler import sample_roots

class SamplingTests(unittest.TestCase):
    def test_deterministic_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"large.epd"
            p.write_bytes(b"".join(f"root-{i:06d} 2 17\r\n".encode() for i in range(200000)))
            calls=[];messages=[]
            def validate(line):
                calls.append(line)
                return line.split()[0]
            a,info=sample_roots(p,{"root-000001"},25,20261204,validate,messages.append)
            b,_=sample_roots(p,{"root-000001"},25,20261204,validate,lambda _:None)
            self.assertEqual(a,b)
            self.assertEqual(len(set(a)),25)
            self.assertNotIn("root-000001",a)
            self.assertEqual(len(messages),25)
            self.assertLessEqual(len(calls),4000)
            self.assertLess(info["attempts"],2000)
    def test_cancel_and_exhaustion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"small.epd";p.write_bytes(b"root\n"*100)
            with self.assertRaises(InterruptedError):
                sample_roots(p,set(),1,1,str,lambda _:None,cancelled=lambda:True)
            with self.assertRaises(ValueError):
                sample_roots(p,{"root"},1,1,str,lambda _:None,max_attempts=5)
    def test_skip_partial_lines_comments_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"mixed.epd"
            p.write_bytes(b"# comment\r\ninvalid\r\n"+b"".join(f"root-{i:03d}\r\n".encode() for i in range(100)))
            def validate(s):
                if not s.startswith("root-"):raise ValueError(s)
                return s
            a,_=sample_roots(p,set(),10,3,validate,lambda _:None)
            self.assertTrue(all(len(x)==8 and x.startswith("root-") for x in a))

if __name__=="__main__":unittest.main()
