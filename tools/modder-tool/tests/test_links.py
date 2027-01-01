"""The links: the URLs at the release's tag, the anchors of the guides' headings (as GitHub makes them), the "readme"
of every pack, the MANUAL.md pages being up to date, and every link of the working folder resolving."""
import json
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import check_links  # noqa: E402
import make_catalog  # noqa: E402
import make_manual  # noqa: E402
from modder_tool import links  # noqa: E402
from modder_tool.catalog import Catalog  # noqa: E402

FIXES = HERE.parents[2] / "wol-fixes"


class Source:
    tag = "0.11.9"


class LinkTest(unittest.TestCase):
    def test_urls_at_the_tag(self):
        self.assertEqual(links.tag_for(Source(), "0.1.0"), "0.11.9")
        self.assertEqual(links.tag_for(None, "0.1.0"), "0.1.0")  # no release: the program's own version
        base = "https://github.com/Gorgorito12/things-new"
        self.assertEqual(links.doc("0.11.9", "bug-fixes.md#menuoptions"),
                         f"{base}/blob/0.11.9/docs/bug-fixes.md#menuoptions")
        self.assertEqual(links.pack_page("0.11.9", "campaign"), f"{base}/tree/0.11.9/wol-fixes/campaign")
        self.assertEqual(links.pack_file("0.11.9", "campaign", "MANUAL.md"),
                         f"{base}/blob/0.11.9/wol-fixes/campaign/MANUAL.md")
        self.assertEqual(links.pack_file("0.11.9", "x", "a b.txt"), f"{base}/blob/0.11.9/wol-fixes/x/a%20b.txt")
        self.assertEqual(links.doc("t", ""), "")

    def test_slug_as_github(self):
        self.assertEqual(make_catalog.slug("`menuOptions`"), "menuoptions")
        self.assertEqual(make_catalog.slug("bufferedFileReads A/B (2026-10-28, ~15:55–16:30)"),
                         "bufferedfilereads-ab-2026-10-28-15551630")
        self.assertEqual(make_catalog.slug("rofFix, stunMovingTargetFix and noCorpseDopples"),
                         "roffix-stunmovingtargetfix-and-nocorpsedopples")
        self.assertEqual(make_catalog.slug("[a link](x.md) and **bold**"), "a-link-and-bold")

    def test_headings_and_the_tables(self):
        tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(tmp.name)
        (root / "docs").mkdir()
        (root / "docs" / "g.md").write_text("# G\n\n#### alphaKey\n\ntext\n\n```\n#### notAHeading\n```\n\n"
                                            "#### alphaKey\n\n#### betaKey and gammaKey\n", encoding="utf-8")
        saved = make_catalog.ROOT
        make_catalog.ROOT = root
        try:
            hs = make_catalog.headings("g.md")
            self.assertEqual([a for _, _, a in hs], ["g", "alphakey", "alphakey-1", "betakey-and-gammakey"])
            make_catalog.PROBLEMS.clear()
            self.assertEqual(make_catalog.guide_link("gammaKey", "g.md", "#betakey-and-gammakey"),
                             "g.md#betakey-and-gammakey")
            self.assertEqual(make_catalog.PROBLEMS, [])
            make_catalog.guide_link("alphaKey", "g.md", "#alpha")  # the table points elsewhere
            make_catalog.guide_link("deltaKey", "g.md", "#deltakey")  # no heading
            self.assertEqual(len(make_catalog.PROBLEMS), 2)
            self.assertIn("links #alpha, but its heading is #alphakey", make_catalog.PROBLEMS[0])
            self.assertIn("no #### heading that names it", make_catalog.PROBLEMS[1])
        finally:
            make_catalog.ROOT = saved
            make_catalog.PROBLEMS.clear()
            tmp.cleanup()

    def test_catalog_links(self):
        cat = Catalog.load()
        self.assertTrue(all(e["guide"] for e in cat.keys))  # every key has its section
        perf = sorted(e["key"] for e in cat.keys if e["perf"])
        self.assertEqual(perf, ["bufferedFileReads", "fastLastInLine", "fastVertexFill", "rendererOption"])
        self.assertEqual(Catalog({"keys": [{"key": "a", "guide": "../x.md#y"}, {"key": "b", "perf": "javascript:x"}]}
                                 ).keys[0]["guide"], "")  # a strange value is no link

    def test_every_pack_has_its_readme(self):
        for pj in sorted(FIXES.glob("*/pack.json")):
            meta = json.loads(pj.read_text(encoding="utf-8"))
            if meta.get("hidden"):
                continue
            with self.subTest(pack=pj.parent.name):
                self.assertTrue(meta.get("readme"), "no readme")
                self.assertTrue((pj.parent / meta["readme"]).is_file())
                if meta.get("replaces_whole_files"):
                    self.assertEqual(meta.get("manual"), "MANUAL.md")

    def test_manuals_are_current(self):
        for pack in make_manual.PACKS:
            with self.subTest(pack=pack):
                text, summary = make_manual.generate(pack)
                self.assertEqual((FIXES / pack / "MANUAL.md").read_bytes().decode("utf-8"), text)
        self.assertEqual(make_manual.main(["--check"]), 0)

    def test_every_link_of_the_working_folder(self):
        self.assertEqual(check_links.main(["--worktree"]), 0)


if __name__ == "__main__":
    unittest.main()
