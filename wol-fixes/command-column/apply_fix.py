"""The seventh column of the command grid, for WoL's own interfaces: the normal one and the minimized one. README.txt has the details.

    python apply_fix.py <WoL folder> [--force]     apply (a backup of every file it changes goes to
                                                   <WoL folder>\\command-column-backup\\ first)
    python apply_fix.py <WoL folder> --check       fixed, original or other; change nothing
    python apply_fix.py <WoL folder> --restore     put the backed-up files back, byte for byte
    (a folder under steamapps is refused unless --force is given; --no-cfg is accepted: the pack writes no cfg)

The work is done by wol-fixes/_common/zipfix.py. The column is one new gadget in each layout file, hidden until the DLL's
key commandPages shows it. A layout that has the column already (min-ui-revamp's) stays as it is.
"""
import importlib.util
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("zipfix", HERE.parent / "_common" / "zipfix.py")
zipfix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zipfix)

STEP = 36                       # the grid's columns are 35.7 apart
BOARD = (700, 627, 1024, 744)   # commandpanel2-main, and the part of its picture that it shows
PICTURE = (0, 0, 0.640625, 0.22265625)
WOOD = (706, 763)               # what is left for the names of the rows, between the rope and the column


def rect(*r):
    return " ".join(map(str, r))


def column(text):
    """The layout with the column's holder: the grid's own wood and rods one cell further left, three buttons with their age marks,
    and the names of the rows in the middle of the wood that is left, in two sizes (the small one for screens under 900 lines)."""
    if "commandpanel2row3" in text.lower():
        return text
    at = zipfix.one(r'([ \t]*)<gadget name="commandpanel2commands"', text, "commandpanel2commands")
    main = zipfix.one(r'<gadget name="commandpanel2-main"[^>]*>', text, "commandpanel2-main").group()
    if f'size1024="{rect(*BOARD)}"' not in main or f'texturecoords="{rect(*PICTURE)}"' not in main:
        raise ValueError("commandpanel2-main is not the game's own grid")
    picture = re.search(r'background="([^"]*)"', main)[1]
    cells = [tuple(map(int, zipfix.one(rf'<gadget name="commandpanel2-button{i}0"[^>]*size1024="([^"]*)"', text, f"button {i}0").group(1).split())) for i in range(3)]
    marks = [tuple(map(int, zipfix.one(rf'<gadget name="ageOverlay2-button{i}0"[^>]*size1024="([^"]*)"', text, f"age mark {i}0").group(1).split())) for i in range(3)]
    names = [tuple(map(int, zipfix.one(rf'<gadget name="commandpanel2-rowLabel{i}"[^>]*size1024="([^"]*)"', text, f"name {i}").group(1).split())) for i in range(3)]
    x1, x2, y1, y2 = cells[0][0] - 4, cells[0][0] - 4 + STEP, 630, BOARD[3]         # from a rod to the next one
    u = lambda x: (x - BOARD[0]) / (BOARD[2] - BOARD[0]) * PICTURE[2]
    v = lambda y: (y - BOARD[1]) / (BOARD[3] - BOARD[1]) * PICTURE[3]
    part = " ".join(f"{q:.6g}" for q in (u(x1), v(y1), u(x2), v(y2)))
    pad, nl = at.group(1), "\r\n" if "\r\n" in text else "\n"
    lines = [f'<gadget name="commandpanel2row3" type="gadget" transparent="" hidden="" size1024="{rect(BOARD[0], y1, x2, y2)}" z="6">',
             f'  <gadget name="uhcSeventhBoard" type="gadget" background="{picture}" size1024="{rect(x1 - STEP, y1, x2 - STEP, y2)}" z="1" texturecoords="{part}"/>']
    for i in range(3):
        a, b, n = cells[i], marks[i], names[i]
        lines += [
            f'  <gadget name="commandpanel2-button3{i}" type="button" size1024="{rect(a[0] - STEP, a[1], a[2] - STEP, a[3])}" z="15" hidden="" activateondown="" anchortooltipbottomleft="">',
            '    <piechartfilling color="255 0 0 100" rotation="cw" fill="false">', "    </piechartfilling>", "  </gadget>",
            f'  <gadget name="ageOverlay2-button3{i}" type="gadget" size1024="{rect(b[0] - STEP, b[1], b[2] - STEP, b[3])}" z="20" transparent="">', "  </gadget>"]
        for kind, font, size in (("", "StatAreaText", 12), ("Small", "SmallButtonFont", 10)):
            lines.append(f'  <gadget name="uhcSeventhRow{kind}{i}" type="formatText" transparent="" size1024="{rect(WOOD[0], n[1], WOOD[1], n[3])}" textfont="{font}" '
                         f'textfontsize="{size}" textcentervert="" textcenterhoriz="" textcolor="255 255 255" z="10" hidden=""></gadget>')
    block = "".join(pad + line + nl for line in [*lines, "</gadget>"])
    return text[:at.start()] + block + text[at.start():]


SPEC = {
    "name": "command-column",
    "backup": "command-column-backup",
    "originals": "originals.json",
    "edits": {"data/uicommandpanelnew.xml": column, "data/uicommandpanelnewmin.xml": column},
    "sources": [],
}

if __name__ == "__main__":
    raise SystemExit(zipfix.main(SPEC, __doc__, here=HERE))
