"""Engine Ext Manager.

    python -m modder_tool                          the window
    python -m modder_tool <folder> status          what the folder holds, the packs' status
    python -m modder_tool <folder> install <zip>   our dinput8.dll from a release zip (beside-another-dll)
    python -m modder_tool <folder> remove-dll
    python -m modder_tool <folder> recommended     the Recommended options
    python -m modder_tool <folder> option <key> on|off [args...]
    python -m modder_tool <folder> apply <pack> [name=value ...]
    python -m modder_tool <folder> remove <pack>
    python -m modder_tool <folder> restore-all     Restore everything
Options: --packs <folder> (default: the repository's wol-fixes), --yes-steamapps (confirm a folder under steamapps).
"""
import pathlib
import sys

from . import manager as managermod

DEFAULT_PACKS = pathlib.Path(__file__).resolve().parents[3] / "wol-fixes"


def main(argv):
    if not argv:
        from . import app
        return app.main()
    packs = DEFAULT_PACKS
    if "--packs" in argv:
        i = argv.index("--packs")
        packs = pathlib.Path(argv[i + 1])
        del argv[i:i + 2]
    yes = "--yes-steamapps" in argv
    argv = [a for a in argv if a != "--yes-steamapps"]
    if len(argv) < 2:
        print(__doc__)
        return 2
    folder, cmd, rest = argv[0], argv[1], argv[2:]
    m = managermod.Manager(folder, packs)
    m.steamapps_confirmed = yes
    try:
        if cmd == "status":
            g = m.game
            print(f"folder: {g.folder}  game: {'yes' if g.is_game else 'no'}  steamapps: {g.under_steamapps}")
            print(f"other uhc.dll: {g.other_uhc_info.get('ProductName', 'yes') if g.other_uhc else 'no'} "
                  f"{g.other_uhc_info.get('FileVersion', '')}")
            print(f"dinput8.dll: {g.dinput8_state} {g.dinput8_version or ''}; running: {g.running() or 'no'}")
            cfg = m.cfg()
            print("cfg block: " + ("; ".join(e.line for e in cfg.entries) or "(none)"))
            for name, p in m.packs.items():
                st, _ = m.pack_status(name)
                print(f"  {name:24} {st}")
            print(f"journal: {len(m.journal.entries)} change(s)")
        elif cmd == "install":
            m.install_dll(rest[0], art="--art" in rest)
        elif cmd == "remove-dll":
            m.remove_dll()
        elif cmd == "recommended":
            m.apply_recommended()
        elif cmd == "option":
            m.save_options({rest[0]: (rest[1] == "on", " ".join(rest[2:]))})
        elif cmd == "apply":
            values = {}
            for kv in rest[1:]:
                k, _, v = kv.partition("=")
                values[k] = True if v == "" else (False if v.lower() in ("off", "false", "no") else v)
            m.apply_pack(rest[0], values)
        elif cmd == "remove":
            m.remove_pack(rest[0])
        elif cmd == "restore-all":
            m.restore_everything()
        else:
            print(__doc__)
            return 2
    except (managermod.GameRunning, managermod.SteamappsNotConfirmed, managermod.PackError) as e:
        print(f"error: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
