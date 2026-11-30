"""Builds EngineExtManager.exe with PyInstaller, from a venv inside this folder (never the system Python).

    python -I tools/modder-tool/build_exe.py [--out DIR] [--venv DIR] [--onedir] [--no-splash] [--version X.Y.Z]
                                                           (default: the repository's dist folder)

The first run makes tools/modder-tool/.venv (ignored by git) and installs PyInstaller there. The exe is one file,
a window program (no console), with catalog.json inside, and a splash picture (media/splash.png, drawn by
make_splash.py) that shows while the one file unpacks itself, closed when the window appears. --onedir builds a
folder instead (a test of the start time; the release ships the one file). --version builds the same program
under another version number (its catalog.json says so): the test of the self-update serves it as a newer
release. The file name has no version (from 0.11.9 on): it stays right after a self-update, and the window's title
bar shows the version. The standard modules the packs' apply_fix.py import are
added by name, since PyInstaller does not see the packs (they are run from disk with runpy).
"""
import argparse
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VENV = HERE / ".venv"
PYINSTALLER = "pyinstaller==6.11.1"
PACK_IMPORTS = ["csv", "xml.etree.ElementTree", "zipfile", "importlib.util", "struct", "tempfile", "subprocess",
                "shutil", "hashlib", "json", "re", "runpy", "webbrowser", "http.client"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "dist")
    ap.add_argument("--venv", type=pathlib.Path, default=VENV, help="the venv with PyInstaller (made if missing)")
    ap.add_argument("--onedir", action="store_true", help="a folder instead of one file (to compare start times)")
    ap.add_argument("--no-splash", action="store_true", help="no splash picture (to compare start times)")
    ap.add_argument("--version", help="another version number (a newer release for the self-update's test)")
    a = ap.parse_args()
    py = a.venv / "Scripts" / "python.exe"
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(a.venv)], check=True)
        subprocess.run([str(py), "-m", "pip", "install", "--quiet", PYINSTALLER], check=True)
    catalog = HERE / "modder_tool" / "catalog.json"
    version = json.loads(catalog.read_text(encoding="utf-8"))["version"]
    if a.version:
        data = json.loads(catalog.read_text(encoding="utf-8"))
        data["version"] = version = a.version
        catalog = HERE / "build" / f"catalog-{version}" / "catalog.json"
        catalog.parent.mkdir(parents=True, exist_ok=True)
        catalog.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    name = "EngineExtManager"
    cmd = [str(py), "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir" if a.onedir else "--onefile",
           "--windowed", "--name", name,
           "--distpath", str(a.out), "--workpath", str(HERE / "build"), "--specpath", str(HERE / "build"),
           "--paths", str(HERE), "--add-data", f"{catalog}{';'}modder_tool"]
    if not a.no_splash:
        cmd += ["--splash", str(HERE / "media" / "splash.png")]
    for m in PACK_IMPORTS:
        cmd += ["--hidden-import", m]
    cmd.append(str(HERE / "engine_ext_manager.py"))
    subprocess.run(cmd, check=True)
    exe = a.out / (f"{name}/{name}.exe" if a.onedir else f"{name}.exe")
    print(f"{exe} ({exe.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
