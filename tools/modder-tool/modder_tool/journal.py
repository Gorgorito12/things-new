"""The record of every change the program makes to a game folder, for "Restore everything".

Each action is one entry, undone in reverse order:
- "files": copies of files taken before the program wrote, created or deleted them (and the folders it made);
  undo puts each file back byte for byte, deletes the ones that did not exist, and removes those folders when empty;
- "pack": a pack applied by its own script; undo runs the pack's --restore (through a callback, packs.py), then
  removes the folders the pack made that are left empty;
- "field": a field the program added to a file of fields (the Renderer entry of data\\options.xml); undo takes out
  that field only, so a field another pack added to the same file stays, in whichever order they came. A copy of the
  file as it was is kept with the entry.
The journal lives outside the game folder (%LOCALAPPDATA%\\EngineExtManager\\journals\\<id>\\), so a restored folder
holds nothing of the program. When every entry is undone, the journal folder is deleted.
"""
import hashlib
import json
import os
import pathlib
import shutil
import time


def default_base():
    root = os.environ.get("ENGINE_EXT_MANAGER_HOME") or os.path.join(
        os.environ.get("LOCALAPPDATA", str(pathlib.Path.home())), "EngineExtManager")
    return pathlib.Path(root) / "journals"


def folder_id(folder):
    norm = os.path.normcase(os.path.abspath(str(folder)))
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:16]


def all_dirs(folder):
    """Every folder under `folder`, relative, as posix strings."""
    out = set()
    for d, dirs, _ in os.walk(folder):
        for name in dirs:
            out.add(os.path.relpath(os.path.join(d, name), folder).replace("\\", "/"))
    return out


class Journal:
    def __init__(self, folder, base=None):
        self.folder = pathlib.Path(folder)
        self.dir = (pathlib.Path(base) if base else default_base()) / folder_id(self.folder)
        self.path = self.dir / "journal.json"
        self.entries = []
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.entries = data.get("entries", [])

    # --- storage -------------------------------------------------------------------------------------------------

    def _save(self):
        if not self.entries:
            if self.dir.exists():
                shutil.rmtree(self.dir)
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        data = {"folder": str(self.folder), "entries": self.entries}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)

    def _new_id(self):
        return f"{len(self.entries) + 1:04d}-{int(time.time() * 1000) % 10**9:09d}"

    # --- recording -----------------------------------------------------------------------------------------------

    def snapshot(self, rels, what):
        """Copies of these files (paths relative to the game folder) as they are now, before the program changes
        them. Returns the entry. Call `done()` after the change, or `drop()` if nothing was changed."""
        eid = self._new_id()
        store = self.dir / eid
        files, dirs = [], []
        for rel in dict.fromkeys(pathlib.PurePosixPath(str(r).replace("\\", "/")).as_posix() for r in rels):
            path = self.folder / rel
            existed = path.is_file()
            if existed:
                (store / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, store / rel)
            files.append({"rel": rel, "existed": existed})
            parent = pathlib.PurePosixPath(rel).parent
            while str(parent) not in ("", "."):
                if not (self.folder / parent).is_dir():
                    dirs.append(str(parent))
                parent = parent.parent
        entry = {"id": eid, "type": "files", "what": what, "files": files, "dirs": sorted(set(dirs)),
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        self.entries.append(entry)
        self._save()
        return entry

    def record_pack(self, name, args, dirs_before, values=None, pack_folder=None):
        entry = {"id": self._new_id(), "type": "pack", "what": f"applied the pack {name}", "pack": name,
                 "args": list(args), "values": values or {}, "pack_folder": str(pack_folder or ""),
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        self.entries.append(entry)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / (entry["id"] + "-dirs.json")).write_text(json.dumps(sorted(dirs_before)), encoding="utf-8")
        self._save()
        return entry

    def record_field(self, rel, name, what):
        """Before the program adds the field `name` to the file `rel`: a copy of the file, and the entry."""
        eid = self._new_id()
        src = self.folder / rel
        if src.is_file():
            (self.dir / eid / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, self.dir / eid / rel)
        entry = {"id": eid, "type": "field", "what": what, "rel": rel, "name": name,
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        self.entries.append(entry)
        self._save()
        return entry

    def last_field(self, rel, name):
        for e in reversed(self.entries):
            if e["type"] == "field" and e["rel"] == rel and e["name"] == name:
                return e
        return None

    def drop(self, entry):
        """Forgets an entry without undoing it (its change did not happen, or a later action cancelled it)."""
        self.entries = [e for e in self.entries if e["id"] != entry["id"]]
        for p in (self.dir / entry["id"], self.dir / (entry["id"] + "-dirs.json")):
            if p.is_dir():
                shutil.rmtree(p)
            elif p.exists():
                p.unlink()
        self._save()

    def last_pack(self, name):
        for e in reversed(self.entries):
            if e["type"] == "pack" and e["pack"] == name:
                return e
        return None

    # --- undoing -------------------------------------------------------------------------------------------------

    def undo(self, entry, restore_pack=None):
        """Undoes one entry (normally the last). restore_pack(name) runs a pack's --restore; it must return True."""
        if entry["type"] == "files":
            store = self.dir / entry["id"]
            for f in reversed(entry["files"]):
                path = self.folder / f["rel"]
                if f["existed"]:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(store / f["rel"], path)
                elif path.is_file():
                    path.unlink()
            for d in sorted(entry["dirs"], key=lambda s: -s.count("/")):
                p = self.folder / d
                if p.is_dir() and not any(p.iterdir()):
                    p.rmdir()
        elif entry["type"] == "field":
            from . import optionsxml
            path = self.folder / entry["rel"]
            if path.is_file():
                text, enc = optionsxml.read(path)
                out = optionsxml.remove(text, entry["name"])
                if out is not None:
                    path.write_bytes(optionsxml.encode(out, enc))
        elif entry["type"] == "pack":
            if restore_pack is None or not restore_pack(entry["pack"]):
                raise RuntimeError(f"the pack {entry['pack']} could not be removed")
            listing = self.dir / (entry["id"] + "-dirs.json")
            if listing.exists():
                before = set(json.loads(listing.read_text(encoding="utf-8")))
                for d in sorted(all_dirs(self.folder) - before, key=lambda s: -s.count("/")):
                    p = self.folder / d
                    if p.is_dir() and not any(p.iterdir()):
                        p.rmdir()
        self.drop(entry)

    def restore_everything(self, restore_pack=None, log=print):
        """Undoes every entry, the last first. Stops at the first failure (the entries left stay recorded)."""
        while self.entries:
            entry = self.entries[-1]
            log(f"undo: {entry['what']}")
            self.undo(entry, restore_pack)
        self._save()
