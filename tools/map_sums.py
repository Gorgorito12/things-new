"""The sums of the official random maps in data\\resources.xml: check them, or write them again after a map changed.

    python -I tools/map_sums.py check  <game folder> [--maps RM4]
    python -I tools/map_sums.py update <game folder> [--maps RM4] [--out <file>]

After any change to an official map (its .xs or its .xml) or a .set, without its new number there every multiplayer
match goes out of sync in seconds, even when every player has the same files. The code, and why, is in
wol-fixes/_common/mapsums.py, which the packs that change maps use too.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "wol-fixes" / "_common"))
from mapsums import updated  # noqa: E402


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "update"):
        sys.exit(__doc__)
    game = pathlib.Path(argv[1])
    maps = game / (argv[argv.index("--maps") + 1] if "--maps" in argv else "RM4")
    path = game / "data" / "resources.xml"
    if not maps.is_dir() or not path.is_file():
        sys.exit(f"{game}: no {maps.name} folder or no data\\resources.xml")
    new, changed, missing = updated(path.read_bytes(), maps)
    for name in missing:
        print(f"{name}: in the list, but its files are not in {maps.name}")
    if argv[0] == "check":
        for name in changed:
            print(f"{name}: the files do not have the sum of data\\resources.xml")
        print("a multiplayer game goes out of sync: run update" if changed else "every sum is right")
        sys.exit(1 if changed or missing else 0)
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else path
    out.write_bytes(new)
    print(f"{len(changed)} sums written to {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
