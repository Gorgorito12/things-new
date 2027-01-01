"""fetch.py against a local stand-in for GitHub (fakerelease.py: the latest-release API and raw files at a tag), and
tools/package_offline.py, which builds the offline zip from a git commit."""
import hashlib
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

PACKAGE = HERE.parents[1] / "package_offline.py"
CATALOG = HERE.parent / "modder_tool" / "catalog.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false"]
                   + list(args), check=True, capture_output=True)


class FetchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(cls.tmp.name)
        repo = cls.repo = base / "repo"
        packs = {}
        for name, deps in (("demo", []), ("needs-demo", ["demo"])):
            d = repo / "wol-fixes" / name
            (d / "files").mkdir(parents=True)
            files = {"apply_fix.py": b"print('hi')\r\n", "files/a b.txt": name.encode() + b"\r\n"}
            for rel, data in files.items():
                (d / rel).write_bytes(data)
            meta = {"contract": 1, "name": name, "title": name, "description": "d", "version": "9.9.9",
                    "files": ["apply_fix.py", "pack.json", "files/"], "backup": f"{name}-backup", "depends": deps,
                    "options": [], "keys": [], "hashes": {rel: sha(d_) for rel, d_ in files.items()}, "size": 20}
            pj = (json.dumps(meta, indent=1) + "\n").encode()
            (d / "pack.json").write_bytes(pj)
            packs[name] = {"path": f"wol-fixes/{name}/pack.json", "sha256": sha(pj)}
        cat = CATALOG.read_bytes()
        (repo / "tools" / "modder-tool" / "modder_tool").mkdir(parents=True)
        (repo / "tools" / "modder-tool" / "modder_tool" / "catalog.json").write_bytes(cat)
        index = {"contract": 1, "catalog": {"path": "tools/modder-tool/modder_tool/catalog.json", "sha256": sha(cat)},
                 "packs": packs}
        (repo / "tools" / "modder-tool" / "packs-index.json").write_text(json.dumps(index, indent=1) + "\n")
        (repo / "CMakeLists.txt").write_text("project(UHC VERSION 9.9.9 LANGUAGES CXX)\n")
        (repo / ".gitattributes").write_text("* -text\n")
        git(repo, "init", "-q")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "x")
        cls.assets = base / "assets"
        cls.assets.mkdir()
        cls.dll = base / "UHC-9.9.9.zip"
        with zipfile.ZipFile(cls.dll, "w") as z:
            z.writestr("UHC-9.9.9/beside-another-dll/dinput8.dll", b"MZ fake")
            z.writestr("UHC-9.9.9/beside-another-dll/engine-ext/engine-ext.cfg", b"#template\r\n")
        cls.exe = base / "EngineExtManager-9.9.9.exe"
        cls.exe.write_bytes(b"MZ exe")
        r = subprocess.run([sys.executable, "-I", str(PACKAGE), "--dll-zip", str(cls.dll), "--exe", str(cls.exe),
                            "--repo", str(repo), "--out", str(cls.assets)], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.package_output = r.stdout
        cls.servers = []
        for name, extra in (("ok", {}), ("bad_file", {"corrupt": ("wol-fixes/demo/files/a b.txt",)}),
                            ("no_digest", {"no_digest": ("UHC-9.9.9.zip",)}),
                            ("bad_index_entry", {"corrupt": ("wol-fixes/needs-demo/pack.json",)}),
                            ("flaky", {"drop_first": 2}), ("dead_raw", {"drop_first": 50, "drop_kinds": ("raw",)}),
                            ("dead", {"drop_first": 50}),
                            ("limited", {"api_status": 403}), ("random", {"drop_rate": 0.3, "seed": 7})):
            counts = {}
            srv, url = fakerelease.serve(cls.assets, "9.9.9", counts=counts, tree=str(repo), **extra)
            cls.servers.append(srv)
            setattr(cls, name, (url, counts))

    @classmethod
    def tearDownClass(cls):
        for s in cls.servers:
            s.shutdown()
        cls.tmp.cleanup()

    def use(self, server):
        url, counts = server
        os.environ["ENGINE_EXT_MANAGER_API"] = url
        os.environ["ENGINE_EXT_MANAGER_RAW"] = url + "/raw"
        counts.clear()
        return counts

    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        os.environ["ENGINE_EXT_MANAGER_HOME"] = self.home.name
        self.saved_backoff, fetch.BACKOFF = fetch.BACKOFF, [0, 0, 0, 0]
        self.lines = []
        fetch.LOG = self.lines.append
        fetch.STATS["retries"] = 0

    def tearDown(self):
        fetch.BACKOFF, fetch.LOG = self.saved_backoff, None
        for k in ("ENGINE_EXT_MANAGER_HOME", "ENGINE_EXT_MANAGER_API", "ENGINE_EXT_MANAGER_RAW"):
            os.environ.pop(k, None)
        self.home.cleanup()

    def test_three_assets_and_the_offline_zip(self):
        self.assertEqual(sorted(p.name for p in self.assets.iterdir()),
                         ["EngineExtManager.exe", "UHC-9.9.9-offline.zip", "UHC-9.9.9.zip"])  # the exe: no version
        names = sorted(zipfile.ZipFile(self.assets / "UHC-9.9.9-offline.zip").namelist())
        self.assertEqual(names, ["EngineExtManager.exe", "UHC-9.9.9.zip", "release.json",
                                 "tools/modder-tool/modder_tool/catalog.json", "tools/modder-tool/packs-index.json",
                                 "wol-fixes/demo/apply_fix.py", "wol-fixes/demo/files/a b.txt", "wol-fixes/demo/pack.json",
                                 "wol-fixes/needs-demo/apply_fix.py", "wol-fixes/needs-demo/files/a b.txt",
                                 "wol-fixes/needs-demo/pack.json"])
        self.assertIn("SHA-256", self.package_output)
        release = json.loads(zipfile.ZipFile(self.assets / "UHC-9.9.9-offline.zip").read("release.json"))
        self.assertEqual(release["version"], "9.9.9")  # the exe's name has no version: release.json gives it
        self.assertEqual(release["assets"]["EngineExtManager.exe"], sha(b"MZ exe"))

    def test_online(self):
        counts = self.use(self.ok)
        src = fetch.Source.from_github()
        self.assertEqual((src.tag, src.version), ("9.9.9", "9.9.9"))
        self.assertEqual(counts, {"api": 1, "raw": 3})  # the index and the two pack.json
        self.assertFalse(src.pack_downloaded("demo"))
        self.assertEqual(src.dll_zip().name, "UHC-9.9.9.zip")
        self.assertEqual(src.ensure_pack("needs-demo"), ["demo", "needs-demo"])  # its dependency first
        self.assertEqual((src.packs_root / "demo" / "files" / "a b.txt").read_bytes(), b"demo\r\n")
        self.assertEqual(counts, {"api": 1, "raw": 7, "asset": 1})
        self.assertEqual(src.ensure_pack("demo"), [])
        again = fetch.Source.from_github()  # a second start: everything from the cache but the one API call
        self.assertTrue(again.pack_downloaded("demo"))
        self.assertEqual(counts, {"api": 2, "raw": 7, "asset": 1})

    def test_several_packs_in_one_go(self):
        counts = self.use(self.ok)
        src = fetch.Source.from_github()
        seen = []
        complete, failed = src.ensure_packs(["needs-demo", "demo"], lambda i, n, path: seen.append((i, n, path)))
        self.assertEqual((complete, failed), (["demo", "needs-demo"], {}))
        self.assertEqual(counts["raw"], 3 + 4)  # demo's two files once, though both packs need demo
        self.assertEqual([i for i, _, _ in seen], [1, 2, 3, 4])
        self.assertEqual(src.ensure_packs(["needs-demo"]), (["demo", "needs-demo"], {}))  # cached: no request
        self.assertEqual(counts["raw"], 7)

    def test_several_packs_one_corrupted(self):
        self.use(self.bad_file)  # a file of demo is corrupted: demo fails, needs-demo cannot go on
        src = fetch.Source.from_github()
        complete, failed = src.ensure_packs(["needs-demo"])
        self.assertEqual(complete, [])
        self.assertIn("refused", failed["demo"])
        self.assertIn("needs demo", failed["needs-demo"])

    def test_several_packs_cancelled(self):
        import threading
        self.use(self.ok)
        src = fetch.Source.from_github()
        stop = threading.Event()
        stop.set()
        complete, failed = src.ensure_packs(["demo"], cancel=stop)
        self.assertEqual((complete, failed), ([], {"demo": "cancelled"}))

    def test_several_packs_with_retries(self):
        counts = self.use(self.random)  # 30 % of the requests dropped
        src = fetch.Source.from_github()
        self.assertEqual(src.ensure_packs(["needs-demo"]), (["demo", "needs-demo"], {}))  # each drop tried again
        self.assertGreater(counts.get("dropped", 0), 0)

    def test_corrupted_pack_file_refused(self):
        self.use(self.bad_file)
        src = fetch.Source.from_github()
        with self.assertRaises(fetch.BadAsset) as cm:
            src.ensure_pack("demo")
        self.assertIn("wol-fixes/demo/files/a b.txt", str(cm.exception))
        self.assertIn("refused", str(cm.exception))
        self.assertFalse((src.packs_root / "demo" / "files" / "a b.txt").exists())
        self.assertFalse(any(src.dir.rglob("*.part")))

    def test_pack_json_against_the_index(self):
        self.use(self.bad_index_entry)
        with self.assertRaises(fetch.BadAsset) as cm:
            fetch.Source.from_github()
        self.assertIn("wol-fixes/needs-demo/pack.json", str(cm.exception))

    def test_asset_without_digest_refused(self):
        self.use(self.no_digest)
        src = fetch.Source.from_github()
        with self.assertRaises(fetch.BadAsset) as cm:
            src.dll_zip()
        self.assertIn("no SHA-256 digest", str(cm.exception))
        self.assertFalse((src.dir / "assets" / "UHC-9.9.9.zip").exists())

    def test_no_internet_then_offline_zip_then_cache(self):
        os.environ["ENGINE_EXT_MANAGER_API"] = "http://127.0.0.1:1"
        os.environ["ENGINE_EXT_MANAGER_RAW"] = "http://127.0.0.1:1/raw"
        with self.assertRaises(fetch.OfflineError):
            fetch.Source.from_github(timeout=3)
        self.assertIsNone(fetch.Source.cached())
        src = fetch.Source.from_offline_zip(self.assets / "UHC-9.9.9-offline.zip")
        self.assertEqual(src.version, "9.9.9")
        self.assertTrue(src.dll_zip().exists())
        self.assertEqual(src.ensure_pack("needs-demo"), ["demo", "needs-demo"])
        again = fetch.Source.cached()
        self.assertEqual(again.version, "9.9.9")
        self.assertTrue(again.dll_zip().exists())
        self.assertTrue(again.pack_downloaded("needs-demo"))

    def test_offline_zip_with_a_changed_file(self):
        bad = pathlib.Path(self.home.name) / "bad-offline.zip"
        with zipfile.ZipFile(self.assets / "UHC-9.9.9-offline.zip") as src, zipfile.ZipFile(bad, "w") as out:
            for n in src.namelist():
                data = src.read(n)
                out.writestr(n, data + b"x" if n == "wol-fixes/demo/files/a b.txt" else data)
        s = fetch.Source.from_offline_zip(bad)
        with self.assertRaises(fetch.BadAsset) as cm:
            s.ensure_pack("demo")
        self.assertIn("wol-fixes/demo/files/a b.txt", str(cm.exception))

    def test_newer_catalog(self):
        self.use(self.ok)
        src = fetch.Source.from_github()
        cat = src.newer_catalog("0.0.1")  # this release (9.9.9) is newer: the tag's catalog, checked
        self.assertIsNotNone(cat)
        self.assertGreater(len(cat.keys), 100)
        self.assertIsNone(src.newer_catalog("99.0.0"))

    def test_a_retry_that_succeeds(self):
        self.use(self.flaky)  # every path drops its first two tries
        src = fetch.Source.from_github()
        self.assertTrue((src.dir / "release.json").exists())
        self.assertTrue(src.dll_zip().exists())
        self.assertEqual(src.ensure_pack("needs-demo"), ["demo", "needs-demo"])
        self.assertGreater(fetch.STATS["retries"], 10)
        self.assertTrue(any(l.startswith("retry 1 of ") for l in self.lines))

    def test_retries_that_run_out(self):
        self.use(self.dead_raw)  # the API answers, every raw file is dropped
        with self.assertRaises(fetch.OfflineError) as cm:
            fetch.Source.from_github()
        self.assertIn("after 5 tries", str(cm.exception))
        self.assertIn("packs-index.json", str(cm.exception))
        self.assertEqual(len(self.lines), 4)  # four retries, then the error
        self.assertFalse(any(pathlib.Path(self.home.name).rglob("release.json")))  # nothing marked complete
        self.assertIsNone(fetch.Source.cached())

    def test_a_failed_start_unmarks_the_cache_it_refreshes(self):
        self.use(self.ok)
        src = fetch.Source.from_github()
        (src.dir / "wol-fixes" / "demo" / "pack.json").unlink()
        self.use(self.dead_raw)  # the index is cached; the missing pack.json cannot come
        with self.assertRaises(fetch.OfflineError):
            fetch.Source.from_github()
        self.assertFalse((src.dir / "release.json").exists())
        self.assertIsNone(fetch.Source.cached())

    def test_api_retries_run_out(self):
        self.use(self.dead)
        with self.assertRaises(fetch.OfflineError) as cm:
            fetch.Source.from_github()
        self.assertIn("releases/latest", str(cm.exception))

    def test_cache_fallback_after_a_failed_start(self):
        self.use(self.ok)
        src = fetch.Source.from_github()
        src.ensure_pack("demo")
        os.environ["ENGINE_EXT_MANAGER_API"] = "http://127.0.0.1:1"
        with self.assertRaises(fetch.OfflineError):
            fetch.Source.from_github(timeout=3)
        cached = fetch.Source.cached()  # the API never answered: the complete cache is used
        self.assertIsNotNone(cached)
        self.assertTrue(cached.pack_downloaded("demo"))
        self.assertEqual(cached.origin, "the cache")

    def test_partial_cache_is_not_used(self):
        self.use(self.ok)
        src = fetch.Source.from_github()
        (src.dir / "wol-fixes" / "needs-demo" / "pack.json").unlink()  # as an interrupted start leaves it
        os.environ["ENGINE_EXT_MANAGER_API"] = "http://127.0.0.1:1"
        os.environ["ENGINE_EXT_MANAGER_RAW"] = "http://127.0.0.1:1/raw"
        self.assertIsNone(fetch.Source.cached())  # no crash: no cache
        self.assertTrue(any("incomplete" in l for l in self.lines))

    def test_api_limit(self):
        self.use(self.limited)
        with self.assertRaises(fetch.RateLimited) as cm:
            fetch.Source.from_github()
        self.assertIn("60 requests an hour", str(cm.exception))

    def test_random_drops(self):
        counts = self.use(self.random)
        src = fetch.Source.from_github()
        src.ensure_pack("needs-demo")
        self.assertTrue(src.dll_zip().exists())
        self.assertGreater(counts.get("dropped", 0), 0)

    def test_versions(self):
        self.assertGreater(fetch.version_tuple("v0.11.1"), fetch.version_tuple("0.11.0"))
        self.assertEqual(fetch.version_tuple("0.11.1"), (0, 11, 1))


if __name__ == "__main__":
    unittest.main()
