"""search.py (the words, the score, the ranking, the pack filter) on the real catalog and on made-up keys, and the
search boxes of the window (the results view, the group counts, Esc, Ctrl+F, the Packs filter with hidden ticks)."""
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from modder_tool import search  # noqa: E402
from modder_tool.catalog import Catalog  # noqa: E402

CATALOG = Catalog.load()


def key(name, summary="", description="", group="Other", aliases=(), needs=()):
    return {"key": name, "summary": summary, "description": description, "group": group, "aliases": list(aliases),
            "needs": list(needs)}


def names(results):
    return [k["key"] for k in results]


class WordsTest(unittest.TestCase):
    def test_tokenize(self):
        self.assertEqual(search.tokenize("fastLastInLine"), ["fast", "last", "in", "line"])
        self.assertEqual(search.tokenize("AIChat"), ["ai", "chat"])
        self.assertEqual(search.tokenize("  Économie, défense! "), ["economie", "defense"])
        self.assertEqual(search.tokenize(""), [])
        self.assertEqual(search.tokenize("   "), [])

    def test_fold(self):
        self.assertEqual(search.fold("ÀÉÎÕÜ ñ ç"), "aeiou n c")


class CatalogSearchTest(unittest.TestCase):
    def test_last_line_finds_fast_last_in_line_first(self):
        r = names(search.rank(CATALOG.keys, "last line"))
        self.assertEqual(r[0], "fastLastInLine")
        self.assertEqual(names(search.rank(CATALOG.keys, "LastInLine"))[0], "fastLastInLine")
        self.assertEqual(names(search.rank(CATALOG.keys, "lastinline"))[0], "fastLastInLine")  # the name whole

    def test_vulkan_finds_renderer_option_first(self):
        self.assertEqual(names(search.rank(CATALOG.keys, "vulkan"))[0], "rendererOption")
        self.assertEqual(names(search.rank(CATALOG.keys, "VULKAN"))[0], "rendererOption")

    def test_guerrilla_finds_partisans(self):
        """partisans says "guerrilla" in its summary, and needs the guerrilla pack."""
        self.assertIn("partisans", names(search.rank(CATALOG.keys, "guerrilla")))
        self.assertIn("partisans", names(search.rank(CATALOG.keys, "guerrilla partisans")))

    def test_every_key_finds_itself_first(self):
        for e in CATALOG.keys:
            with self.subTest(key=e["key"]):
                self.assertEqual(names(search.rank(CATALOG.keys, e["key"]))[0], e["key"])

    def test_empty_and_no_match(self):
        self.assertEqual(search.rank(CATALOG.keys, ""), [])
        self.assertEqual(search.rank(CATALOG.keys, "   "), [])
        self.assertEqual(search.rank(CATALOG.keys, "zzzqqq"), [])
        self.assertEqual(search.rank(CATALOG.keys, "vulkan zzzqqq"), [])  # every word must match (AND)

    def test_group_counts(self):
        r = search.rank(CATALOG.keys, "vulkan")
        self.assertEqual(search.group_counts(r), {"Vulkan": 1})


class RankingTest(unittest.TestCase):
    keys = [key("aaa", description="the walls burn"),
            key("bbb", summary="walls of stone"),
            key("wallsKeep", summary="something"),
            key("ccc", group="Walls"),
            key("ddd", needs=[{"kind": "pack", "pack": "stone-walls"}]),
            key("eee", aliases=["oldWallName"]),
            key("fff", summary="nothing here")]

    def test_name_then_summary_then_description(self):
        r = names(search.rank(self.keys, "walls"))
        self.assertEqual(r[:2], ["wallsKeep", "bbb"])  # the name, then the summary
        self.assertEqual(r.index("ccc") < r.index("aaa"), True)  # the group weighs as the summary
        self.assertIn("ddd", r)  # through the pack it needs
        self.assertNotIn("fff", r)
        self.assertEqual(names(search.rank(self.keys, "wall"))[0], "wallsKeep")
        self.assertEqual(names(search.rank(self.keys, "old wall name")), ["eee"])  # an alias is a name

    def test_whole_name_first(self):
        ks = [key("civFirstTC", aliases=["firstTC"]), key("firstTC"), key("firstTCLimit")]
        self.assertEqual(names(search.rank(ks, "firstTC")), ["firstTC", "civFirstTC", "firstTCLimit"])

    def test_ties_keep_the_catalog_order(self):
        ks = [key("x1", summary="fire"), key("x2", summary="fire"), key("x3", summary="fire")]
        self.assertEqual(names(search.rank(ks, "fire")), ["x1", "x2", "x3"])

    def test_accents(self):
        ks = [key("frenchKey", summary="Défense du fort"), key("other", summary="defence")]
        self.assertEqual(names(search.rank(ks, "défense")), ["frenchKey"])
        self.assertEqual(names(search.rank(ks, "DEFENSE")), ["frenchKey"])
        self.assertEqual(names(search.rank(ks, "fôrt")), ["frenchKey"])

    def test_score(self):
        k = key("fastLastInLine", summary="the last tech of each line", description="slow")
        self.assertEqual(search.score(k, "last"), search.NAME)
        self.assertEqual(search.score(k, "fastlastinline"), search.EXACT + search.NAME)
        self.assertEqual(search.score(k, "tech"), search.SUMMARY)
        self.assertEqual(search.score(k, "slow"), search.DESCRIPTION)
        self.assertEqual(search.score(k, "slow last"), search.DESCRIPTION + search.NAME)
        self.assertEqual(search.score(k, "slow nope"), 0)
        self.assertEqual(search.score(k, ""), 0)


class PackFilterTest(unittest.TestCase):
    packs = [{"name": "guerrilla", "title": "Spanish guerrilla", "description": "Partisans from buildings",
              "keys": ["partisans"]},
             {"name": "faith", "title": "Faith resource", "description": "A fourth resource", "keys": ["faithResource"]},
             {"name": "min-ui", "title": "Minimal UI", "description": "The stat panel", "keys": ["minUIStats"]}]

    def test_filter(self):
        self.assertEqual(search.filter_packs(self.packs, ""), ["guerrilla", "faith", "min-ui"])
        self.assertEqual(search.filter_packs(self.packs, "guerrilla"), ["guerrilla"])
        self.assertEqual(search.filter_packs(self.packs, "partisans"), ["guerrilla"])  # a key it needs
        self.assertEqual(search.filter_packs(self.packs, "faith resource"), ["faith"])  # title, AND
        self.assertEqual(search.filter_packs(self.packs, "ui stats"), ["min-ui"])  # minUIStats split
        self.assertEqual(search.filter_packs(self.packs, "resource"), ["faith"])
        self.assertEqual(search.filter_packs(self.packs, "zzz"), [])

    def test_hidden_ticked(self):
        shown = search.filter_packs(self.packs, "faith")
        self.assertEqual(search.hidden_ticked({"guerrilla", "faith"}, shown), ["guerrilla"])
        self.assertEqual(search.hidden_ticked(["faith"], shown), [])


class WindowSearchTest(unittest.TestCase):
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
        self.a = appmod.App(self.root, None, packs_root=HERE.parents[2] / "wol-fixes", online=False, remember=False)

    def tearDown(self):
        self.root.destroy()
        self.env.stop()
        self.home.cleanup()

    def texts(self):
        out = []
        todo = [self.a.keys_frame.inner]
        while todo:
            w = todo.pop(0)
            try:
                out.append(str(w.cget("text")))
            except Exception:  # noqa: BLE001 - a frame
                pass
            todo += w.winfo_children()
        return out

    def test_results_counts_and_esc(self):
        a = self.a
        a.search_var.set("last line")
        a.run_search()
        self.assertTrue(a.search_view)
        self.assertIn("Search results (5)", self.texts())
        self.assertEqual(a.groups.item("Performance", "text"), "Performance (2)")
        a.option_vars["fastLastInLine"][0].set(True)  # a tick in the results: the same variable as in the group
        a.update_pending()
        self.assertEqual(a.groups.item("Performance", "text"), "Performance (2) · 1 on")
        a.search_var.set("")  # what Esc does (the drive flow presses the key itself: search-esc)
        a.run_search()
        self.assertFalse(a.search_view)
        self.assertEqual(a.search_var.get(), "")
        self.assertEqual(a.groups.item("Performance", "text"), "Performance  (1 on)")

    def test_no_match_and_search_packs(self):
        a = self.a
        a.search_var.set("guerrilla zzz")
        a.run_search()
        self.assertIn("Search results (0)", self.texts())
        self.assertIn("No option matches “guerrilla zzz”.", self.texts())
        a.search_packs_for("guerrilla")
        self.assertEqual(a.nb.index("current"), 2)
        self.assertEqual(list(a.pack_tree.get_children()), ["guerrilla"])

    def test_ctrl_f(self):
        a = self.a
        a.nb.select(2)
        a.on_ctrl_f()
        self.assertEqual(a.nb.index("current"), 1)

    def test_group_leaves_the_search(self):
        a = self.a
        a.search_var.set("vulkan")
        a.run_search()
        a.groups.selection_set("Combat")
        a.show_group()
        self.assertFalse(a.search_view)
        self.assertIn("Combat", self.texts())


class WindowPacksSearchTest(WindowSearchTest):
    """The Packs tab's box, with a small game folder (the packs listed with their status)."""

    def setUp(self):
        super().setUp()
        game = pathlib.Path(self.home.name) / "game"
        (game / "engine-ext").mkdir(parents=True)
        (game / "age3y.exe").write_bytes(b"MZ")
        (game / "engine-ext" / "engine-ext.cfg").write_bytes(b"#template\r\n")
        self.a.journal_base = pathlib.Path(self.home.name) / "journals"
        self.a.set_folder(str(game))

    def test_filter_keeps_hidden_ticks(self):
        a = self.a
        every = list(a.pack_tree.get_children())
        self.assertGreater(len(every), 20)
        a.tick_set(["faith", "min-ui"])
        a.pack_search_var.set("guerrilla")
        a.run_pack_search()
        self.assertEqual(list(a.pack_tree.get_children()), ["guerrilla"])
        self.assertTrue(a.tick_text.get().startswith("2 ticked (2 hidden by the search)"))
        self.assertEqual(a.targets(), [n for n in every if n in ("faith", "min-ui")])  # Apply acts on them too
        a.on_tick_all()  # a search: which ones?
        self.assertIsNotNone(a.dialog)
        self.assertEqual(a.confirm_ok.cget("text"), "The 1 shown")
        a.confirm_ok.invoke()
        self.assertEqual(a.ticked, {"faith", "min-ui", "guerrilla"})
        a.pack_search_var.set("")
        a.run_pack_search()
        self.assertEqual(list(a.pack_tree.get_children()), every)  # all of them again
        self.assertTrue(a.tick_text.get().startswith("3 ticked,"))
        a.pack_search_var.set("guerrilla")
        a.run_pack_search()
        a.on_tick_all()
        a.confirm_later.invoke()  # "All N"
        self.assertEqual(a.ticked, set(every))
        a.pack_search_var.set("zzz")
        a.run_pack_search()
        self.assertEqual(list(a.pack_tree.get_children()), [])
        self.assertIn("No pack matches", a.packs_note.get())


if __name__ == "__main__":
    unittest.main()
