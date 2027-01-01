"""engine-ext.cfg with a block the program manages.

The program's lines go between two marker lines; every other line of the file is kept byte for byte, and its
active key lines are shown as "set by hand". The DLL reads the file like this (src/config.cpp): a line whose first
word starts with # is a comment, anything after // is a comment, keys are case-insensitive, `key=value` is
`key value`, and a key may have several lines (each one an entry).

A line in the block may end with `// pack: a, b`: the packs that need it. A line with no such tail was chosen in
the Options tab. `//` is a comment for the DLL, so the tail changes nothing for the game.
"""
import re

BEGIN = "# --- modder tool ---"
END = "# --- end ---"
PACK_TAIL = re.compile(r"\s*//\s*pack:\s*(.*)$")


def words(line):
    """The words the DLL reads from one line: [] for a comment or a blank line."""
    line = line.split("//", 1)[0]
    parts = line.replace("\t", " ").replace("\r", " ").split()
    if not parts or parts[0].startswith("#"):
        return []
    key = parts[0]
    rest = parts[1:]
    if "=" in key:
        key, value = key.split("=", 1)
        if value:
            rest = [value] + rest
    elif rest and rest[0].startswith("="):
        rest[0] = rest[0][1:]
        if not rest[0]:
            rest = rest[1:]
    return [key] + rest if key else []


class Entry:
    """One key line of the managed block."""

    def __init__(self, key, args="", packs=()):
        self.key = key
        self.args = " ".join(str(args).split())
        self.packs = list(dict.fromkeys(packs))

    @property
    def line(self):
        text = f"{self.key} {self.args}".rstrip()
        return text + (f"  // pack: {', '.join(self.packs)}" if self.packs else "")

    def __repr__(self):
        return f"Entry({self.line!r})"

    def __eq__(self, other):
        return isinstance(other, Entry) and self.line == other.line


class CfgFile:
    """The text of one cfg file, split into the lines before the block, the block and the lines after it."""

    def __init__(self, data=b""):
        self.original = bytes(data)
        text = self.original.decode("latin-1")  # any byte survives the round trip
        self.newline = "\r\n" if "\r\n" in text or not text else "\n"
        lines = text.splitlines(keepends=True)
        begin = next((i for i, l in enumerate(lines) if l.strip() == BEGIN), None)
        end = next((i for i, l in enumerate(lines) if l.strip() == END and begin is not None and i > begin), None)
        if begin is None or end is None:
            self.before, self.block_lines, self.after = lines, [], []
            self.has_block = False
        else:
            self.before, self.block_lines, self.after = lines[:begin], lines[begin + 1:end], lines[end + 1:]
            self.has_block = True
        self.entries = []
        for line in self.block_lines:
            w = words(line)
            if not w:
                continue
            m = PACK_TAIL.search(line.rstrip("\r\n"))
            packs = [p.strip() for p in m.group(1).split(",") if p.strip()] if m else []
            self.entries.append(Entry(w[0], " ".join(w[1:]), packs))

    @classmethod
    def load(cls, path):
        return cls(path.read_bytes() if path.exists() else b"")

    # --- reading -------------------------------------------------------------------------------------------------

    def hand_lines(self):
        """{lowercase key: [words after the key, ...]} for the active lines outside the block."""
        out = {}
        for line in self.before + self.after:
            w = words(line)
            if w:
                out.setdefault(w[0].lower(), []).append(w[1:])
        return out

    def find(self, key):
        return [e for e in self.entries if e.key.lower() == key.lower()]

    def active_keys(self):
        """Every key the DLL will read, block and hand lines together, lowercase."""
        return set(self.hand_lines()) | {e.key.lower() for e in self.entries}

    # --- changing the block --------------------------------------------------------------------------------------

    def set_option(self, key, on, args=""):
        """The Options tab: the key on (with these arguments) or off. A line a pack needs stays while that pack is
        applied; switching such a key off only drops the Options tab's own claim (a line with no pack tail)."""
        mine = [e for e in self.find(key) if not e.packs]
        packs = [e for e in self.find(key) if e.packs]
        if on:
            if mine:
                mine[0].args = " ".join(str(args).split())
                for extra in mine[1:]:
                    self.entries.remove(extra)
            elif packs and not args:
                pass  # a pack's line already turns it on
            else:
                self.entries.append(Entry(key, args))
        else:
            for e in mine:
                self.entries.remove(e)

    def add_pack_line(self, pack, key, args="", mode="single"):
        """A line the pack needs. mode: "single" (the DLL reads one line of the key), "multi" (each line is an entry,
        as techGadgets) or "merge" (one line holds every pack's arguments, as turretArc: a second line is ignored).
        Returns "added", "shared" (the same line was there: the pack is added to its tail), "merged" (its arguments
        were added to the key's line), "by hand" (an active line outside the block sets the key: nothing written) or
        "different" (single: the block has the key with other arguments, which are kept)."""
        if key.lower() in self.hand_lines():
            return "by hand"
        args = " ".join(str(args).split())
        same = [e for e in self.find(key) if e.args == args]
        if same:
            if pack not in same[0].packs:
                same[0].packs.append(pack)
            return "shared"
        others = self.find(key)
        if others and mode == "merge":
            e = others[0]
            if args and args not in e.args:
                e.args = f"{e.args} {args}".strip()
            if pack not in e.packs:
                e.packs.append(pack)
            return "merged"
        if others and mode != "multi":
            if pack not in others[0].packs:
                others[0].packs.append(pack)
            return "different"
        self.entries.append(Entry(key, args, [pack]))
        return "added"

    def drop_pack(self, pack, merged=()):
        """Takes the pack off every tail; a line no one needs any more goes. merged: [(key, args)] the pack added to a
        shared "merge" line, taken out of it when other packs still need the line."""
        for e in list(self.entries):
            if pack in e.packs:
                e.packs.remove(pack)
                if not e.packs:
                    self.entries.remove(e)
                    continue
                for key, args in merged:
                    a = " ".join(str(args).split())
                    if key.lower() == e.key.lower() and a and a in e.args and e.args != a:
                        e.args = " ".join(e.args.replace(a, " ", 1).split())

    # --- writing -------------------------------------------------------------------------------------------------

    def render(self):
        """The file's bytes: the lines outside the block untouched; no block at all when it is empty."""
        nl = self.newline
        out = list(self.before)
        if self.entries:
            if out and not out[-1].endswith(("\n", "\r")):
                out[-1] = out[-1] + nl
            out.append(BEGIN + nl)
            out += [e.line + nl for e in self.entries]
            out.append(END + nl)
        out += self.after
        return "".join(out).encode("latin-1")

    def changed_lines(self):
        """(removed, added) key lines between the file as loaded and as it would be written."""
        old = [l.rstrip("\r\n") for l in self.original.decode("latin-1").splitlines()]
        new = [l.rstrip("\r\n") for l in self.render().decode("latin-1").splitlines()]
        keep = lambda l: l.strip() and l.strip() not in (BEGIN, END)
        removed = [l for l in old if l not in new and keep(l)]
        added = [l for l in new if l not in old and keep(l)]
        return removed, added
