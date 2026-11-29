"""Drives the window from code (no mouse) and saves a PNG of each state, through PrintWindow.

    python -I tools/modder-tool/screenshots.py <out folder> <script> [--scale 1.0] [args...]

<script> is a list of steps, one per line ("#" comments):
    folder <path>              choose the game folder
    zip <path>                 choose the release zip
    tab game|options|packs
    install | update | remove-dll
    recommended | save | advanced on|off | group <name>
    pack <name>                select a pack in the list
    form <option> <value>      set a field of the selected pack's form
    apply | unapply            the pack's Apply / Remove buttons
    restore                    Restore everything (no confirmation box)
    steam-ok                   tick "I understand"
    shot <file.png>            save the window
    wait <seconds>
Every step waits for the window's work to finish first.
"""
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from modder_tool import app as appmod, capture  # noqa: E402


def settle(a, extra=0.3):
    root = a.root
    end = time.time() + 600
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
    out = pathlib.Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    steps = [l.strip() for l in pathlib.Path(argv[1]).read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.strip().startswith("#")]
    scale = float(argv[argv.index("--scale") + 1]) if "--scale" in argv else None
    journal = argv[argv.index("--journal") + 1] if "--journal" in argv else None
    packs = argv[argv.index("--packs") + 1] if "--packs" in argv else appmod.DEFAULT_PACKS
    root = appmod.make_root(scale)
    root.geometry("+40+40")
    a = appmod.App(root, None, packs_root=packs, journal_base=journal)
    settle(a, 1.0)
    for step in steps:
        cmd, _, rest = step.partition(" ")
        settle(a)
        print("step:", step, flush=True)
        if cmd == "folder":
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
        else:
            raise SystemExit(f"unknown step: {step}")
    settle(a)
    root.destroy()


if __name__ == "__main__":
    main(sys.argv[1:])
