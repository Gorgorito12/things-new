"""The packs: their pack.json, their status, and running their apply_fix.py in this process.

A pack's script reads sys.argv and ends with sys.exit(...) or by returning; here it runs with runpy, its own
sys.argv, its output captured, and SystemExit caught. What its exit means:
- 0 (or no exit): done; for --check, the packs that say so in pack.json ("check_exit") use 0 for "all applied";
- a text (sys.exit("apply_fix: ...")): an error, the text is the message;
- 1: an error (its output says why), or for --check of a "check_exit" pack, "not all applied";
- 2 (editor, min-ui): refused or a wrong command line; the message is in its output.
The program always passes --no-cfg to a pack that writes keys, and writes those keys itself (pack.json "keys").
"""
import contextlib
import io
import json
import pathlib
import re
import runpy
import sys
import threading

CONTRACT = 1
_LOCK = threading.Lock()  # one pack script at a time: they share sys.argv, sys.stdout and the cwd

NEGATIVE = re.compile(r"\b(not applied|missing|absent|does not have|does not name|no faith|as WoL ships it|"
                      r"stock|other|differs|neither)\b|[1-9]\d* not fixed|: no\b|: off\b|\boff \(|: none\b",
                      re.I)
POSITIVE = re.compile(r"\b(applied|present|fixed|has the|has a|yes|on\b|new clip|new art|dances|names)\b",
                      re.I)


def classify(line, ignore=()):
    """+1 when a --check line says something is applied, -1 when it says something is not, 0 when it says neither."""
    if any(re.search(r, line) for r in ignore):
        return 0
    m = re.search(r"\b(\d+) of (\d+)\b", line)
    if m:
        return 1 if m.group(1) == m.group(2) and m.group(2) != "0" else -1
    if re.search(r"(^|: )0 \w", line):
        return -1
    if NEGATIVE.search(line):
        return -1
    return 1 if POSITIVE.search(line) else 0


class Result:
    def __init__(self, code, output, message=""):
        self.code, self.output, self.message = code, output, message

    @property
    def ok(self):
        return self.code == 0

    def __repr__(self):
        return f"Result({self.code}, {self.message or self.output[-80:]!r})"


class Pack:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.meta = json.loads((self.folder / "pack.json").read_text(encoding="utf-8"))
        if self.meta.get("contract", 1) > CONTRACT:
            raise ValueError(f"{self.folder.name}: pack.json contract {self.meta['contract']} is newer than this program")
        self.name = self.meta["name"]

    def __repr__(self):
        return f"Pack({self.name})"

    title = property(lambda self: self.meta.get("title", self.name))
    description = property(lambda self: self.meta.get("description", ""))
    options = property(lambda self: self.meta.get("options", []))
    depends = property(lambda self: self.meta.get("depends", []))
    requires_applied = property(lambda self: self.meta.get("requires_applied", []))
    excludes = property(lambda self: self.meta.get("excludes", []))
    replaces_whole = property(lambda self: self.meta.get("replaces_whole_files", []))  # game files it replaces whole
    edits = property(lambda self: self.meta.get("edits", []))  # data files it changes in place
    conflicts = property(lambda self: self.meta.get("conflicts", []))
    external = property(lambda self: self.meta.get("requires_external"))
    writes_cfg = property(lambda self: bool(self.meta.get("no_cfg_flag")))

    @property
    def script(self):
        return self.folder / "apply_fix.py"

    @property
    def downloaded(self):
        return self.script.exists()

    def size(self):
        """Bytes of the files the pack ships (pack.json "files"; a folder counts with what is in it); before the
        download, the size of its zip."""
        if not self.downloaded:
            return self.meta.get("size", self.meta.get("_download_size", 0))
        total = 0
        for rel in self.meta.get("files", []):
            p = self.folder / rel
            if p.is_dir():
                total += sum(q.stat().st_size for q in p.rglob("*") if q.is_file())
            elif p.is_file():
                total += p.stat().st_size
        return total

    def missing_files(self):
        return [rel for rel in self.meta.get("files", []) if not (self.folder / rel).exists()]

    # --- options -------------------------------------------------------------------------------------------------

    def defaults(self):
        return {o["name"]: o.get("default") for o in self.options}

    def validate(self, values):
        """A list of problems with these option values, in plain words ([] when they are fine)."""
        problems = []
        for o in self.options:
            v = values.get(o["name"], o.get("default"))
            if v in (None, "", False):
                continue
            label = o.get("label", o["name"])
            if o["type"] in ("number", "integer"):
                try:
                    n = float(v) if o["type"] == "number" else int(str(v))
                except ValueError:
                    problems.append(f"{label}: a {'whole ' if o['type'] == 'integer' else ''}number is needed")
                    continue
                lo, hi = o.get("min"), o.get("max")
                if lo is not None and (n <= lo if o.get("min_exclusive") else n < lo):
                    problems.append(f"{label}: {'above' if o.get('min_exclusive') else 'at least'} {lo}")
                if hi is not None and n > hi:
                    problems.append(f"{label}: at most {hi}")
            elif o["type"] == "choice" and str(v) not in [str(c) for c in o.get("choices", [])]:
                problems.append(f"{label}: one of {', '.join(map(str, o['choices']))}")
            need = o.get("requires")
            if need and values.get(need, self.defaults().get(need)) in (None, "", False):
                other = next((p.get("label", need) for p in self.options if p["name"] == need), need)
                problems.append(f"{label} needs {other}")
        return problems

    def args(self, values):
        """The script's command line options for these values (options with no "arg" are the program's own)."""
        out = []
        for o in self.options:
            v = values.get(o["name"], o.get("default"))
            arg = o.get("arg")
            if not arg or v in (None, "", False):
                continue
            if o["type"] == "flag":
                out.append(arg)
            elif o["type"] == "choice" and str(v) == str(o.get("default")) and o.get("omit_default", True):
                continue
            else:
                out += [arg, str(v)]
        return out

    def keys(self, values=None, every=False):
        """[(key, args, mode)] the cfg needs for these option values (every=True: all the pack may write)."""
        values = values or {}
        out = []
        for k in self.meta.get("keys", []):
            when = k.get("when")
            if when and not every and values.get(when, self.defaults().get(when)) in (None, "", False):
                continue
            words = k["line"].split()
            out.append((words[0], " ".join(words[1:]), k.get("mode", "single")))
        return out

    # --- running -------------------------------------------------------------------------------------------------

    def run(self, game, extra, force=False):
        """Runs apply_fix.py <game> <extra...> in this process. Returns a Result."""
        argv = [str(self.script), str(game)] + list(extra)
        if self.writes_cfg and "--no-cfg" not in argv:
            argv.append("--no-cfg")
        if force and "--force" not in argv:
            argv.append("--force")
        out = io.StringIO()
        code = 0
        with _LOCK:
            saved, saved_bytecode = sys.argv, sys.dont_write_bytecode
            sys.argv = argv
            sys.dont_write_bytecode = True  # no __pycache__ in the pack folders (oil-panel imports faith-panel)
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    try:
                        runpy.run_path(str(self.script), run_name="__main__")
                    except SystemExit as e:
                        code = e.code
            except Exception as e:  # a bug in a pack: reported, never fatal for the program
                return Result(1, out.getvalue(), f"{type(e).__name__}: {e}")
            finally:
                sys.argv, sys.dont_write_bytecode = saved, saved_bytecode
        text = out.getvalue()
        if code is None:
            code = 0
        if isinstance(code, str):
            message = code.strip()
            if message.startswith(("Wars of Liberty", '"""')) or "python apply_fix.py" in message:
                message = "the pack did not accept that command line"
            return Result(1, text + code + "\n", message)
        message = ""
        if code:
            lines = [l for l in text.strip().splitlines() if l.strip()]
            message = lines[-1] if lines else f"exit code {code}"
            if code == 2 and "python apply_fix.py" in text:
                message = "the pack did not accept that command line"
        return Result(int(code), text, message)

    def apply(self, game, values, force=False):
        return self.run(game, self.args(values), force)

    def restore(self, game, force=False):
        return self.run(game, ["--restore"], force)

    def check(self, game, force=False):
        """--check, in each mode of pack.json "check_modes" (faith-panel, oil-panel: a check in the wrong mode stops
        with "applied in another mode") until one answers. The result's .mode is the arguments of that mode."""
        r = None
        for mode in self.meta.get("check_modes", [[]]):
            r = self.run(game, ["--check"] + list(mode), force)
            r.mode = list(mode)
            if "another mode" not in (r.message + r.output):
                return r
        return r

    # --- status --------------------------------------------------------------------------------------------------

    def backup_present(self, game):
        game = pathlib.Path(game)
        b = self.meta.get("backup")
        if b:
            return (game / b).exists()
        marker = self.meta.get("backup_marker")  # trigger-names: <file>.names-orig copies
        if marker:
            return any(game.glob(marker))
        return False

    def status(self, game):
        """("not applied" | "applied" | "partial" | "unknown", the check's output)."""
        if self.external:
            return "console only", ""
        backup = self.backup_present(game)
        if not self.downloaded:
            return ("applied, not downloaded" if backup else "not downloaded"), ""
        r = self.check(game)
        lines = [l for l in r.output.splitlines() if l.strip() and not l.lower().startswith(("backup", "mode:"))]
        marks = [classify(l, self.meta.get("status_ignore", [])) for l in lines]
        if self.meta.get("check_exit"):
            if r.code == 0:
                return "applied", r.output
            return ("partial" if backup or 1 in marks else "not applied"), r.output
        if r.code not in (0, None):
            return "unknown", r.output + r.message
        if backup and -1 not in marks:
            return "applied", r.output
        if backup or 1 in marks:
            return "partial", r.output
        return "not applied", r.output


def load_all(root):
    """{name: Pack} for every folder of `root` with a pack.json, but the hidden ones (_common: code that packs
    share, downloaded as a dependency, never applied)."""
    out = {}
    for p in sorted(pathlib.Path(root).iterdir()):
        if (p / "pack.json").is_file():
            pack = Pack(p)
            if not pack.meta.get("hidden"):
                out[pack.name] = pack
    return out


def backup_files(game, pack):
    """The files a pack's --restore will write or delete, relative to the game folder: what its backup holds and
    what its manifest says it added (manifests call the changed files "changed", or "replaced"). Used to take a
    copy before removing a pack the program did not apply."""
    game = pathlib.Path(game)
    out = set()
    b = pack.meta.get("backup")
    if b and (game / b).is_dir():
        root = game / b
        for p in root.rglob("*"):
            if p.is_file():
                rel = p.relative_to(root).as_posix()
                out.add(f"{b}/{rel}")
                if p.name not in ("manifest.json", "added.txt", "created.txt", "new-files.txt"):
                    out.add(rel)
        m = root / "manifest.json"
        if m.exists():
            data = json.loads(m.read_text(encoding="utf-8"))
            for k in ("added", "changed", "replaced", "removed"):
                out.update(data.get(k, []))
        for listing in ("added.txt", "created.txt", "new-files.txt"):
            if (root / listing).exists():
                out.update(l.strip().replace("\\", "/") for l in (root / listing).read_text(encoding="utf-8").split())
    marker = pack.meta.get("backup_marker")
    if marker:
        for p in game.glob(marker):
            rel = p.relative_to(game).as_posix()
            out.add(rel)
            out.add(rel[: -len(".names-orig")] if rel.endswith(".names-orig") else rel)
    return sorted(out)
