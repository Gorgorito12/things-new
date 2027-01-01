"""Test data for the attack keys in a WoL bed, to run them all in one scenario (our UHC.dll alone, or our
dinput8.dll beside WoL's own uhc.dll):

    python -I tools/attack_testdata.py <bed>            writes the tags, keeping the originals as *.atk-orig
    python -I tools/attack_testdata.py <bed> --restore  puts the originals back

Writes data\\tactics\\*.tactics, with CRLF as they are (a WoL bed reads its data loose):
- fort.tactics, CannonAttack: <ScaleByContainedUnits target="ROF"/> (containedUnitsROF: the fort fires faster with
  units inside) and <MultiLaunchpoint>1</MultiLaunchpoint> (multiLaunchpoint);
- wolInfantryRangedEscopetero.tactics, VolleyRangedAttack: <NumberOfShots>3</NumberOfShots>
  <ShotInterval>0.4</ShotInterval> (numberOfShots; its <numberprojectiles>4 is WoL's own, for "projectiles");
- organGun.tactics, CannonAttack (WOLMercMaximGun, 12 Attack tags a cycle): <RetargetInAction>1</RetargetInAction>
  (retargetInAction).
handReachCharge needs no tag (the Nowkar's 4 m lance); turretArc needs the gatling-camel pack.
"""
import os
import pathlib
import shutil
import sys

SUFFIX = ".atk-orig"
EDITS = (
    ("fort.tactics", "CannonAttack",
     ('<ScaleByContainedUnits target="ROF"></ScaleByContainedUnits>', "<MultiLaunchpoint>1</MultiLaunchpoint>")),
    ("wolInfantryRangedEscopetero.tactics", "VolleyRangedAttack",
     ("<NumberOfShots>3</NumberOfShots>", "<ShotInterval>0.4</ShotInterval>")),
    ("organGun.tactics", "CannonAttack", ("<RetargetInAction>1</RetargetInAction>",)),
)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bed = pathlib.Path(sys.argv[1])
    if "steamapps" in os.fspath(bed).lower():
        sys.exit("attack_testdata: refusing a folder inside a Steam library")
    folder = bed / "data" / "tactics"
    for name, action, tags in EDITS:
        path = folder / name
        orig = path.with_name(name + SUFFIX)
        if "--restore" in sys.argv:
            if orig.exists():
                shutil.copy2(orig, path)
                orig.unlink()
            continue
        if not orig.exists():
            shutil.copy2(path, orig)
        text = orig.read_bytes().decode("utf-8")
        start = text.index(f">{action}</name>")
        end = text.index("</action>", start)
        text = text[:end] + "".join(f"\t{tag}\r\n\t" for tag in tags) + text[end:]
        path.write_bytes(text.encode("utf-8"))
        print(f"attack_testdata: {name} {action}: {', '.join(tags)}")
    if "--restore" in sys.argv:
        print("attack_testdata: restored")


if __name__ == "__main__":
    main()
