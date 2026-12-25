"""The Armoured Cannon (Fahrpanzer): its own animations, gunner and tactics. README.txt has the details.

    python apply_fix.py <WoL folder> [--force]     apply (a backup of every file it replaces goes to
                                                   <WoL folder>\\armoured-cannon-backup\\ first)
    python apply_fix.py <WoL folder> --check       fixed, original or other; change nothing
    python apply_fix.py <WoL folder> --restore     put the backed-up files back, byte for byte
    (a folder under steamapps is refused unless --force is given)

The work is done by wol-fixes/_common/zipfix.py, shared by the packs that only install files; its docstring has
the details. Every file must be WoL's original (originals.json) or this pack's, else nothing is written. In protoy.xml
the cannon gets tactics of its own; in techtreey.xml its improvements change the look of the cannons already built.
"""
import importlib.util
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parent / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)

UNIT = "Fahrpanzer"
OLD_TACTICS, NEW_TACTICS = "cannon.tactics", "fahrpanzer.tactics"
OLD_SPEED, NEW_SPEED = 3.0, "3.4500"
TECHS = ("GuardFahrpanzer", "GuardFahrpanzerRo", "GuardFahrpanzerBu", "ImperialFahrpanzerGr", "ImperialFahrpanzerSe",
         "ImperialFahrpanzerRo", "ImperialFahrpanzerBu")


def own_unit(text):
    """protoy.xml: the unit's tactics file, as WoL's is shared by some 30 cannons, and how fast it goes in tow. The speed
    is here and not in the tactics: the game multiplies by a tactic's <speedmodifier> only once the unit changes to it."""
    unit = zipfix.one(rf'<Unit\b[^>]*\bname\s*=\s*["\']{UNIT}["\'][^>]*>.*?</Unit>', text, f"unit {UNIT}")
    line = zipfix.one(r"<Tactics>([^<]*)</Tactics>", unit.group(), f"the tactics of {UNIT}")
    now = line.group(1).strip().lower()
    if now == NEW_TACTICS:
        return text
    if now != OLD_TACTICS:
        raise ValueError(f"{UNIT} has the tactics {now}, not {OLD_TACTICS}")
    speed = zipfix.one(r"<MaxVelocity>([^<]*)</MaxVelocity>", unit.group(), f"the speed of {UNIT}")
    if float(speed.group(1)) != OLD_SPEED:
        raise ValueError(f"{UNIT} goes at {speed.group(1)}, not {OLD_SPEED}")
    for found, new in sorted(((line, NEW_TACTICS), (speed, NEW_SPEED)), key=lambda e: -e[0].start(1)):
        start, end = (unit.start() + n for n in found.span(1))
        text = text[:start] + new + text[end:]
    return text


def new_looks(text):
    """techtreey.xml: each improvement refreshes the look of the cannons already built, as the Musketeer's do."""
    for name in TECHS:
        tech = zipfix.one(rf'<Tech\b[^>]*\bname\s*=\s*["\']{name}["\'][^>]*>.*?</Tech>', text, f"tech {name}")
        if re.search(rf"subtype\s*=\s*'UpdateVisual'\s+unittype\s*=\s*'{UNIT}'", tech.group(), re.I):
            continue
        end = zipfix.one(r"(\r?\n)([ \t]*)</Effects>", tech.group(), f"the end of the effects of {name}")
        line, indent = end.group(1), end.group(2) + "\t"
        added = (f"{line}{indent}<Effect type ='Data' amount ='0.00' subtype ='UpdateVisual' unittype ='{UNIT}' relativity ='Absolute'>"
                 f"{line}{indent}\t<Target type ='Player' /></Effect>")
        at = tech.start() + end.start()
        text = text[:at] + added + text[at:]
    return text


SPEC = {
    "name": "armoured-cannon",
    "backup": "armoured-cannon-backup",
    "originals": "originals.json",
    "edits": {"data/protoy.xml": own_unit, "data/techtreey.xml": new_looks},
    "sources": [
        {
            "folder": "files",
            "to": ""
        }
    ]
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
