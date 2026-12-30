"""The sums of the official random maps in data\\resources.xml, for every pack that changes a map of RM4 (tools/map_sums.py is
the same from the console).

Why. data\\resources.xml (root <rmfilecrc>) holds one number per official map and set. When a multiplayer game
starts, the game sums the files again (0x83195B) and compares the total with the list's (0x831861). If they differ,
the first human player's game puts a RANDOM number in the synced data (0x6AE711 to 0x6AE7A6, world.cpp, "BCRM"), so the
match goes out of sync in a few seconds even when every player has the same files. One changed letter in one map, also
a comment, is enough, and it breaks every map, not only the changed one. Single player does not look.

So whoever changes an official map (its .xs or its .xml) or a .set must write the list again and ship it with the map:
map = crc32(<name>.xs) ^ crc32(<name>.xml), set = crc32(<name>.set). Files included by a map (triggers\\*.xs,
mercenaries.xs, ...) are not in the sum. Only the numbers change; the rest of the file stays byte for byte.

The list always follows the maps that are there, so a pack calls sync() after it applies and after it restores, and never
keeps a copy of resources.xml in its backup: with several packs on, in any order, the numbers come out right, and with
WoL's own maps they are WoL's own file again, byte for byte. Standard library only.
"""
import pathlib
import re
import zlib

ENTRY = re.compile(rb'(<(set|map) name="([^"]+)">)(\d+)(?=<)')
SUFFIXES = (".xs", ".xml", ".set")
LIST = "data/resources.xml"


def names_of(paths):
    """The maps and sets, in lower case, that these game paths belong to (RM4/<name>.xs, .xml or .set; no subfolder)."""
    out = set()
    for rel in paths:
        parts = str(rel).replace("\\", "/").split("/")
        if len(parts) == 2 and parts[0].lower() == "rm4" and parts[1].lower().endswith(SUFFIXES):
            out.add(parts[1].rsplit(".", 1)[0].lower())
    return out


def updated(resources, maps, overlay=None):
    """(the bytes of resources.xml with the sums of the files in `maps`, names changed, names without files).
    overlay: a folder whose files win over the ones in `maps` (maps written elsewhere, not yet installed)."""
    changed, missing = [], []

    def crc(name):
        path = overlay / name if overlay and (overlay / name).is_file() else maps / name
        return zlib.crc32(path.read_bytes())

    def entry(m):
        name = m[3].decode("utf-8")
        try:
            value = crc(f"{name}.set") if m[2] == b"set" else crc(f"{name}.xs") ^ crc(f"{name}.xml")
        except FileNotFoundError:
            missing.append(name)
            return m[0]
        if value != int(m[4]):
            changed.append(name)
        return m[1] + str(value).encode()

    return ENTRY.sub(entry, resources), changed, missing


def sync(game, out=None):
    """Writes the list again from the maps in the folder, and says so. out: a folder with maps (RM4) not installed yet; the
    list goes there. A folder without the list is left alone."""
    game = pathlib.Path(game)
    if not (game / LIST).is_file():
        return []
    raw = (game / LIST).read_bytes()
    new, changed, _ = updated(raw, game / "RM4", pathlib.Path(out) / "RM4" if out else None)
    if out:
        (pathlib.Path(out) / LIST).parent.mkdir(parents=True, exist_ok=True)
        (pathlib.Path(out) / LIST).write_bytes(new)
    elif new != raw:
        (game / LIST).write_bytes(new)
    print(f"data\\resources.xml: {len(changed)} map sums written")
    return changed


def wrong(game, names):
    """The maps among `names` (lower case, names_of) whose number in the list is not their files'."""
    game = pathlib.Path(game)
    if not (game / LIST).is_file():
        return []
    return [n for n in updated((game / LIST).read_bytes(), game / "RM4")[1] if n.lower() in names]


def report(game, names):
    """For a pack's --check: True when the list is right for these maps; else it says so and returns False. It says nothing
    when it is right, because it is right too in a game without the pack."""
    bad = wrong(game, names)
    if bad:
        print(f"map sums: not applied for {len(bad)} maps, every multiplayer game goes out of sync")
    return not bad
