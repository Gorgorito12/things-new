"""Engine Ext Manager.

    EngineExtManager [--folder <folder>]              the window (with that game folder)
    EngineExtManager <folder> status                  what the folder holds, the packs' status
    EngineExtManager <folder> install [<zip>]         our dinput8.dll (from the zip, else from the release)
    EngineExtManager <folder> remove-dll
    EngineExtManager <folder> recommended             the Recommended options
    EngineExtManager <folder> option <key> on|off [args...]
    EngineExtManager <folder> download <pack> ...     only download packs (with --online / --offline)
    EngineExtManager <folder> apply <pack> [name=value ...] [--yes]   (--yes: a pack that replaces whole files)
    EngineExtManager <folder> remove <pack>
    EngineExtManager <folder> restore-all             Restore everything
    EngineExtManager - latest                         the latest release and whether it is newer than this program
    EngineExtManager - update                         this exe updates itself to the latest release (SHA-256 checked)
    EngineExtManager --drive <steps.txt> <out folder> the window, driven by a list of steps (screenshots)
Where the DLL and the packs come from:
    --online            the latest GitHub release and the repository at its tag (SHA-256 of every file checked)
    --offline <zip>     UHC-<version>-offline.zip (no internet)
    --packs <folder>    a folder of packs (default, from the source code: its wol-fixes folder)
--yes-steamapps confirms a folder under steamapps. The window version has no console: what it prints also goes to
%LOCALAPPDATA%\\EngineExtManager\\last-run.log.
"""
import pathlib
import sys

from . import fetch, manager as managermod, selfupdate
from .catalog import Catalog

DEFAULT_PACKS = pathlib.Path(__file__).resolve().parents[3] / "wol-fixes"


def setup_output():
    """A frozen window program has no stdout: print to the parent console if there is one, and always to
    last-run.log."""
    log = fetch.home() / "last-run.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    f = open(log, "w", encoding="utf-8", buffering=1)

    class Tee:
        def __init__(self, *streams):
            self.streams = [s for s in streams if s is not None]

        def write(self, s):
            for st in self.streams:
                try:
                    st.write(s)
                except (OSError, ValueError):
                    pass
            return len(s)

        def flush(self):
            for st in self.streams:
                try:
                    st.flush()
                except (OSError, ValueError):
                    pass

    console = sys.stdout
    if console is None:
        try:
            import ctypes
            if ctypes.windll.kernel32.AttachConsole(-1):
                console = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        except (OSError, AttributeError):
            console = None
    sys.stdout = Tee(console, f)
    sys.stderr = Tee(sys.stderr if sys.stderr is not None else console, f)


def take(argv, flag, has_value=True):
    if flag not in argv:
        return None
    i = argv.index(flag)
    value = argv[i + 1] if has_value else True
    del argv[i:i + (2 if has_value else 1)]
    return value


def release_line(rel, mine, dll_version=None):
    """The status lines about the latest release: the program's, and the game's DLL when it is older."""
    lines = []
    if selfupdate.newer(rel["version"], mine):
        lines.append(f"program: {mine}; a newer release is out: {rel['version']} ({rel['html_url']}). "
                     "The update command installs it.")
    else:
        lines.append(f"program: {mine}; the latest release is {rel['version']}: up to date")
    if dll_version and selfupdate.newer(rel["version"], dll_version):
        lines.append(f"dinput8.dll {dll_version}; {rel['version']} is out: `install --online` updates it "
                     "(the cfg is kept)")
    return lines


def update(mine):
    """The console's self-update: download, check, replace (no restart: the next start runs the new exe)."""
    if not selfupdate.frozen():
        print("this copy runs from the source code: update it with git (the exe updates itself)")
        return 1
    rel = fetch.latest_release()
    if not selfupdate.newer(rel["version"], mine):
        print(f"this program is {mine}, the latest release is {rel['version']}: up to date")
        return 0
    exe = selfupdate.running_exe()
    name = selfupdate.exe_asset(rel["assets"], rel["version"]) or selfupdate.EXE_NAME
    print(f"downloading {name} (release {rel['version']}; this program is {mine})")
    try:
        old = selfupdate.install(rel["assets"], rel["version"], exe)
    except selfupdate.UpdateError as e:
        print(f"error: the update could not be installed: {e}. Nothing was changed: {exe.name} is still {mine}. "
              f"The release: {rel['html_url']}")
        return 1
    print(f"updated: {exe} is now {rel['version']}; {old.name} is deleted at its next start")
    return 0


def main(argv):
    if not argv or argv[0] in ("--folder", "--updated"):
        from . import app
        return app.main(list(argv))
    if argv[0] in ("latest", "update"):
        argv = ["-"] + list(argv)
    setup_output()
    from .app import close_splash
    close_splash()  # a console command: the exe's splash has nothing to cover
    if selfupdate.frozen():  # the copy an earlier update left (the window does the same at its start)
        for p in selfupdate.cleanup(wait=5):
            print(f"removed {p.name}, left by the update")
    fetch.LOG = print  # each retry of a download is a line
    if argv[0] == "--drive":
        from . import drive
        return drive.main(argv[1:])
    argv = list(argv)
    packs = take(argv, "--packs")
    offline = take(argv, "--offline")
    online = take(argv, "--online", False)
    yes = take(argv, "--yes-steamapps", False)
    sure = take(argv, "--yes", False)
    if len(argv) < 2:
        print(__doc__)
        return 2
    folder, cmd, rest = argv[0], argv[1], argv[2:]
    try:
        if cmd == "latest":
            rel = fetch.latest_release()
            mine = Catalog.load().version
            newer = fetch.version_tuple(rel["version"]) > fetch.version_tuple(mine)
            print(f"latest release {rel['tag']} ({rel['html_url']}); this program {mine}: "
                  + ("a newer version is out" if newer else "up to date"))
            return 0
        if cmd == "update":
            return update(Catalog.load().version)
        source = None
        if offline:
            source = fetch.Source.from_offline_zip(offline)
        elif online:
            source = fetch.Source.from_github()
        if source:
            print(f"release {source.version} from {source.origin}")
        m = managermod.Manager(folder, None if source else (packs or DEFAULT_PACKS), log=print, source=source)
        m.steamapps_confirmed = bool(yes)
        if cmd == "status":
            g = m.game
            print(f"folder: {g.folder}  game: {'yes' if g.is_game else 'no'}  steamapps: {g.under_steamapps}")
            print(f"other uhc.dll: {g.other_uhc_info.get('ProductName', 'yes') if g.other_uhc else 'no'} "
                  f"{g.other_uhc_info.get('FileVersion', '')}")
            print(f"dinput8.dll: {g.dinput8_state} {g.dinput8_version or ''}; running: {g.running() or 'no'}")
            cfg = m.cfg()
            print("cfg block: " + ("; ".join(e.line for e in cfg.entries) or "(none)"))
            for name in m.packs:
                st, _ = m.pack_status(name)
                print(f"  {name:24} {st}")
            print(f"journal: {len(m.journal.entries)} change(s)")
            if not offline:  # the one API call (none more when --online made it already)
                try:
                    rel = {"version": source.version, "html_url": source.html_url} if source else \
                        fetch.latest_release(timeout=10)
                    for line in release_line(rel, Catalog.load().version,
                                             g.dinput8_version if g.dinput8_state == "ours" else None):
                        print(line)
                except (fetch.OfflineError, OSError, ValueError) as e:
                    print(f"program: {Catalog.load().version}; the latest release was not reached ({e})")
        elif cmd == "install":
            m.install_dll(rest[0] if rest and not rest[0].startswith("--") else None, art="--art" in rest)
        elif cmd == "remove-dll":
            m.remove_dll()
        elif cmd == "recommended":
            m.apply_recommended()
        elif cmd == "option":
            m.save_options({rest[0]: (rest[1] == "on", " ".join(rest[2:]))})
        elif cmd == "download":
            for name in rest:
                m.download_pack(name)
        elif cmd == "apply":
            warning = m.whole_file_warning([rest[0]]) if rest and rest[0] in m.packs else None
            if warning:
                print(managermod.warning_text(warning))
                from . import links
                tag = links.tag_for(source, Catalog.load().version)
                for name in warning["packs"]:
                    if m.packs[name].meta.get("manual"):
                        print(f"  Add it by hand instead ({m.packs[name].title}): "
                              + links.pack_file(tag, name, m.packs[name].meta["manual"]))
                if not sure:
                    print("Nothing was changed. Add --yes to apply it anyway.")
                    return 1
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
    except (managermod.GameRunning, managermod.SteamappsNotConfirmed, managermod.PackError, fetch.OfflineError,
            fetch.BadAsset) as e:
        print(f"error: {e}")
        return 1
    finally:
        s = fetch.STATS
        if any(s.values()):
            print(f"requests: {s['api']} API, {s['raw']} raw files, {s['asset']} assets, {s['retries']} retries")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
