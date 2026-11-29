"""fetch.py against a local fake release (fakerelease.py), and tools/package_packs.py that builds it."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fakerelease  # noqa: E402
from modder_tool import fetch  # noqa: E402

PACKAGE = HERE.parents[1] / "package_packs.py"
PACK_JSON = {"contract": 1, "name": "demo", "title": "Demo", "description": "d", "version": "0",
             "files": ["apply_fix.py", "pack.json", "files/"], "backup": "demo-backup", "no_cfg_flag": False,
             "options": [], "keys": []}


class FetchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(cls.tmp.name)
        packs = base / "packs"
        for name, deps in (("demo", []), ("needs-demo", ["demo"])):
            d = packs / name
            (d / "files" / "__pycache__").mkdir(parents=True)
            (d / "apply_fix.py").write_text("print('hi')\n")
            (d / "files" / "a.txt").write_text(name)
            (d / "files" / "__pycache__" / "x.pyc").write_bytes(b"x")
            (d / "notes.png").write_bytes(b"not shipped")
            (d / "pack.json").write_text(json.dumps(dict(PACK_JSON, name=name, depends=deps)))
        dllzip = base / "UHC-9.9.9.zip"
        with zipfile.ZipFile(dllzip, "w") as z:
            z.writestr("UHC-9.9.9/beside-another-dll/dinput8.dll", b"MZ fake")
            z.writestr("UHC-9.9.9/beside-another-dll/engine-ext/engine-ext.cfg", b"#template\r\n")
        exe = base / "EngineExtManager-9.9.9.exe"
        exe.write_bytes(b"MZ exe")
        cls.release = base / "release"
        r = subprocess.run([sys.executable, "-I", str(PACKAGE), "--dll-zip", str(dllzip), "--exe", str(exe),
                            "--version", "9.9.9", "--out", str(cls.release), "--packs", str(packs)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.srv, cls.url = fakerelease.serve(cls.release, tag="v9.9.9")
        cls.bad_srv, cls.bad_url = fakerelease.serve(cls.release, tag="v9.9.9", corrupt=("pack-demo-9.9.9.zip",))

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.bad_srv.shutdown()
        cls.tmp.cleanup()

    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        os.environ["ENGINE_EXT_MANAGER_HOME"] = self.home.name
        os.environ["ENGINE_EXT_MANAGER_API"] = self.url

    def tearDown(self):
        os.environ.pop("ENGINE_EXT_MANAGER_HOME")
        os.environ.pop("ENGINE_EXT_MANAGER_API")
        self.home.cleanup()

    def test_package(self):
        m = json.loads((self.release / "manifest.json").read_text())
        self.assertEqual(m["version"], "9.9.9")
        self.assertEqual(sorted(m["assets"]), ["EngineExtManager-9.9.9.exe", "UHC-9.9.9.zip", "catalog.json",
                                               "pack-demo-9.9.9.zip", "pack-needs-demo-9.9.9.zip"])
        names = zipfile.ZipFile(self.release / "pack-demo-9.9.9.zip").namelist()
        self.assertEqual(sorted(names), ["demo/apply_fix.py", "demo/files/a.txt", "demo/pack.json"])
        offline = zipfile.ZipFile(self.release / "UHC-9.9.9-offline.zip").namelist()
        self.assertEqual(len(offline), 6)

    def test_newer_catalog(self):
        src = fetch.Source.from_github()
        cat = src.newer_catalog("0.0.1")  # this release (9.9.9) is newer: its catalog, checked
        self.assertIsNotNone(cat)
        self.assertGreater(len(cat.keys), 100)
        self.assertIsNone(src.newer_catalog("99.0.0"))  # an older release: the bundled catalog stays

    def test_latest_download_and_packs(self):
        src = fetch.Source.from_github()
        self.assertEqual(src.version, "9.9.9")
        self.assertFalse(src.pack_downloaded("demo"))
        self.assertTrue((src.packs_root / "demo" / "pack.json").exists())  # listed before the download
        z = src.dll_zip()
        self.assertEqual(z.name, "UHC-9.9.9.zip")
        self.assertEqual(src.ensure_pack("needs-demo"), ["demo", "needs-demo"])  # its dependency first
        self.assertEqual((src.packs_root / "demo" / "files" / "a.txt").read_text(), "demo")
        self.assertEqual(src.ensure_pack("demo"), [])

    def test_bad_sha_refused(self):
        os.environ["ENGINE_EXT_MANAGER_API"] = self.bad_url
        src = fetch.Source.from_github()
        with self.assertRaises(fetch.BadAsset) as cm:
            src.ensure_pack("demo")
        self.assertIn("refused", str(cm.exception))
        self.assertFalse(src.pack_downloaded("demo"))
        self.assertFalse(any(src.dir.glob("*.part")))
        self.assertFalse((src.dir / "pack-demo-9.9.9.zip").exists())
        src.dll_zip()  # the other assets still come through

    def test_no_internet(self):
        os.environ["ENGINE_EXT_MANAGER_API"] = "http://127.0.0.1:1"
        with self.assertRaises(fetch.OfflineError):
            fetch.Source.from_github(timeout=3)
        self.assertIsNone(fetch.Source.cached())

    def test_offline_zip_and_cache(self):
        os.environ["ENGINE_EXT_MANAGER_API"] = "http://127.0.0.1:1"
        src = fetch.Source.from_offline_zip(self.release / "UHC-9.9.9-offline.zip")
        self.assertEqual(src.version, "9.9.9")
        self.assertTrue(src.dll_zip().exists())
        self.assertEqual(src.ensure_pack("needs-demo"), ["demo", "needs-demo"])
        again = fetch.Source.cached()
        self.assertEqual(again.version, "9.9.9")
        self.assertTrue(again.dll_zip().exists())

    def test_offline_zip_with_a_changed_file(self):
        bad = pathlib.Path(self.home.name) / "bad-offline.zip"
        with zipfile.ZipFile(self.release / "UHC-9.9.9-offline.zip") as src, zipfile.ZipFile(bad, "w") as out:
            for n in src.namelist():
                data = src.read(n)
                out.writestr(n, data + b"x" if n == "pack-demo-9.9.9.zip" else data)
        with self.assertRaises(fetch.BadAsset) as cm:
            fetch.Source.from_offline_zip(bad)
        self.assertIn("pack-demo-9.9.9.zip", str(cm.exception))

    def test_versions(self):
        self.assertGreater(fetch.version_tuple("v0.11.0"), fetch.version_tuple("0.10.0"))
        self.assertEqual(fetch.version_tuple("v1.2.3"), (1, 2, 3))


if __name__ == "__main__":
    unittest.main()
