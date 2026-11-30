"""Drives the window from code (no mouse): a list of steps, and a PNG of the window where a step says so.

    EngineExtManager --drive <steps.txt> <out folder> [--journal DIR] [--packs DIR] [--scale S] [--theme T]
    python -I tools/modder-tool/screenshots.py <out folder> <steps.txt> [...]   (the same, from the source code)

Steps, one per line ("#" comments); every step waits for the window's work to finish first:
    online                     look for the latest release (Check online)
    offline <zip>              use an offline zip (or a release zip) as with "Use a zip..."
    folder <path>              choose the game folder
    zip <path>                 a release zip for the DLL
    tab game|options|packs
    install | update | remove-dll
    recommended | save | advanced on|off | group <name> | option <key> on|off [arguments]
    art on|off                 the art check box, as the modder would click it
    dxvk on|off                the Vulkan group's "Copy the dxvk folder" box
    pack <name>                select a pack in the list
    form <option> <value>      set a field of the selected pack's form
    apply | unapply | download the Apply / Remove / Download buttons (on the ticked packs, else the selected rows)
    tick <a,b,...>             tick exactly these packs (as clicks in the tick column would)
    tick-all | tick-none | tick-new   the Select all / Select none / Not downloaded buttons
    select <a,b,...>           select these rows (Ctrl+click), the last one's form shown
    space                      the space bar on the list: toggles the ticks of the selected rows
    confirm ok|cancel|later    a button of the confirmation window (later: the pack offer's "Save only")
    close                      close the confirmation or the summary
    during <regex> <file.png>  right after an action, without waiting for it: wait until the progress line (or
                               the line at the bottom: "Checking GitHub...", or the update bar) matches, then save
                               the window
    update-now                 the update bar's Update now (without waiting: "during" shows its progress); when the
                               new exe's window is open, this one closes and the steps end
    update-later | update-skip the update bar's Later (or Dismiss, Close) and Skip this version
    dll-line update|later      the update bar's line about the game's older dinput8.dll
    recheck                    the check for a newer release that runs every few hours, now
    search <words>             type in the Options tab's search box (its 150 ms wait included); prints the results
    search-esc                 Esc in that box (it clears it: the group again)
    ctrl-f                     Ctrl+F (the Options tab, its search box focused); prints where the focus went
    pack-search <words>        type in the Packs tab's search box; prints the packs shown and the tick counter
    cancel                     the Cancel button of a running batch (without waiting for it)
    theme system|light|dark    the Theme choice at the bottom right (as the modder picks it; not saved here)
    theme-open | theme-close   open or close the Theme list (a shot shows it open)
    error <text>               show the error bar with "Try again", as when GitHub cannot be reached
    restore-ask                Restore everything with its confirmation (then "confirm ok" or "confirm cancel")
    link <text>                press the first link whose text starts with <text> (the window and its dialog);
                               the page is not opened, its address goes to the log
    focus-link <text>          give that link the keyboard focus (it shows underlined, as under the mouse)
    restore                    Restore everything (no confirmation box)
    steam-ok                   tick "I understand"
    shot <file.png>            save the window (with the confirmation or the summary on it, when one is open)
    wait <seconds>
    expect-log <text>          stop with exit code 1 unless the log holds that text
    expect-cfg <text>          exit code 1 unless the folder's engine-ext.cfg holds that text
    size minimum|default       the window at its minimum or its default size (in this screen's pixels)
"""
import pathlib
import re
import sys
import time

from . import app as appmod, capture


def settle(a, extra=0.3):
    root = a.root
    end = time.time() + 1800
    while time.time() < end and not a.exited:
        root.update()
        if not a.busy and not a.connecting and not a.rechecking and a.tasks.empty():
            break
        time.sleep(0.05)
    t = time.time() + extra
    while time.time() < t and not a.exited:
        root.update()
        time.sleep(0.02)


def typed(a, var, text):
    """Sets a search box's text and lets its 150 ms wait run out."""
    var.set(text)
    end = time.time() + 0.45
    while time.time() < end:
        a.root.update()
        time.sleep(0.02)


def find_link(a, text):
    """The first link (a label with a url) whose text starts with `text`, in the dialog first, then the window."""
    tops = ([a.dialog] if a.dialog is not None else []) + [a.root]
    for top in tops:
        todo = [top]
        while todo:
            w = todo.pop(0)
            if getattr(w, "url", None) and str(w.cget("text")).startswith(text):
                return w
            todo += w.winfo_children()
    return None


def main(argv):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    steps_file, out = pathlib.Path(argv[0]), pathlib.Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    steps = [l.strip() for l in steps_file.read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.strip().startswith("#")]
    scale = float(opt("--scale")) if opt("--scale") else None
    root = appmod.make_root(scale)
    root.geometry("+40+40")
    a = appmod.App(root, None, packs_root=opt("--packs", appmod.DEFAULT_PACKS), journal_base=opt("--journal"),
                   online=False, remember=False, theme=opt("--theme", "light"), open_links=False)
    appmod.close_splash()
    settle(a, 1.0)
    code = 0
    for step in steps:
        cmd, _, rest = step.partition(" ")
        if cmd not in ("during", "cancel"):
            settle(a)
        if a.exited:
            print("the window closed for the update: the steps end here", flush=True)
            return code
        print("step:", step, flush=True)
        if cmd == "online":
            a.connect()
        elif cmd == "offline":
            a.use_zip(rest)
        elif cmd == "folder":
            a.set_folder(rest)
        elif cmd == "zip":
            a.zip_path.set(rest)
            a.refresh_all()
        elif cmd == "tab":
            a.nb.select({"game": 0, "options": 1, "packs": 2}[rest])
        elif cmd == "install":
            a.b_install.invoke()
        elif cmd == "update":
            a.b_update.invoke()
        elif cmd == "remove-dll":
            a.b_remove.invoke()
        elif cmd == "recommended":
            a.b_recommended.invoke()
        elif cmd == "save":
            a.b_save.invoke()
        elif cmd == "advanced":
            a.adv_var.set(rest == "on")
            a.show_keys()
        elif cmd == "group":
            a.groups.selection_set(rest)
            a.groups.see(rest)
            root.update()
            a.show_group()
        elif cmd == "option":
            key, _, rest2 = rest.partition(" ")
            state, _, args = rest2.partition(" ")
            a.option_vars[key][0].set(state == "on")
            if args:
                a.option_vars[key][1].set(args)
            a.update_pending()
            a.show_keys()  # the rows as they are: the group, or the search results
        elif cmd == "dxvk":
            a.dxvk_var.set(rest == "on")
            a.update_pending()
        elif cmd == "art":
            a.art_var.set(rest == "on")
            a.on_art_toggle()
        elif cmd == "pack":
            a.pack_tree.selection_set(rest)
            a.pack_tree.see(rest)
            root.update()
            a.show_pack()
        elif cmd == "form":
            name, _, value = rest.partition(" ")
            o, v = a.form_vars[name]
            v.set(value.lower() in ("1", "on", "true", "yes") if o["type"] == "flag" else value)
        elif cmd == "tick":
            a.tick_set(rest.split(","))
        elif cmd in ("tick-all", "tick-none", "tick-new"):
            {"tick-all": a.b_tick_all, "tick-none": a.b_tick_none, "tick-new": a.b_tick_new}[cmd].invoke()
        elif cmd == "select":
            names = rest.split(",")
            a.pack_tree.selection_set(names)
            a.pack_tree.focus(names[-1])
            a.pack_tree.see(names[-1])
            root.update()
            a.show_pack()
        elif cmd == "space":
            a.toggle_ticks(a.pack_tree.selection())
        elif cmd == "download":
            a.b_download.invoke()
        elif cmd == "confirm":
            {"ok": a.confirm_ok, "later": getattr(a, "confirm_later", None)}.get(rest, a.confirm_cancel).invoke()
        elif cmd == "close":
            a.close_dialog()
        elif cmd == "during":
            pattern, _, name = rest.rpartition(" ")
            end = time.time() + 900
            while time.time() < end and not re.search(pattern, a.progress_text.get() + " | " + a.net_text.get()
                                                      + " | " + a.update_text.get()):
                root.update()
                time.sleep(0.02)
            for _ in range(5):
                root.update()
            w, h = capture.window_png(root.winfo_id(), str(out / name))
            print(f"  saved {name} ({w}x{h}) at: {a.progress_text.get() or a.net_text.get()}", flush=True)
        elif cmd == "cancel":
            a.b_cancel.invoke()
        elif cmd == "update-now":
            a.b_update_now.invoke()
        elif cmd == "update-later":
            a.b_update_later.invoke()
        elif cmd == "update-skip":
            a.b_update_skip.invoke()
        elif cmd == "dll-line":
            (a.b_dll_line if rest == "update" else a.b_dll_line_later).invoke()
        elif cmd == "recheck":
            a.recheck()
        elif cmd == "search":
            typed(a, a.search_var, rest)
            r = a.search_results or []
            counts = {a.groups.item(g, "text") for g in a.catalog.groups if a.groups.item(g, "text") != g}
            print(f"  {len(r)} result(s): {', '.join(k['key'] for k in r[:8])}; groups: {sorted(counts)}", flush=True)
        elif cmd == "search-esc":
            a.search_entry.focus_force()
            root.update()
            a.search_entry.event_generate("<Escape>")
            typed(a, a.search_var, a.search_var.get())
            print(f"  box: \"{a.search_var.get()}\", search view: {a.search_view}", flush=True)
        elif cmd == "ctrl-f":
            root.focus_force()
            root.update()
            (root.focus_get() or a.nb).event_generate("<Control-f>")
            root.update()
            print(f"  tab {a.nb.index('current')}, focus on the search box: {root.focus_get() is a.search_entry}",
                  flush=True)
        elif cmd == "pack-search":
            typed(a, a.pack_search_var, rest)
            print(f"  shown: {list(a.pack_tree.get_children())}; {a.tick_text.get()}", flush=True)
        elif cmd == "theme":
            a.theme_var.set(appmod.thememod.LABELS[rest])
            a.on_theme(appmod.thememod.LABELS[rest])
        elif cmd == "theme-open":
            a.theme_box.focus_set()
            root.tk.call("ttk::combobox::Post", str(a.theme_box))
        elif cmd == "theme-close":
            root.tk.call("ttk::combobox::Unpost", str(a.theme_box))
        elif cmd in ("link", "focus-link"):
            found = find_link(a, rest)
            if found is None:
                print(f"  NO LINK: {rest}", flush=True)
                code = 1
            elif cmd == "link":  # as the keyboard does it: the focus, then Enter
                found.focus_force()
                root.update()
                found.event_generate("<Return>")
            else:
                found.focus_force()
                found.event_generate("<FocusIn>")
        elif cmd == "error":
            a.show_error(rest, retry=True)
        elif cmd == "restore-ask":
            a.on_restore_all(confirm=True)
        elif cmd == "apply":
            a.b_apply.invoke()
        elif cmd == "unapply":
            a.b_unapply.invoke()
        elif cmd == "restore":
            a.on_restore_all(confirm=False)
        elif cmd == "steam-ok":
            a.steam_check.invoke()
        elif cmd == "shot":
            settle(a, 0.6)
            over = [a.dialog.winfo_id()] if a.dialog is not None else []
            pd = str(root.tk.call("ttk::combobox::PopdownWindow", str(a.theme_box)))
            if int(root.tk.call("winfo", "ismapped", pd)):  # the Theme list, open
                over.append(int(str(root.tk.call("winfo", "id", pd)), 0))
            w, h = capture.window_png(root.winfo_id(), str(out / rest), over)
            print(f"  saved {rest} ({w}x{h})", flush=True)
        elif cmd == "wait":
            settle(a, float(rest))
        elif cmd == "size":
            sc = root.tk.call("tk", "scaling") * 72 / 96
            w, h = {"minimum": (900, 580), "default": (1100, 700)}[rest]
            root.geometry(f"{int(w * sc)}x{int(h * sc)}")
            settle(a, 0.6)
        elif cmd == "expect-cfg":
            settle(a)
            cfg = a.m.cfg_path.read_text(encoding="utf-8", errors="replace") if a.m and a.m.cfg_path.exists() else ""
            if rest not in cfg:
                print(f"  NOT IN THE CFG: {rest}", flush=True)
                code = 1
            else:
                print(f"  the cfg holds: {rest}", flush=True)
        elif cmd == "expect-log":
            settle(a)
            text = a.log_text.get("1.0", "end")
            if rest not in text:
                print(f"  NOT IN THE LOG: {rest}", flush=True)
                code = 1
        else:
            raise SystemExit(f"unknown step: {step}")
    settle(a)
    if a.exited:
        print("the window closed for the update", flush=True)
        return code
    print("--- the window's log ---")
    print(a.log_text.get("1.0", "end").rstrip())
    root.destroy()
    return code
