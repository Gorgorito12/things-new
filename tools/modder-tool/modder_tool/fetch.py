"""Where the DLL, the packs and the key list come from: the latest GitHub release and the repository at its tag, an
offline zip, or a local release zip.

Online, the program makes ONE call to the GitHub API (repos/<repo>/releases/latest): it gives the release's tag and
its three assets (UHC-<version>.zip, EngineExtManager.exe, UHC-<version>-offline.zip; before 0.11.9 the exe was
EngineExtManager-<version>.exe), each with GitHub's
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
cache\\<tag>\\assets\\<asset>. A tag's cache is complete only when its release.json is there: it is written last,
after the index and every pack.json are in and checked; a cache without it is not used.

The raw files go through one kept-alive connection per worker thread (http.client): a new TLS connection to
raw.githubusercontent.com often waits 1 to 7 s for its handshake, so 34 pack.json took about 20 s with a connection
each, and take under 2 s on kept connections.

Every request is tried up to 5 times (waits of 0.5, 1, 2 and 4 s) on a dropped connection, a timeout, a 5xx or a
429; never again on a 404 or a SHA-256 mismatch. A 403 or 429 from the API is GitHub's limit of 60 calls an hour.
Each retry is logged (LOG) and counted (STATS["retries"]).

ENGINE_EXT_MANAGER_API and ENGINE_EXT_MANAGER_RAW replace https://api.github.com and https://raw.githubusercontent.com
(the tests point them at a local server). ENGINE_EXT_MANAGER_TAG asks the API for that tag's release instead of the
latest (a test of a new program against a published release).
"""
import concurrent.futures
import hashlib
import io
import http.client
import socket
import time
import json
import os
import pathlib
import re
import shutil
import ssl
import threading
import urllib.parse
import urllib.error
import urllib.request
import zipfile

REPO = "Gorgorito12/things-new"
USER_AGENT = "EngineExtManager"
INDEX = "tools/modder-tool/packs-index.json"
STATS = {"api": 0, "raw": 0, "asset": 0, "retries": 0}  # requests made by this process, for the log and the tests
BACKOFF = [0.5, 1, 2, 4]  # the waits between the tries of one request (the tests set them to 0)
LOG = None  # a function that takes a line: the program's log (retries are written there)
PACK_JSON_WORKERS = 6
PACK_FILE_WORKERS = 8


class OfflineError(Exception):
    """No answer from the server (no internet, or the server is down), or a file that only the network has."""


class BadAsset(Exception):
    """A file whose SHA-256 is not the one it must have, or an asset with no digest to check it against."""


class RateLimited(OfflineError):
    """GitHub's API refused the call: its limit for this address is used up."""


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


def _log(line):
    if LOG is not None:
        try:
            LOG(line)
        except Exception:  # the log must never stop a download
            pass


def _retryable(error):
    if isinstance(error, http.client.InvalidURL):  # a path the request could not carry: the same on every try
        return False
    if isinstance(error, urllib.error.HTTPError):
        return error.code == 429 or error.code >= 500
    return isinstance(error, (urllib.error.URLError, OSError, http.client.HTTPException, socket.timeout))


_KEPT = threading.local()  # {(scheme, host, port): http.client connection} of this thread


class _Response:
    """What _open gives back: a readable body with the status (urllib's response, or a kept connection's)."""

    def __init__(self, raw, done):
        self.raw, self.done = raw, done

    def read(self, *a):
        return self.raw.read(*a)

    def __enter__(self):
        return self.raw

    def __exit__(self, *exc):
        self.done(exc[0] is None)


def _kept_get(url, headers, timeout):
    """GET on this thread's kept connection to url's host; raises urllib.error.HTTPError on a status other than 200,
    and drops the connection on any error (the retry opens a new one)."""
    u = urllib.parse.urlsplit(url)
    key = (u.scheme, u.hostname, u.port)
    pool = getattr(_KEPT, "pool", None)
    if pool is None:
        pool = _KEPT.pool = {}
    conn = pool.get(key)
    if conn is None:
        if u.scheme == "https":
            conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=timeout,
                                               context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=timeout)
        pool[key] = conn
    path = u.path + ("?" + u.query if u.query else "")
    try:
        conn.request("GET", path, headers=dict(headers, Connection="keep-alive"))
        r = conn.getresponse()
        if r.status != 200:
            body = r.read()
            raise urllib.error.HTTPError(url, r.status, r.reason, r.headers, io.BytesIO(body))
    except Exception:
        conn.close()
        pool.pop(key, None)
        raise

    def done(ok):
        if not ok or r.will_close:
            conn.close()
            pool.pop(key, None)

    return _Response(r, done)


def _request(url, timeout=20, accept=None, sink=None, api=False, keep=False, progress=None):
    """GETs url, with the retries above. Returns the body, or writes it to the open file `sink` (from the start again
    on each try; progress(bytes written) after each piece) and returns None."""
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    host, what = url.split("/")[2], urllib.parse.unquote(url.split("/", 3)[-1])
    for attempt in range(len(BACKOFF) + 1):
        try:
            opened = _kept_get(url, headers, timeout) if keep else \
                urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)
            with opened as r:
                if sink is None:
                    return r.read()
                sink.seek(0)
                sink.truncate()
                done = 0
                for piece in iter(lambda: r.read(1 << 16), b""):
                    sink.write(piece)
                    done += len(piece)
                    if progress is not None:
                        progress(done)
                return None
        except Exception as e:  # noqa: BLE001 - sorted below
            code = getattr(e, "code", None)
            if api and code in (403, 429) and (code == 403 or attempt == len(BACKOFF)):
                raise RateLimited("GitHub's limit of 60 requests an hour for this address is used up (the API "
                                  f"answered {code}). Try again later, or use the offline zip (Use a zip...).") from e
            if not _retryable(e) or attempt == len(BACKOFF):
                if isinstance(e, urllib.error.HTTPError):
                    raise OfflineError(f"{host} answered {e.code} for {what}") from e
                if not _retryable(e):
                    raise
                reason = getattr(e, "reason", e)
                raise OfflineError(f"no answer from {host} for {what} after {attempt + 1} tries: {reason}") from e
            STATS["retries"] += 1
            _log(f"retry {attempt + 1} of {what} ({host}) in {BACKOFF[attempt]} s: "
                 f"{getattr(e, 'reason', None) or e}")
            time.sleep(BACKOFF[attempt])


def latest_release(timeout=20):
    """{"version", "tag", "html_url", "assets": {name: {"url", "size", "sha256" or None}}}: the one API call."""
    STATS["api"] += 1
    tag = os.environ.get("ENGINE_EXT_MANAGER_TAG")
    which = f"tags/{tag}" if tag else "latest"
    body = _request(f"{api_base()}/repos/{REPO}/releases/{which}", timeout, "application/vnd.github+json", api=True)
    data = json.loads(body.decode("utf-8"))
    tag = data.get("tag_name", "")
    assets = {}
    for a in data.get("assets", []):
        digest = a.get("digest") or ""
        assets[a["name"]] = {"url": a["browser_download_url"], "size": a.get("size"),
                             "sha256": digest[7:].lower() if digest.lower().startswith("sha256:") else None}
    return {"version": ".".join(map(str, version_tuple(tag))), "tag": tag, "html_url": data.get("html_url", ""),
            "assets": assets}


def check_file(path, sha, name):
    """Deletes `path` and raises BadAsset unless its SHA-256 is `sha`."""
    got = sha256_file(path)
    if got != sha:
        pathlib.Path(path).unlink()
        raise BadAsset(f"{name}: SHA-256 {got[:12]}... is not the release's {sha[:12]}...; refused")


def download_checked(asset, name, target, progress=None):
    """A release asset ({"url", "size", "sha256"}) to `target`, through `target`.part, kept only when its SHA-256 is
    the asset's digest; an asset without a digest is refused before anything is downloaded. progress(bytes)."""
    sha = (asset or {}).get("sha256")
    if not sha:
        raise BadAsset(f"{name} has no SHA-256 digest in the release, so it cannot be checked; refused")
    target = pathlib.Path(target)
    tmp = target.with_name(target.name + ".part")
    STATS["asset"] += 1
    try:
        with open(tmp, "wb") as out:
            _request(asset["url"], 120, sink=out, progress=progress)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    check_file(tmp, sha, name)
    os.replace(tmp, target)
    return target


def _safe(path):
    p = pathlib.PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise BadAsset(f"refused a path outside the repository: {path}")
    return p.as_posix()


class Source:
    """One release: its tag, its assets, and the repository's files at that tag, fetched on demand and cached."""

    def __init__(self, tag, version, assets=None, html_url="", origin="GitHub", offline_zip=None, online=True,
                 progress=None):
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
        jobs = [(e["path"], e["sha256"]) for e in self.index["packs"].values()]
        with concurrent.futures.ThreadPoolExecutor(max_workers=1 if offline_zip else PACK_JSON_WORKERS) as pool:
            for i, _ in enumerate(pool.map(lambda j: self.file(*j), jobs), 1):  # every pack.json: the Packs tab
                if progress:                                                    # lists them
                    progress(i, len(jobs))
        self._write_release_json()  # last: from now on this tag's cache is complete

    # --- making one ----------------------------------------------------------------------------------------------

    @classmethod
    def from_github(cls, timeout=20, progress=None):
        """The latest release (one API call), its index and every pack.json; progress(i, n) after each pack.json."""
        rel = latest_release(timeout)
        dll = f"UHC-{rel['version']}.zip"
        if dll not in rel["assets"]:
            raise BadAsset(f"the release {rel['tag']} has no {dll}")
        return cls(rel["tag"], rel["version"], rel["assets"], rel["html_url"], "GitHub", progress=progress)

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
        """The newest release whose cache is complete (a start with no internet), or None. A tag folder without
        release.json, or whose index or pack.json files are missing or changed, is not used."""
        root = home() / "cache"
        found = []
        for info in root.glob("*/release.json") if root.exists() else []:
            try:
                data = json.loads(info.read_text(encoding="utf-8"))
                found.append((version_tuple(data["version"]), data))
            except (ValueError, KeyError, OSError):
                continue
        for _, data in sorted(found, key=lambda x: x[0], reverse=True):
            assets = {n: {"url": None, "size": None, "sha256": s} for n, s in data.get("assets", {}).items()}
            try:
                return cls(data["tag"], data["version"], assets, "", "the cache", online=False)
            except (OfflineError, BadAsset, ValueError, KeyError, OSError) as e:
                _log(f"the cache of {data.get('tag')} is incomplete ({e}); not used")
        return None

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
        url = f"{raw_base()}/{urllib.parse.quote(self.tag)}/{urllib.parse.quote(path, safe='/')}"  # spaces: %20
        return _request(url, 20, keep=True)  # a stuck handshake is tried again sooner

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
        info = self.dir / "release.json"
        if info.exists() and self.online:
            info.unlink()  # rebuilt at the end of this start: an interrupted start leaves no complete mark
        data = json.loads(self.file(INDEX).read_text(encoding="utf-8"))
        if not isinstance(data.get("packs"), dict) or "catalog" not in data:
            raise BadAsset(f"{INDEX} at {self.tag} is not an index of packs")
        return data

    def _write_release_json(self):
        tmp = self.dir / "release.json.part"
        tmp.write_text(json.dumps(
            {"tag": self.tag, "version": self.version,
             "assets": {n: a.get("sha256") for n, a in self.assets.items() if a.get("sha256")}}, indent=1),
            encoding="utf-8")
        os.replace(tmp, self.dir / "release.json")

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
        with concurrent.futures.ThreadPoolExecutor(max_workers=1 if self.offline_zip else PACK_FILE_WORKERS) as pool:
            for _ in pool.map(lambda j: self.file(*j), jobs):
                pass
        return done + [name]

    def ensure_packs(self, names, progress=None, cancel=None):
        """ensure_pack for several packs at once: their files and their dependencies' files, each file once, in one
        pool of PACK_FILE_WORKERS (each file with the retries of _request). progress(done, total, path) after each
        file; cancel (a threading.Event) skips the files not started yet. Returns (complete, failed): the packs whose
        files are all there now, dependencies first, and {pack: the reason} for the others."""
        order, seen = [], set()

        def visit(n):
            if n not in seen:
                seen.add(n)
                for dep in self.pack_meta(n).get("depends", []):
                    visit(dep)
                order.append(n)

        for n in names:
            visit(n)
        jobs, owners = {}, {}
        for n in order:
            meta = self.pack_meta(n)
            if not meta.get("hashes"):
                raise BadAsset(f"wol-fixes/{n}/pack.json has no hashes: its files cannot be checked")
            base = pathlib.PurePosixPath(self.index["packs"][n]["path"]).parent.as_posix()
            owners[n] = [f"{base}/{rel}" for rel in meta["hashes"]]
            for rel, sha in meta["hashes"].items():
                p = f"{base}/{rel}"
                if not ((self.dir / p).is_file() and sha256_file(self.dir / p) == sha):
                    jobs[p] = sha
        total, count, errors = len(jobs), [0], {}

        def one(item):
            path, sha = item
            if cancel is not None and cancel.is_set():
                return
            try:
                self.file(path, sha)
            except Exception as e:  # noqa: BLE001 - the pack that owns the file is reported as failed
                errors[path] = e
                return
            count[0] += 1
            if progress:
                progress(count[0], total, path)

        if jobs:
            with concurrent.futures.ThreadPoolExecutor(
                    max_workers=1 if self.offline_zip else PACK_FILE_WORKERS) as pool:
                list(pool.map(one, jobs.items()))
        complete, failed = [], {}
        for n in order:
            bad = [p for p in owners[n] if p in errors]
            missing = [p for p in owners[n] if not (self.dir / p).is_file()]
            deps = [d for d in self.pack_meta(n).get("depends", []) if d in failed]
            if bad:
                failed[n] = f"{bad[0].rsplit('/', 1)[-1]}: {errors[bad[0]]}"
            elif deps:
                failed[n] = f"it needs {deps[0]}, which did not download"
            elif missing:
                failed[n] = "cancelled"
            else:
                complete.append(n)
        return complete, failed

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
        if self.offline_zip:
            tmp = target.with_name(name + ".part")
            with zipfile.ZipFile(self.offline_zip) as z, z.open(name) as f, open(tmp, "wb") as out:
                shutil.copyfileobj(f, out)
            check_file(tmp, sha, name)
            os.replace(tmp, target)
            return target
        if self.online and a.get("url"):
            return download_checked(a, name, target, progress)
        raise OfflineError(f"{name} is not in the cache, and there is no connection to download it")

    def dll_zip(self, progress=None):
        return self.asset(f"UHC-{self.version}.zip", progress)

    def dll_zip_cached(self):
        a = self.assets.get(f"UHC-{self.version}.zip") or {}
        t = self.dir / "assets" / f"UHC-{self.version}.zip"
        return bool(a.get("sha256")) and t.is_file() and sha256_file(t) == a["sha256"]
