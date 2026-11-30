"""The three files of a release, in one folder, for Engine Ext Manager (tools/modder-tool):
UHC-<version>.zip, EngineExtManager.exe and UHC-<version>-offline.zip.

Usage: python -I tools/package_offline.py --dll-zip dist/UHC-<ver>.zip --exe dist/EngineExtManager.exe
                                          [--ref COMMIT] [--tag TAG] [--version X.Y.Z] [--out DIR]

Packs and the key list are not release assets: the program fetches them from the repository at the release's tag
(raw.githubusercontent.com), checked against tools/modder-tool/packs-index.json and each pack.json's "hashes".
The offline zip holds the same files, laid out like the repository, so that the same code reads them with no
internet:
    release.json                                  the tag, the version, the SHA-256 of the DLL zip and of the exe
    UHC-<version>.zip, EngineExtManager.exe (the exe's name has no version from 0.11.9 on: an --exe of another name
                                       is stored under it; release.json gives the version)
    tools/modder-tool/packs-index.json, tools/modder-tool/modder_tool/catalog.json
    wol-fixes/<pack>/pack.json and every file its "hashes" list
Those repository files are read from the commit (--ref, default HEAD) as git stores them, which is what GitHub serves
at the tag; each is checked against the index and its pack.json, and the run stops on any mismatch (run
tools/modder-tool/make_catalog.py, commit, and build again). It prints the SHA-256 of the three files, for the
release notes (GitHub also shows each asset's digest).
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = "tools/modder-tool/packs-index.json"
EXE_NAME = "EngineExtManager.exe"
STAMP = (2026, 1, 1, 0, 0, 0)


def fail(message):
    sys.exit(f"package_offline: {message}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Blobs:
    """The repository's files at a commit, as git stores them."""

    def __init__(self, repo, ref):
        self.repo, self.ref = repo, ref

    def read(self, path):
        r = subprocess.run(["git", "-C", str(self.repo), "cat-file", "blob", f"{self.ref}:{path}"],
                           capture_output=True)
        if r.returncode:
            fail(f"{path} is not in {self.ref}")
        return r.stdout


def add(z, name, data):
    info = zipfile.ZipInfo(name, STAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dll-zip", type=pathlib.Path, required=True)
    ap.add_argument("--exe", type=pathlib.Path, required=True)
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--repo", type=pathlib.Path, default=ROOT)
    ap.add_argument("--version")
    ap.add_argument("--tag")
    ap.add_argument("--out", type=pathlib.Path)
    a = ap.parse_args()
    blobs = Blobs(a.repo, a.ref)
    version = a.version or re.search(r"project\(UHC VERSION (\d+\.\d+\.\d+)",
                                     blobs.read("CMakeLists.txt").decode("utf-8")).group(1)
    tag = a.tag or version
    out = a.out or ROOT / "dist" / f"release-{version}"
    for f in (a.dll_zip, a.exe):
        if not f.is_file():
            fail(f"{f} not found")
    if a.dll_zip.name != f"UHC-{version}.zip":
        fail(f"{a.dll_zip.name} is not UHC-{version}.zip")

    index_bytes = blobs.read(INDEX)
    index = json.loads(index_bytes)
    files = {INDEX: index_bytes}
    cat = blobs.read(index["catalog"]["path"])
    if sha256(cat) != index["catalog"]["sha256"]:
        fail(f"{index['catalog']['path']} does not match packs-index.json")
    files[index["catalog"]["path"]] = cat
    for name, entry in index["packs"].items():
        pj = blobs.read(entry["path"])
        if sha256(pj) != entry["sha256"]:
            fail(f"{entry['path']} does not match packs-index.json")
        files[entry["path"]] = pj
        base = entry["path"].rsplit("/", 1)[0]
        for rel, want in json.loads(pj).get("hashes", {}).items():
            data = blobs.read(f"{base}/{rel}")
            if sha256(data) != want:
                fail(f"{base}/{rel} does not match its pack.json (is it stored with -text in .gitattributes?)")
            files[f"{base}/{rel}"] = data

    out.mkdir(parents=True, exist_ok=True)
    names = {a.dll_zip: a.dll_zip.name, a.exe: EXE_NAME}  # the published names
    for f, name in names.items():
        if f.resolve() != (out / name).resolve():
            shutil.copy2(f, out / name)
    for old in out.glob("EngineExtManager-*.exe"):  # a versioned exe of an earlier build of this release
        old.unlink()
    release = {"tag": tag, "version": version,
               "assets": {name: sha256(f.read_bytes()) for f, name in names.items()}}
    offline = out / f"UHC-{version}-offline.zip"
    with zipfile.ZipFile(offline, "w") as z:
        add(z, "release.json", json.dumps(release, indent=1) + "\n")
        for f, name in names.items():
            add(z, name, f.read_bytes())
        for path, data in sorted(files.items()):
            add(z, path, data)
    print(f"{len(index['packs'])} packs ({len(files) - 2} repository files) in {offline.name} "
          f"({offline.stat().st_size / 1e6:.1f} MB), tag {tag}, in {out}")
    print("SHA-256:")
    for p in (out / EXE_NAME, out / a.dll_zip.name, offline):
        print(f"{p.name:32} {sha256(p.read_bytes())}")


if __name__ == "__main__":
    main()
