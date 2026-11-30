"""The program updates itself from the latest release (from 0.11.9 on; older exes only show a link).

At each start, and every few hours while the window is open, the one API call (fetch.latest_release) gives the latest
release. When it is newer than this program, a bar across the top of the window says so: What's new (the release's
page), Update now, Later (until the next start) and Skip this version (kept in settings.json). Update now:

1. The release's exe is downloaded into a new temporary folder and kept only when its SHA-256 is the release's
   digest. An asset with no digest, or one that does not match, is refused and nothing changes. The exe is found by
   name: EngineExtManager.exe (from 0.11.9 on, a name with no version, so shortcuts keep working after an update),
   else the older EngineExtManager-<version>.exe.
2. It is copied next to the running exe as <exe>.new and checked again: a folder the program cannot write in fails
   here, with nothing changed.
3. The running exe is renamed <exe>.old (Windows lets a running exe be renamed, not deleted), and <exe>.new takes the
   running exe's name: the same path as before.
4. The new exe is started with the same game folder (--updated <version> --folder <folder>). It writes
   update-started.json in the program's folder (fetch.home()) when its window shows, and then the old one closes. If it
   closes before that (an antivirus stops it, say), the old exe is put back at its path.
5. At each start the program deletes a leftover <exe>.old (the old process may still be closing, so it tries for a
   minute) and a <exe>.new more than ten minutes old.

Any failure puts the old exe back at its path, with a plain message and the release's link. The program never
updates itself while a batch or another task runs: Update now then waits, and is offered when the task ends. Run from
the source code (not frozen), the program shows the bar and the link only.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

from . import fetch

STARTED = "update-started.json"


class UpdateError(Exception):
    """The update did not happen, and the program is as it was; the message says why, in plain words."""


EXE_NAME = "EngineExtManager.exe"  # the release's exe from 0.11.9 on; the window's title bar shows the version


def exe_asset(assets, version):
    """The name of the release's exe among `assets`: EngineExtManager.exe, else the older
    EngineExtManager-<version>.exe; None when the release has neither."""
    for name in (EXE_NAME, f"EngineExtManager-{version}.exe"):
        if name in (assets or {}):
            return name
    return None


def newer(latest, mine):
    return fetch.version_tuple(latest) > fetch.version_tuple(mine)


def notice(latest, mine, skip=None, later=None):
    """True when the bar says that `latest` is out: it is newer than this program, it is not the version the modder
    skipped, and it is newer than the one he put off with Later (until the next start)."""
    if not latest or not newer(latest, mine):
        return False
    if skip and fetch.version_tuple(skip) == fetch.version_tuple(latest):
        return False
    if later and not newer(latest, later):
        return False
    return True


def frozen():
    return bool(getattr(sys, "frozen", False))


def running_exe():
    """The exe this program runs from (the one file, not its unpacked folder), or None from the source code."""
    return pathlib.Path(sys.executable).resolve() if frozen() else None


def side(exe, suffix):
    exe = pathlib.Path(exe)
    return exe.with_name(exe.name + suffix)


def _why(e):
    return getattr(e, "strerror", None) or str(e)


def _unlink(path):
    try:
        pathlib.Path(path).unlink(missing_ok=True)
    except OSError:
        pass


def download(assets, version, folder=None, progress=None):
    """The release's exe into `folder` (a new temporary folder by default), checked against its digest; its path."""
    name = exe_asset(assets, version)
    if name is None:
        raise UpdateError(f"the release has no {EXE_NAME}")
    a = assets[name]
    if not a.get("sha256"):
        raise UpdateError(f"{name} has no SHA-256 digest in the release, so it cannot be checked; it was refused")
    try:
        folder = pathlib.Path(folder or tempfile.mkdtemp(prefix="EngineExtManager-update-"))
        return fetch.download_checked(a, name, folder / name, progress)
    except fetch.BadAsset as e:
        detail = str(e).split(": ", 1)[-1].replace("; refused", "")
        raise UpdateError(f"the download does not match the release's SHA-256, so it was refused ({detail})") from e
    except fetch.OfflineError as e:
        raise UpdateError(f"the download failed ({e})") from e
    except OSError as e:
        raise UpdateError(f"the download could not be saved ({_why(e)})") from e


def replace(exe, new_file, sha):
    """new_file (already checked) takes exe's path; returns the path of the old exe (<exe>.old). Any failure raises
    UpdateError with exe back at its path."""
    exe = pathlib.Path(exe)
    staged, old = side(exe, ".new"), side(exe, ".old")
    for leftover in (staged, old):
        try:
            leftover.unlink(missing_ok=True)
        except OSError as e:
            raise UpdateError(f"{leftover.name}, left by an earlier update, is still in use ({_why(e)}): close the "
                              "other copy of the program and try again") from e
    try:
        shutil.copyfile(new_file, staged)
    except OSError as e:
        _unlink(staged)
        raise UpdateError(f"the program's folder {exe.parent} cannot be written ({_why(e)})") from e
    if fetch.sha256_file(staged) != sha:
        _unlink(staged)
        raise UpdateError("the copy in the program's folder does not match the release's SHA-256, so it was refused")
    try:
        os.replace(exe, old)
    except OSError as e:
        _unlink(staged)
        raise UpdateError(f"{exe.name} could not be renamed ({_why(e)})") from e
    try:
        os.replace(staged, exe)
    except OSError as e:
        back = put_back(exe)
        _unlink(staged)
        raise UpdateError(f"the new exe could not take the name {exe.name} ({_why(e)})"
                          + ("" if back else f"; the old exe is {old.name}: rename it {exe.name}")) from e
    return old


def put_back(exe):
    """The old exe (<exe>.old) back at exe's path, over the new one. True when it is there."""
    try:
        os.replace(side(exe, ".old"), exe)
        return True
    except OSError:
        return False


def install(assets, version, exe=None, progress=None):
    """Download, check and replace (the console's `update`); returns the old exe's path."""
    exe = exe or running_exe()
    if exe is None:
        raise UpdateError("the program runs from the source code: update it with git, or take the exe from the "
                          "release page")
    path = download(assets, version, progress=progress)
    try:
        return replace(exe, path, assets[exe_asset(assets, version)]["sha256"])
    finally:
        shutil.rmtree(path.parent, ignore_errors=True)


def cleanup(exe=None, wait=60.0, step=0.5, stale=600):
    """Deletes <exe>.old (the old process may still be closing: it tries for `wait` s) and a <exe>.new older than
    `stale` s (one still being copied by another copy of the program is younger). Returns the paths removed."""
    exe = exe or running_exe()
    if exe is None:
        return []
    removed = []
    end = time.time() + wait
    old, staged = side(exe, ".old"), side(exe, ".new")
    try:
        if staged.exists() and time.time() - staged.stat().st_mtime > stale:
            staged.unlink()
            removed.append(staged)
    except OSError:
        pass
    while old.exists():
        try:
            old.unlink()
            removed.append(old)
            break
        except OSError:
            if time.time() >= end:
                break
            time.sleep(step)
    return removed


def child_env():
    """The environment for the new exe: without the variables of this exe's unpacked folder (it is deleted when this
    one closes), and with PYINSTALLER_RESET_ENVIRONMENT, so the new exe unpacks itself as a new program."""
    drop = ("TCL_LIBRARY", "TK_LIBRARY")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("_PYI", "_MEI")) and k.upper() not in drop}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def started_path():
    return fetch.home() / STARTED


def start(exe, version, folder=None):
    """Starts the new exe (the window, with the game folder); returns its process."""
    _unlink(started_path())
    args = [str(exe), "--updated", str(version)] + (["--folder", str(folder)] if folder else [])
    flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP: it outlives this one
    try:
        return subprocess.Popen(args, env=child_env(), cwd=str(pathlib.Path(exe).parent), close_fds=True,
                                creationflags=flags | 0x01000000)  # CREATE_BREAKAWAY_FROM_JOB, when allowed
    except OSError:
        return subprocess.Popen(args, env=child_env(), cwd=str(pathlib.Path(exe).parent), close_fds=True,
                                creationflags=flags)


def write_started(version):
    """The new exe's answer: its window is shown."""
    try:
        p = started_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"version": version, "pid": os.getpid(), "time": time.time()}), encoding="utf-8")
    except OSError:
        pass


def has_started(version, since):
    """True when the new exe (of `version`) wrote that its window is shown, after `since`."""
    try:
        data = json.loads(started_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return data.get("version") == version and float(data.get("time", 0)) >= since - 1
