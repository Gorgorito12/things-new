"""A local server with the shape of GitHub's latest-release API, serving the files of a folder as its assets.
Nothing is published: the program is pointed at it with ENGINE_EXT_MANAGER_API=http://127.0.0.1:<port>.

    python -I fakerelease.py <folder with manifest.json and the assets> [--port 8765] [--tag v0.10.0]
                             [--corrupt <asset name>]   serve that asset with one byte changed
"""
import http.server
import json
import pathlib
import sys
import threading

REPO = "Gorgorito12/things-new"


def make_handler(folder, tag, corrupt=()):
    folder = pathlib.Path(folder)

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            host = f"http://{self.headers.get('Host')}"
            if self.path == f"/repos/{REPO}/releases/latest":
                assets = [{"name": p.name, "size": p.stat().st_size,
                           "browser_download_url": f"{host}/download/{tag}/{p.name}"}
                          for p in sorted(folder.iterdir()) if p.is_file()]
                body = json.dumps({"tag_name": tag, "html_url": f"{host}/releases/tag/{tag}",
                                   "assets": assets}).encode()
                return self.send(200, body)
            prefix = f"/download/{tag}/"
            if self.path.startswith(prefix):
                p = folder / self.path[len(prefix):]
                if p.is_file():
                    data = bytearray(p.read_bytes())
                    if p.name in corrupt:
                        data[len(data) // 2] ^= 0xFF
                    return self.send(200, bytes(data), "application/octet-stream")
            self.send(404, b'{"message": "Not Found"}')

    return Handler


def serve(folder, port=0, tag="v0.10.0", corrupt=()):
    """Starts the server in a thread; returns (server, base URL)."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(folder, tag, corrupt))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


if __name__ == "__main__":
    args = sys.argv[1:]
    port = int(args[args.index("--port") + 1]) if "--port" in args else 8765
    tag = args[args.index("--tag") + 1] if "--tag" in args else "v0.10.0"
    corrupt = [args[i + 1] for i, a in enumerate(args) if a == "--corrupt"]
    srv, url = serve(args[0], port, tag, corrupt)
    print(f"serving {args[0]} as release {tag} at {url}", flush=True)
    threading.Event().wait()
