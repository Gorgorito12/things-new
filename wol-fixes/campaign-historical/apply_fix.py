"""The campaign's historical version, ON TOP of the campaign fix (apply that pack first): five hidden civs, flags,
units and texts. It replaces whole data files (civs.xml, protoy.xml, stringtabley.xml, techtreey.xml,
buttonsets.xml): they must be WoL 1.2.0e's (with the campaign fix), or it stops. LEEME-README.txt has the details.

    python apply_fix.py <WoL folder> [--variant NAME] [--force]   apply (a backup of every file it replaces or removes
                                                                 goes to <WoL folder>\\campaign-historical-backup\\ first)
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
    "name": "campaign-historical",
    "backup": "campaign-historical-backup",
    "originals": "originals.json",
    "sources": [
        {
            "zip": "WoL-campaign-historical.zip"
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
