"""selfupdate.py: the version compare, the download refused without a digest or with a wrong one, the replacement and
its rollback (a folder that cannot be written, a locked file), the cleanup of <exe>.old, Skip this version and Later,
the wait for a running task, the DLL line, and the console's status lines."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fakerelease  # noqa: E402
from modder_tool import fetch, selfupdate  # noqa: E402
from modder_tool import __main__ as cli  # noqa: E402

OLD, NEW = b"MZ the old exe " * 100, b"MZ the new exe " * 300


def sha(data):
    return hashlib.sha256(data).hexdigest()


class VersionTest(unittest.TestCase):
    def test_compare(self):
        self.assertTrue(selfupdate.newer("0.11.10", "0.11.9"))
        self.assertTrue(selfupdate.newer("0.12.0", "0.11.10"))
        self.assertFalse(selfupdate.newer("0.11.9", "0.11.9"))
        self.assertFalse(selfupdate.newer("0.11.9", "0.11.10"))
        self.assertTrue(selfupdate.newer("v1.0.0", "0.99.99"))

    def test_notice_skip_and_later(self):
        self.assertTrue(selfupdate.notice("0.11.10", "0.11.9"))
        self.assertFalse(selfupdate.notice("0.11.9", "0.11.9"))
        self.assertFalse(selfupdate.notice(None, "0.11.9"))
        self.assertFalse(selfupdate.notice("0.11.10", "0.11.9", skip="0.11.10"))  # skipped
        self.assertTrue(selfupdate.notice("0.11.11", "0.11.9", skip="0.11.10"))  # a newer one shows again
        self.assertFalse(selfupdate.notice("0.11.10", "0.11.9", later="0.11.10"))  # Later, this session
        self.assertTrue(selfupdate.notice("0.12.0", "0.11.9", later="0.11.10"))

    def test_child_env(self):
        with mock.patch.dict(os.environ, {"_MEIPASS2": "x", "_PYI_ARCHIVE_FILE": "y", "TCL_LIBRARY": "z",
                                          "KEEP_ME": "1"}):
            env = selfupdate.child_env()
        self.assertEqual(env["PYINSTALLER_RESET_ENVIRONMENT"], "1")
        self.assertEqual(env["KEEP_ME"], "1")
        for k in ("_MEIPASS2", "_PYI_ARCHIVE_FILE", "TCL_LIBRARY"):
            self.assertNotIn(k, env)


class DownloadTest(unittest.TestCase):
    """The exe from a local stand-in for GitHub."""

    def setUp(self):
        fetch.BACKOFF[:] = [0, 0, 0, 0]
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.assets = base / "assets"
        self.assets.mkdir()
        (self.assets / "EngineExtManager.exe").write_bytes(NEW)
        self.out = base / "out"
        self.out.mkdir()
        self.servers = []

    def tearDown(self):
        for s in self.servers:
            s.shutdown()
            s.server_close()
        self.tmp.cleanup()

    def release(self, **kw):
        srv, url = fakerelease.serve(self.assets, "0.11.10", tree=self.tmp.name, **kw)
        self.servers.append(srv)
        with mock.patch.dict(os.environ, {"ENGINE_EXT_MANAGER_API": url, "ENGINE_EXT_MANAGER_RAW": url + "/raw"}):
            return fetch.latest_release(5)

    def test_checked_download(self):
        rel = self.release()
        seen = []
        path = selfupdate.download(rel["assets"], rel["version"], self.out, seen.append)
        self.assertEqual(path.read_bytes(), NEW)
        self.assertEqual(seen[-1], len(NEW))
        self.assertEqual([p.name for p in self.out.iterdir()], ["EngineExtManager.exe"])

    def test_no_digest_refused(self):
        rel = self.release(no_digest=["EngineExtManager.exe"])
        with self.assertRaisesRegex(selfupdate.UpdateError, "no SHA-256 digest"):
            selfupdate.download(rel["assets"], rel["version"], self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_wrong_digest_refused(self):
        rel = self.release(corrupt=["EngineExtManager.exe"])
        with self.assertRaisesRegex(selfupdate.UpdateError, "does not match"):
            selfupdate.download(rel["assets"], rel["version"], self.out)
        self.assertEqual(list(self.out.iterdir()), [])  # neither the exe nor its .part

    def test_no_exe_in_the_release(self):
        with self.assertRaisesRegex(selfupdate.UpdateError, "has no EngineExtManager.exe"):
            selfupdate.download({}, "0.11.10", self.out)

    def test_asset_choice(self):
        new, old = "EngineExtManager.exe", "EngineExtManager-0.11.10.exe"
        a = {"url": "x", "size": 1, "sha256": "0" * 64}
        self.assertEqual(selfupdate.exe_asset({new: a, "UHC-0.11.10.zip": a}, "0.11.10"), new)  # the new name
        self.assertEqual(selfupdate.exe_asset({old: a, "UHC-0.11.10.zip": a}, "0.11.10"), old)  # an older release
        self.assertEqual(selfupdate.exe_asset({old: a, new: a}, "0.11.10"), new)  # both: the name with no version
        self.assertIsNone(selfupdate.exe_asset({"EngineExtManager-0.11.8.exe": a}, "0.11.10"))  # another version's
        self.assertIsNone(selfupdate.exe_asset({}, "0.11.10"))

    def test_download_by_the_old_name(self):
        (self.assets / "EngineExtManager.exe").rename(self.assets / "EngineExtManager-0.11.10.exe")
        rel = self.release()
        path = selfupdate.download(rel["assets"], rel["version"], self.out)
        self.assertEqual((path.name, path.read_bytes()), ("EngineExtManager-0.11.10.exe", NEW))

    def test_both_names_take_the_new_one(self):
        (self.assets / "EngineExtManager-0.11.10.exe").write_bytes(OLD)
        rel = self.release()
        path = selfupdate.download(rel["assets"], rel["version"], self.out)
        self.assertEqual((path.name, path.read_bytes()), ("EngineExtManager.exe", NEW))


class ReplaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.app = base / "app"
        self.app.mkdir()
        self.exe = self.app / "EngineExtManager.exe"
        self.exe.write_bytes(OLD)
        self.new = base / "EngineExtManager.exe"
        self.new.write_bytes(NEW)

    def tearDown(self):
        self.tmp.cleanup()

    def names(self):
        return sorted(p.name for p in self.app.iterdir())

    def test_replace(self):
        old = selfupdate.replace(self.exe, self.new, sha(NEW))
        self.assertEqual(self.exe.read_bytes(), NEW)
        self.assertEqual(old.read_bytes(), OLD)
        self.assertEqual(self.names(), ["EngineExtManager.exe", "EngineExtManager.exe.old"])
        self.assertTrue(selfupdate.put_back(self.exe))  # a new exe that does not start: the old one is back
        self.assertEqual(self.exe.read_bytes(), OLD)
        self.assertEqual(self.names(), ["EngineExtManager.exe"])

    def test_wrong_copy_refused(self):
        with self.assertRaisesRegex(selfupdate.UpdateError, "does not match"):
            selfupdate.replace(self.exe, self.new, sha(b"something else"))
        self.assertEqual(self.exe.read_bytes(), OLD)
        self.assertEqual(self.names(), ["EngineExtManager.exe"])

    @unittest.skipUnless(sys.platform == "win32", "Windows ACLs")
    def test_read_only_folder(self):
        """A folder the program cannot write in (a deny ACE for this user): nothing changes."""
        user = subprocess.run(["whoami"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["icacls", str(self.app), "/deny", f"{user}:(WD,AD)"], check=True, capture_output=True)
        try:
            with self.assertRaisesRegex(selfupdate.UpdateError, "cannot be written"):
                selfupdate.replace(self.exe, self.new, sha(NEW))
        finally:
            subprocess.run(["icacls", str(self.app), "/remove:d", user], check=True, capture_output=True)
        self.assertEqual(self.exe.read_bytes(), OLD)
        self.assertEqual(self.names(), ["EngineExtManager.exe"])

    def test_locked_new_exe_rolls_back(self):
        """The new file is held open (as an antivirus scanning it does) when it should take the exe's name: the old
        exe is put back at its path."""
        held = []
        real = shutil.copyfile

        def copy_and_hold(src, dst):
            real(src, dst)
            held.append(open(dst, "rb"))  # no FILE_SHARE_DELETE: it cannot be renamed while open
            return dst

        try:
            with mock.patch.object(selfupdate.shutil, "copyfile", copy_and_hold):
                with self.assertRaisesRegex(selfupdate.UpdateError, "could not take the name"):
                    selfupdate.replace(self.exe, self.new, sha(NEW))
            self.assertEqual(self.exe.read_bytes(), OLD)
            self.assertFalse((self.app / "EngineExtManager.exe.old").exists())
        finally:
            for f in held:
                f.close()

    def test_locked_running_exe(self):
        """The exe itself cannot be renamed (held open without sharing the delete): nothing changes."""
        with open(self.exe, "rb"):
            with self.assertRaisesRegex(selfupdate.UpdateError, "could not be renamed"):
                selfupdate.replace(self.exe, self.new, sha(NEW))
        self.assertEqual(self.exe.read_bytes(), OLD)
        self.assertEqual(self.names(), ["EngineExtManager.exe"])

    def test_cleanup_old(self):
        old = selfupdate.side(self.exe, ".old")
        old.write_bytes(OLD)
        stale = selfupdate.side(self.exe, ".new")
        stale.write_bytes(NEW)
        os.utime(stale, (time.time() - 3600, time.time() - 3600))
        f = open(old, "rb")  # the old process is still closing
        threading.Timer(0.6, f.close).start()
        removed = selfupdate.cleanup(self.exe, wait=10, step=0.1)
        self.assertEqual(sorted(p.name for p in removed), ["EngineExtManager.exe.new",
                                                           "EngineExtManager.exe.old"])
        self.assertEqual(self.names(), ["EngineExtManager.exe"])

    def test_cleanup_gives_up_and_keeps_a_young_new(self):
        old = selfupdate.side(self.exe, ".old")
        old.write_bytes(OLD)
        young = selfupdate.side(self.exe, ".new")
        young.write_bytes(NEW)  # another copy of the program may be copying it
        with open(old, "rb"):
            self.assertEqual(selfupdate.cleanup(self.exe, wait=0.3, step=0.1), [])
        self.assertTrue(old.exists() and young.exists())

    def test_started_marker(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"ENGINE_EXT_MANAGER_HOME": home}):
            t = time.time()
            self.assertFalse(selfupdate.has_started("0.11.10", t))
            selfupdate.write_started("0.11.10")
            self.assertTrue(selfupdate.has_started("0.11.10", t))
            self.assertFalse(selfupdate.has_started("0.11.11", t))
            self.assertFalse(selfupdate.has_started("0.11.10", t + 60))  # an older answer


class ConsoleTest(unittest.TestCase):
    def test_status_lines(self):
        rel = {"version": "0.11.10", "html_url": "https://example.invalid/r"}
        lines = cli.release_line(rel, "0.11.9", "0.11.8")
        self.assertIn("a newer release is out: 0.11.10", lines[0])
        self.assertIn("dinput8.dll 0.11.8; 0.11.10 is out", lines[1])
        self.assertEqual(cli.release_line(rel, "0.11.10", "0.11.10"),
                         ["program: 0.11.10; the latest release is 0.11.10: up to date"])

    def test_update_from_source(self):
        self.assertEqual(cli.update("0.11.9"), 1)  # not frozen: no self-replace


class WindowBarTest(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
            self.root = tk.Tk()
        except Exception as e:  # noqa: BLE001 - no display
            self.skipTest(f"no Tk: {e}")
        self.root.withdraw()
        self.home = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"ENGINE_EXT_MANAGER_HOME": self.home.name})
        self.env.start()
        from modder_tool import app as appmod
        self.appmod = appmod
        dirs = mock.patch.object(appmod, "DEFAULT_ZIP_DIRS", [])  # a zip built in dist/ must not count here
        dirs.start()
        self.addCleanup(dirs.stop)

    def tearDown(self):
        self.root.destroy()
        self.env.stop()
        self.home.cleanup()

    def make(self, frozen=True):
        a = self.appmod.App(self.root, None, packs_root=HERE.parents[2] / "wol-fixes", online=False)
        a.can_self_update = frozen
        mine = a.program_version
        major, minor, patch = fetch.version_tuple(mine)
        self.v = f"{major}.{minor}.{patch + 1}"
        a.latest = {"version": self.v, "tag": self.v, "html_url": f"https://example.invalid/{self.v}",
                    "assets": {selfupdate.EXE_NAME: {"url": "x", "size": 1, "sha256": "0" * 64}}}
        a.refresh_update_bar()
        self.root.update()
        return a

    def shown(self, w):
        return bool(w.winfo_manager())

    def test_bar_later_and_skip(self):
        a = self.make()
        self.assertTrue(self.shown(a.update_bar))
        self.assertEqual(a.update_text.get(), f"Engine Ext Manager {self.v} is out (you have {a.program_version}).")
        for w in (a.update_page, a.b_update_now, a.b_update_later, a.b_update_skip):
            self.assertTrue(self.shown(w))
        self.assertEqual(a.update_page.url, f"https://example.invalid/{self.v}")
        self.assertIn(self.v, a.update_link.cget("text"))  # the Game tab's line says the same
        a.on_update_later()
        self.assertFalse(self.shown(a.update_bar))
        self.assertIn(self.v, a.update_link.cget("text"))  # still there after Later
        a.later_version = None
        a.on_update_skip()
        self.assertFalse(self.shown(a.update_bar))
        settings = json.loads((pathlib.Path(self.home.name) / "settings.json").read_text())
        self.assertEqual(settings["skip_version"], self.v)
        b = self.make()  # the next start: skipped still
        self.assertEqual(b.skip_version, self.v)
        self.assertFalse(self.shown(b.update_bar))
        major, minor, patch = fetch.version_tuple(self.v)
        b.latest = dict(b.latest, version=f"{major}.{minor}.{patch + 1}")  # a newer one shows again
        b.refresh_update_bar()
        self.assertTrue(self.shown(b.update_bar))

    def test_from_source_no_update_now(self):
        a = self.make(frozen=False)
        self.assertTrue(self.shown(a.update_bar))
        self.assertFalse(self.shown(a.b_update_now))
        self.assertIn("source code", a.update_text.get())

    def test_waits_for_a_task(self):
        a = self.make()
        started = []
        a.start_update = lambda: started.append(1)
        a.busy = True
        a.on_update_now()
        self.assertEqual(a.update_state, "waiting")
        self.assertFalse(self.shown(a.b_update_now))
        self.assertEqual(started, [])
        a._finish(None, None)  # the task ends
        self.assertEqual(a.update_state, "ready")
        self.assertTrue(self.shown(a.b_update_now))
        a.on_update_now()
        self.assertEqual(started, [1])

    def test_failure_message(self):
        a = self.make()
        a.update_failed("the program's folder C:\\x cannot be written (Access is denied)")
        self.assertIn("Nothing was changed", a.update_text.get())
        self.assertEqual(a.update_page.cget("text"), "Release page \u2197")
        self.assertEqual(a.b_update_later.cget("text"), "Dismiss")
        a.on_update_later()
        self.assertFalse(self.shown(a.update_bar))

    def test_dll_line(self):
        a = self.make()
        a.m = types.SimpleNamespace(game=types.SimpleNamespace(is_game=True, dinput8_state="ours",
                                                                dinput8_version="0.11.8"))
        a.source = types.SimpleNamespace(online=True, version=self.v)
        self.assertEqual(a.dll_line(), f"Your game has dinput8.dll 0.11.8; {self.v} is out.")
        a.m.game.dinput8_version = self.v
        self.assertEqual(a.dll_line(), "")
        a.m.game.dinput8_version = "0.11.8"
        a.source.online = False  # from the cache or an offline zip: the Game tab's row says it
        self.assertEqual(a.dll_line(), "")


if __name__ == "__main__":
    unittest.main()
