"""Checks the sizes and the symmetry of the pack's layouts: python -I check_layout.py [folder of the XML files]

1. Every icon is a button (24 x 32 units), a portrait of the selection (21 x 28), a cell of the grid (30 x 33), an order (30 x 20) or the picture beside a number
   (15 x 20; 12 x 16 beside the seventh column in Legacy UI). The layout space is 1024 x 768 on any screen, so 3n x 4n units is a square on a 16:9 one, and 30 x 20 is twice
   as wide as tall. The grid's pictures fill their cells, a fifth wider than tall, as JTMaston asked (WoL's are a third).
2. Buttons of one block stand on the same columns and rows, evenly apart, and the building's queue stands on the grid's columns.
3. No icon covers another of its block, and none leaves its panel.
4. The left half of the screen mirrors the right one: the age bar's container and the panels centred on x = 512, and the two
   sides of every frame. The population is in the middle between the age bar and the menu, and every resource bar is as long
   as its resources need.
5. In the unit panel no picture, portrait or bar touches a rope or a rod, and the attacks' rows are the special stats' rows.
6. The grid's seventh column (commandPages) is one cell further left, and the unit panel of Legacy UI, as much narrower while it
   shows, passes 5 too.
7. From the bottom up: the orders, the grid, the rows of what a building trains and holds.
Exit code 1 with a list, one problem per line, when something breaks a rule (the studio reads it: make_review.py).
"""
import itertools
import pathlib
import re
import sys

BUTTON, FACE, CELL, DATA, AIR = (24, 32), (21, 28), (30, 33), (15, 20), (2, 4)
COLUMN, SMALL = 32, (12, 16)        # the grid's seventh column, and the attacks' pictures in the unit panel that it makes narrower
# block: file, names, size, columns and rows apart (None: not a grid), the gadget that holds it
BLOCKS = [
    ("grid", "uicommandpanelnewmin", r"commandpanel2-button[0-2]\d", CELL, AIR, "commandpanel2-main"),
    ("orders", "uicommandpanelnewmin", r"commandpanel2commands-Button\d", (30, 20), (2, 0), "commandpanel2commands"),
    ("building queue", "uitrainsandcontainsmin", r"trainsandcontains-button[01]\d", CELL, (2, 5), None),
    ("trading post", "uitraderoutepanel2min", r"traderoutepanel2-button\d\d", CELL, AIR, "traderoutepanel2"),
    ("native post", "uinativecommandpanel2min", r"nativecommandpanel2-button\d\d", CELL, AIR, "nativecommandpanel2"),
    ("queue", "uiunittrainingpanelmin", r"unittrainpanel-unitButton\d", BUTTON, (0, 4), "unitTrainingPanel"),
    ("wonder powers", "uiwonderpowerpanelmin", r"WonderPowerPanel-Button[0-4]", BUTTON, (3, 0), "uiwonderpowerpanel"),
    ("selection", "uiunitselectionmin", r"unitselectionpanel-unitStackButton(Big)?\d", FACE, None, "unitselectionpanel-stackQueue"),
    ("statistics", "uiunitselectionmin", r"unitselectionpanel-uhcStat(Side)?\dIcon", DATA, None, "uhcFrame-stats"),
    ("attacks", "uiunitselectionmin", r"unitselectionpanel-uhcAttack\d\w+Icon", DATA, None, "uhcFrame-body"),
    ("population", "uiminimappanelnewmin", r"uhcPop-(building|villager|heavy_infantry)", DATA, None, "uhcPopulation"),
]
BAR = r"uhcRes-(food|wood|gold|oil|export|dance)([da])(Eur|Asi|Nat)(pre|post)GW"
CENTRED = [("uiunitselectionmin", "unitselectionpanel")]


def gadgets(path):
    data = path.read_bytes()
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    out = {}
    for m in re.finditer(r"<gadget\b([^>]*)>", text):
        a = {k.lower(): v for k, v in re.findall(r'(\w+)="([^"]*)"', m.group(1))}
        r = a.get("size1024", "").replace(",", " ").split()
        if a.get("name") and len(r) == 4:
            out[a["name"]] = tuple(float(v) for v in r)
    return out


def main(argv):
    folder = pathlib.Path(argv[0]) if argv else pathlib.Path(__file__).resolve().parents[1] / "data"
    files = {p.stem: gadgets(p) for p in folder.glob("*.xml")}
    bad, seen = [], 0

    def check(block, items, size, apart, holder):
        nonlocal seen
        seen += len(items)
        if not items:
            bad.append(f"{block}: no gadget found")
        for name, r in items.items():
            if (r[2] - r[0], r[3] - r[1]) != size:
                bad.append(f"{block}: {name} is {r[2] - r[0]:g} x {r[3] - r[1]:g}, not {size[0]} x {size[1]}")
            if r[0] < holder[0] or r[1] < holder[1] or r[2] > holder[2] or r[3] > holder[3]:
                bad.append(f"{block}: {name} leaves its panel")
        if apart is None:
            return
        for axis in (0, 1):
            at = sorted({r[axis] for r in items.values()})
            steps = {b - a for a, b in itertools.pairwise(at)}
            if steps - {size[axis] + apart[axis]}:
                bad.append(f"{block}: {'columns' if axis == 0 else 'rows'} {steps} apart, not {size[axis] + apart[axis]}")

    for block, stem, pattern, size, apart, holder in BLOCKS:
        items = {n: r for n, r in files[stem].items() if re.fullmatch(pattern, n)}
        if holder and holder not in files[stem]:
            bad.append(f"{block}: no gadget {holder}")
            continue
        check(block, items, size, apart, files[stem][holder] if holder else (0, 0, 1024, 768))
        if block != "selection":        # the game places the selection's portraits side by side itself
            for (a, ra), (b, rb) in itertools.combinations(items.items(), 2):
                over = 1 if block in ("statistics", "attacks") else 0    # seven rows in 135 units: the pictures' own empty edges share one
                if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] + over < rb[3] and rb[1] + over < ra[3]:
                    bad.append(f"{block}: {a} covers {b}")
    panel = files["uiunitselectionmin"]

    def clear(panel, what):
        """No picture on a rope or a rod, and the columns' pictures on the rows of the special stats."""
        lines = {n: r for n, r in panel.items() if re.fullmatch(r"uhcFrame-(rope\w+|column\d|\w+(Top|Left|Right)\w*)", n)
                 and "Bend" not in n}        # a round corner's rope is in the outer half of its box
        for name, r in panel.items():
            if re.fullmatch(r"unitselectionpanel-(uhc(Attack|Stat|Gather)\w+Icon|unitStackButton\w*|unitPortrait|unitHealthBar\w+)", name) and r[2] > r[0]:
                for other, q in lines.items():
                    if r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3]:
                        bad.append(f"{what}: {name} {r} crosses {other} {q}")
        rows = {r[1] + r[3] for n, r in panel.items() if re.fullmatch(r"unitselectionpanel-uhcStat\dIcon", n)}
        for name, r in panel.items():
            if re.fullmatch(r"unitselectionpanel-uhc(Attack|Gather)\w+Icon", name) and r[1] + r[3] not in rows:
                bad.append(f"{what}: {name} is not on a row of the special stats")
    clear(panel, "lines")
    # the grid's seventh column: a cell beside each of the first ones, and with Legacy UI the unit panel as much narrower
    cells, places = files["uicommandpanelnewmin"], {n.split("-", 1)[1]: r for n, r in panel.items() if n.startswith("uhcSeventh-")}
    seen += 3
    for k in range(3):
        for kind, first in (("commandpanel2-button", "commandpanel2-button"), ("ageOverlay2-button", "ageOverlay2-button")):
            r, q = cells[f"{kind}3{k}"], cells[f"{first}{k}0"]
            if r != (q[0] - COLUMN, q[1], q[2] - COLUMN, q[3]):
                bad.append(f"seventh column: {kind}3{k} is not beside {first}{k}0")
    wide, whole = cells["uhcSeventh-commandpanel2"], cells["commandpanel2"]
    if wide != (whole[0] - COLUMN, *whole[1:]) or cells["uhcFrame-ColumnBack"][:2] != wide[:2]:
        bad.append("seventh column: the panel does not grow by its width")
    if places["unitselectionpanel"][2] != panel["unitselectionpanel"][2] - COLUMN:
        bad.append("seventh column: the unit panel of Legacy UI does not give up its width")
    narrow = {n: places.get(n, r) for n, r in panel.items()}
    clear(narrow, "narrow unit panel")
    for name, r in narrow.items():
        if re.fullmatch(r"unitselectionpanel-uhc(Attack|Gather)\w+Icon", name) and (r[2] - r[0], r[3] - r[1]) != SMALL:
            bad.append(f"narrow unit panel: {name} is {r[2] - r[0]:g} x {r[3] - r[1]:g}, not {SMALL[0]} x {SMALL[1]}")
        if name.startswith("unitselectionpanel-") and r[2] - r[0] and r[0] < 1024 and r[2] > narrow["unitselectionpanel"][2]:
            bad.append(f"narrow unit panel: {name} leaves it")
    main_ = files["uimainnew"]
    for form, culture, age in itertools.product(("default", "advanced"), ("Eur", "Asi", "Nat"), ("pre", "post")):
        bar = main_[f"SettlerCountDialog-{form}Panel{culture}Min-{age}GW"]
        icons = {n: r for n, r in main_.items() if (m := re.fullmatch(BAR, n)) and m.groups()[1:] == (form[0], culture, age)}
        check(f"resources {form} {culture} {age}", icons, DATA, None, bar)
        if bar[2] - bar[0] != 8 + 64 * len(icons):
            bad.append(f"resources {form} {culture} {age}: {len(icons)} in a bar {bar[2] - bar[0]:g} wide")

    mini, grid, unit = files["uiminimappanelnewmin"], files["uicommandpanelnewmin"], files["uiunitselectionmin"]["unitselectionpanel"]
    board = grid["commandpanel2"]
    age, end, flag, ring, ships = main_["uimain-Score"], mini["uhcAgeRight"], mini["uimain-homeCityToggle"], mini["uhcShipsDial"], mini["shipsDisplay"]
    # the bar is 8 pixels thick of its 75 x 48; the flag's picture has a frame of 3 at the left, 6 at the right, 3 above and 6 below
    x, y = (ring[2] - ring[0]) * 8 / 75, (ring[3] - ring[1]) * 8 / 48
    w, h = (flag[2] - flag[0]) / 75, (flag[3] - flag[1]) / 48
    cloth = (flag[0] + 3 * w, flag[1] + 3 * h, flag[2] - 6 * w, flag[3] - 6 * h)
    if any(d < -0.5 for d in (cloth[0] - ring[0] - x, cloth[1] - ring[1] - y, ring[2] - x - cloth[2], ring[3] - y - cloth[3])):
        bad.append("shipments: their bar covers the flag")
    if not all(a <= b for a, b in zip(ring[:2] + flag[2:], flag[:2] + ring[2:])):
        bad.append("shipments: their bar is not round the flag")
    if not main_["uimain-AgeAdvBG"][2] < ring[0] < ring[2] < ships[0] < ships[2] < end[0]:
        bad.append("shipments: not the age, the flag and the number from left to right inside the container")
    if files["uihomecitytransportpanelheader"]["homecitytransportpanel-header"][2] >= ring[0]:
        bad.append("home city: its header covers the shipments' bar")
    queue = {r[0] for n, r in files["uitrainsandcontainsmin"].items() if re.fullmatch(r"trainsandcontains-button\d\d", n)}
    if queue != {r[0] for n, r in grid.items() if re.fullmatch(r"commandpanel2-button[0-2]\d", n)}:
        bad.append("building queue: not in the grid's columns")
    pairs = [("the ends of the age bar's container", (age[0], 0, age[0] + 15, 0), end)]
    for what, a, b in pairs:
        if (a[0], a[2]) != (1024 - b[2], 1024 - b[0]):
            bad.append(f"mirror: {what}: {a[0]:g}..{a[2]:g} against {b[0]:g}..{b[2]:g}")
    people = mini["uhcPopulation"]
    if people[0] - end[2] != main_["minimapPanel-menubutton"][0] - people[2]:
        bad.append(f"population: {people[0]:g}..{people[2]:g} is not in the middle between the age and the menu")
    disc = mini["AGameMinimap"] if "AGameMinimap" in mini else (10, 566, 202, 758)
    if unit[0] - disc[2] != board[0] - unit[2]:
        bad.append(f"mirror: {unit[0] - disc[2]:g} from the map to the unit panel, {board[0] - unit[2]:g} from it to the grid")
    for a, b in (("chat", "FilterToggle"), ("flareButton", "explorerButton")):
        a, b = mini["minimapPanel-" + a], mini["minimapPanel-" + b]
        if a[0] + b[2] != disc[0] + disc[2] or (a[1], a[3], a[2] - a[0]) != (b[1], b[3], b[2] - b[0]):
            bad.append(f"mirror: the buttons at the minimap's corners: {a[0]:g}..{a[2]:g} against {b[0]:g}..{b[2]:g}")
    for stem, name in CENTRED:
        r = files[stem][name]
        if r[0] + r[2] != 1024:
            bad.append(f"centre: {name} {r[0]:g}..{r[2]:g}")
    for what, r in (("grid", board), ("orders", grid["commandpanel2commands"])):
        inside = [q for n, q in grid.items() if re.fullmatch(r"commandpanel2-button[0-2]\d" if what == "grid" else r"commandpanel2commands-Button\d", n)]
        left, right = min(q[0] for q in inside) - r[0], r[2] - max(q[2] for q in inside)
        if what == "grid":      # from the first and the last of the board's seven rods, which end 7 and 5 from the edges
            left, right = left - 7, right - 5
        if left != right:
            bad.append(f"margins: {what}: {left:g} at the left, {right:g} at the right")
    # the grid's big pictures stand over whole cells, with as much room over them as under them
    cells = {n[-2:]: r for n, r in grid.items() if re.fullmatch(r"commandpanel2-button[0-2]\d", n)}
    for name, first, last in (("-bigbutton3", "00", "21"), ("-bigbutton2", "02", "23"), ("nativepanel-Button0", "04", "25"), ("-bighugebutton", "00", "25")):
        r, a, b = grid["commandpanel2" + name], cells[first], cells[last]
        if (r[0], r[2]) != (a[0], b[2]) or r[1] - a[1] != b[3] - r[3] or r[1] < a[1]:
            bad.append(f"big picture: commandpanel2{name} is not over the cells {first} to {last}")
    # a frame's piece at the left has its mirror at the right, in the same panel
    for stem, found in files.items():
        for name, r in found.items():
            other = found.get(name.replace("Left", "Right"))
            if name.startswith("uhcFrame-") and "Left" in name and not name.startswith("uhcFrame-Column"):      # its right side is the grid
                if other is None or (r[1], r[3], r[2] - r[0]) != (other[1], other[3], other[2] - other[0]):
                    bad.append(f"frame: {stem}: {name} has no mirror")
    main_grid, orders, row = grid["commandpanel2-main"], grid["commandpanel2commands"], files["uitrainsandcontainsmin"]["trainsandcontains"]
    if not ((row[0], row[2]) == (main_grid[0], main_grid[2]) and row[3] == main_grid[1] and main_grid[3] == orders[1] and orders[3] == 768):
        bad.append("order: not the queue, the grid and the orders from the top down, one on the other")
    if grid["commandpanel2"][1] != unit[1]:
        bad.append(f"heights: the grid starts at {grid['commandpanel2'][1]:g}, the unit panel at {unit[1]:g}")
    for line in bad:
        print("check_layout: " + line)
    print(f"check_layout: {seen} icons, {'all pass' if not bad else str(len(bad)) + ' problems'}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
