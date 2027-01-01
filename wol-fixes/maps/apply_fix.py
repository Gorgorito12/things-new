""""NEW" Levant: every player gets a Town Center in 6- and 8-player games (RM4\\NEWLevant.xs with fallback placements).
levant-20261121.txt has the why. It replaces the same file as the King of the Hill pack (maps-koth): apply one or
the other.

    python apply_fix.py <WoL folder> [--variant NAME] [--force]   apply (a backup of every file it replaces or removes
                                                                 goes to <WoL folder>\\maps-backup\\ first)
    python apply_fix.py <WoL folder> --check                      fixed, original or other; change nothing
    python apply_fix.py <WoL folder> --restore                    put the backed-up files back, byte for byte
    (a folder under steamapps is refused unless --force is given)

The work is done by wol-fixes/_common/zipfix.py, shared by the packs that only install files; its docstring has
the details. Every file must be WoL's original (originals.json) or this pack's, else nothing is written.
"""
import importlib.util
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parent / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)

SPEC = {
    "name": "maps",
    "backup": "maps-backup",
    "originals": "originals.json",
    "sources": [
        {
            "folder": "levant/RM4",
            "to": "RM4"
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
