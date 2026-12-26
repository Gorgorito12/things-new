"""The Armoured Cannon (Fahrpanzer): its barrel recoils and its carriage bends at the hitch. README.txt has the details.

    python apply_fix.py <WoL folder> [--force]     apply (a backup of every file it replaces goes to
                                                   <WoL folder>\\armoured-cannon-backup\\ first)
    python apply_fix.py <WoL folder> --check       fixed, original or other; change nothing
    python apply_fix.py <WoL folder> --restore     put the backed-up files back, byte for byte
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
    "name": "armoured-cannon",
    "backup": "armoured-cannon-backup",
    "originals": "originals.json",
    "sources": [
        {
            "folder": "files",
            "to": ""
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
