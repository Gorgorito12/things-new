"""King of the Hill on the 113 random maps of WoL that lacked it and have room for it: their map scripts (RM4\\*.xs)
with the hill's code inside if(rmGetIsKOTH()); a normal game runs the same code as before. README.md has the table
of maps.

    python apply_fix.py <WoL folder> [--variant NAME] [--force]   apply (a backup of every file it replaces or removes
                                                                 goes to <WoL folder>\\maps-koth-backup\\ first)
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
    "name": "maps-koth",
    "backup": "maps-koth-backup",
    "originals": "originals.json",
    "sources": [
        {
            "folder": "RM4",
            "to": "RM4"
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
