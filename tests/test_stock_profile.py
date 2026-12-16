import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from stock_profile import boot_header, profile

class StockProfileTests(unittest.TestCase):
    def test_boot_header(self):
        data = bytearray(1632)
        data[:8] = b"ANDROID!"
        struct.pack_into("<10I", data, 8, 4097, 0, 100, 0, 0, 0, 0, 2048, 0, 0)
        self.assertEqual(boot_header(data)["ramdisk_offset"], 8192)
        self.assertFalse(boot_header(b"invalid")["recognized"])
        struct.pack_into("<I", data, 36, 100)
        self.assertFalse(boot_header(data)["recognized"])

    def test_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ota.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("system.transfer.list", "4\n")
                z.writestr("META-INF/com/android/metadata", "post-build=test")
                z.writestr("boot.img", b"bad")
            r = profile(p)
            self.assertEqual(r["system_format"], "block OTA")
            self.assertFalse(r["boot_headers"]["boot.img"]["recognized"])
            self.assertEqual(r["metadata"]["META-INF/com/android/metadata"], "post-build=test")
