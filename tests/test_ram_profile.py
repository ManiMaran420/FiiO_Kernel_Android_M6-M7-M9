import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from ram_profile import EXPECTED, tune, properties, sample
class RamTests(unittest.TestCase):
    def test_exact(self):
        text="\n".join(k+"="+v for k,v in EXPECTED.items())+"\nro.other=keep\n"
        new=tune(text)
        self.assertEqual(properties(new),{**EXPECTED,"dalvik.vm.heapstartsize":"8m"})
        self.assertIn("ro.other=keep\n",new)
        self.assertEqual(new.replace("heapstartsize=8m","heapstartsize=32m"),text)
    def test_fail_closed(self):
        with self.assertRaises(ValueError): tune("ro.config.low_ram=true")
    def test_sample(self):
        self.assertEqual(sample("MemTotal: 600000 kB\nMemAvailable: 344000 kB\n")["used_mib"],250)
        with self.assertRaises(ValueError): sample("MemTotal: 600000 kB")
