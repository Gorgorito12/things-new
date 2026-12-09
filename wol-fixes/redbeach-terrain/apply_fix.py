"""Red Beach terrain recoloured (variant B, maroon / wine), so player 2's red stands out from the ground: the nine
diffuse textures of art\\terrain\\wotta\\red beach, red_beach_grass.ddt and art\\terrain\\terraintypes.xml (the minimap
colour). README.txt has the comparison.

    python apply_fix.py <WoL folder> [--variant NAME] [--force]   apply (a backup of every file it replaces or removes
                                                                 goes to <WoL folder>\\redbeach-terrain-backup\\ first)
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
    "name": "redbeach-terrain",
    "backup": "redbeach-terrain-backup",
    "originals": "originals.json",
    "sources": [
        {
            "folder": "art",
            "to": "art"
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
