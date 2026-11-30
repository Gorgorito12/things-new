"""A local stand-in for GitHub: the latest-release API and raw.githubusercontent.com, for testing Engine Ext Manager
without publishing anything. The program is pointed at it with
    ENGINE_EXT_MANAGER_API=http://127.0.0.1:<port>   ENGINE_EXT_MANAGER_RAW=http://127.0.0.1:<port>/raw

    python -I fakerelease.py --assets <folder with the release's files> --tag 0.11.1
                             (--git <repository> --ref <commit> | --tree <folder>) [--port 8765]
                             [--corrupt <asset name or repository path>] [--no-digest <asset name>]
                             [--drop-rate 0.2 [--seed N]] [--drop-first N] [--rate <bytes per second>]

The assets get a "digest" (sha256:...) as GitHub gives them, unless --no-digest names them. The repository's files at
the tag come from a commit of a git repository (the bytes git stores, as raw.githubusercontent.com serves them) or
from a folder. --corrupt serves that file with one byte changed. --drop-rate drops that share of the connections at
random (a reset, as raw.githubusercontent.com sometimes does); --drop-first drops the first N tries of every path.
--rate sends the assets at that speed (a download's progress, for the screenshots).
GET /stats gives the requests served, by kind, and the drops.
"""
import hashlib
import http.server
import json
import pathlib
import random
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.parse

REPO = "Gorgorito12/things-new"


def make_handler(assets, tag, git=None, ref=None, tree=None, corrupt=(), no_digest=(), counts=None, drop_rate=0.0,
                 seed=None, drop_first=0, api_status=None, drop_kinds=("api", "raw", "asset"), rate=0):
    assets = pathlib.Path(assets)
    rng = random.Random(seed)
    tries = {}
    lock = threading.Lock()

    def repo_file(path):
        if tree is not None:
            p = pathlib.Path(tree) / path
            return p.read_bytes() if p.is_file() else None
        r = subprocess.run(["git", "-C", str(git), "cat-file", "blob", f"{ref}:{path}"], capture_output=True)
        return r.stdout if r.returncode == 0 else None

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json", slow=False):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not (slow and rate):
                self.wfile.write(body)
                return
            piece = max(1024, int(rate) // 20)
            for i in range(0, len(body), piece):
                self.wfile.write(body[i:i + piece])
                time.sleep(piece / rate)

        def do_GET(self):
            host = f"http://{self.headers.get('Host')}"
            if self.path == "/stats":  # the requests served so far (not counted)
                return self.send(200, json.dumps(counts or {}).encode())
            kind = "api" if self.path.startswith("/repos/") else "raw" if self.path.startswith("/raw/") else "asset"
            with lock:
                if counts is not None:
                    counts[kind] = counts.get(kind, 0) + 1
                tries[self.path] = tries.get(self.path, 0) + 1
                drop = kind in drop_kinds and (tries[self.path] <= drop_first or
                                               (drop_rate and rng.random() < drop_rate))
                if drop and counts is not None:
                    counts["dropped"] = counts.get("dropped", 0) + 1
            if drop:  # a reset, with no answer: what the client sees as WinError 10054
                self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                self.close_connection = True
                self.connection.close()
                return
            if self.path.startswith(f"/repos/{REPO}/releases/") and api_status:
                return self.send(api_status, b'{"message": "API rate limit exceeded"}')
            if self.path in (f"/repos/{REPO}/releases/latest", f"/repos/{REPO}/releases/tags/{tag}"):
                out = []
                for p in sorted(assets.iterdir()):
                    if p.is_file():
                        a = {"name": p.name, "size": p.stat().st_size,
                             "browser_download_url": f"{host}/download/{tag}/{p.name}"}
                        if p.name not in no_digest:
                            a["digest"] = "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest()
                        out.append(a)
                body = json.dumps({"tag_name": tag, "html_url": f"{host}/releases/tag/{tag}", "assets": out})
                return self.send(200, body.encode())
            data, name = None, None
            if self.path.startswith(f"/download/{tag}/"):
                name = self.path.rsplit("/", 1)[1]
                p = assets / name
                data = p.read_bytes() if p.is_file() else None
            elif self.path.startswith(f"/raw/{REPO}/{tag}/"):
                name = urllib.parse.unquote(self.path[len(f"/raw/{REPO}/{tag}/"):])  # as GitHub, %20 is a space
                data = repo_file(name)
            if data is None:
                return self.send(404, b"404: Not Found", "text/plain")
            if name in corrupt:
                data = bytearray(data)
                data[len(data) // 2] ^= 0xFF
                data = bytes(data)
            self.send(200, data, "application/octet-stream", slow=kind == "asset")

    return Handler


def serve(assets, tag, port=0, **kw):
    """Starts the server in a thread; returns (server, base URL)."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(assets, tag, **kw))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


if __name__ == "__main__":
    a = sys.argv[1:]

    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default

    def many(name):
        return [a[i + 1] for i, x in enumerate(a) if x == name]

    counts = {}
    srv, url = serve(opt("--assets"), opt("--tag", "0.11.1"), int(opt("--port", "8765")), git=opt("--git"),
                     ref=opt("--ref"), tree=opt("--tree"), corrupt=many("--corrupt"), no_digest=many("--no-digest"),
                     counts=counts, drop_rate=float(opt("--drop-rate", "0")),
                     seed=int(opt("--seed")) if opt("--seed") else None, drop_first=int(opt("--drop-first", "0")),
                     rate=float(opt("--rate", "0")))
    print(f"serving tag {opt('--tag', '0.11.1')} at {url} (API) and {url}/raw (raw)", flush=True)
    try:
        threading.Event().wait()
    finally:
        print(f"requests: {counts}", flush=True)
