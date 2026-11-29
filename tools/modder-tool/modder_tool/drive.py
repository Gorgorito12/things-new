"""Drives the window from code (no mouse): a list of steps, and a PNG of the window where a step says so.

    EngineExtManager --drive <steps.txt> <out folder> [--journal DIR] [--packs DIR] [--scale S]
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
    pack <name>                select a pack in the list
    form <option> <value>      set a field of the selected pack's form
    apply | unapply            the pack's Apply / Remove buttons
    restore                    Restore everything (no confirmation box)
    steam-ok                   tick "I understand"
    shot <file.png>            save the window
    wait <seconds>
    expect-log <text>          stop with exit code 1 unless the log holds that text
"""
import pathlib
import sys
import time

from . import app as appmod, capture


def settle(a, extra=0.3):
    root = a.root
    end = time.time() + 1800
    while time.time() < end:
        root.update()
        if not a.busy and a.tasks.empty():
            break
        time.sleep(0.05)
    t = time.time() + extra
    while time.time() < t:
        root.update()
        time.sleep(0.02)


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
                   online=False)
    settle(a, 1.0)
    code = 0
    for step in steps:
        cmd, _, rest = step.partition(" ")
        settle(a)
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
            a.show_group()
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
            a.show_group()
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
            w, h = capture.window_png(root.winfo_id(), str(out / rest))
            print(f"  saved {rest} ({w}x{h})", flush=True)
        elif cmd == "wait":
            settle(a, float(rest))
        elif cmd == "expect-log":
            settle(a)
            text = a.log_text.get("1.0", "end")
            if rest not in text:
                print(f"  NOT IN THE LOG: {rest}", flush=True)
                code = 1
        else:
            raise SystemExit(f"unknown step: {step}")
    settle(a)
    print("--- the window's log ---")
    print(a.log_text.get("1.0", "end").rstrip())
    root.destroy()
    return code
