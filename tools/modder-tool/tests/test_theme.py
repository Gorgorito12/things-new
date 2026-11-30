"""The theme: reading Windows' app theme, the setting (saved in settings.json), the palettes' contrast, and the window
switching between light and dark while it runs."""
import json
import os
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from modder_tool import theme  # noqa: E402


def fails():
    raise OSError("no such value")


class ThemeTest(unittest.TestCase):
    def test_system_theme(self):
        self.assertTrue(theme.system_dark(lambda: 0))
        self.assertFalse(theme.system_dark(lambda: 1))
        self.assertFalse(theme.system_dark(fails))  # no value (older Windows): light
        self.assertIsInstance(theme.system_dark(), bool)  # the real registry, whatever it says

    def test_setting(self):
        self.assertEqual(theme.normalise(None), "dark")  # nothing saved: Dark
        self.assertEqual(theme.normalise(""), "dark")
        self.assertEqual(theme.normalise("System"), "system")  # a saved choice is kept
        self.assertEqual(theme.normalise("light"), "light")
        self.assertEqual(theme.normalise("Dark"), "dark")
        self.assertEqual(theme.normalise("purple"), "dark")
        self.assertEqual(theme.CHOICES[0], "dark")  # first in the Theme list
        self.assertEqual(theme.resolve(None, lambda: 1), "dark")  # a first start is dark, whatever Windows uses
        self.assertEqual(theme.resolve("light", lambda: 0), "light")
        self.assertEqual(theme.resolve("dark", lambda: 1), "dark")
        self.assertEqual(theme.resolve("system", lambda: 0), "dark")
        self.assertEqual(theme.resolve("system", lambda: 1), "light")
        self.assertEqual(theme.resolve("system", fails), "light")

    def test_contrast_meets_aa(self):
        self.assertAlmostEqual(theme.contrast("#000000", "#ffffff"), 21.0, places=1)
        for name, p in (("light", theme.LIGHT), ("dark", theme.DARK)):
            for fg, bgs in (("fg", ("bg", "surface")), ("muted", ("bg", "surface")), ("link", ("bg",)),
                            ("applied", ("surface",)), ("failed", ("surface",)), ("warn_fg", ("warn_bg",)),
                            ("err_fg", ("err_bg",)),
                            ("note_fg", ("note_bg",)), ("note_link", ("note_bg",))):
                for bg in bgs:
                    with self.subTest(palette=name, fg=fg, bg=bg):
                        self.assertGreaterEqual(theme.contrast(p[fg], p[bg]), 4.5)
        self.assertGreaterEqual(theme.contrast(theme.DARK["partial"], theme.DARK["surface"]), 4.5)
        self.assertGreaterEqual(theme.contrast(theme.DARK["select_fg"], theme.DARK["select"]), 4.5)


class WindowThemeTest(unittest.TestCase):
    def test_switch_and_save(self):
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as e:  # noqa: BLE001 - no display
            self.skipTest(f"no Tk: {e}")
        root.withdraw()
        home = tempfile.TemporaryDirectory()
        os.environ["ENGINE_EXT_MANAGER_HOME"] = home.name
        try:
            from modder_tool import app as appmod
            (pathlib.Path(home.name) / "settings.json").write_text(json.dumps({"theme": "dark"}))
            a = appmod.App(root, None, packs_root=HERE.parents[2] / "wol-fixes", online=False)
            self.assertEqual((a.theme_choice, a.mode, a.style.theme_use()), ("dark", "dark", "clam"))
            self.assertEqual(a.log_text.cget("background"), theme.DARK["log_bg"])
            a.on_theme("Light")
            self.assertEqual(a.mode, "light")
            self.assertEqual(json.loads((pathlib.Path(home.name) / "settings.json").read_text())["theme"], "light")
            if "vista" in a.style.theme_names():
                self.assertEqual(a.style.theme_use(), "vista")
            self.assertEqual(a.log_text.cget("background"), theme.LIGHT["log_bg"])
            a.on_theme("System")
            self.assertEqual(a.mode, theme.resolve("system"))
            self.assertEqual(json.loads((pathlib.Path(home.name) / "settings.json").read_text())["theme"], "system")
        finally:
            root.destroy()
            os.environ.pop("ENGINE_EXT_MANAGER_HOME", None)
            home.cleanup()


if __name__ == "__main__":
    unittest.main()
