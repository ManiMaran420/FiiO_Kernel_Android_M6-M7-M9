import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
class BootstrapTests(unittest.TestCase):
    def test_pins(self):
        self.assertEqual(len(module("sync_sources").read_lock()), 4)
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "ota.zip"
            with zipfile.ZipFile(archive, "w") as f:
                f.writestr("boot.img", b"test")
            report = module("inspect_ota").inspect(archive)
            self.assertEqual(len(report["sha256"]), 64)
            self.assertEqual(report["files"][0]["bytes"], 4)
            self.assertIn("boot.img", report["candidates"])
