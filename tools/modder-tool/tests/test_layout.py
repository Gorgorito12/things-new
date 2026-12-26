"""Nothing is cut at the right edge: every key's rows (all of the catalog, group by group with the arguments shown,
and in search results with their group tags), every pack's pane, and the update, error and warning bars, at the
window's minimum size and at its default size, at 100 % and 200 % scaling. A widget is cut when the room its cell
gives it is narrower than it asks for; the rows as a whole must not ask for more than the width they have.

Each size and scale runs in a process of its own (one Tk window per process, as the program has), mapped off the
screen far to the left so that Tk lays it out; no input is sent to it.

    python -I tests/test_layout.py --one <scale> <minimum|default>   one of them, printing what is cut
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

SIZES = {"minimum": (900, 580), "default": (1100, 700)}  # app.make_root's, in 96-dpi pixels
CLASSES = ("TLabel", "TCheckbutton", "TButton", "TFrame", "TEntry", "TCombobox", "TSpinbox")


def cut(top):
    """[(widget class, text, asked, given)] of the widgets under `top` that get less width than they ask for."""
    out = []
    todo = list(top.winfo_children())
    while todo:
        w = todo.pop(0)
        todo += w.winfo_children()
        if not w.winfo_ismapped() or w.winfo_class() not in CLASSES:
            continue
        asked, given = w.winfo_reqwidth(), w.winfo_width()
        if given + 1 < asked:
            try:
                text = str(w.cget("text"))[:70]
            except Exception:  # noqa: BLE001 - a frame or an entry
                text = str(w)[-40:]
            out.append((w.winfo_class(), text, asked, given))
    return out


def run_one(scale, size):
    """Every view at one scale and size; returns the problems found, one line each."""
    from modder_tool import app as appmod
    problems = []
    with tempfile.TemporaryDirectory() as home:
        os.environ["ENGINE_EXT_MANAGER_HOME"] = home
        game = pathlib.Path(home) / "game"
        (game / "engine-ext").mkdir(parents=True)
        (game / "age3y.exe").write_bytes(b"MZ")
        (game / "engine-ext" / "engine-ext.cfg").write_bytes(b"#template\r\n")
        root = appmod.make_root(scale)
        s = root.tk.call("tk", "scaling") * 72 / 96
        w, h = (int(x * s) for x in SIZES[size])
        root.geometry(f"{w}x{h}+-{w + 4000}+0")  # off the screen: laid out, never in the way
        a = appmod.App(root, None, packs_root=HERE.parents[2] / "wol-fixes", online=False, remember=False,
                       theme="light", journal_base=pathlib.Path(home) / "journals")
        a.set_folder(str(game))

        def settle():
            for _ in range(3):
                root.update_idletasks()
                root.update()

        def check(where, top):
            a.fit_keys()
            a.fit_pack()
            settle()
            problems.extend(f"{where}: {c} {t!r} asks {x} px, gets {y}" for c, t, x, y in cut(top))

        try:
            a.nb.select(1)
            settle()
            inner, canvas = a.keys_frame.inner, a.keys_frame.canvas
            a.adv_var.set(True)  # the arguments shown: every line a row can have
            drawn = set()
            for g in a.catalog.groups:
                a.groups.selection_set(g)
                a.show_group()
                check(f"group {g}", a.tab_options)
                if inner.winfo_reqwidth() > canvas.winfo_width() + 1:
                    problems.append(f"group {g}: the rows ask {inner.winfo_reqwidth()} px of "
                                    f"{canvas.winfo_width()}")
                drawn |= {e["key"] for e in a.catalog.group(g)}
            if drawn != {e["key"] for e in a.catalog.keys}:
                problems.append(f"keys never drawn: {sorted({e['key'] for e in a.catalog.keys} - drawn)}")
            for q in ("the", "pack", "zzzz no match"):  # results with their group tags, and no match
                a.search_var.set(q)
                a.run_search()
                check(f"search {q!r}", a.tab_options)
            a.search_var.set("")
            a.run_search()
            a.nb.select(2)
            settle()
            for name in a.m.packs:
                a.pack_tree.selection_set(name)
                a.pack_tree.focus(name)
                a.show_pack()
                check(f"pack {name}", a.tab_packs)
            a.pack_search_var.set("guerrilla")
            a.run_pack_search()
            check("packs searched", a.tab_packs)
            a.nb.select(0)
            settle()
            check("the Game tab", a.tab_game)
            check("the log and the bottom line", a.log_text.master)
            long = ("The update could not be installed: the program's folder C:\\Some\\Very\\Long\\Folder\\Name\\"
                    "That\\Goes\\On\\EngineExtManager cannot be written (Access is denied). Nothing was changed.")
            a.latest = {"version": "9.9.9", "tag": "9.9.9", "html_url": "https://example.invalid/9.9.9", "assets": {}}
            a.can_self_update = True
            a.refresh_update_bar()
            check("the update bar", a.update_bar)
            a.update_failed(long)
            a.show_error(long + " " + long, retry=True)
            a.warn_text.set(long + " " + long)
            a.warn_bar.grid()
            for name, bar in (("update", a.update_bar), ("error", a.error_bar), ("warning", a.warn_bar)):
                check(f"the {name} bar", bar)
        finally:
            root.destroy()
    return problems


class LayoutTest(unittest.TestCase):
    def one(self, scale, size):
        try:
            import tkinter  # noqa: F401
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"no Tk: {e}")
        r = subprocess.run([sys.executable, "-I", __file__, "--one", str(scale), size], capture_output=True,
                           text=True, timeout=600)
        lines = [line for line in r.stdout.splitlines() if line.startswith(("CUT ", "DONE"))]
        self.assertIn("DONE", lines, r.stdout[-2000:] + r.stderr[-2000:])
        self.assertEqual([line for line in lines if line.startswith("CUT ")], [])

    def test_minimum_100(self):
        self.one(1.0, "minimum")

    def test_default_100(self):
        self.one(1.0, "default")

    def test_minimum_200(self):
        self.one(2.0, "minimum")

    def test_default_200(self):
        self.one(2.0, "default")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        for p in run_one(float(sys.argv[2]), sys.argv[3]):
            print("CUT " + p)
        print("DONE", flush=True)
    else:
        unittest.main()
