"""wol-fixes/_common/zipfix.py, the applier the file packs share: apply, check and restore on a fake game folder."""
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
import zipfile
import zlib
from contextlib import redirect_stdout

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parents[2] / "wol-fixes" / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tree(root):
    out = {}
    for d, dirs, files in os.walk(root):
        for n in files:
            p = pathlib.Path(d) / n
            out[p.relative_to(root).as_posix()] = p.read_bytes()
        for n in dirs:
            out["dir:" + (pathlib.Path(d) / n).relative_to(root).as_posix()] = b""
    return out


class ZipFixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.game = base / "game"
        (self.game / "data").mkdir(parents=True)
        (self.game / "art" / "old").mkdir(parents=True)
        (self.game / "data" / "a.xml").write_bytes(b"A original\r\n")
        (self.game / "art" / "old" / "m.gr2").write_bytes(b"old model")
        self.pack = base / "pack"
        self.pack.mkdir()
        with zipfile.ZipFile(self.pack / "fix.zip", "w") as z:
            z.writestr("data/a.xml", b"A fixed\r\n")
            z.writestr("art/new/deep/m.gr2", b"new model")
            z.writestr("README.txt", b"not a game file")
        with zipfile.ZipFile(self.pack / "fix-big.zip", "w") as z:
            z.writestr("data/a.xml", b"A fixed, big\r\n")
            z.writestr("art/new/deep/m.gr2", b"new model, big")
        (self.pack / "RM4").mkdir()
        (self.pack / "RM4" / "map.xs").write_bytes(b"koth")
        (self.game / "RM4").mkdir()
        (self.game / "RM4" / "map.xs").write_bytes(b"stock map")
        (self.pack / "moved.txt").write_text("art\\old\\m.gr2 -> art\\new\\deep\\m.gr2\n", encoding="utf-8")
        self.spec = {"name": "demo", "backup": "demo-backup", "originals": "originals.json",
                     "sources": [{"zip": "fix.zip", "variant": "small"}, {"zip": "fix-big.zip", "variant": "big"},
                                 {"folder": "RM4", "to": "RM4"}],
                     "default_variant": "small", "skip": ["README.txt"], "remove": "moved.txt"}
        zipfix.make_originals(self.spec, self.pack, self.game, self.pack / "originals.json")
        self.before = tree(self.game)

    def tearDown(self):
        self.tmp.cleanup()

    def run_fix(self, *args):
        out = io.StringIO()
        code = 0
        with redirect_stdout(out):
            try:
                code = zipfix.main(self.spec, "usage", [str(self.game)] + list(args), here=self.pack) or 0
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_originals(self):
        o = json.loads((self.pack / "originals.json").read_text())
        self.assertEqual(o["targets"]["data/a.xml"], sha(b"A original\r\n"))
        self.assertIsNone(o["targets"]["art/new/deep/m.gr2"])  # a file the pack adds
        self.assertEqual(o["removes"], {"art/old/m.gr2": sha(b"old model")})
        self.assertNotIn("README.txt", o["targets"])

    def test_apply_check_restore(self):
        code, out = self.run_fix("--check")
        self.assertEqual(code, 1)
        self.assertIn("fixed: 0 of 3", out)
        code, out = self.run_fix()
        self.assertEqual(code, 0, out)
        self.assertIn("2 files replaced, 1 added, 1 old copies removed", out)
        self.assertEqual((self.game / "data" / "a.xml").read_bytes(), b"A fixed\r\n")
        self.assertFalse((self.game / "art" / "old" / "m.gr2").exists())
        self.assertFalse((self.game / "README.txt").exists())
        code, out = self.run_fix("--check")
        self.assertEqual(code, 0, out)
        self.assertIn("fixed: 3 of 3 (small)", out)
        code, out = self.run_fix()
        self.assertEqual(code, "apply_fix: already applied (%s exists); run --restore first" % (self.game / "demo-backup"))
        code, out = self.run_fix("--restore")
        self.assertEqual(code, 0)
        self.assertEqual(tree(self.game), self.before)  # byte for byte, and the folders it made are gone

    def test_variant(self):
        code, out = self.run_fix("--variant", "big")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.game / "data" / "a.xml").read_bytes(), b"A fixed, big\r\n")
        code, out = self.run_fix("--check")  # the applied variant, from the manifest
        self.assertEqual(code, 0, out)
        self.run_fix("--restore")
        self.assertEqual(tree(self.game), self.before)
        code, _ = self.run_fix("--variant", "huge")
        self.assertIn("--variant takes", code)

    def test_other_file_refused_then_forced(self):
        (self.game / "data" / "a.xml").write_bytes(b"A edited by the modder")
        before = tree(self.game)
        code, _ = self.run_fix()
        self.assertIn("not WoL's originals", code)
        self.assertIn("data/a.xml", code)
        self.assertEqual(tree(self.game), before)  # nothing written
        code, out = self.run_fix("--force")
        self.assertEqual(code, 0, out)
        self.run_fix("--restore")
        self.assertEqual(tree(self.game), before)

    def test_partial_state(self):
        self.run_fix()
        (self.game / "RM4" / "map.xs").write_bytes(b"stock map")  # someone put one file back
        code, out = self.run_fix("--check")
        self.assertEqual(code, 1)
        self.assertIn("fixed: 2 of 3", out)
        self.assertIn("backup: present", out)

    def test_steamapps(self):
        steam = pathlib.Path(self.tmp.name) / "steamapps" / "common" / "g"
        (steam / "data").mkdir(parents=True)
        code = None
        try:
            zipfix.main(self.spec, "usage", [str(steam)], here=self.pack)
        except SystemExit as e:
            code = e.code
        self.assertIn("Steam folder", code)

    def test_no_cfg_is_accepted(self):
        code, out = self.run_fix("--no-cfg")
        self.assertEqual(code, 0, out)

    def test_edit_of_a_cfg(self):
        """A pack that takes its old key lines out of a cfg: --no-cfg leaves the cfg alone, on the way in and back."""
        cfg = self.game / "engine-ext" / "engine-ext.cfg"
        cfg.parent.mkdir()
        cfg.write_bytes(b"old line\r\nkept \xe9\r\n")
        before = tree(self.game)
        self.spec.update(edits={"engine-ext/engine-ext.cfg": lambda text: text.replace("old line\r\n", ""),
                                "Startup/wol.cfg": str.upper}, if_present=("engine-ext/engine-ext.cfg", "Startup/wol.cfg"))
        self.assertEqual(self.run_fix("--no-cfg")[0], 0)
        self.assertEqual(cfg.read_bytes(), b"old line\r\nkept \xe9\r\n")
        self.assertEqual(self.run_fix("--no-cfg", "--check")[0], 0)
        self.assertEqual(self.run_fix("--check")[0], 1)
        self.run_fix("--restore", "--no-cfg")
        self.assertEqual(tree(self.game), before)
        self.assertEqual(self.run_fix()[0], 0)
        self.assertEqual(cfg.read_bytes(), b"kept \xe9\r\n")
        self.assertEqual(self.run_fix("--check")[0], 0)
        self.run_fix("--restore")
        self.assertEqual(tree(self.game), before)
        self.run_fix()
        self.run_fix("--restore", "--no-cfg")  # the program takes out a pack that the console applied: its cfg stays
        self.assertEqual(cfg.read_bytes(), b"kept \xe9\r\n")


class MapSums(ZipFixTest):
    """A pack that installs a random map keeps the sums of data\\resources.xml right (mapsums.py)."""

    def setUp(self):
        super().setUp()
        (self.game / "RM4" / "map.xml").write_bytes(b"<mapinfo/>")
        (self.game / "RM4" / "Other Map.xs").write_bytes(b"other")
        (self.game / "RM4" / "Other Map.xml").write_bytes(b"<mapinfo other/>")
        (self.game / "RM4" / "all.set").write_bytes(b"map")
        self.list = self.game / "data" / "resources.xml"
        self.list.write_bytes(self.right())
        self.before = tree(self.game)

    def right(self):
        def crc(name):
            return zlib.crc32((self.game / "RM4" / name).read_bytes())
        maps = "".join(f'  <map name="{n}">{crc(n + ".xs") ^ crc(n + ".xml")}</map>\r\n' for n in ("map", "Other Map"))
        return (f'\ufeff<rmfilecrc>\r\n  <set name="all">{crc("all.set")}</set>\r\n{maps}'
                f'  <map name="gone">7</map>\r\n</rmfilecrc>').encode()

    def test_apply_writes_them_and_restore_too(self):
        old = self.list.read_bytes()
        code, out = self.run_fix()
        self.assertEqual(code, 0, out)
        self.assertIn("1 map sums written", out)
        self.assertEqual(self.list.read_bytes(), self.right())
        self.assertNotEqual(self.list.read_bytes(), old)
        self.assertFalse((self.game / "demo-backup" / "data" / "resources.xml").exists())  # it follows the maps
        self.assertEqual(self.run_fix("--check")[0], 0)
        self.run_fix("--restore")
        self.assertEqual(tree(self.game), self.before)

    def test_another_pack_changes_the_same_map(self):
        """The other pack edits the map's .xml while this one is on, and this one goes first."""
        self.run_fix()
        (self.game / "RM4" / "map.xml").write_bytes(b"<mapinfo details/>")
        self.list.write_bytes(self.right())
        self.run_fix("--restore")
        self.assertEqual(self.list.read_bytes(), self.right())

    def test_applied_by_an_older_version(self):
        old = self.list.read_bytes()
        self.run_fix()
        self.list.write_bytes(old)  # what a version without the sums left
        code, out = self.run_fix("--check")
        self.assertEqual(code, 1)
        self.assertIn("map sums: not applied for 1 maps", out)
        code, out = self.run_fix()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.list.read_bytes(), self.right())
        self.assertEqual(self.run_fix("--check")[0], 0)
        self.assertIn("already applied", self.run_fix()[0])

    def test_names(self):
        names = zipfix.mapsums().names_of
        self.assertEqual(names(["RM4/NEWLevant.xs", "RM4\\a.xml", "RM4/b.set"]), {"newlevant", "a", "b"})
        self.assertEqual(names(["RM4/triggers/wottatriggers.xs", "RM4/a.xs.obs-orig", "data/a.xml"]), set())


class RealPacks(unittest.TestCase):
    """The eight file packs of the repository: their apply_fix.py load the shared applier, and their originals.json
    list every file they install."""

    def test_all(self):
        fixes = HERE.parents[2] / "wol-fixes"
        names = ["maps-koth", "maps", "redbeach-terrain", "building-bones", "homecity-models", "paraguayan-works",
                 "campaign", "campaign-historical"]
        for n in names:
            with self.subTest(pack=n):
                g = {"__name__": "x", "__file__": str(fixes / n / "apply_fix.py")}
                exec(compile((fixes / n / "apply_fix.py").read_text(encoding="utf-8"), "apply_fix.py", "exec"), g)
                fix = g["zipfix"].Fix(fixes / n, g["SPEC"])
                self.assertGreater(len(fix.targets), 0)


THIN = """import importlib.util, pathlib
HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parent / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)
SPEC = %r
if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
"""


class ManagerWithFilePacks(unittest.TestCase):
    """The program with zipfix packs: _common hidden, two packs that replace the same file (excludes), and one that
    goes on top of another (requires_applied) and blocks its removal (LIFO)."""

    def setUp(self):
        sys.path.insert(0, str(HERE.parent))
        from modder_tool import manager, packs
        self.managermod, self.packsmod = manager, packs
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.game = base / "game"
        for d in ("data", "RM4", "Startup"):
            (self.game / d).mkdir(parents=True)
        (self.game / "age3y.exe").write_bytes(b"MZ")
        (self.game / "data" / "t.xml").write_bytes(b"stock tech")
        (self.game / "RM4" / "lev.xs").write_bytes(b"stock map")
        self.packs = base / "packs"
        (self.packs / "_common").mkdir(parents=True)
        (self.packs / "_common" / "zipfix.py").write_bytes(
            (HERE.parents[2] / "wol-fixes" / "_common" / "zipfix.py").read_bytes())
        (self.packs / "_common" / "mapsums.py").write_bytes(
            (HERE.parents[2] / "wol-fixes" / "_common" / "mapsums.py").read_bytes())
        (self.packs / "_common" / "pack.json").write_text(json.dumps(
            {"contract": 1, "name": "_common", "title": "Shared", "description": "d", "version": "0",
             "files": ["zipfix.py", "pack.json"], "hidden": True, "options": [], "keys": []}))
        self.make("koth", {"RM4/lev.xs": b"koth map"}, excludes=["lev"])
        self.make("lev", {"RM4/lev.xs": b"fallback map"}, excludes=["koth"])
        self.make("base", {"data/t.xml": b"base tech"})
        self.make("top", {"data/t.xml": b"top tech", "data/new.xml": b"new"}, requires_applied=["base"],
                  originals={"data/t.xml": sha(b"base tech")})
        self.before = tree(self.game)

    def make(self, name, files, originals=None, **meta):
        d = self.packs / name
        (d / "src").mkdir(parents=True)
        for rel, data in files.items():
            (d / "src" / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / "src" / rel).write_bytes(data)
        spec = {"name": name, "backup": f"{name}-backup", "originals": "originals.json",
                "sources": [{"folder": "src", "to": ""}]}
        o = {rel: (originals or {}).get(rel, zipfix.file_sha(self.game / rel)) for rel in files}
        (d / "originals.json").write_text(json.dumps({"targets": o, "removes": {}}))
        (d / "apply_fix.py").write_text(THIN % spec)
        m = {"contract": 1, "name": name, "title": name.title(), "description": "d", "version": "0",
             "files": ["apply_fix.py", "pack.json", "originals.json", "src/"], "backup": f"{name}-backup",
             "check_exit": True, "depends": ["_common"], "no_cfg_flag": False, "options": [], "keys": []}
        m.update(meta)
        (d / "pack.json").write_text(json.dumps(m))

    def tearDown(self):
        self.tmp.cleanup()

    def test_flow(self):
        m = self.managermod.Manager(self.game, self.packs, self.tmp.name + "/journals", log=lambda s: None)
        self.assertNotIn("_common", m.packs)
        m.apply_pack("koth")
        self.assertEqual(m.pack_status("koth")[0], "applied")
        with self.assertRaises(self.managermod.PackError) as e:
            m.apply_pack("lev")
        self.assertIn("replace the same files", str(e.exception))
        m.apply_pack("top")  # applies base first
        self.assertEqual((self.game / "data" / "t.xml").read_bytes(), b"top tech")
        self.assertTrue(self.packs.joinpath("base").exists() and m.packs["base"].backup_present(self.game))
        with self.assertRaises(self.managermod.PackError) as e:
            m.remove_pack("base")  # top changed the same file after it
        self.assertIn("Remove Top first", str(e.exception))
        m.remove_pack("top")
        self.assertEqual((self.game / "data" / "t.xml").read_bytes(), b"base tech")
        m.restore_everything()
        self.assertEqual(tree(self.game), self.before)


if __name__ == "__main__":
    unittest.main()
