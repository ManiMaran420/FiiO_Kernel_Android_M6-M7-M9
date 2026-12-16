import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from build_dot_system import entries, check_apk

class IntegrationTests(unittest.TestCase):
    def test_listing(self):
        self.assertEqual(list(entries("/12/040755/0/0/Music//\n/13/100644/0/0/Music.apk/100/\n")), [("Music",0o40755),("Music.apk",0o100644)])
    def test_apk(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"app.apk"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("AndroidManifest.xml","fixture")
                z.writestr("classes.dex","fixture")
            check_apk(p)
            with zipfile.ZipFile(p,"a") as z:
                z.writestr("lib/arm64-v8a/test.so","fixture")
            with self.assertRaises(ValueError):
                check_apk(p)
