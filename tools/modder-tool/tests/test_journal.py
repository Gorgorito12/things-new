import hashlib
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from modder_tool import journal  # noqa: E402


def tree(root):
    out = {}
    for d, dirs, files in os.walk(root):
        for n in files:
            p = os.path.join(d, n)
            out[os.path.relpath(p, root)] = hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
        for n in dirs:
            out["dir:" + os.path.relpath(os.path.join(d, n), root)] = ""
    return out


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.game = pathlib.Path(self.tmp.name) / "game"
        self.base = pathlib.Path(self.tmp.name) / "journals"
        (self.game / "data").mkdir(parents=True)
        (self.game / "data" / "a.xml").write_bytes(b"A")
        (self.game / "keep.txt").write_bytes(b"K")

    def tearDown(self):
        self.tmp.cleanup()

    def test_files_round_trip(self):
        before = tree(self.game)
        j = journal.Journal(self.game, self.base)
        j.snapshot(["data/a.xml", "new/deep/b.dll"], "write")
        (self.game / "data" / "a.xml").write_bytes(b"changed")
        (self.game / "new" / "deep").mkdir(parents=True)
        (self.game / "new" / "deep" / "b.dll").write_bytes(b"B")
        j.snapshot(["data/a.xml"], "delete")
        (self.game / "data" / "a.xml").unlink()
        self.assertTrue(j.path.exists())
        j2 = journal.Journal(self.game, self.base)  # read back from disk
        self.assertEqual(len(j2.entries), 2)
        j2.restore_everything(log=lambda s: None)
        self.assertEqual(tree(self.game), before)
        self.assertFalse(j2.dir.exists())

    def test_pack_entry_uses_callback_and_removes_new_dirs(self):
        before = tree(self.game)
        j = journal.Journal(self.game, self.base)
        dirs = journal.all_dirs(self.game)
        (self.game / "art" / "x").mkdir(parents=True)
        (self.game / "art" / "x" / "m.gr2").write_bytes(b"M")
        j.record_pack("p", ["--opt"], dirs)
        calls = []

        def restore(name):
            calls.append(name)
            (self.game / "art" / "x" / "m.gr2").unlink()
            return True

        j.restore_everything(restore, log=lambda s: None)
        self.assertEqual(calls, ["p"])
        self.assertEqual(tree(self.game), before)

    def test_failed_pack_restore_keeps_entry(self):
        j = journal.Journal(self.game, self.base)
        j.record_pack("p", [], journal.all_dirs(self.game))
        with self.assertRaises(RuntimeError):
            j.restore_everything(lambda name: False, log=lambda s: None)
        self.assertEqual(len(journal.Journal(self.game, self.base).entries), 1)

    def test_drop(self):
        j = journal.Journal(self.game, self.base)
        e = j.snapshot(["data/a.xml"], "x")
        j.drop(e)
        self.assertEqual(j.entries, [])
        self.assertFalse(j.dir.exists())

    def test_folder_id_is_case_and_slash_blind(self):
        self.assertEqual(journal.folder_id("C:\\Games\\WoL"), journal.folder_id("c:/games/wol"))


if __name__ == "__main__":
    unittest.main()
