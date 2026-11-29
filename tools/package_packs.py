"""The pack zips, the manifest and the offline zip of a release, for Engine Ext Manager (tools/modder-tool).

Usage: python -I tools/package_packs.py --dll-zip dist/UHC-<ver>.zip [--exe dist/EngineExtManager-<ver>.exe]
                                        [--version X.Y.Z] [--out DIR] [--packs wol-fixes] [--catalog FILE]

It writes to DIR (default dist/release-<version>/):
  - pack-<name>-<version>.zip for every wol-fixes/<name>/pack.json: only the files that pack.json lists (a folder
    entry with what is in it, never __pycache__), under <name>/; the pack.json inside carries the version;
  - a copy of the DLL zip, of the exe and of tools/modder-tool/modder_tool/catalog.json (the keys of this release:
    an older program takes them from there);
  - manifest.json: the version, the name of the DLL zip and of the exe, the SHA-256 and the size of every asset,
    and each pack's pack.json with the name of its zip;
  - UHC-<version>-offline.zip: the exe, the DLL zip, every pack zip and manifest.json, for a machine with no internet.
The release then carries every file of DIR. A pack.json that lists a missing file stops the run.
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAMP = (2026, 1, 1, 0, 0, 0)  # every zip entry gets this time, so the same files give the same zip


def fail(message):
    sys.exit(f"package_packs: {message}")


def version_of_repo():
    m = re.search(r"project\(UHC VERSION (\d+\.\d+\.\d+)", (ROOT / "CMakeLists.txt").read_text(encoding="utf-8"))
    return m.group(1)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add(z, arcname, data):
    info = zipfile.ZipInfo(arcname, STAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def pack_files(folder, entries):
    """[(relative posix path, Path)] of a pack.json "files" list."""
    out = []
    for entry in entries:
        if entry == "pack.json":
            continue
        p = folder / entry.rstrip("/")
        if p.is_dir():
            out += [(q.relative_to(folder).as_posix(), q) for q in sorted(p.rglob("*"))
                    if q.is_file() and "__pycache__" not in q.parts]
        elif p.is_file():
            out.append((entry, p))
        else:
            fail(f"{folder.name}/pack.json lists {entry}, which is missing")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dll-zip", type=pathlib.Path, required=True)
    ap.add_argument("--exe", type=pathlib.Path)
    ap.add_argument("--version")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--packs", type=pathlib.Path, default=ROOT / "wol-fixes")
    ap.add_argument("--catalog", type=pathlib.Path, default=ROOT / "tools" / "modder-tool" / "modder_tool" / "catalog.json")
    a = ap.parse_args()
    version = a.version or version_of_repo()
    out = a.out or ROOT / "dist" / f"release-{version}"
    if not a.dll_zip.is_file():
        fail(f"{a.dll_zip} not found")
    if a.exe and not a.exe.is_file():
        fail(f"{a.exe} not found")
    out.mkdir(parents=True, exist_ok=True)

    assets, packs = {}, {}
    for pj in sorted(a.packs.glob("*/pack.json")):
        folder = pj.parent
        meta = json.loads(pj.read_text(encoding="utf-8"))
        meta["version"] = version
        name = meta["name"]
        if name != folder.name:
            fail(f"{pj}: name {name!r} is not the folder's name")
        zname = f"pack-{name}-{version}.zip"
        with zipfile.ZipFile(out / zname, "w") as z:
            add(z, f"{name}/pack.json", json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
            for rel, p in pack_files(folder, meta["files"]):
                add(z, f"{name}/{rel}", p.read_bytes())
        packs[name] = {"asset": zname, "pack": meta}
        assets[zname] = None
    shutil.copy2(a.catalog, out / "catalog.json")  # an older program shows the keys of this release from it
    assets["catalog.json"] = None
    for f in [a.dll_zip] + ([a.exe] if a.exe else []):
        if f.resolve() != (out / f.name).resolve():
            shutil.copy2(f, out / f.name)
        assets[f.name] = None
    for name in assets:
        p = out / name
        assets[name] = {"sha256": sha256(p), "size": p.stat().st_size}
    manifest = {"version": version, "dll_zip": a.dll_zip.name, "exe": a.exe.name if a.exe else None,
                "catalog": "catalog.json",
                "assets": assets, "packs": packs}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    offline = out / f"UHC-{version}-offline.zip"
    with zipfile.ZipFile(offline, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(out / "manifest.json", "manifest.json")
        for name in assets:
            z.write(out / name, name)
    total = sum(e["size"] for e in assets.values())
    print(f"{len(packs)} pack zips, {len(assets)} assets ({total / 1e6:.1f} MB), manifest.json, "
          f"{offline.name} ({offline.stat().st_size / 1e6:.1f} MB) in {out}")


if __name__ == "__main__":
    main()
