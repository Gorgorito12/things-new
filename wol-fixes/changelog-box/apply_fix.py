"""Gives the "latest changes" text of Wars of Liberty's home screen the look of the map descriptions: the same dark panel,
the same frame with its corners, the same fonts and the same gold title.

    python apply_fix.py <WoL folder>              apply (a backup goes to <WoL folder>\\changelog-box-backup\\ first)
    python apply_fix.py <WoL folder> --restore    put the box back as it was
    python apply_fix.py <WoL folder> --check      say what is applied, change nothing
    (a folder under steamapps is refused unless --force is given)
    --no-cfg is accepted and changes nothing: this pack needs no key and writes no cfg

What it changes (README.txt has the why): three gadgets of data\\uipregamenew.xml, "Current version", "latest changes" and
"latest changes background". The texts stay WoL's strings (5000040 and 5000041), and the rest of the file stays byte for
byte. --restore puts back those three gadgets only, so a change another pack made in the file since is kept.
"""
import json
import pathlib
import re
import shutil
import sys
from xml.etree import ElementTree

BACKUP = "changelog-box-backup"
LAYOUT = "data/uipregamenew.xml"
TITLE, TEXT, PANEL = "Current version", "latest changes", "latest changes background"

# The panel in the 1024 x 768 layout space. The frame's corners reach 32 further out on every side, so it stands
# 8 from the screen's right and bottom edges, and clear of the main menu's submenus (they end at 496).
LEFT, TOP, RIGHT, BOTTOM = 536, 376, 984, 728
PAD, TITLE_HEIGHT = 8, 56  # as in the map descriptions' box (uirmsetup.xml)
EDGE, CORNER = 8, 32
Z = 20  # under the main menu (30), so its submenus open over the box; WoL's box is at 100, over them


def size(*rect):
    return 'size1024="%d %d %d %d"' % rect


def title_tag():
    return (f'<gadget name="{TITLE}" type="formatText" textfont="SPCLoadingTitle" textfontsize="40" textcentervert="" '
            f'textcolor="255 210 87" textcenterhoriz="" z="{Z + 2}" '
            f'{size(LEFT + PAD, TOP + PAD, RIGHT - PAD, TOP + PAD + TITLE_HEIGHT)}>')


def text_tag():
    return (f'<gadget name="{TEXT}" type="formatText" textmarkup="" formattextconvertuserlf="" '
            f'textfont="SPLoadingScreenText" textfontsize="14" textcolor="255 255 255" z="{Z + 1}" '
            f'{size(LEFT + PAD, TOP + 2 * PAD + TITLE_HEIGHT, RIGHT - PAD, BOTTOM - PAD)}>')


def panel_tag():
    return (f'<gadget name="{PANEL}" type="gadget" {size(LEFT, TOP, RIGHT, BOTTOM)} '
            f'background="ui\\core_ui\\shaded_dark" z="{Z}">')


def frame_lines():
    """The frame's eight pieces, as the map descriptions' box has them."""
    out = []
    for name, art, rect, z, more in (
            ("BordersTop", "top", (LEFT, TOP - EDGE, RIGHT, TOP), 5, ""),
            ("BordersBottom", "bottom", (LEFT, BOTTOM, RIGHT, BOTTOM + EDGE), 5, ""),
            ("BordersLeft", "left", (LEFT - EDGE, TOP, LEFT, BOTTOM), 5, ' tilebackgroundvert=""'),
            ("BordersRight", "right", (RIGHT, TOP, RIGHT + EDGE, BOTTOM), 5, ' tilebackgroundvert=""'),
            ("BordersRightTop", "topright_corner", (RIGHT, TOP - CORNER, RIGHT + CORNER, TOP), 6, ' clampbackground=""'),
            ("BordersLeftTop", "topleft_corner", (LEFT - CORNER, TOP - CORNER, LEFT, TOP), 6, ' clampbackground=""'),
            ("BordersRightBottom", "bottomright_corner", (RIGHT, BOTTOM, RIGHT + CORNER, BOTTOM + CORNER), 6,
             ' clampbackground=""'),
            ("BordersLeftBottom", "bottomleft_corner", (LEFT - CORNER, BOTTOM, LEFT, BOTTOM + CORNER), 6,
             ' clampbackground=""')):
        out.append(f'<gadget name="{TEXT} {name}" type="gadget" background="ui\\core_ui\\faded_trim_{art}" {size(*rect)} '
                   f'z="{z}" transparent=""{more}/>')
    return out


def gadget(text, name):
    """(start, end, start tag, inside) of the gadget `name`, from its "<" to the end of its "</gadget>". None of the three
    holds another gadget in WoL's file; applied, the panel holds the frame, whose pieces close themselves."""
    tags = list(re.finditer(r'<gadget\s+name="%s"[^>]*>' % re.escape(name), text))
    if len(tags) != 1 or tags[0][0].endswith("/>"):
        sys.exit(f"apply_fix: {LAYOUT} has {len(tags)} usable gadgets named {name!r}, not one; nothing changed")
    end = text.index("</gadget>", tags[0].end())
    return tags[0].start(), end + len("</gadget>"), tags[0][0], text[tags[0].end():end]


def is_applied(text):
    return gadget(text, PANEL)[2] == panel_tag()


def restyle(text):
    """The file with the three gadgets in the new look."""
    newline = "\r\n" if "\r\n" in text else "\n"
    for name, tag in ((TITLE, title_tag()), (TEXT, text_tag())):
        start, end, _, inside = gadget(text, name)
        text = text[:start] + tag + inside + "</gadget>" + text[end:]
    start, end, _, inside = gadget(text, PANEL)
    if inside.strip():
        sys.exit(f"apply_fix: {PANEL!r} holds something already; nothing changed")
    indent = re.search(r"[ \t]*$", text[:start])[0]
    frame = "".join(f"{newline}{indent}\t{line}" for line in frame_lines())
    return text[:start] + panel_tag() + frame + newline + indent + "</gadget>" + text[end:]


def check_xml(text):
    try:
        ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        sys.exit(f"apply_fix: {LAYOUT} would not be valid XML ({error}); nothing changed")


def read(path):
    if not path.exists():
        sys.exit(f"apply_fix: {path} is missing: is this a Wars of Liberty folder?")
    return path.read_bytes().decode("latin-1")  # every byte comes back as it was


def apply(root):
    backup = root / BACKUP
    if (backup / "manifest.json").exists():
        sys.exit(f"apply_fix: already applied ({backup} exists); run --restore first")
    path = root / LAYOUT
    text = read(path)
    if is_applied(text):
        sys.exit("apply_fix: the box has the new look already; nothing changed")
    before = {}
    for name in (TITLE, TEXT, PANEL):
        start, end, _, _ = gadget(text, name)
        before[name] = text[start:end]
    out = restyle(text)
    check_xml(out)

    (backup / "data").mkdir(parents=True)
    shutil.copy2(path, backup / LAYOUT)
    manifest = {"changed": [LAYOUT], "added": [], "gadgets": before}
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    path.write_bytes(out.encode("latin-1"))
    print("data\\uipregamenew.xml: the latest changes box has the look of the map descriptions")
    print(f"applied; backup in {backup}")


def restore(root):
    backup = root / BACKUP
    if not (backup / "manifest.json").exists():
        sys.exit(f"apply_fix: no backup at {backup}")
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    path = root / LAYOUT
    text = read(path)
    if is_applied(text):
        for name, old in manifest["gadgets"].items():
            start, end, _, _ = gadget(text, name)
            text = text[:start] + old + text[end:]
        check_xml(text)
        path.write_bytes(text.encode("latin-1"))
    else:
        print("data\\uipregamenew.xml: the box does not have this pack's look any more; left as it is")
    shutil.rmtree(backup)
    print("restored")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    root = pathlib.Path(sys.argv[1])
    if "steamapps" in str(root).lower() and "--force" not in sys.argv:
        sys.exit("apply_fix: this is a Steam folder; work on a copy, or add --force to change it anyway")
    if "--restore" in sys.argv:
        restore(root)
    elif "--check" in sys.argv:
        done = is_applied(read(root / LAYOUT))
        print(f"data\\uipregamenew.xml: the latest changes box: {'applied' if done else 'not applied'}")
        sys.exit(0 if done else 1)
    else:
        apply(root)


if __name__ == "__main__":
    main()
