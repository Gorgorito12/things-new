import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from modder_tool import cfgfile  # noqa: E402

TEMPLATE = (b"# engine-ext.cfg template\r\n# A comment\r\n#bufferedFileReads 64\r\n# fastVertexFill\r\n"
            b"selectionLimit 75\r\n\r\n#lanAutoStart\r\n")


class Words(unittest.TestCase):
    def test_comments_and_equals(self):
        self.assertEqual(cfgfile.words("# x y"), [])
        self.assertEqual(cfgfile.words("#key 1"), [])
        self.assertEqual(cfgfile.words("basePop=500"), ["basePop", "500"])
        self.assertEqual(cfgfile.words("basePop = 500"), ["basePop", "500"])
        self.assertEqual(cfgfile.words("key a b // note"), ["key", "a", "b"])
        self.assertEqual(cfgfile.words("   \t\r"), [])
        self.assertEqual(cfgfile.words("key\ta"), ["key", "a"])


class Block(unittest.TestCase):
    def test_no_change_same_bytes(self):
        c = cfgfile.CfgFile(TEMPLATE)
        self.assertEqual(c.render(), TEMPLATE)
        self.assertEqual(c.changed_lines(), ([], []))

    def test_hand_lines(self):
        c = cfgfile.CfgFile(TEMPLATE)
        self.assertEqual(c.hand_lines(), {"selectionlimit": [["75"]]})

    def test_option_on_off_round_trip(self):
        c = cfgfile.CfgFile(TEMPLATE)
        c.set_option("bufferedFileReads", True, "64")
        c.set_option("fastVertexFill", True)
        out = c.render()
        self.assertTrue(out.startswith(TEMPLATE))
        self.assertIn(b"\r\n# --- modder tool ---\r\nbufferedFileReads 64\r\nfastVertexFill\r\n# --- end ---\r\n", out)
        c2 = cfgfile.CfgFile(out)
        self.assertEqual([e.line for e in c2.entries], ["bufferedFileReads 64", "fastVertexFill"])
        c2.set_option("bufferedFileReads", False)
        c2.set_option("fastVertexFill", False)
        self.assertEqual(c2.render(), TEMPLATE)

    def test_lines_after_block_kept(self):
        c = cfgfile.CfgFile(TEMPLATE)
        c.set_option("a", True)
        data = c.render() + b"handAdded 1\r\n"
        c2 = cfgfile.CfgFile(data)
        c2.set_option("b", True, "x  y")
        out = c2.render()
        self.assertTrue(out.endswith(b"a\r\nb x y\r\n# --- end ---\r\nhandAdded 1\r\n"))
        self.assertIn("handadded", c2.hand_lines())

    def test_args_change(self):
        c = cfgfile.CfgFile(TEMPLATE)
        c.set_option("modelCacheLimit", True, "0")
        c.set_option("modelCacheLimit", True, "500")
        self.assertEqual([e.line for e in c.entries], ["modelCacheLimit 500"])
        removed, added = cfgfile.CfgFile(TEMPLATE).changed_lines()
        self.assertEqual((removed, added), ([], []))

    def test_pack_lines(self):
        c = cfgfile.CfgFile(TEMPLATE)
        self.assertEqual(c.add_pack_line("guerrilla", "partisans"), "added")
        self.assertEqual(c.add_pack_line("other", "partisans"), "shared")
        self.assertEqual(c.add_pack_line("x", "selectionLimit", "50"), "by hand")
        self.assertEqual([e.line for e in c.entries], ["partisans  // pack: guerrilla, other"])
        c2 = cfgfile.CfgFile(c.render())
        self.assertEqual(c2.entries[0].packs, ["guerrilla", "other"])
        c2.drop_pack("guerrilla")
        self.assertEqual([e.line for e in c2.entries], ["partisans  // pack: other"])
        c2.drop_pack("other")
        self.assertEqual(c2.render(), TEMPLATE)

    def test_option_and_pack_share_a_key(self):
        c = cfgfile.CfgFile(TEMPLATE)
        c.add_pack_line("p", "autoScout")
        c.set_option("autoScout", True)  # already on through the pack: no second line
        self.assertEqual(len(c.find("autoScout")), 1)
        c.set_option("autoScout", False)  # the pack still needs it
        self.assertEqual(len(c.find("autoScout")), 1)

    def test_multi_and_merge(self):
        c = cfgfile.CfgFile(TEMPLATE)
        c.add_pack_line("oil", "techGadgets", "T A1 B1", "multi")
        c.add_pack_line("oil", "techGadgets", "T A2 B2", "multi")
        self.assertEqual(len(c.find("techGadgets")), 2)
        c.add_pack_line("zamburak", "turretArc", "MEZamburak z.aim", "merge")
        c.add_pack_line("camel", "turretArc", "GatlingCamel a.aim", "merge")
        self.assertEqual([e.line for e in c.find("turretArc")],
                         ["turretArc MEZamburak z.aim GatlingCamel a.aim  // pack: zamburak, camel"])
        c.drop_pack("zamburak", [("turretArc", "MEZamburak z.aim")])
        self.assertEqual([e.line for e in c.find("turretArc")], ["turretArc GatlingCamel a.aim  // pack: camel"])
        c.drop_pack("oil")
        self.assertEqual(c.find("techGadgets"), [])

    def test_empty_file(self):
        c = cfgfile.CfgFile(b"")
        c.set_option("x", True)
        self.assertEqual(c.render(), b"# --- modder tool ---\r\nx\r\n# --- end ---\r\n")

    def test_lf_file_and_no_final_newline(self):
        c = cfgfile.CfgFile(b"a 1\nb")
        c.set_option("x", True)
        self.assertEqual(c.render(), b"a 1\nb\n# --- modder tool ---\nx\n# --- end ---\n")

    def test_bytes_outside_kept(self):
        data = "# caf\xe9 é\r\n".encode("utf-8") + b"\xff\xfe junk\r\n"
        c = cfgfile.CfgFile(data)
        c.set_option("x", True)
        self.assertTrue(c.render().startswith(data))


if __name__ == "__main__":
    unittest.main()
