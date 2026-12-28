"""The Cuban tents: a stable, a barracks and a house of canvas, as three new units. README.txt has the details.

    python apply_fix.py <WoL folder> [--civ-tech NAME] [--builders A,B] [--force]
                                                   apply (a backup of every file it changes goes to
                                                   <WoL folder>\\cuban-tents-backup\\ first)
    python apply_fix.py <WoL folder> --check       fixed, original or other; change nothing
    python apply_fix.py <WoL folder> --restore     put the backed-up files back, byte for byte
    (a folder under steamapps is refused unless --force is given; --no-cfg is accepted: the pack writes no cfg)

    --civ-tech NAME    the age 0 tech of the Cuban civ (data\\techtreey.xml): it enables the new buildings, in place of the
                       Colombian tents when it enables those. Without it the buildings are there but no civ has them.
    --builders A,B     units that get the buttons besides the ones that already build the Colombian tents

The work is done by wol-fixes/_common/zipfix.py. Each new unit is a copy of the folder's own Colombian tent with
another name, number and anim file, so its cost, hitpoints, trainable units and techs are the ones of that folder. A new
building of the set is one more line in BUILDINGS and its files in files/.
"""
import importlib.util
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parent / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)

ANIM = "War of the Triple Alliance\\Buildingsets\\Cuban\\"
# Colombian tent, Cuban one, anim file, values that change
BUILDINGS = (
    ("WoLTentStable", "WoLCubanTentStable", "cuban_tent_stable.xml",
     {"ObstructionRadiusX": "3.0000", "ObstructionRadiusZ": "5.0000", "DeadReplacement": "BuildingRubble5x3",
      "PhysicsInfo": "stable"}),
    ("Barracks2", "WoLCubanTentBarracks", "cuban_tent_barracks.xml", {}),
    # 1.5 x 1.5 is 0.56 of the ground of a normal house (2 x 2). Population (5, half a house), cost, hitpoints and limit are the ones of the copy
    ("Housebrazil2", "WoLCubanTentHouse", "cuban_tent_house.xml",
     {"ObstructionRadiusX": "1.5000", "ObstructionRadiusZ": "1.5000"}),
)
NEW = {old: new for old, new, _, _ in BUILDINGS}


def unit(text, name):
    return zipfix.one(rf'<Unit\b[^>]*\bname\s*=\s*["\']{name}["\'][^>]*>.*?</Unit>', text, f"unit {name}")


def set_tag(block, tag, value, name):
    found = zipfix.one(rf"<{tag}>([^<]*)</{tag}>", block, f"<{tag}> of {name}")
    return block[:found.start(1)] + value + block[found.end(1):]


def protos(builders):
    def edit(text):
        """protoy.xml: the new units at the end, so no other unit's place changes, and their buttons."""
        newline = "\r\n" if "\r\n" in text else "\n"
        number = max(map(int, re.findall(r'<Unit\s+id\s*=\s*["\'](\d+)', text) + re.findall(r"<DBID>(\d+)<", text)))
        added = ""
        for old, new, anim, values in BUILDINGS:
            if re.search(rf'<Unit\b[^>]*\bname\s*=\s*["\']{new}["\']', text, re.I):
                continue
            number += 1
            block = unit(text, old).group()
            block = re.sub(r'(<Unit\s+id\s*=\s*["\'])\d+(["\']\s+name\s*=\s*["\'])[^"\']+', rf"\g<1>{number}\g<2>{new}", block, count=1)
            for tag, value in {"DBID": str(number), "AnimFile": ANIM + anim, **values}.items():
                block = set_tag(block, tag, value, new)
            added += "\t" + block + newline
        end = zipfix.one(r"[ \t]*</Proto>\s*$", text, "the end of protoy.xml")
        text = text[:end.start()] + added + text[end.start():]
        for old, new in NEW.items():                    # beside each button of a Colombian tent; only the enabled one shows
            text = re.sub(rf"([ \t]*<Train\b[^>]*>){old}(</Train>\r?\n)(?![ \t]*<Train\b[^>]*>{new}<)", rf"\g<0>\g<1>{new}\g<2>", text)
        for name in builders:
            block = unit(text, name)
            rows = "".join(f'\t\t<Train column="{i}" page="6" row="1">{new}</Train>{newline}' for i, new in enumerate(NEW.values())
                           if f">{new}</Train>" not in block.group())
            at = block.end() - len(re.search(r"[ \t]*</Unit>$", block.group()).group())
            text = text[:at] + rows + text[at:]
        return text
    return edit


def techs(civ_tech):
    def edit(text):
        """techtreey.xml: a card that changes a Colombian tent by name changes the Cuban one too, and the civ's tech enables it."""
        newline = "\r\n" if "\r\n" in text else "\n"
        row = r"[ \t]*<Effect\b[^>]*>\s*<Target\b[^>]*>{}</Target>\s*</Effect>\r?\n"
        for old, new in NEW.items():
            def double(found, old=old, new=new):
                twin = found.group().replace(f">{old}<", f">{new}<")
                enable = re.search(r"subtype\s*=\s*['\"]Enable['\"]", found.group(), re.I)
                return found.group() if enable or text.startswith(twin, found.end()) else found.group() + twin
            text = re.sub(row.format(old), double, text)
        if not civ_tech:
            return text
        tech = zipfix.one(rf"<Tech\b[^>]*\bname\s*=\s*['\"]{re.escape(civ_tech)}['\"][^>]*>.*?</Tech>", text, f"tech {civ_tech}")
        block = tech.group()
        for old, new in NEW.items():
            if f">{new}</Target>" in block:
                continue
            if f">{old}</Target>" in block:
                block = block.replace(f">{old}</Target>", f">{new}</Target>")
                continue
            end = zipfix.one(r"[ \t]*</Effects>", block, f"the effects of {civ_tech}")
            block = (block[:end.start()] + "\t\t\t<Effect type ='Data' amount ='1.00' subtype ='Enable' relativity ='Absolute'>" + newline
                     + f"\t\t\t\t<Target type ='ProtoUnit'>{new}</Target></Effect>" + newline + block[end.start():])
        return text[:tech.start()] + block + text[tech.end():]
    return edit


def spec(civ_tech=None, builders=()):
    return {
        "name": "cuban-tents",
        "backup": "cuban-tents-backup",
        "originals": "originals.json",
        "edits": {"data/protoy.xml": protos(builders), "data/techtreey.xml": techs(civ_tech)},
        "sources": [{"folder": "files", "to": ""}],
    }


SPEC = spec()

if __name__ == "__main__":
    names = [n.strip() for n in (zipfix.option(sys.argv, "--builders") or "").split(",") if n.strip()]
    raise SystemExit(zipfix.main(spec(zipfix.option(sys.argv, "--civ-tech"), names), __doc__, here=HERE))
