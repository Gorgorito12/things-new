"""Test data for civSpecificTechText: culture blocks in tech strings of a test bed's stringtabley.xml.

Usage: python -I tools/culturetext_testdata.py <bed> [--key <Civ>=<K>] [--restore]

The European market tech HuntingDogs (name 23401, rollover 23400), the Asian trade market tech
ypMarketHuntingDogs (63976, 63975) and the Ethiopians' age-up tech (82413, 82414) get an {E^...^} and a {J^...^}
block each, so a civ keyed J in civs.xml (the Japanese) sees the J text and any other civ the E text. --key
Ethiopians=J also gives that civ the key J in civs.xml (a test scenario's player is Ethiopian). The files are kept
as *.culture-orig; --restore puts them back. The game reads the data once, at startup: close it first.
"""
import pathlib
import re
import shutil
import sys

TEXTS = {
    "23401": "{E^Hunting Dogs (E block)^}{J^Hunting Dogs (J block)^}",
    "23400": "{E^E block: villagers gather food from hunted animals faster.^}"
             "{J^J block: hunters bring more food to the Shrines.^}",
    "63976": "{E^Hunting Eagles (E block)^}{J^Hunting Eagles (J block)^}",
    "63975": "{E^E block: villagers gather food from hunted animals faster.^}"
             "{J^J block: hunters bring more food to the Shrines.^}",
    "82413": "{E^National Age (E block)^}{J^National Age (J block)^}",
    "82414": "{E^E block: advance in Age researching improvements at the Library.^}"
             "{J^J block: advance in Age at the Shrine.^}",
}
BOMS = (b"\xff\xfe", b"\xfe\xff")


def set_key(civs, civs_orig, civ, key):
    if not civs_orig.exists():
        shutil.copy2(civs, civs_orig)
    raw = civs_orig.read_bytes()
    enc = "utf-16" if raw[:2] in BOMS else "utf-8"
    data = raw.decode(enc)
    data, count = re.subn(r"(<name>" + re.escape(civ) + r"</name>)",
                          lambda m: m.group(1) + "\n\t\t<key>" + key + "</key>", data, count=1)
    if count != 1:
        sys.exit(f"civ {civ} not found")
    civs.write_bytes(data.encode(enc))
    print(f"{civ} has the key {key} in {civs}")


def main(argv):
    if not argv:
        sys.exit(__doc__)
    data_dir = pathlib.Path(argv[0]) / "data"
    table = data_dir / "stringtabley.xml"
    orig = table.with_name(table.name + ".culture-orig")
    civs = data_dir / "civs.xml"
    civs_orig = civs.with_name(civs.name + ".culture-orig")
    if "--restore" in argv:
        for file, kept in ((table, orig), (civs, civs_orig)):
            if kept.exists():
                shutil.copy2(kept, file)
                kept.unlink()
                print(f"restored {file}")
        return
    if "--key" in argv:
        civ, key = argv[argv.index("--key") + 1].split("=")
        set_key(civs, civs_orig, civ, key)
    if not orig.exists():
        shutil.copy2(table, orig)
    text = orig.read_bytes().decode("utf-16")
    for loc, value in TEXTS.items():
        text, count = re.subn(r"(<String _locID='" + loc + r"'>)(.*?)(</String>)",
                              lambda m: m.group(1) + value + m.group(3), text, count=1)
        if count != 1:
            sys.exit(f"string {loc} not found")
    table.write_bytes(text.encode("utf-16"))
    print(f"wrote {len(TEXTS)} culture strings into {table} (original kept as {orig.name})")


main(sys.argv[1:])
