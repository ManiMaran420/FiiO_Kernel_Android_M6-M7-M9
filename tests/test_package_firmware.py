import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from package_firmware import transfer,SYSTEM_BYTES,SCRIPT,package
from reconstruct_stock import ranges
class FirmwareTests(unittest.TestCase):
    def test_testkey_requires_opt_in(self):
        with self.assertRaises(PermissionError):
            package(Path("missing.zip"),Path("missing-build"),Path("missing-out"))
    def test_exact_coverage(self):
        lines=transfer(SYSTEM_BYTES).splitlines()
        self.assertEqual(lines[:4],["4","256000","0","0"])
        blocks=[pair for line in lines[4:] for pair in ranges(line.split()[1])]
        self.assertEqual(blocks[0][0],0)
        self.assertEqual(blocks[-1][1],256000)
        self.assertTrue(all(b==c for (_,b),(c,_) in zip(blocks,blocks[1:])))
    def test_system_only(self):
        self.assertIn('getprop("ro.product.name") == "m6"',SCRIPT)
        self.assertEqual(SCRIPT.count("block_image_update"),1)
        self.assertNotIn("mmcblk0boot0",SCRIPT)
