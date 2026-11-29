"""Where the DLL, the packs and the key list come from: the latest GitHub release and the repository at its tag, an
offline zip, or a local release zip.

Online, the program makes ONE call to the GitHub API (repos/<repo>/releases/latest): it gives the release's tag and
its three assets (UHC-<version>.zip, EngineExtManager-<version>.exe, UHC-<version>-offline.zip), each with GitHub's
"digest" (sha256:...). An asset is used only when its SHA-256 matches its digest; an asset without a digest is
refused. Everything else comes from raw.githubusercontent.com at that tag, which is not the API (no rate limit of
60 an hour):
    tools/modder-tool/packs-index.json        the trust root: fetched over HTTPS at the pinned tag, checked against
                                              nothing more; it gives the SHA-256 of catalog.json and of each pack.json
    tools/modder-tool/modder_tool/catalog.json   checked against the index
    wol-fixes/<pack>/pack.json                checked against the index; its "hashes" give each file's SHA-256
    wol-fixes/<pack>/<file>                   checked against its pack.json
A file that does not match is deleted and refused (BadAsset). (A tag can in principle be moved on GitHub; the index
is then whatever the tag points at, over HTTPS. That is the limit of this chain.)

Offline, UHC-<version>-offline.zip holds the same paths (the repository's layout), the DLL zip, the exe and
release.json (the tag, and the SHA-256 of the DLL zip and of the exe): the same code reads it instead of the network.

The cache, keyed by tag and path: %LOCALAPPDATA%\\EngineExtManager\\cache\\<tag>\\<path in the repository> and
cache\\<tag>\\assets\\<asset>. ENGINE_EXT_MANAGER_API and ENGINE_EXT_MANAGER_RAW replace https://api.github.com and
https://raw.githubusercontent.com (the tests point them at a local server).
"""
import concurrent.futures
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
INDEX = "tools/modder-tool/packs-index.json"
STATS = {"api": 0, "raw": 0, "asset": 0}  # requests made by this process, for the log and the tests


class OfflineError(Exception):
    """No answer from the server (no internet, or the server is down), or a file that only the network has."""


class BadAsset(Exception):
    """A file whose SHA-256 is not the one it must have, or an asset with no digest to check it against."""


def home():
    return pathlib.Path(os.environ.get("ENGINE_EXT_MANAGER_HOME") or os.path.join(
        os.environ.get("LOCALAPPDATA", str(pathlib.Path.home())), "EngineExtManager"))


def api_base():
    return os.environ.get("ENGINE_EXT_MANAGER_API", "https://api.github.com").rstrip("/")


def raw_base():
    return os.environ.get("ENGINE_EXT_MANAGER_RAW", "https://raw.githubusercontent.com").rstrip("/") + "/" + REPO


def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3]) or (0,)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _open(url, timeout=20, accept=None):
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)
    except urllib.error.HTTPError as e:
        raise OfflineError(f"{url.split('/')[2]} answered {e.code} for {url.split('/', 3)[-1]}") from e
    except (urllib.error.URLError, OSError) as e:
        raise OfflineError(f"no answer from {url.split('/')[2]}: {getattr(e, 'reason', e)}") from e


def latest_release(timeout=20):
    """{"version", "tag", "html_url", "assets": {name: {"url", "size", "sha256" or None}}}: the one API call."""
    STATS["api"] += 1
    with _open(f"{api_base()}/repos/{REPO}/releases/latest", timeout, "application/vnd.github+json") as r:
        data = json.loads(r.read().decode("utf-8"))
    tag = data.get("tag_name", "")
    assets = {}
    for a in data.get("assets", []):
        digest = a.get("digest") or ""
        assets[a["name"]] = {"url": a["browser_download_url"], "size": a.get("size"),
                             "sha256": digest[7:].lower() if digest.lower().startswith("sha256:") else None}
    return {"version": ".".join(map(str, version_tuple(tag))), "tag": tag, "html_url": data.get("html_url", ""),
            "assets": assets}


def _safe(path):
    p = pathlib.PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise BadAsset(f"refused a path outside the repository: {path}")
    return p.as_posix()


class Source:
    """One release: its tag, its assets, and the repository's files at that tag, fetched on demand and cached."""

    def __init__(self, tag, version, assets=None, html_url="", origin="GitHub", offline_zip=None, online=True):
        self.tag = tag
        self.version = version
        self.assets = assets or {}
        self.html_url = html_url
        self.origin = origin
        self.offline_zip = offline_zip
        self.online = online and offline_zip is None
        self.dir = home() / "cache" / re.sub(r"[^\w.\-]", "_", tag)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.packs_root = self.dir / "wol-fixes"
        self.index = self._load_index()
        for name, entry in self.index["packs"].items():
            self.file(entry["path"], entry["sha256"])  # every pack.json: the Packs tab lists them

    # --- making one ----------------------------------------------------------------------------------------------

    @classmethod
    def from_github(cls, timeout=20):
        rel = latest_release(timeout)
        dll = f"UHC-{rel['version']}.zip"
        if dll not in rel["assets"]:
            raise BadAsset(f"the release {rel['tag']} has no {dll}")
        return cls(rel["tag"], rel["version"], rel["assets"], rel["html_url"], "GitHub")

    @classmethod
    def from_offline_zip(cls, path):
        """UHC-<version>-offline.zip: release.json, the repository's files at the tag, the DLL zip and the exe."""
        try:
            with zipfile.ZipFile(path) as z:
                info = json.loads(z.read("release.json").decode("utf-8"))
        except KeyError:
            raise BadAsset(f"{pathlib.Path(path).name} has no release.json: not an offline zip") from None
        assets = {name: {"url": None, "size": None, "sha256": sha} for name, sha in info.get("assets", {}).items()}
        return cls(info["tag"], info["version"], assets, "", f"the offline zip {pathlib.Path(path).name}",
                   offline_zip=str(path))

    @classmethod
    def cached(cls):
        """The newest release already in the cache (a start with no internet), or None."""
        root = home() / "cache"
        best = None
        for idx in root.glob("*/" + INDEX) if root.exists() else []:
            info = idx.parents[2] / "release.json"
            if not info.exists():
                continue
            data = json.loads(info.read_text(encoding="utf-8"))
            if best is None or version_tuple(data["version"]) > version_tuple(best["version"]):
                best = data
        if best is None:
            return None
        assets = {n: {"url": None, "size": None, "sha256": s} for n, s in best.get("assets", {}).items()}
        return cls(best["tag"], best["version"], assets, "", "the cache", online=False)

    # --- the repository's files at the tag -----------------------------------------------------------------------

    def _fetch(self, path):
        """The bytes of a repository file at the tag, from the offline zip or raw.githubusercontent.com."""
        if self.offline_zip:
            with zipfile.ZipFile(self.offline_zip) as z:
                try:
                    return z.read(path)
                except KeyError:
                    raise BadAsset(f"{path} is not in {pathlib.Path(self.offline_zip).name}") from None
        if not self.online:
            raise OfflineError(f"{path} is not in the cache, and there is no connection to download it")
        STATS["raw"] += 1
        with _open(f"{raw_base()}/{self.tag}/{path}", 60) as r:
            return r.read()

    def file(self, path, sha256=None):
        """A repository file at the tag, from the cache or fetched; checked against sha256 when one is given (only
        the index has none: it is the trust root)."""
        path = _safe(path)
        target = self.dir / path
        if target.is_file() and (sha256 is None or sha256_file(target) == sha256):
            return target
        data = self._fetch(path)
        if sha256 is not None and sha256_bytes(data) != sha256:
            raise BadAsset(f"{path}: SHA-256 {sha256_bytes(data)[:12]}... is not {sha256[:12]}...; refused")
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, target)
        return target

    def _load_index(self):
        data = json.loads(self.file(INDEX).read_text(encoding="utf-8"))
        if not isinstance(data.get("packs"), dict) or "catalog" not in data:
            raise BadAsset(f"{INDEX} at {self.tag} is not an index of packs")
        (self.dir / "release.json").write_text(json.dumps(
            {"tag": self.tag, "version": self.version,
             "assets": {n: a.get("sha256") for n, a in self.assets.items() if a.get("sha256")}}, indent=1),
            encoding="utf-8")
        return data

    def catalog_path(self):
        c = self.index["catalog"]
        return self.file(c["path"], c["sha256"])

    def newer_catalog(self, current_version):
        """The tag's catalog.json (checked) when this release is newer than `current_version`, else None. Any
        failure leaves the bundled catalog in use."""
        from .catalog import Catalog
        if version_tuple(self.version) <= version_tuple(current_version):
            return None
        try:
            cat = Catalog.load(self.catalog_path(), origin=f"the {self.version} release")
        except (OfflineError, BadAsset, ValueError, OSError):
            return None
        return cat if cat.keys else None

    # --- packs ---------------------------------------------------------------------------------------------------

    def pack_meta(self, name):
        entry = self.index["packs"][name]
        return json.loads(self.file(entry["path"], entry["sha256"]).read_text(encoding="utf-8"))

    def pack_downloaded(self, name):
        meta = self.pack_meta(name)
        folder = self.packs_root / name
        return all((folder / rel).is_file() for rel in meta.get("hashes", {}))

    def ensure_pack(self, name, progress=None):
        """Downloads every file of a pack (and of the packs it depends on), each checked against its pack.json.
        Returns the names of the packs that were completed."""
        meta = self.pack_meta(name)
        done = []
        for dep in meta.get("depends", []):
            done += self.ensure_pack(dep, progress)
        hashes = meta.get("hashes")
        if not hashes:
            raise BadAsset(f"wol-fixes/{name}/pack.json has no hashes: its files cannot be checked")
        base = pathlib.PurePosixPath(self.index["packs"][name]["path"]).parent.as_posix()
        jobs = [(f"{base}/{rel}", sha) for rel, sha in hashes.items()
                if not ((self.dir / base / rel).is_file() and sha256_file(self.dir / base / rel) == sha)]
        if not jobs:
            return done
        with concurrent.futures.ThreadPoolExecutor(max_workers=1 if self.offline_zip else 8) as pool:
            for _ in pool.map(lambda j: self.file(*j), jobs):
                pass
        return done + [name]

    # --- release assets ------------------------------------------------------------------------------------------

    def asset(self, name, progress=None):
        """An asset of the release (the DLL zip), checked against its digest; refused when it has none."""
        a = self.assets.get(name)
        if a is None:
            raise BadAsset(f"the release {self.tag} has no {name}")
        sha = a.get("sha256")
        if not sha:
            raise BadAsset(f"{name} has no SHA-256 digest in the release, so it cannot be checked; refused")
        target = self.dir / "assets" / name
        if target.is_file() and sha256_file(target) == sha:
            return target
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(name + ".part")
        if self.offline_zip:
            with zipfile.ZipFile(self.offline_zip) as z, z.open(name) as f, open(tmp, "wb") as out:
                shutil.copyfileobj(f, out)
        elif self.online and a.get("url"):
            STATS["asset"] += 1
            with _open(a["url"], 120) as r, open(tmp, "wb") as out:
                done = 0
                while True:
                    chunk = r.read(1 << 16)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(name, done, a.get("size") or 0)
        else:
            raise OfflineError(f"{name} is not in the cache, and there is no connection to download it")
        got = sha256_file(tmp)
        if got != sha:
            tmp.unlink()
            raise BadAsset(f"{name}: SHA-256 {got[:12]}... is not the release's {sha[:12]}...; refused")
        os.replace(tmp, target)
        return target

    def dll_zip(self, progress=None):
        return self.asset(f"UHC-{self.version}.zip", progress)

    def dll_zip_cached(self):
        a = self.assets.get(f"UHC-{self.version}.zip") or {}
        t = self.dir / "assets" / f"UHC-{self.version}.zip"
        return bool(a.get("sha256")) and t.is_file() and sha256_file(t) == a["sha256"]
