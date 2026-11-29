"""107 building models of WoL with the bones their damage templates name (no reload of a model in use, a cause of
crashes). --variant compressed (default: Oodle, as WoL's, the same size) or uncompressed (loads faster, 9.6 MB
bigger). LEEME-README.txt has the details.

    python apply_fix.py <WoL folder> [--variant NAME] [--force]   apply (a backup of every file it replaces or removes
                                                                 goes to <WoL folder>\\building-bones-backup\\ first)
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
    "name": "building-bones",
    "backup": "building-bones-backup",
    "originals": "originals.json",
    "sources": [
        {
            "zip": "WoL-building-bones-fix-compressed.zip",
            "variant": "compressed"
        },
        {
            "zip": "WoL-building-bones-fix.zip",
            "variant": "uncompressed"
        }
    ],
    "default_variant": "compressed",
    "skip": [
        "LEEME-README.txt"
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
