"""Checks the sizes and the symmetry of the pack's layouts: python -I check_layout.py [folder of the XML files]

1. Every icon is one of two squares: a button (27 x 36 units) or the picture beside a number (15 x 20). The layout space
   is 1024 x 768 on any screen, so 3n x 4n units is a square on a 16:9 one.
2. Buttons of one block stand on the same columns and rows, 6 x 8 units apart (the training queue at the left: 4).
3. No icon covers another of its block, and none leaves its panel.
4. The left half of the screen mirrors the right one: the pairs of PAIRS, and the panels centred on x = 512.
Exit code 1 with a list when something breaks a rule.
"""
import itertools
import pathlib
import re
import sys

BUTTON, DATA, AIR = (24, 32), (15, 20), (8, 5)
# block: file, names, size, columns and rows apart (None: not a grid), the gadget that holds it
BLOCKS = [
    ("grid", "uicommandpanelnewmin", r"commandpanel2-button\d\d", BUTTON, AIR, "commandpanel2-main"),
    ("orders", "uicommandpanelnewmin", r"commandpanel2commands-Button\d", (30, 20), (2, 0), "commandpanel2commands"),
    ("building queue", "uitrainsandcontainsmin", r"trainsandcontains-button[01]\d", BUTTON, (3, 4), "trainsandcontains"),
    ("trading post", "uitraderoutepanel2min", r"traderoutepanel2-button\d\d", BUTTON, AIR, "traderoutepanel2"),
    ("native post", "uinativecommandpanel2min", r"nativecommandpanel2-button\d\d", BUTTON, AIR, "nativecommandpanel2"),
    ("queue", "uiunittrainingpanelmin", r"unittrainpanel-unitButton\d", BUTTON, (0, 4), "unitTrainingPanel"),
    ("wonder powers", "uiwonderpowerpanelmin", r"WonderPowerPanel-Button[1-4]", BUTTON, (3, 0), "uiwonderpowerpanel"),
    ("selection", "uiunitselectionmin", r"unitselectionpanel-unitStackButton(Big)?\d", BUTTON, None, "unitselectionpanel-stackQueue"),
    ("statistics", "uiunitselectionmin", r"unitselectionpanel-uhcStat\dIcon", DATA, None, "uhcFrame-stats"),
    ("attacks", "uiunitselectionmin", r"unitselectionpanel-uhcAttack\d\w+Icon", DATA, None, "uhcFrame-body"),
    ("population", "uiminimappanelnewmin", r"uhcPop-(building|villager|heavy_infantry)", DATA, None, "uhcPopulation"),
    ("shipments", "uiminimappanelnewmin", r"uhcShipsIcon", DATA, None, "uhcShips"),
]
BAR = r"uhcRes-(food|wood|gold|oil|export|dance)[da](Eur|Asi|Nat)(pre|post)GW"
CENTRED = [("uimainnew", "uimain-Score"), ("uihomecitytransportpanelheader", "homecitytransportpanel-header"),
           ("uiunitselectionmin", "unitselectionpanel")]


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
        if holder not in files[stem]:
            bad.append(f"{block}: no gadget {holder}")
            continue
        check(block, items, size, apart, files[stem][holder])
        if block != "selection":        # the game places the selection's portraits side by side itself
            for (a, ra), (b, rb) in itertools.combinations(items.items(), 2):
                if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] < rb[3] and rb[1] < ra[3]:
                    bad.append(f"{block}: {a} covers {b}")
    main_ = files["uimainnew"]
    bar = main_["SettlerCountDialog-defaultPanelEurMin"]
    check("resources", {n: r for n, r in main_.items() if re.fullmatch(BAR, n)}, DATA, None, bar)

    mini, grid, unit = files["uiminimappanelnewmin"], files["uicommandpanelnewmin"], files["uiunitselectionmin"]["unitselectionpanel"]
    if "uhcShips" not in mini or "uhcPopulation" not in mini:
        bad.append("mirror: no uhcShips or uhcPopulation at the top")
        mini = {"uhcShips": (0, 0, 0, 0), "uhcPopulation": (0, 0, 0, 0), **mini}
    corners = (mini["minimapPanel-chat"][0] - 1, mini["minimapPanel-explorerButton"][2])
    board = grid["commandpanel2"]
    pairs = [("the flag and the shipments", mini["uimain-homeCityToggle"], mini["uhcShips"]),
             ("the resources and the population's side", bar, (mini["uhcPopulation"][0], 0, 1024, 0))]
    for what, a, b in pairs:
        if (a[0], a[2]) != (1024 - b[2], 1024 - b[0]):
            bad.append(f"mirror: {what}: {a[0]:g}..{a[2]:g} against {b[0]:g}..{b[2]:g}")
    disc = mini["AGameMinimap"] if "AGameMinimap" in mini else (10, 566, 202, 758)
    if unit[0] - disc[2] != board[0] - unit[2]:
        bad.append(f"mirror: {unit[0] - disc[2]:g} from the map to the unit panel, {board[0] - unit[2]:g} from it to the grid")
    for stem, name in CENTRED:
        r = files[stem][name]
        if r[0] + r[2] != 1024:
            bad.append(f"centre: {name} {r[0]:g}..{r[2]:g}")
    for what, r in (("grid", board), ("orders", grid["commandpanel2commands"])):
        inside = [q for n, q in grid.items() if re.fullmatch(r"commandpanel2-button\d\d" if what == "grid" else r"commandpanel2commands-Button\d", n)]
        left, right = min(q[0] for q in inside) - r[0], r[2] - max(q[2] for q in inside)
        if left != right:
            bad.append(f"margins: {what}: {left:g} at the left, {right:g} at the right")
    if grid["commandpanel2"][1] != unit[1]:
        bad.append(f"heights: the grid starts at {grid['commandpanel2'][1]:g}, the unit panel at {unit[1]:g}")
    for line in bad:
        print("check_layout: " + line)
    print(f"check_layout: {seen} icons, {'all pass' if not bad else str(len(bad)) + ' problems'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
