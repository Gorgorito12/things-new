"""Engine Ext Manager: the window (tkinter, the OS theme).

Three tabs (Game, Options, Packs) and a status bar with the log and "Restore everything". The long work (a pack's
script, the status of every pack) runs in a worker thread; the window stays usable and shows "Working...".
Every change goes through manager.Manager, which keeps the journal.
"""
import ctypes
import os
import pathlib
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import dll, manager as managermod
from .catalog import Catalog

TITLE = "Engine Ext Manager"
SUBTITLE = "engine-ext (dinput8.dll) and the WoL packs"
PAD = 8
STATUS_COLOURS = {"applied": "#1e7d32", "partial": "#b26a00", "not applied": "#555555", "unknown": "#a00000",
                  "console only": "#555555", "checking...": "#555555",
                  "included": "#1e7d32"}
DEFAULT_PACKS = pathlib.Path(__file__).resolve().parents[3] / "wol-fixes"
DEFAULT_ZIP_DIRS = [pathlib.Path(__file__).resolve().parents[3] / "dist"]


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


class ScrollFrame(ttk.Frame):
    """A frame whose inner frame scrolls vertically (the mouse wheel too)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.bar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def top(self):
        self.canvas.yview_moveto(0)


class App:
    def __init__(self, root, folder=None, packs_root=DEFAULT_PACKS, zip_path=None, journal_base=None):
        self.root = root
        self.s = root.tk.call("tk", "scaling") * 72 / 96  # 1.0 at 96 dpi
        self.packs_root = pathlib.Path(packs_root)
        self.journal_base = journal_base
        self.catalog = Catalog.load()
        self.m = None
        self.busy = False
        self.running = False
        self.tasks = queue.Queue()
        self.pack_status = {}
        self.option_vars = {}
        self.zip_path = tk.StringVar(value=str(zip_path or self.find_zip() or ""))
        root.title(f"{TITLE} - {SUBTITLE}")
        self.build()
        self.root.after(100, self.poll)
        if folder:
            self.set_folder(folder)
        else:
            self.refresh_all()

    # --- helpers -------------------------------------------------------------------------------------------------

    def px(self, n):
        """n pixels at 96 dpi, in this screen's pixels."""
        return int(n * self.s)

    def find_zip(self):
        for d in DEFAULT_ZIP_DIRS:
            zips = sorted(d.glob("UHC-*.zip"), key=lambda p: [int(x) if x.isdigit() else x for x in
                                                               p.stem[4:].replace("-", ".").split(".")])
            if zips:
                return zips[-1]
        return None

    def log(self, text):
        """Thread safe: the worker threads log through the queue."""
        self.tasks.put(("log", text))

    def _log_now(self, text):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def poll(self):
        try:
            while True:
                kind, payload = self.tasks.get_nowait()
                if kind == "log":
                    self._log_now(payload)
                elif kind == "call":
                    payload()
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

    def run(self, what, fn, done=None):
        """fn() in a worker thread; done(result or exception) back in the window's thread."""
        if self.busy:
            return
        self.set_busy(True, what)

        def work():
            try:
                result = fn()
            except Exception as e:  # shown to the modder, never a crash
                result = e
            self.tasks.put(("call", lambda: self._finish(result, done)))

        threading.Thread(target=work, daemon=True).start()

    def _finish(self, result, done):
        self.set_busy(False)
        if isinstance(result, managermod.SteamappsNotConfirmed):
            self.show_error(str(result))
        elif isinstance(result, managermod.GameRunning):
            self.show_error(str(result))
        elif isinstance(result, Exception):
            self.show_error(f"{result}")
        if done:
            done(result)
        self.refresh_all()

    def show_error(self, text):
        self._log_now("error: " + text)
        self.error_text.set(text)
        self.error_bar.grid()

    def set_busy(self, on, what=""):
        self.busy = on
        self.busy_text.set(f"Working: {what}..." if on else "")
        self.root.configure(cursor="watch" if on else "")

    # --- layout --------------------------------------------------------------------------------------------------

    def build(self):
        style = ttk.Style(self.root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Muted.TLabel", foreground="#555555")
        style.configure("Key.TCheckbutton", font=("Segoe UI", 9, "bold"))
        style.configure("Warn.TFrame", background="#fff4ce")
        style.configure("Warn.TLabel", background="#fff4ce", foreground="#5c3c00")
        style.configure("Warn.TCheckbutton", background="#fff4ce", foreground="#5c3c00")
        style.configure("Err.TFrame", background="#fde7e9")
        style.configure("Err.TLabel", background="#fde7e9", foreground="#8a0000")
        style.configure("Treeview", rowheight=self.px(22))

        outer = ttk.Frame(self.root, padding=PAD)
        outer.grid(row=0, column=0, sticky="nsew")
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(2, weight=1)

        # the error bar (hidden until something fails)
        self.error_text = tk.StringVar()
        self.error_bar = ttk.Frame(outer, style="Err.TFrame", padding=(PAD, 6))
        self.error_bar.grid(row=0, column=0, sticky="ew", pady=(0, PAD))
        self.error_bar.columnconfigure(0, weight=1)
        ttk.Label(self.error_bar, textvariable=self.error_text, style="Err.TLabel", wraplength=self.px(900),
                  justify="left").grid(row=0, column=0, sticky="w")
        ttk.Button(self.error_bar, text="Dismiss", command=self.error_bar.grid_remove).grid(row=0, column=1, padx=(PAD, 0))
        self.error_bar.grid_remove()

        # the warning bar (steamapps, the game running)
        self.warn_text = tk.StringVar()
        self.warn_bar = ttk.Frame(outer, style="Warn.TFrame", padding=(PAD, 6))
        self.warn_bar.grid(row=1, column=0, sticky="ew", pady=(0, PAD))
        self.warn_bar.columnconfigure(0, weight=1)
        ttk.Label(self.warn_bar, textvariable=self.warn_text, style="Warn.TLabel", wraplength=self.px(900),
                  justify="left").grid(row=0, column=0, sticky="w")
        self.steam_ok = tk.BooleanVar(value=False)
        self.steam_check = ttk.Checkbutton(self.warn_bar, text="I understand: change this folder anyway",
                                           variable=self.steam_ok, style="Warn.TCheckbutton",
                                           command=self.on_steam_ok)
        self.steam_check.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.warn_bar.grid_remove()

        self.nb = ttk.Notebook(outer)
        self.nb.grid(row=2, column=0, sticky="nsew")
        self.tab_game = ttk.Frame(self.nb, padding=PAD * 1.5)
        self.tab_options = ttk.Frame(self.nb, padding=PAD * 1.5)
        self.tab_packs = ttk.Frame(self.nb, padding=PAD * 1.5)
        self.nb.add(self.tab_game, text="  Game  ")
        self.nb.add(self.tab_options, text="  Options  ")
        self.nb.add(self.tab_packs, text="  Packs  ")
        self.build_game()
        self.build_options()
        self.build_packs()
        self.build_status(outer)

    def build_status(self, outer):
        bar = ttk.LabelFrame(outer, text="Log", padding=(PAD, 4, PAD, PAD))
        bar.grid(row=3, column=0, sticky="ew", pady=(PAD, 0))
        bar.columnconfigure(0, weight=1)
        self.log_text = tk.Text(bar, height=5, wrap="word", state="disabled", relief="flat",
                                font=("Consolas", 9), background="#fbfbfb")
        sb = ttk.Scrollbar(bar, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.grid(row=0, column=0, rowspan=3, sticky="nsew")
        sb.grid(row=0, column=1, rowspan=3, sticky="ns")
        right = ttk.Frame(bar)
        right.grid(row=0, column=2, rowspan=3, sticky="ns", padx=(PAD, 0))
        self.restore_button = ttk.Button(right, text="Restore everything", command=self.on_restore_all, width=20)
        self.restore_button.grid(row=0, column=0, sticky="ew")
        self.journal_text = tk.StringVar(value="No changes recorded.")
        ttk.Label(right, textvariable=self.journal_text, style="Muted.TLabel", wraplength=self.px(170),
                  justify="center").grid(row=1, column=0, pady=(6, 0))
        self.busy_text = tk.StringVar()
        ttk.Label(right, textvariable=self.busy_text, foreground="#0b5cad", wraplength=self.px(170),
                  justify="center").grid(row=2, column=0, pady=(6, 0))

    # --- Game tab ------------------------------------------------------------------------------------------------

    def build_game(self):
        t = self.tab_game
        t.columnconfigure(0, weight=1)
        box = ttk.LabelFrame(t, text="Game folder", padding=PAD)
        box.grid(row=0, column=0, sticky="ew")
        box.columnconfigure(0, weight=1)
        self.folder_var = tk.StringVar()
        ttk.Entry(box, textvariable=self.folder_var, state="readonly").grid(row=0, column=0, sticky="ew")
        ttk.Button(box, text="Choose...", command=self.on_choose_folder, width=12).grid(row=0, column=1, padx=(PAD, 0))
        ttk.Label(box, text="The folder with age3y.exe: the copy of the game you work on, never the Steam install.",
                  style="Muted.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

        info = ttk.LabelFrame(t, text="What the folder holds", padding=PAD)
        info.grid(row=1, column=0, sticky="ew", pady=(PAD * 1.5, 0))
        info.columnconfigure(1, weight=1)
        self.info_vars = {}
        rows = [("exe", "Game"), ("uhc", "Other UHC.dll"), ("dll", "Our dinput8.dll"), ("cfg", "engine-ext.cfg"),
                ("journal", "Changes by this program")]
        for i, (key, label) in enumerate(rows):
            ttk.Label(info, text=label + ":").grid(row=i, column=0, sticky="w", padx=(0, PAD * 2), pady=3)
            v = tk.StringVar(value="-")
            self.info_vars[key] = v
            ttk.Label(info, textvariable=v).grid(row=i, column=1, sticky="w", pady=3)

        dllbox = ttk.LabelFrame(t, text="The DLL", padding=PAD)
        dllbox.grid(row=2, column=0, sticky="ew", pady=(PAD * 1.5, 0))
        dllbox.columnconfigure(1, weight=1)
        ttk.Label(dllbox, text="Release zip:").grid(row=0, column=0, sticky="w", padx=(0, PAD * 2))
        ttk.Entry(dllbox, textvariable=self.zip_path, state="readonly").grid(row=0, column=1, sticky="ew")
        ttk.Button(dllbox, text="Choose...", command=self.on_choose_zip, width=12).grid(row=0, column=2, padx=(PAD, 0))
        self.zip_info = tk.StringVar()
        ttk.Label(dllbox, textvariable=self.zip_info, style="Muted.TLabel").grid(row=1, column=1, columnspan=2,
                                                                                 sticky="w", pady=(4, 0))
        buttons = ttk.Frame(dllbox)
        buttons.grid(row=2, column=0, columnspan=3, sticky="w", pady=(PAD, 0))
        self.b_install = ttk.Button(buttons, text="Install", command=self.on_install, width=14)
        self.b_update = ttk.Button(buttons, text="Update", command=self.on_install, width=14)
        self.b_remove = ttk.Button(buttons, text="Remove", command=self.on_remove_dll, width=14)
        for i, b in enumerate((self.b_install, self.b_update, self.b_remove)):
            b.grid(row=0, column=i, padx=(0 if i == 0 else PAD, 0))
        self.art_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(buttons, text="Also copy the art folder (aura rings, bar ends, progress pie)",
                        variable=self.art_var).grid(row=0, column=3, padx=(PAD * 2, 0))
        self.dll_note = tk.StringVar()
        ttk.Label(dllbox, textvariable=self.dll_note, style="Muted.TLabel", wraplength=self.px(900),
                  justify="left").grid(row=3, column=0, columnspan=3, sticky="w", pady=(PAD, 0))

    # --- Options tab ---------------------------------------------------------------------------------------------

    def build_options(self):
        t = self.tab_options
        t.columnconfigure(1, weight=1)
        t.rowconfigure(1, weight=1)
        top = ttk.Frame(t)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, PAD))
        top.columnconfigure(1, weight=1)
        self.b_recommended = ttk.Button(top, text="Recommended", command=self.on_recommended, width=16)
        self.b_recommended.grid(row=0, column=0, sticky="w")
        rec = ", ".join(f"{e['key']} {e['recommended_args'] or ''}".strip() for e in self.catalog.recommended())
        ttk.Label(top, text=f"Ticks the performance set that changes no game rule: {rec}.",
                  style="Muted.TLabel", wraplength=self.px(640), justify="left").grid(row=0, column=1, sticky="w", padx=PAD)
        self.adv_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Advanced: arguments", variable=self.adv_var,
                        command=self.show_group).grid(row=0, column=2, padx=(PAD, PAD))
        self.b_save = ttk.Button(top, text="Save", command=self.on_save_options, width=12)
        self.b_save.grid(row=0, column=3, sticky="e")

        left = ttk.Frame(t)
        left.grid(row=1, column=0, sticky="ns", padx=(0, PAD))
        left.rowconfigure(0, weight=1)
        self.groups = ttk.Treeview(left, show="tree", selectmode="browse", height=14)
        self.groups.column("#0", width=self.px(210), stretch=False)
        self.groups.grid(row=0, column=0, sticky="ns")
        for g in self.catalog.groups:
            self.groups.insert("", "end", iid=g, text=g)
        self.groups.bind("<<TreeviewSelect>>", lambda e: self.show_group())

        self.keys_frame = ScrollFrame(t)
        self.keys_frame.grid(row=1, column=1, sticky="nsew")
        self.keys_frame.inner.columnconfigure(1, weight=1)
        self.pending_text = tk.StringVar()
        ttk.Label(t, textvariable=self.pending_text, style="Muted.TLabel").grid(row=2, column=0, columnspan=2,
                                                                                sticky="w", pady=(PAD, 0))
        for e in self.catalog.keys:
            self.option_vars[e["key"]] = (tk.BooleanVar(value=False), tk.StringVar(value=""))
        self.dxvk_var = tk.BooleanVar(value=False)
        self.groups.selection_set(self.catalog.groups[0])

    def show_group(self):
        sel = self.groups.selection()
        group = sel[0] if sel else self.catalog.groups[0]
        inner = self.keys_frame.inner
        for w in inner.winfo_children():
            w.destroy()
        ttk.Label(inner, text=group, style="Title.TLabel").grid(row=0, column=0, columnspan=3, sticky="w",
                                                                pady=(0, PAD))
        hand = self.m.cfg().hand_lines() if self.m and self.m.cfg_path.exists() else {}
        row = 1
        wrap = max(self.px(380), self.keys_frame.winfo_width() - self.px(260))
        for e in self.catalog.group(group):
            on, args = self.option_vars[e["key"]]
            by_hand = e["key"].lower() in hand
            cb = ttk.Checkbutton(inner, text=e["key"], variable=on, style="Key.TCheckbutton",
                                 command=self.update_pending)
            cb.grid(row=row, column=0, sticky="nw", padx=(0, PAD * 2), pady=(4, 0))
            if by_hand:
                cb.state(["disabled"])
            tags = []
            if by_hand:
                tags.append("set by hand in the cfg")
            if e.get("simulation") is True:
                tags.append("every player needs the same")
            elif e.get("simulation") is False:
                tags.append("local")
            if e.get("dinput8_only"):
                tags.append("dinput8.dll only")
            ttk.Label(inner, text=e["summary"], wraplength=wrap, justify="left").grid(row=row, column=1, sticky="nw",
                                                                                     pady=(4, 0))
            row += 1
            if tags:
                ttk.Label(inner, text=" · ".join(tags), style="Muted.TLabel").grid(row=row, column=1, sticky="w")
                row += 1
            if self.adv_var.get():
                f = ttk.Frame(inner)
                f.grid(row=row, column=1, sticky="w", pady=(4, 2))
                ttk.Label(f, text="Arguments:", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
                ent = ttk.Entry(f, textvariable=args, width=36)
                ent.grid(row=0, column=1, padx=(PAD, PAD))
                ent.bind("<KeyRelease>", lambda ev: self.update_pending())
                if e["example"]:
                    ttk.Label(f, text="example: " + " | ".join(e["example"])[:70], style="Muted.TLabel").grid(
                        row=0, column=2, sticky="w")
                if by_hand:
                    ent.state(["disabled"])
                row += 1
                if e["description"].strip() != e["summary"].strip():
                    desc = ttk.Label(inner, text=e["description"], wraplength=wrap, justify="left",
                                     style="Muted.TLabel")
                    desc.grid(row=row, column=1, sticky="w", pady=(0, 6))
                    row += 1
            if e["key"] == "rendererOption":
                ttk.Checkbutton(inner, text="Copy the dxvk folder (DXVK's d3d9.dll) next to the exe",
                                variable=self.dxvk_var, command=self.update_pending).grid(
                    row=row, column=1, sticky="w", pady=(2, 0))
                row += 1
                ttk.Label(inner, text="Vulkan also needs the Renderer field in data\\options.xml: a DropDown "
                                      "named OptionRenderer with two <value> lines, DirectX 9 first. Without it the "
                                      "game stays on DirectX 9.", style="Muted.TLabel", wraplength=wrap,
                          justify="left").grid(row=row, column=1, sticky="w", pady=(2, 0))
                row += 1
        self.keys_frame.top()
        self.update_pending()

    def load_options_from_cfg(self):
        for on, args in self.option_vars.values():
            on.set(False)
            args.set("")
        if not self.m or not self.m.cfg_path.exists():
            return
        cfg = self.m.cfg()
        for e in cfg.entries:
            entry = self.catalog.get(e.key)
            if entry:
                on, args = self.option_vars[entry["key"]]
                on.set(True)
                if not e.packs:
                    args.set(e.args)
        for key in cfg.hand_lines():
            entry = self.catalog.get(key)
            if entry:
                self.option_vars[entry["key"]][0].set(True)

    def option_choices(self):
        """{key: (on, args)} that differ from the cfg's block."""
        if not self.m:
            return {}
        cfg = self.m.cfg() if self.m.cfg_path.exists() else None
        hand = cfg.hand_lines() if cfg else {}
        out = {}
        for key, (on, args) in self.option_vars.items():
            if key.lower() in hand:
                continue
            mine = [e for e in cfg.find(key) if not e.packs] if cfg else []
            any_line = cfg.find(key) if cfg else []
            now_on = bool(mine) or bool(any_line)
            now_args = mine[0].args if mine else ""
            want_on, want_args = on.get(), " ".join(args.get().split())
            if want_on != now_on or (want_on and mine and want_args != now_args) or (want_on and not mine and want_args):
                out[key] = (want_on, want_args)
        return out

    def update_pending(self):
        n = len(self.option_choices())
        extra = " The dxvk folder will be copied." if self.dxvk_var.get() and self.m and not \
            (self.m.folder / "dxvk" / "d3d9.dll").exists() else ""
        self.pending_text.set(f"{n} unsaved change(s).{extra} Save writes them to engine-ext\\engine-ext.cfg." if n or extra
                              else "No unsaved changes.")
        for g in self.catalog.groups:
            count = sum(1 for e in self.catalog.group(g) if self.option_vars[e["key"]][0].get())
            self.groups.item(g, text=f"{g}  ({count} on)" if count else g)

    # --- Packs tab -----------------------------------------------------------------------------------------------

    def build_packs(self):
        t = self.tab_packs
        t.columnconfigure(0, weight=3)
        t.columnconfigure(1, weight=2)
        t.rowconfigure(0, weight=1)
        left = ttk.Frame(t)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, PAD))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        cols = ("status", "size", "keys")
        self.pack_tree = ttk.Treeview(left, columns=cols, show="tree headings", selectmode="browse")
        self.pack_tree.heading("#0", text="Pack", anchor="w")
        self.pack_tree.heading("status", text="Status", anchor="w")
        self.pack_tree.heading("size", text="Size", anchor="e")
        self.pack_tree.heading("keys", text="Keys it needs", anchor="w")
        self.pack_tree.column("#0", width=self.px(200), stretch=True)
        self.pack_tree.column("status", width=self.px(95), stretch=False)
        self.pack_tree.column("size", width=self.px(70), stretch=False, anchor="e")
        self.pack_tree.column("keys", width=self.px(190), stretch=True)
        sb = ttk.Scrollbar(left, orient="vertical", command=self.pack_tree.yview)
        self.pack_tree.configure(yscrollcommand=sb.set)
        self.pack_tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        for st, colour in STATUS_COLOURS.items():
            self.pack_tree.tag_configure(st, foreground=colour)
        self.pack_tree.bind("<<TreeviewSelect>>", lambda e: self.show_pack())
        below = ttk.Frame(left)
        below.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(PAD, 0))
        self.b_check = ttk.Button(below, text="Check again", command=self.refresh_packs, width=14)
        self.b_check.grid(row=0, column=0, sticky="w")
        self.packs_note = tk.StringVar()
        ttk.Label(below, textvariable=self.packs_note, style="Muted.TLabel").grid(row=0, column=1, sticky="w",
                                                                                 padx=PAD)

        self.pack_box = ttk.LabelFrame(t, text="Pack", padding=PAD)
        self.pack_box.grid(row=0, column=1, sticky="nsew")
        self.pack_box.columnconfigure(0, weight=1)
        self.pack_box.rowconfigure(1, weight=1)
        self.pack_head = ttk.Frame(self.pack_box)
        self.pack_head.grid(row=0, column=0, sticky="ew")
        self.pack_head.columnconfigure(0, weight=1)
        self.pack_form = ScrollFrame(self.pack_box)
        self.pack_form.grid(row=1, column=0, sticky="nsew", pady=(PAD, 0))
        self.pack_form.inner.columnconfigure(1, weight=1)
        buttons = ttk.Frame(self.pack_box)
        buttons.grid(row=2, column=0, sticky="ew", pady=(PAD, 0))
        self.b_apply = ttk.Button(buttons, text="Apply", command=self.on_apply_pack, width=12)
        self.b_unapply = ttk.Button(buttons, text="Remove", command=self.on_remove_pack, width=12)
        self.b_download = ttk.Button(buttons, text="Download", width=12, state="disabled")
        self.b_apply.grid(row=0, column=0)
        self.b_unapply.grid(row=0, column=1, padx=(PAD, 0))
        self.b_download.grid(row=0, column=2, padx=(PAD, 0))
        self.form_vars = {}

    def show_pack(self):
        for w in self.pack_head.winfo_children() + self.pack_form.inner.winfo_children():
            w.destroy()
        sel = self.pack_tree.selection()
        if not sel or not self.m or sel[0] not in self.m.packs:
            ttk.Label(self.pack_head, text="Choose a pack in the list.", style="Muted.TLabel").grid(row=0, column=0,
                                                                                                sticky="w")
            for b in (self.b_apply, self.b_unapply):
                b.state(["disabled"])
            return
        p = self.m.packs[sel[0]]
        status = self.pack_status.get(p.name, "checking...")
        self.pack_box.configure(text=p.title)
        ttk.Label(self.pack_head, text=p.description, wraplength=self.px(380), justify="left").grid(row=0, column=0, sticky="w")
        facts = [f"Status: {status}", f"Size: {human_size(p.size())}"]
        if p.depends:
            facts.append("Uses the files of: " + ", ".join(self.m.packs[d].title if d in self.m.packs else d
                                                          for d in p.depends))
        keys = sorted({k for k, _, _ in p.keys(every=True)})
        facts.append("Keys: " + (", ".join(keys) if keys else "none"))
        ttk.Label(self.pack_head, text="\n".join(facts), style="Muted.TLabel", justify="left").grid(
            row=1, column=0, sticky="w", pady=(6, 0))
        if p.meta.get("notes"):
            ttk.Label(self.pack_head, text=p.meta["notes"], style="Muted.TLabel", wraplength=self.px(380),
                      justify="left").grid(row=2, column=0, sticky="w", pady=(6, 0))
        inner = self.pack_form.inner
        self.form_vars = {}
        if p.external:
            ttk.Label(inner, text=f"Console only: it needs {p.external}. Its README.txt says how to run it.",
                      wraplength=self.px(380), justify="left").grid(row=0, column=0, columnspan=2, sticky="w")
        elif not p.options:
            ttk.Label(inner, text="This pack has no options.", style="Muted.TLabel").grid(row=0, column=0,
                                                                                    sticky="w")
        else:
            ttk.Label(inner, text="Options", style="Title.TLabel").grid(row=0, column=0, columnspan=2, sticky="w",
                                                                        pady=(0, 4))
        used = self.m.applied_values(p.name)
        locked = p.backup_present(self.m.folder)
        row = 1
        if locked and p.options:
            ttk.Label(inner, text="Applied" + (" with these options" if used is not None else " (not by this program)")
                      + ". To change them, remove the pack and apply it again.", style="Muted.TLabel",
                      wraplength=self.px(360), justify="left").grid(row=row, column=0, columnspan=3, sticky="w",
                                                                    pady=(0, 4))
            row += 1
        for o in [] if p.external else p.options:
            if used is not None and o["name"] in used:
                o = dict(o, default=used[o["name"]])
            if o["type"] == "flag":
                v = tk.BooleanVar(value=bool(o.get("default")))
                ttk.Checkbutton(inner, text=o["label"], variable=v).grid(row=row, column=0, columnspan=2,
                                                                         sticky="w", pady=(4, 0))
            else:
                ttk.Label(inner, text=o["label"] + ":").grid(row=row, column=0, sticky="w", pady=(4, 0),
                                                             padx=(0, PAD))
                default = o.get("default")
                v = tk.StringVar(value="" if default is None else str(default))
                if o["type"] == "choice":
                    w = ttk.Combobox(inner, textvariable=v, values=o["choices"], state="readonly", width=12)
                elif o["type"] in ("number", "integer"):
                    lo, hi = o.get("min", 0), o.get("max", 100000)
                    w = ttk.Spinbox(inner, textvariable=v, from_=lo, to=hi, width=10,
                                    increment=1 if o["type"] == "integer" else 5)
                else:
                    w = ttk.Entry(inner, textvariable=v, width=24)
                w.grid(row=row, column=1, sticky="w", pady=(4, 0))
                if o["type"] == "folder":
                    ttk.Button(inner, text="Browse...", width=10,
                               command=lambda var=v: var.set(filedialog.askdirectory() or var.get())).grid(
                        row=row, column=2, sticky="w", padx=(PAD, 0), pady=(4, 0))
            self.form_vars[o["name"]] = (o, v)
            if locked:
                for w in inner.grid_slaves(row=row):
                    if isinstance(w, (ttk.Entry, ttk.Checkbutton, ttk.Combobox, ttk.Spinbox, ttk.Button)):
                        w.state(["disabled"])
            row += 1
            hint = o.get("help", "")
            if o["type"] in ("number", "integer") and (o.get("min") is not None or o.get("max") is not None):
                lo, hi = o.get("min"), o.get("max")
                hint += (f" Above {lo}" if o.get("min_exclusive") else f" From {lo}") + \
                        (f", up to {hi}." if hi is not None else ", no upper limit.")
            if o.get("test_only"):
                hint += " For a test copy, not for a release."
            ttk.Label(inner, text=hint.strip(), style="Muted.TLabel", wraplength=self.px(360), justify="left").grid(
                row=row, column=0, columnspan=3, sticky="w", padx=(18 if o["type"] == "flag" else 0, 0))
            row += 1
        applied = status in ("applied", "partial") or status.startswith("in ")
        free = not self.busy and not self.running
        self.b_apply.state(["!disabled"] if not applied and not p.external and free else ["disabled"])
        self.b_unapply.state(["!disabled"] if p.backup_present(self.m.folder) and free else ["disabled"])
        self.pack_form.top()

    def form_values(self):
        out = {}
        for name, (o, v) in self.form_vars.items():
            val = v.get()
            if o["type"] == "flag":
                out[name] = bool(val)
            else:
                out[name] = val.strip() or None
        return out

    # --- refreshing ----------------------------------------------------------------------------------------------

    def set_folder(self, folder):
        self.m = managermod.Manager(folder, self.packs_root, self.journal_base, log=self.log)
        self.folder_var.set(str(self.m.folder))
        self.steam_ok.set(False)
        self.pack_status = {}
        self.log(f"folder: {self.m.folder}")
        self.load_options_from_cfg()
        self.show_group()
        self.refresh_all()
        self.refresh_packs()

    def refresh_all(self):
        self.refresh_game()
        self.refresh_warnings()
        self.update_pending()
        self.fill_pack_tree()
        n = len(self.m.journal.entries) if self.m else 0
        self.journal_text.set(f"{n} change{'s' if n != 1 else ''} recorded" if n else "No changes recorded.")
        self.restore_button.state(["!disabled"] if n and not self.busy and not self.running else ["disabled"])

    def refresh_game(self):
        v = self.info_vars
        zip_ok = pathlib.Path(self.zip_path.get()).is_file() if self.zip_path.get() else False
        zip_version = None
        if zip_ok:
            try:
                r = dll.Release(self.zip_path.get())
                zip_version = r.version
                r.close()
                self.zip_info.set(f"dinput8.dll {zip_version} in this zip (its beside-another-dll folder)")
            except (ValueError, OSError) as e:
                self.zip_info.set(f"not a release zip: {e}")
                zip_ok = False
        else:
            self.zip_info.set("Choose a release zip (UHC-<version>.zip).")
        if not self.m:
            for k in v:
                v[k].set("-")
            v["exe"].set("No folder chosen.")
            for b in (self.b_install, self.b_update, self.b_remove, self.b_recommended, self.b_save):
                b.state(["disabled"])
            self.dll_note.set("")
            return
        g = self.m.game.refresh()
        self.running = bool(g.running())
        if not g.is_game:
            v["exe"].set("No age3y.exe in this folder: choose the game folder.")
        else:
            kind = {"stock": "the Steam exe, unchanged", "loader": "an exe with a UHC.dll loader",
                    "other": "a changed exe"}.get(g.exe_kind(), "")
            v["exe"].set(f"age3y.exe found ({kind})")
        if g.other_uhc:
            info = g.other_uhc_info
            name = f"{info.get('ProductName', '')} {info.get('FileVersion', '')}".strip()
            name = name or "no version information"
            v["uhc"].set(f"uhc.dll ({name}): left as it is")
        else:
            v["uhc"].set("none")
        state = g.dinput8_state
        if state == "none":
            v["dll"].set("not installed")
        elif state == "ours":
            newer = zip_version and zip_version != g.dinput8_version and \
                [int(x) for x in zip_version.split(".")] > [int(x) for x in (g.dinput8_version or "0.0.0").split(".")]
            v["dll"].set(f"version {g.dinput8_version} installed" + (f"; {zip_version} is in the zip: Update"
                                                                        if newer else ""))
        else:
            target = g.foreign_target()
            v["dll"].set(f"another dinput8.dll ({g.dinput8_info.get('ProductName') or 'unknown'})" +
                         (f", it loads {target}" if target else ""))
        if g.cfg.exists():
            c = self.m.cfg()
            v["cfg"].set(f"present: {len(c.entries)} line(s) by this program, {len(c.hand_lines())} set by hand")
        else:
            v["cfg"].set("not there yet (Install puts the template there)")
        n = len(self.m.journal.entries)
        v["journal"].set(f"{n} recorded (Restore everything undoes them, the last first)" if n else "none")
        ok = g.is_game and zip_ok and not self.busy and not self.running
        self.b_install.state(["!disabled"] if ok and state != "ours" else ["disabled"])
        self.b_update.state(["!disabled"] if ok and state == "ours" and zip_version != g.dinput8_version
                            else ["disabled"])
        self.b_remove.state(["!disabled"] if g.is_game and state == "ours" and not self.busy and not self.running
                            else ["disabled"])
        cfg_ok = g.cfg.exists() and not self.busy and not self.running
        self.b_recommended.state(["!disabled"] if cfg_ok else ["disabled"])
        self.b_save.state(["!disabled"] if cfg_ok else ["disabled"])
        if state == "foreign":
            target = g.foreign_target()
            self.dll_note.set("Install replaces that dinput8.dll (a copy is kept for Restore everything)."
                              + (f" To keep what it loads, turn on preloadDll {target} in Options." if target
                                 else " If it loaded a DLL of the mod, name it with preloadDll in Options."))
        elif state == "none" and g.is_game:
            self.dll_note.set("Install copies dinput8.dll next to the exe and the template engine-ext\\engine-ext.cfg "
                              "(every key off). The other UHC.dll and its cfg are not touched.")
        else:
            self.dll_note.set("")

    def refresh_warnings(self):
        texts = []
        steam = False
        if self.m:
            g = self.m.game
            if g.running():
                texts.append("The game is running from this folder. Close it, then press Check again: nothing can be "
                             "changed while the game keeps its files in use.")
            if g.under_steamapps:
                steam = True
                texts.append("This folder is inside steamapps: it looks like the Steam install. Work on a copy of the "
                             "game. Steam may also put its own files back over the changes.")
        if texts:
            self.warn_text.set("\n".join(texts))
            self.warn_bar.grid()
            if steam:
                self.steam_check.grid()
            else:
                self.steam_check.grid_remove()
        else:
            self.warn_bar.grid_remove()

    def fill_pack_tree(self):
        tree = self.pack_tree
        sel = tree.selection()
        tree.delete(*tree.get_children())
        if not self.m:
            self.packs_note.set("Choose the game folder first.")
            return
        counts = {}
        for name, p in self.m.packs.items():
            st = self.pack_status.get(name, "checking...")
            counts[st] = counts.get(st, 0) + 1
            keys = sorted({k for k, _, _ in p.keys(every=True)})
            tree.insert("", "end", iid=name, text=p.title, values=(st, human_size(p.size()),
                                                                   "    " + (", ".join(keys) if keys else "-")),
                        tags=(st if st in STATUS_COLOURS else "included",))
        if sel and sel[0] in self.m.packs:
            tree.selection_set(sel[0])
            tree.see(sel[0])
        self.packs_note.set(", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + ".")

    def refresh_packs(self, names=None):
        if not self.m:
            return
        m = self.m
        names = list(names or m.packs)

        def work():
            out = {}
            for n in names:
                try:
                    out[n] = m.pack_status(n)[0]
                except Exception:
                    out[n] = "unknown"
                self.tasks.put(("call", lambda n=n, st=out[n]: self._set_status(n, st)))
            return out

        self.run("checking the packs", work, lambda r: self.show_pack())

    def _set_status(self, name, st):
        self.pack_status[name] = st
        if self.pack_tree.exists(name):
            self.pack_tree.set(name, "status", st)
            self.pack_tree.item(name, tags=(st if st in STATUS_COLOURS else "included",))

    # --- actions -------------------------------------------------------------------------------------------------

    def on_steam_ok(self):
        if self.m:
            self.m.steamapps_confirmed = self.steam_ok.get()
            self.log("steamapps: confirmed by the modder" if self.steam_ok.get() else "steamapps: not confirmed")

    def on_choose_folder(self):
        d = filedialog.askdirectory(title="The game folder (with age3y.exe)")
        if d:
            self.set_folder(d)

    def on_choose_zip(self):
        f = filedialog.askopenfilename(title="A release zip", filetypes=[("Release zip", "UHC-*.zip"), ("Zip", "*.zip")])
        if f:
            self.zip_path.set(f)
            self.refresh_all()

    def on_install(self):
        art, zip_path = self.art_var.get(), self.zip_path.get()  # tk values are read here, never in the worker
        self.run("installing the DLL", lambda: self.m.install_dll(zip_path, art=art),
                 lambda r: self.load_options_from_cfg() if not isinstance(r, Exception) else None)

    def on_remove_dll(self):
        self.run("removing the DLL", self.m.remove_dll)

    def on_recommended(self):
        for e in self.catalog.recommended():
            on, args = self.option_vars[e["key"]]
            on.set(True)
            args.set(e["recommended_args"] or "")
        self.groups.selection_set("Performance")
        self.show_group()
        self.log("Recommended: " + ", ".join(e["key"] for e in self.catalog.recommended()) + " ticked; Save writes them")

    def on_save_options(self):
        choices = self.option_choices()
        dxvk = self.dxvk_var.get() and not (self.m.folder / "dxvk" / "d3d9.dll").exists()
        zip_path = self.zip_path.get()

        def work():
            out = self.m.save_options(choices) if choices else ([], [])
            if dxvk:
                self.m.install_dxvk(zip_path)
            return out

        def done(r):
            if isinstance(r, Exception):
                return
            removed, added = r
            self.log(f"saved: {len(added)} line(s) added, {len(removed)} removed" if added or removed
                     else "saved: nothing changed in the cfg")
            self.load_options_from_cfg()
            self.show_group()

        self.run("saving the options", work, done)

    def on_apply_pack(self):
        sel = self.pack_tree.selection()
        if not sel:
            return
        name, values = sel[0], self.form_values()
        problems = self.m.packs[name].validate(values)
        if problems:
            self.show_error(f"{self.m.packs[name].title}: " + "; ".join(problems))
            return
        touched = [name] + list(self.m.packs[name].conflicts)
        self.run(f"applying {self.m.packs[name].title}", lambda: self.m.apply_pack(name, values),
                 lambda r: (self.load_options_from_cfg(), self.refresh_packs(touched)))

    def on_remove_pack(self):
        sel = self.pack_tree.selection()
        if not sel:
            return
        name = sel[0]
        self.run(f"removing {self.m.packs[name].title}", lambda: self.m.remove_pack(name),
                 lambda r: (self.load_options_from_cfg(), self.refresh_packs([name])))

    def on_restore_all(self, confirm=True):
        if confirm and not messagebox.askyesno(TITLE, "Undo every change this program made to this folder, the last "
                                                      "first?"):
            return
        self.run("restoring everything", self.m.restore_everything,
                 lambda r: (self.load_options_from_cfg(), self.show_group(), self.refresh_packs()))


def set_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def make_root(scale=None):
    set_dpi_awareness()
    root = tk.Tk()
    if scale:
        root.tk.call("tk", "scaling", scale * 96 / 72)
    s = root.tk.call("tk", "scaling") * 72 / 96
    root.geometry(f"{int(1100 * s)}x{int(700 * s)}")
    root.minsize(int(900 * s), int(580 * s))
    return root


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    folder = argv[0] if argv and not argv[0].startswith("--") else None
    root = make_root()
    App(root, folder)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
