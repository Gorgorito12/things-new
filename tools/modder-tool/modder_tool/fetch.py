"""Where the DLL and the packs come from: the latest GitHub release, an offline zip, or a local release zip.

A release carries, beside UHC-<version>.zip, one pack-<name>-<version>.zip per pack, EngineExtManager-<version>.exe,
UHC-<version>-offline.zip and manifest.json (tools/package_packs.py). manifest.json gives the SHA-256 and the size of
every asset, and each pack's pack.json. Nothing is used before its SHA-256 matches the manifest: a file that does
not match is deleted and refused (BadAsset).

The cache: %LOCALAPPDATA%\\EngineExtManager\\cache\\<version>\\ holds manifest.json, the assets, and packs\\<name>\\
(each pack unpacked; before its download only its pack.json, from the manifest, so the Packs tab lists it).
The repository is public, so the API needs no account. ENGINE_EXT_MANAGER_API replaces https://api.github.com
(the tests point it at a local server).
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import urllib.error
import urllib.request
import zipfile

REPO = "Gorgorito12/things-new"
USER_AGENT = "EngineExtManager"


class OfflineError(Exception):
    """No answer from the release server (no internet, or the server is down)."""


class BadAsset(Exception):
    """A file whose SHA-256 or size is not the manifest's."""


def home():
    return pathlib.Path(os.environ.get("ENGINE_EXT_MANAGER_HOME") or os.path.join(
        os.environ.get("LOCALAPPDATA", str(pathlib.Path.home())), "EngineExtManager"))


def api_base():
    return os.environ.get("ENGINE_EXT_MANAGER_API", "https://api.github.com").rstrip("/")


def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3]) or (0,)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except (urllib.error.URLError, OSError) as e:
        raise OfflineError(f"no answer from {url.split('/')[2]}: {getattr(e, 'reason', e)}") from e


def latest_release(timeout=20):
    """{"version", "tag", "html_url", "assets": {name: url}} of the latest release."""
    with _get(f"{api_base()}/repos/{REPO}/releases/latest", timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    tag = data.get("tag_name", "")
    return {"version": ".".join(map(str, version_tuple(tag))), "tag": tag, "html_url": data.get("html_url", ""),
            "assets": {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}}


def check(path, entry):
    """True when the file has the manifest entry's size and SHA-256."""
    path = pathlib.Path(path)
    return path.is_file() and path.stat().st_size == entry["size"] and sha256_file(path) == entry["sha256"]


class Source:
    """One release, from the cache: its manifest, the DLL zip and the packs, fetched on demand."""

    def __init__(self, manifest, assets=None, html_url="", origin="GitHub"):
        self.manifest = manifest
        self.version = manifest["version"]
        self.assets = assets or {}  # name -> download URL (none for an offline zip)
        self.html_url = html_url
        self.origin = origin
        self.dir = home() / "cache" / self.version
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        self.packs_root = self.dir / "packs"
        for name, meta in manifest.get("packs", {}).items():
            folder = self.packs_root / name
            if not (folder / "apply_fix.py").exists():
                folder.mkdir(parents=True, exist_ok=True)
                stub = dict(meta["pack"], _download_size=manifest["assets"][meta["asset"]]["size"])
                (folder / "pack.json").write_text(json.dumps(stub, indent=1), encoding="utf-8")

    # --- making one ----------------------------------------------------------------------------------------------

    @classmethod
    def from_github(cls, timeout=20):
        rel = latest_release(timeout)
        if "manifest.json" not in rel["assets"]:
            raise BadAsset(f"the release {rel['tag']} has no manifest.json")
        with _get(rel["assets"]["manifest.json"], timeout) as r:
            manifest = json.loads(r.read().decode("utf-8"))
        if version_tuple(manifest.get("version")) != version_tuple(rel["version"]):
            raise BadAsset(f"manifest.json is for {manifest.get('version')}, the release is {rel['tag']}")
        return cls(manifest, rel["assets"], rel["html_url"], "GitHub")

    @classmethod
    def from_offline_zip(cls, path):
        """UHC-<version>-offline.zip: its manifest, and every asset in it checked and copied to the cache."""
        with zipfile.ZipFile(path) as z:
            names = {pathlib.PurePosixPath(n).name: n for n in z.namelist() if not n.endswith("/")}
            if "manifest.json" not in names:
                raise BadAsset(f"{pathlib.Path(path).name} has no manifest.json: not an offline zip")
            manifest = json.loads(z.read(names["manifest.json"]).decode("utf-8"))
            src = cls(manifest, None, "", f"the offline zip {pathlib.Path(path).name}")
            bad = []
            for name, entry in manifest["assets"].items():
                if name not in names or name.endswith(".exe"):
                    continue
                target = src.dir / name
                if check(target, entry):
                    continue
                tmp = target.with_suffix(target.suffix + ".part")
                with z.open(names[name]) as f, open(tmp, "wb") as out:
                    shutil.copyfileobj(f, out)
                if check(tmp, entry):
                    os.replace(tmp, target)
                else:
                    tmp.unlink()
                    bad.append(name)
        if bad:
            raise BadAsset("these files of the offline zip do not match its manifest and were refused: "
                           + ", ".join(bad))
        return src

    @classmethod
    def cached(cls):
        """The newest release already in the cache (for a start with no internet), or None."""
        root = home() / "cache"
        best = None
        for m in root.glob("*/manifest.json") if root.exists() else []:
            try:
                data = json.loads(m.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if best is None or version_tuple(data.get("version")) > version_tuple(best.get("version")):
                best = data
        return cls(best, None, "", "the cache") if best else None

    # --- assets --------------------------------------------------------------------------------------------------

    def asset(self, name, progress=None):
        """The path of a checked asset in the cache, downloaded when it is not there yet."""
        entry = self.manifest["assets"].get(name)
        if entry is None:
            raise BadAsset(f"{name} is not in the manifest of {self.version}")
        target = self.dir / name
        if check(target, entry):
            return target
        url = self.assets.get(name)
        if not url:
            raise OfflineError(f"{name} is not in the cache, and there is no connection to download it")
        tmp = target.with_suffix(target.suffix + ".part")
        with _get(url, 120) as r, open(tmp, "wb") as out:
            done = 0
            while True:
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress:
                    progress(name, done, entry["size"])
        if not check(tmp, entry):
            got = sha256_file(tmp)
            tmp.unlink()
            raise BadAsset(f"{name}: SHA-256 {got[:12]}... is not the manifest's {entry['sha256'][:12]}...; refused")
        os.replace(tmp, target)
        return target

    def newer_catalog(self, current_version):
        """The release's catalog.json (SHA-256 checked) when the release is newer than `current_version`, else None.
        Any failure leaves the bundled catalog in use."""
        from .catalog import Catalog
        name = self.manifest.get("catalog")
        if not name or name not in self.manifest.get("assets", {}) or \
                version_tuple(self.version) <= version_tuple(current_version):
            return None
        try:
            cat = Catalog.load(self.asset(name), origin=f"the {self.version} release")
        except (OfflineError, BadAsset, ValueError, OSError):
            return None
        return cat if cat.keys else None

    def dll_zip(self, progress=None):
        return self.asset(self.manifest["dll_zip"], progress)

    def pack_downloaded(self, name):
        return (self.packs_root / name / "apply_fix.py").exists()

    def ensure_pack(self, name, progress=None):
        """Downloads and unpacks a pack (and the packs it depends on). Returns the names it unpacked."""
        meta = self.manifest["packs"][name]
        done = []
        for dep in meta["pack"].get("depends", []):
            done += self.ensure_pack(dep, progress)
        if self.pack_downloaded(name):
            return done
        z = self.asset(meta["asset"], progress)
        folder = self.packs_root / name
        tmp = self.packs_root / (name + ".part")
        if tmp.exists():
            shutil.rmtree(tmp)
        with zipfile.ZipFile(z) as zf:
            for info in zf.infolist():
                rel = pathlib.PurePosixPath(info.filename)
                if info.is_dir() or rel.parts[0] != name or ".." in rel.parts:
                    continue
                out = tmp / pathlib.Path(*rel.parts[1:])
                out.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as f, open(out, "wb") as o:
                    shutil.copyfileobj(f, o)
        if folder.exists():
            shutil.rmtree(folder)
        os.replace(tmp, folder)
        return done + [name]
