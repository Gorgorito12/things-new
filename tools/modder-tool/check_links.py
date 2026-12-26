"""Checks every page Engine Ext Manager links to: each key's "Docs" and "Measured" sections, each pack's folder, its
README and its MANUAL.md.

    python -I tools/modder-tool/check_links.py [--ref <git ref> | --worktree]   before publishing: in the repository at that
                                                                         ref (default HEAD), the file is there and,
                                                                         for a section, its heading too
    python -I tools/modder-tool/check_links.py --github --tag <tag>      after publishing: a HEAD request for every
                                                                         page at the tag (github.com, not the API) and
                                                                         the anchors read from the raw files

The links are made as the program makes them (modder_tool/links.py), from the catalog.json and the pack.json files
of that ref (or of the tag on GitHub). Exit code 0 when every link resolves; each broken one is printed.
"""
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from modder_tool import fetch, links  # noqa: E402
import make_catalog  # noqa: E402


def git_show(ref, path):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def git_dir(ref, path):
    r = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", f"{ref}:{path}"], capture_output=True,
                       text=True)
    return r.returncode == 0 and bool(r.stdout.strip())


def anchors(text):
    """The anchors of a Markdown text, as GitHub makes them (make_catalog.slug, repeats numbered)."""
    out, seen, fenced = set(), {}, False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not line.startswith("#"):
            continue
        title = line.lstrip("#").strip().rstrip("#").strip()
        if not title or not line[len(line) - len(line.lstrip("#")):].startswith(" "):
            continue
        a = make_catalog.slug(title)
        n = seen.get(a, 0)
        seen[a] = n + 1
        out.add(a if n == 0 else f"{a}-{n}")
    return out


def wanted(read_text, list_packs):
    """[(what, url, repository path, anchor or None, is a folder)] for every link."""
    out = []
    cat = json.loads(read_text("tools/modder-tool/modder_tool/catalog.json"))
    tag = "TAG"
    for e in cat["keys"]:
        for field, label in (("guide", "Docs"), ("perf", "Measured")):
            if e.get(field):
                page, _, anchor = e[field].partition("#")
                out.append((f"{e['key']} {label}", links.doc(tag, e[field]), f"docs/{page}", anchor, False))
    for name in list_packs():
        meta = json.loads(read_text(f"wol-fixes/{name}/pack.json"))
        if meta.get("hidden"):
            continue
        out.append((f"{name} Pack page", links.pack_page(tag, name), f"wol-fixes/{name}", None, True))
        for field, label in (("readme", "Read me"), ("manual", "How to add it by hand")):
            if meta.get(field):
                out.append((f"{name} {label}", links.pack_file(tag, name, meta[field]),
                            f"wol-fixes/{name}/{meta[field]}", None, False))
    return out


def head(url, tries=4):
    """The status of a HEAD request; a 429 or 5xx (github.com under load) is tried again after 2, 4 and 8 s."""
    import time
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD",
                                                               headers={"User-Agent": fetch.USER_AGENT}), timeout=30):
                return 200
        except urllib.error.HTTPError as e:
            if e.code not in (429,) and e.code < 500 or i == tries - 1:
                return e.code
        except (urllib.error.URLError, OSError):
            if i == tries - 1:
                return "no answer"
        time.sleep(2 ** (i + 1))
    return "no answer"


def main(argv):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    bad, cache = [], {}
    if "--github" in argv:
        tag = opt("--tag") or sys.exit("check_links: --github needs --tag <tag>")
        raw = f"https://raw.githubusercontent.com/{fetch.REPO}/{urllib.parse.quote(tag)}/"

        def read_text(path):
            if path not in cache:
                with urllib.request.urlopen(raw + urllib.parse.quote(path), timeout=30) as r:
                    cache[path] = r.read().decode("utf-8", errors="replace")
            return cache[path]

        index = json.loads(read_text("tools/modder-tool/packs-index.json"))
        items = wanted(read_text, lambda: sorted(index["packs"]))
        for what, url, path, anchor, folder in items:
            url = url.replace("/TAG/", f"/{urllib.parse.quote(tag)}/")
            code = head(url)
            if code != 200:
                bad.append(f"{what}: {url} answered {code}")
                continue
            if anchor and anchor not in anchors(read_text(path)):
                bad.append(f"{what}: {path} has no heading #{anchor}")
        where = f"GitHub at {tag}"
    elif "--worktree" in argv:  # the working folder, before a commit
        def read_text(path):
            p = ROOT / path
            if not p.is_file():
                raise FileNotFoundError(path)
            return p.read_text(encoding="utf-8", errors="replace")

        items = wanted(read_text, lambda: sorted(p.parent.name for p in (ROOT / "wol-fixes").glob("*/pack.json")))
        for what, url, path, anchor, folder in items:
            if folder:
                if not (ROOT / path).is_dir():
                    bad.append(f"{what}: no folder {path}")
                continue
            try:
                text = read_text(path)
            except FileNotFoundError:
                bad.append(f"{what}: no file {path}")
                continue
            if anchor and anchor not in anchors(text):
                bad.append(f"{what}: {path} has no heading #{anchor}")
        where = "the working folder"
    else:
        ref = opt("--ref", "HEAD")

        def read_text(path):
            if path not in cache:
                data = git_show(ref, path)
                cache[path] = None if data is None else data.decode("utf-8", errors="replace")
            if cache[path] is None:
                raise FileNotFoundError(path)
            return cache[path]

        def list_packs():
            r = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", f"{ref}:wol-fixes"],
                               capture_output=True, text=True)
            return [n for n in r.stdout.split() if git_show(ref, f"wol-fixes/{n}/pack.json") is not None]

        items = wanted(read_text, list_packs)
        for what, url, path, anchor, folder in items:
            if folder:
                if not git_dir(ref, path):
                    bad.append(f"{what}: no folder {path} at {ref}")
                continue
            try:
                text = read_text(path)
            except FileNotFoundError:
                bad.append(f"{what}: no file {path} at {ref}")
                continue
            if anchor and anchor not in anchors(text):
                bad.append(f"{what}: {path} has no heading #{anchor}")
        where = f"the repository at {ref}"
    for b in bad:
        print("BROKEN: " + b)
    print(f"check_links: {len(items)} links checked in {where}, {len(bad)} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
