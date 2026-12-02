import json
from pathlib import Path
import sys
import tempfile
import unittest
from run_batch import make_run_dir, execute, settings

class BatchTests(unittest.TestCase):
    def test_unique_and_safe(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            self.assertNotEqual(make_run_dir(base,'test'),make_run_dir(base,'test'))
            with self.assertRaises(ValueError):
                make_run_dir(base,'../escape')
    def test_capture_and_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); r=make_run_dir(base,'test')
            cmd=[sys.executable,'-c','import os,sys; print(os.environ["LOBE_RUN_DIR"]); print("stderr",file=sys.stderr); sys.exit(7)']
            self.assertEqual(execute(cmd,base,r,'normal'),7)
            log=(r/'run.log').read_text(encoding='utf-8')
            self.assertIn(str(r),log)
            self.assertIn('stderr',log)
            s=json.loads((r/'summary.json').read_text())
            self.assertEqual(s['exit_code'],7)
            self.assertEqual(s['status'],'failed')
            self.assertEqual(settings(r)['OPENBLAS_NUM_THREADS'],'1')
if __name__=='__main__':
    unittest.main()
