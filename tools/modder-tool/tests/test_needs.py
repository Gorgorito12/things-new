"""What a key needs beyond its cfg line: the catalog's "needs", Save's offer to apply a key's pack (yes, no, several
keys, faithResource refused), the whole-file warning in the chain, menuOptions' fields, and check.py's rule."""
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import make_catalog  # noqa: E402
from modder_tool import manager as managermod, optionsxml  # noqa: E402
from modder_tool.catalog import Catalog  # noqa: E402

FIXES = HERE.parents[2] / "wol-fixes"
OPTIONS = (
    '<?xml version="1.0" encoding="utf-8"?>\r\n<options>\r\n'
    '\t<group>\r\n\t\t$$37086$$Graphics Options\r\n\t\t<section expanded="true">\r\n'
    '\t\t\t<field>\r\n\t\t\t\tDropDown\r\n\t\t\t\t<name>OptionGrfxAAQuality</name>\r\n'
    '\t\t\t\t<value>Off</value>\r\n\t\t\t</field>\r\n'
    '\t\t</section>\r\n\t</group>\r\n</options>\r\n')


class NeedsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.game = base / "game"
        (self.game / "data").mkdir(parents=True)
        (self.game / "engine-ext").mkdir()
        (self.game / "age3y.exe").write_bytes(b"MZ")
        (self.game / "engine-ext" / "engine-ext.cfg").write_bytes(b"#template\r\n")
        (self.game / "data" / "options.xml").write_bytes(OPTIONS.encode("utf-8"))
        self.m = managermod.Manager(self.game, FIXES, base / "journals", log=lambda s: None)

    def tearDown(self):
        self.tmp.cleanup()

    def test_catalog_needs(self):
        cat = {e["key"]: e["needs"] for e in Catalog.load().keys}
        self.assertEqual(cat["minUIStats"], [{"kind": "pack", "pack": "min-ui"}])
        self.assertTrue(cat["faithResource"][0]["refuse"])
        self.assertEqual(cat["incomeRates"][0]["values"], {"rates": True})
        self.assertEqual([n["kind"] for n in cat["rendererOption"]], ["options-field", "dxvk"])
        self.assertEqual(cat["xsErrorLog"], [])  # needs nothing more
        self.assertEqual(Catalog({"keys": [{"key": "a", "needs": [{"kind": "rocket"}, "x"]}]}).keys[0]["needs"], [])

    def test_offer_one_several_and_optional(self):
        self.assertEqual(self.m.pack_offers({"minUIStats": (True, "")}), [("minUIStats", "min-ui", "offer")])
        offers = self.m.pack_offers({"minUIStats": (True, ""), "editorSearch": (True, ""), "faithResource": (True, ""),
                                     "modelCacheLimit": (True, "0"), "xsErrorLog": (True, ""),
                                     "partisans": (False, "")})
        self.assertEqual(offers, [("minUIStats", "min-ui", "offer"), ("editorSearch", "editor", "offer"),
                                  ("faithResource", "faith", "refuse")])  # optional and unticked: no offer
        self.assertEqual(self.m.pack_values("oil-panel", ["incomeRates"]), {"rates": True})

    def test_yes_applies_the_pack_after_the_key(self):
        # a key that needs the options-menu pack (it works on this small folder); the pack writes the same key
        self.m.catalog = Catalog({"keys": [{"key": "displayedRange", "needs": [{"kind": "pack",
                                                                                "pack": "options-menu"}]}]})
        before = (self.game / "data" / "options.xml").read_bytes()
        offers = self.m.pack_offers({"displayedRange": (True, "")})
        self.assertEqual(offers, [("displayedRange", "options-menu", "offer")])
        self.m.save_options({"displayedRange": (True, "")}, ["options-menu"])
        r = self.m.run_batch("apply", self.m.plan_apply(["options-menu"])[0])  # as the window does after Yes
        self.assertEqual([o for _, o, _ in r], ["done"])
        self.assertEqual(self.m.pack_offers({"displayedRange": (True, "")}), [])  # applied now: no offer
        cfg = self.m.cfg_path.read_text()
        self.assertEqual(sum(1 for l in cfg.splitlines() if l.startswith("displayedRange")), 1)  # one line, shared
        self.m.restore_everything()
        self.assertEqual((self.game / "data" / "options.xml").read_bytes(), before)

    def test_no_saves_the_key_only(self):
        self.m.save_options({"minUIStats": (True, "")}, [])
        self.assertIn("minUIStats", self.m.cfg_path.read_text())
        self.assertFalse(self.m.packs["min-ui"].backup_present(self.game))

    def test_faith_refused_without_its_pack(self):
        before = self.m.cfg_path.read_bytes()
        with self.assertRaises(managermod.PackError) as e:
            self.m.save_options({"faithResource": (True, "")})
        self.assertIn("faithResource needs the pack Faith", str(e.exception))
        self.assertEqual(self.m.cfg_path.read_bytes(), before)  # nothing saved
        self.m.save_options({"faithResource": (True, "")}, ["faith"])  # chosen in the dialog
        self.assertIn("faithResource", self.m.cfg_path.read_text())

    def test_whole_file_warning_in_the_chain(self):
        self.m.catalog = Catalog({"keys": [{"key": "campaignThing", "needs": [{"kind": "pack", "pack": "campaign"}]}]})
        offers = self.m.pack_offers({"campaignThing": (True, "")})
        self.assertEqual(offers, [("campaignThing", "campaign", "offer")])
        order, _ = self.m.plan_apply([p for _, p, _ in offers])
        w = self.m.whole_file_warning(order)
        self.assertIsNotNone(w)
        self.assertEqual(w["title"], "Campaign fix replaces whole game files")

    def test_menu_options_two_keys_add_two_fields(self):
        self.m.save_options({"menuOptions": (True, "bufferedFileReads fastLastInLine")})
        t = (self.game / "data" / "options.xml").read_bytes().decode("utf-8")
        self.assertTrue(optionsxml.has_field(t, "OptionBufferedReads"))
        self.assertTrue(optionsxml.has_field(t, "OptionFastLastInLine"))
        self.assertFalse(optionsxml.has_field(t, "OptionFastVertexFill"))
        self.m.save_options({"rendererOption": (True, "")})
        t = (self.game / "data" / "options.xml").read_bytes().decode("utf-8")
        self.assertLess(t.index("OptionGrfxAAQuality"), t.index("OptionRenderer"))
        self.m.save_options({"menuOptions": (True, "bufferedFileReads")})  # one key fewer: its field goes
        t = (self.game / "data" / "options.xml").read_bytes().decode("utf-8")
        self.assertFalse(optionsxml.has_field(t, "OptionFastLastInLine"))
        self.assertTrue(optionsxml.has_field(t, "OptionBufferedReads"))
        self.m.restore_everything()
        self.assertEqual((self.game / "data" / "options.xml").read_bytes().decode("utf-8"), OPTIONS)


class CheckRuleTest(unittest.TestCase):
    def test_a_shipped_need_must_be_handled(self):
        make_catalog.PROBLEMS.clear()
        saved = make_catalog.NEEDS.pop("minUIStats")
        try:
            self.assertEqual(make_catalog.needs_for("minUIStats", FIXES), [])
            self.assertTrue(any("minUIStats: its guide row names something we ship" in p
                                for p in make_catalog.PROBLEMS))
            make_catalog.PROBLEMS.clear()
            make_catalog.NEEDS["minUIStats"] = [{"kind": "manual"}]  # manual, but without a link
            make_catalog.needs_for("minUIStats", FIXES)
            self.assertTrue(any("without a link" in p for p in make_catalog.PROBLEMS))
        finally:
            make_catalog.NEEDS["minUIStats"] = saved
            make_catalog.PROBLEMS.clear()
        make_catalog.build()
        self.assertEqual(make_catalog.PROBLEMS, [])


if __name__ == "__main__":
    unittest.main()
