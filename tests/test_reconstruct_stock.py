import io
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from reconstruct_stock import reconstruct, BLOCK

class ReconstructTests(unittest.TestCase):
    def test_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"system.img"
            payload=b"A"*BLOCK+b"B"*BLOCK
            report=reconstruct("4\n2\n0\n0\nnew 4,0,1,2,3\nerase 2,1,2\n",io.BytesIO(payload),p,len(payload))
            self.assertEqual(p.read_bytes(),b"A"*BLOCK+b"\0"*BLOCK+b"B"*BLOCK)
            self.assertEqual(report["new_blocks"],2)
    def test_incremental_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                reconstruct("4\n1\n0\n0\nmove 2,0,1\n",io.BytesIO(b""),Path(tmp)/"system.img",0)
