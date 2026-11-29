"""What the window and the console do to a game folder: one object per folder, every change in the journal.

The rules it keeps:
- nothing is written while the game runs from the folder (GameRunning);
- a folder under steamapps is written only after the modder confirms (SteamappsNotConfirmed), and the packs then
  get --force;
- a pack writes no cfg (--no-cfg): its pack.json keys go into the cfg's managed block, with the pack's name;
- a pack is removed only when no pack applied after it changed the same files (its --restore puts whole files back).
"""
import pathlib

from . import cfgfile, dll, game as gamemod, journal as journalmod, packs as packsmod
from .catalog import Catalog


class GameRunning(Exception):
    pass


class SteamappsNotConfirmed(Exception):
    pass


class PackError(Exception):
    pass


class Manager:
    def __init__(self, folder, packs_root=None, journal_base=None, log=print, source=None):
        self.folder = pathlib.Path(folder)
        self.game = gamemod.GameFolder(self.folder)
        self.journal = journalmod.Journal(self.folder, journal_base)
        self.source = source  # fetch.Source: the packs and the DLL zip come from a release
        if source is not None:
            packs_root = source.packs_root
        self.packs = packsmod.load_all(packs_root) if packs_root and pathlib.Path(packs_root).is_dir() else {}
        self.catalog = Catalog.load()
        self.log = log
        self.steamapps_confirmed = False

    # --- guards --------------------------------------------------------------------------------------------------

    def guard(self):
        self.game.refresh()
        if self.game.running():
            raise GameRunning("The game is running from this folder. Close it first: files in use cannot be changed.")
        if self.game.under_steamapps and not self.steamapps_confirmed:
            raise SteamappsNotConfirmed("This folder is inside steamapps (the Steam install). Work on a copy of the "
                                        "game instead, or confirm that you really want to change this folder.")

    # --- the DLL -------------------------------------------------------------------------------------------------

    def release_zip(self, zip_path=None):
        """The DLL zip to use: the one given, else the release's (downloaded and checked)."""
        if zip_path:
            return zip_path
        if self.source is None:
            raise PackError("Choose a release zip, or connect to download the release.")
        return self.source.dll_zip()

    def install_dll(self, zip_path=None, art=False):
        self.guard()
        release = dll.Release(self.release_zip(zip_path))
        try:
            out = dll.install(self.folder, release, self.journal, art=art, log=self.log)
        finally:
            release.close()
        self.game.refresh()
        return out

    def remove_dll(self):
        self.guard()
        out = dll.remove(self.folder, self.journal, log=self.log)
        self.game.refresh()
        return out

    def install_art(self, zip_path=None):
        self.guard()
        release = dll.Release(self.release_zip(zip_path))
        try:
            return dll.install_art(self.folder, release, self.journal, log=self.log)
        finally:
            release.close()

    def install_dxvk(self, zip_path=None):
        self.guard()
        release = dll.Release(self.release_zip(zip_path))
        try:
            return dll.install_dxvk(self.folder, release, self.journal, log=self.log)
        finally:
            release.close()

    # --- the cfg -------------------------------------------------------------------------------------------------

    @property
    def cfg_path(self):
        return self.folder / dll.CFG

    def cfg(self):
        return cfgfile.CfgFile.load(self.cfg_path)

    def write_cfg(self, cfg, what):
        """Writes the cfg if it changed (a copy first, in the journal). Returns (removed, added) lines."""
        removed, added = cfg.changed_lines()
        if not removed and not added:
            return [], []
        if not self.cfg_path.parent.is_dir():
            raise PackError("There is no engine-ext folder: install the DLL first.")
        self.journal.snapshot([dll.CFG], what)
        self.cfg_path.write_bytes(cfg.render())
        for line in removed:
            self.log(f"cfg: removed  {line}")
        for line in added:
            self.log(f"cfg: added    {line}")
        return removed, added

    def save_options(self, choices):
        """choices: {key: (on, args)}. Writes the managed block; returns (removed, added)."""
        self.guard()
        cfg = self.cfg()
        for key, (on, args) in choices.items():
            cfg.set_option(key, on, args)
        return self.write_cfg(cfg, "saved the options")

    def recommended(self):
        return {e["key"]: (True, e["recommended_args"] or "") for e in self.catalog.recommended()}

    def apply_recommended(self):
        return self.save_options(self.recommended())

    # --- packs ---------------------------------------------------------------------------------------------------

    def pack_status(self, name):
        """(status, the check's output); a pack another applied pack includes (faith-panel in oil-panel with its
        faith row) is "in <that pack's title>"."""
        for other, p in self.packs.items():
            if name in p.conflicts and other != name and p.backup_present(self.folder):
                return f"in {p.title}", ""
        return self.packs[name].status(self.folder)

    def applied_values(self, name):
        """The option values the pack was applied with by this program, or None."""
        e = self.journal.last_pack(name)
        return dict(e.get("values") or {}) if e else None

    def applied_packs(self):
        """Names of the packs whose backup is in the folder."""
        return [n for n, p in self.packs.items() if not p.external and p.backup_present(self.folder)]

    def download_pack(self, name):
        """Downloads a pack (and its dependencies) from the release; returns the names unpacked."""
        if self.source is None:
            return []
        done = self.source.ensure_pack(name)
        for n in done:
            p = packsmod.Pack(self.source.packs_root / n)
            if not p.meta.get("hidden"):  # _common: shared code, never listed
                self.packs[n] = p
            self.log(f"got the pack {n} from release {self.source.version} (SHA-256 checked)")
        return done

    def apply_pack(self, name, values=None, log_output=True):
        self.guard()
        self.download_pack(name)
        pack = self.packs[name]
        values = dict(pack.defaults(), **(values or {}))
        if pack.external:
            raise PackError(f"{pack.title} needs {pack.external}: run it from the console (its README.txt says how).")
        problems = pack.validate(values)
        if problems:
            raise PackError("; ".join(problems))
        for dep in pack.depends:
            if dep not in self.packs and not dep.startswith("_"):  # _common: shared code, not a pack of its own
                raise PackError(f"{pack.title} needs the pack {dep} next to it (its files are used); it is missing.")
        for need in pack.requires_applied:  # a pack that goes on top of another (campaign-historical)
            if need not in self.packs:
                raise PackError(f"{pack.title} goes on top of the pack {need}, which is missing.")
            if not self.packs[need].backup_present(self.folder):
                self.log(f"{pack.title} goes on top of {self.packs[need].title}: applying that pack first")
                self.apply_pack(need, None, log_output)
        for other in pack.excludes:  # the same file, two versions: one or the other (maps-koth, maps)
            if other in self.packs and self.packs[other].backup_present(self.folder):
                raise PackError(f"{pack.title} and {self.packs[other].title} replace the same files: remove "
                                f"{self.packs[other].title} first.")
        for other in pack.conflicts:
            if other in self.packs and self.packs[other].backup_present(self.folder):
                if self.journal.last_pack(other) is None:
                    raise PackError(f"{self.packs[other].title} is applied (not by this program); {pack.title} "
                                    f"includes it: remove it first.")
                self.log(f"{pack.title} includes {self.packs[other].title}: removing that pack first")
                self.remove_pack(other)
        if pack.backup_present(self.folder):
            raise PackError(f"{pack.title} is applied already: remove it first to apply it with other options.")
        if pack.keys(values) and not self.cfg_path.parent.is_dir():
            raise PackError(f"{pack.title} needs keys in engine-ext\\engine-ext.cfg: install the DLL first.")
        dirs = journalmod.all_dirs(self.folder)
        r = pack.apply(self.folder, values, force=self.game.under_steamapps)
        if log_output:
            for line in r.output.strip().splitlines():
                self.log(f"{name}: {line}")
        if not r.ok:
            if pack.backup_present(self.folder):  # it wrote something before it stopped: keep a way back
                self.journal.record_pack(name, pack.args(values), dirs, values, pack.folder)
            raise PackError(f"{pack.title}: {r.message or 'it stopped'}")
        self.journal.record_pack(name, pack.args(values), dirs, values, pack.folder)
        keys = pack.keys(values)
        if keys:
            cfg = self.cfg()
            for key, args, mode in keys:
                how = cfg.add_pack_line(name, key, args, mode)
                if how == "by hand":
                    self.log(f"cfg: {key} is set by hand outside the program's block; left as it is")
                elif how == "different":
                    self.log(f"cfg: {key} is already there with other arguments; they were kept")
            self.write_cfg(cfg, f"the keys of {name}")
        self.log(f"applied {pack.title}")
        return r

    def overlapping_later(self, name):
        """Packs applied after `name` (by the journal's order, else any applied one) that changed a file it changed."""
        mine = set(packsmod.backup_files(self.folder, self.packs[name])) - {self.packs[name].meta.get("backup")}
        entry = self.journal.last_pack(name)
        later = []
        if entry is not None:
            seen = False
            for e in self.journal.entries:
                if e is entry:
                    seen = True
                elif seen and e["type"] == "pack":
                    later.append(e["pack"])
        out = []
        for other in later:
            if other in self.packs and self.packs[other].backup_present(self.folder):
                theirs = set(packsmod.backup_files(self.folder, self.packs[other]))
                shared = sorted(f for f in mine & theirs if "/" in f or "." in f)
                if shared:
                    out.append((other, shared))
        return out

    def remove_pack(self, name):
        self.guard()
        self.download_pack(name)
        pack = self.packs[name]
        if not pack.backup_present(self.folder):
            raise PackError(f"{pack.title} is not applied (no backup of it in the folder).")
        blocking = self.overlapping_later(name)
        if blocking:
            raise PackError(f"Remove {', '.join(self.packs[o].title for o, _ in blocking)} first: applied after "
                            f"{pack.title}, it changed the same files ({', '.join(blocking[0][1][:3])}).")
        entry = self.journal.last_pack(name)
        if entry is not None:
            self.journal.undo(entry, self._restore_pack)
        else:  # applied before the program: keep a copy of what its --restore changes
            snap = self.journal.snapshot(packsmod.backup_files(self.folder, pack), f"removed the pack {name}")
            if not self._restore_pack(name):
                self.journal.undo(snap)
                raise PackError(f"{pack.title}: its --restore failed")
        cfg = self.cfg()
        cfg.drop_pack(name, [(k, a) for k, a, m in pack.keys(every=True) if m == "merge"])
        self.write_cfg(cfg, f"dropped the keys of {name}")
        self.log(f"removed {pack.title}")

    def _restore_pack(self, name):
        if name not in self.packs:  # applied from another packs folder (a release's cache): use that copy
            e = self.journal.last_pack(name)
            if e and e.get("pack_folder") and (pathlib.Path(e["pack_folder"]) / "pack.json").exists():
                self.packs[name] = packsmod.Pack(e["pack_folder"])
        self.download_pack(name)
        r = self.packs[name].restore(self.folder, force=self.game.under_steamapps)
        for line in r.output.strip().splitlines():
            self.log(f"{name}: {line}")
        return r.ok

    # --- everything ----------------------------------------------------------------------------------------------

    def restore_everything(self):
        self.guard()
        n = len(self.journal.entries)
        self.journal.restore_everything(self._restore_pack, log=self.log)
        self.game.refresh()
        self.log(f"restored everything: {n} change(s) undone")
        return n
