"""Builds the two mock-ups of the minimized UI revamp (WoL #150) from WoL's CURRENT layouts, and the scenes that draw them.

    <aoe3-blender-tools>\\venv\\Scripts\\python -I make_layout.py --tools <aoe3-blender-tools> --game <WoL copy> --out <folder>

Writes <out>\\A\\data and <out>\\B\\data (the layout files) and <out>\\scenes-A.json, scenes-B.json, for
aoe3-blender-tools' tools\\hud_shot.py. A has the sizes of JTMaston's sketch, B the same places in a compact size.
The copy is only read. Every rectangle is in the game's 1024 x 768 layout space, whole numbers.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = "ui\\ingame\\ingame_ui_small_01_ypack"          # wood, ropes, the grid, the resource rows (1024 x 1024)
ASIAN = "ui\\ingame\\ingame_ui_small_01_asian"          # the same rows with the export's leaf
PANEL = "ui\\ingame\\ingame_ui_small_02_ypack"          # the unit panel (512 x 512)
ROWS = {"oil": (SMALL, 500, 530), "dance": (SMALL, 533, 568), "food": (SMALL, 573, 606), "wood": (SMALL, 611, 645),
        "gold": (SMALL, 651, 684), "villagers": (SMALL, 690, 723), "export": (ASIAN, 533, 568)}
STAT = "ui\\ingame\\stat_icon_"
TRANSPARENT = ' transparent=""'
EMPTY = "ui\\uhc\\empty"                                  # nothing: a cell's picture until the DLL gives it one

# ---------------------------------------------------------------------------------- the two versions
SIZES = {
    "A": dict(bar=(0, 0, 360, 39), flag=(360, 2, 394, 54), age=(396, 0, 652, 37), pop=(681, 0, 867, 36),
              banner=(41, 51, 15), queue=(0, 489, 37, 44), map=(0, 566, 162, 758),
              chat=(9, 554, 29, 581), flare=(145, 566, 165, 593), corner=(147, 728, 167, 755),
              stats=(219, 543, 305, 768), band=(305, 487, 715, 542), names=(305, 542, 715, 576),
              portrait=(308, 577, 455, 744), hp=(308, 745, 455, 767), columns=(456, 577, 715, 768),
              commands=(723, 480, 1024, 541), grid=(723, 541, 1024, 768), wonder=(219, 487)),
    "B": dict(bar=(0, 0, 364, 29), flag=(364, 1, 407, 34), age=(410, 0, 636, 40), pop=(681, 0, 867, 29),
              banner=(31, 73, 22), queue=(4, 512, 24, 32), map=(10, 566, 202, 758),
              chat=(1, 708, 65, 772), flare=(1, 708, 65, 772), corner=(146, 708, 210, 772),
              stats=(244, 614, 318, 768), band=(244, 577, 780, 615), names=(318, 615, 780, 634),
              portrait=(320, 637, 401, 745), hp=(320, 747, 401, 767), columns=(404, 634, 780, 768),
              commands=(842, 618, 1024, 648), grid=(842, 648, 1024, 768), wonder=(244, 527)),
}
OFF = "1100 0 1110 10"          # outside the screen: a gadget the game still finds by its name


def rect(r):
    return " ".join(str(int(v)) for v in r)


def uv(x1, y1, x2, y2, size=1024):
    return " ".join(f"{v / size:.6g}" for v in (x1, y1, x2, y2))


def art(name, r, z, tex, crop, size=1024, inner="", solid=False):
    """solid: the mouse stops there (a panel's board); otherwise it goes through to what is under it."""
    head = f'<gadget name="{name}" type="gadget"{"" if solid else TRANSPARENT} size1024="{rect(r)}" z="{z}" background="{tex}" texturecoords="{uv(*crop, size)}"'
    return head + (f">{inner}</gadget>" if inner else "/>")


def text(name, r, z, body="", font="StatText", size=12, colour="255 255 255", align="", more="", tip=""):
    a = {"c": ' textcenterhoriz=""', "r": ' textjustifyright=""'}.get(align, "")
    t = f' mouseovertext="{tip}"' if tip else ""
    return (f'<gadget name="{name}" type="formatText" background="" textmarkup="" formattextusedatareplace="" size1024="{rect(r)}" '
            f'z="{z}" datarefreshrate=".5" textcolor="{colour}" textfont="{font}" textfontsize="{size}" '
            f'textcentervert=""{a}{t}{more}>{body}</gadget>')


def click(name, r, z, command, tip="", plain=False):
    """A button that draws nothing: today's panel has the same ones over its painted rows."""
    t = f' mouseovertext="{tip}"' if tip else ""
    if plain:
        return (f'<gadget name="{name}" type="button" size1024="{rect(r)}" z="{z}" foreground="" donthighlight="" '
                f'activateondown=""{t}><command>{command}</command></gadget>')
    return (f'<gadget name="{name}" type="stateButton" size1024="{rect(r)}" z="{z}" statebuttonuseinternalstates="" activateondown="" '
            f'textfont="SmallButtonFont" textfontsize="10" textcolor="255 255 255" background=""{t}>'
            f'<command>{command}</command><stateentry background=""/></gadget>')


def cells(r, n, gap=1):
    """n cells side by side filling r, whole numbers, the rest spread from the left."""
    x1, y1, x2, y2 = r
    w = x2 - x1 - gap * (n - 1)
    edges = [x1 + round(w * k / n) + gap * k for k in range(n + 1)]
    return [(edges[k], y1, edges[k + 1] - gap, y2) for k in range(n)]


def pair(name, r, z, icon_px=26, **k):
    """A cell with a picture and its value: the picture square on a 16:9 screen, centred, two units of air before the value."""
    w, h = round(icon_px / 1.875), round(icon_px / 1.40625)
    y = r[1] + (r[3] - r[1] - h) // 2
    return [f'<gadget name="{name}Icon" type="gadget" background="{EMPTY}" size1024="{rect((r[0], y, r[0] + w, y + h))}" z="{z}"/>',
            text(name, (r[0] + w + 2, r[1], r[2], r[3]), z, **k)]


def frame(r):
    """The rope-framed dark board of the commands row, the container of the two bars at the top."""
    return (SMALL, (0, 237, 657, 316))


class Build:
    def __init__(self, uilayout, game, sizes):
        self.u, self.game, self.s, self.docs = uilayout, game, sizes, {}

    def doc(self, stem):
        if stem not in self.docs:
            self.docs[stem] = self.u.parse(self.game.layout(stem)[0])
        return self.docs[stem]

    def get(self, stem, name):
        e = self.u.find(self.doc(stem), name)
        if isinstance(e, (list, tuple)):
            e = e[0] if e else None
        if e is None:
            raise SystemExit(f"{stem}: no gadget {name}")
        return e

    def place(self, stem, name, r, **attrs):
        e = self.get(stem, name)
        self.u.set_attr(e, "size1024", r if isinstance(r, str) else rect(r))
        for k, v in attrs.items():
            self.u.set_attr(e, k, v)
        return e

    def children(self, e):
        return [c for c in e.elements() if c.name_lower == "gadget"]

    # ------------------------------------------------------------ the bars at the top
    def chip(self, name, r, z, row):
        """The picture of today's row, at its own proportions on a 16:9 screen (4 / 3 pixels a unit wide to one tall)."""
        tex, y1, y2 = ROWS[row]
        x1, x2 = (511, 585) if row == "villagers" else (511, 559)
        w = round((r[3] - r[1]) * (x2 - x1) / (y2 - y1) * 0.75)
        return art(name, (r[0], r[1], r[0] + w, r[3]), z, tex, (x1, y1, x2, y2))

    def resources(self, variant, culture, oil, gatherers=True):
        x1, y1, x2, y2 = self.s["bar"]
        inner = (x1 + 3, y1 + 4, x2 - 3, y2 - 5)
        kinds = ["food", "wood", "gold"] + (["oil"] if oil else [])
        kinds += {"Asi": ["export"], "Nat": ["dance"]}.get(culture, [])
        out, value = [art(f"uhcRes-plank{variant}", inner, 11, SMALL, (565, 613, 670, 643), solid=True)], {"food": "resource(food)", "wood": "resource(wood)", "gold": "resource(gold)",
                          "oil": "resource(fame)", "export": "resource(trade)", "dance": "danceQuickValue"}
        count = {"oil": "numGatherers(fame)", "export": "numGatherers(trade)", "dance": "numDancers"}
        # as in today's panel: the icon selects who gathers it, the amount opens the tribute screen, the dance's its fire pit
        tips = {"food": "$$18397$$", "wood": "$$18419$$", "gold": "$$18420$$", "oil": "Oil Gatherers: {numGatherers(fame)}",
                "export": "$$61365$$", "dance": "$$45791$$"}
        who = {k: f"uiFindResourceGatherers(\"{k}\")" for k in ("food", "wood", "gold")}
        who.update(oil='uiFindResourceGatherers("fame")', dance="uiFindDancers")
        tribute = "uiShowPlayerSummaryDialog uiEnterGameMenuModeIfNotResigned"
        ship = 46
        boxes = cells((inner[0], inner[1], inner[2] - ship - 1, inner[3]), len(kinds)) + [(inner[2] - ship, inner[1], inner[2], inner[3])]
        for k, r in zip(kinds, boxes):
            out.append(self.chip(f"uhcRes-{k}{variant}", r, 12, k))
            left = r[0] + round((r[3] - r[1]) * 1.42 * 0.75) + 2
            out.append(text(f"minimapPanel-{k}", (left, r[1], r[2], r[3]), 13, "{" + value[k] + "}"
                            + ("" if not gatherers else ' ({' + count.get(k, f"numGatherers({k})") + "})"),
                            font="SmallNumbers", size=10))
            out.append(click(f"uhcRes-{k}Who{variant}", (r[0], r[1], left - 1, r[3]), 14, who.get(k, tribute), tips[k]))
            out.append(click(f"uhcRes-{k}More{variant}", (left - 1, r[1], r[2], r[3]), 14,
                             "uiSelectFirepit" if k == "dance" else tribute, "{danceDescription}" if k == "dance" else tips[k], plain=True))
        self.ship_box = boxes[-1]
        return "".join(out)

    def top(self):
        s, main = self.s, "uimainnew"
        tex, crop = frame(s["bar"])
        for culture in ("Eur", "Asi", "Nat"):
            for kind in ("default", "advanced"):
                name = f"SettlerCountDialog-{kind}Panel{culture}Min"
                # not transparent: under a transparent holder the clicks of the buttons go through to the map
                e = self.place(main, name, s["bar"], background=tex, texturecoords=uv(*crop), z="11", transparent=None)
                for c in self.children(e):
                    self.u.remove(c)
                for gw in ("preGW", "postGW"):
                    hidden = ' hidden=""' if gw == "preGW" else ""   # what shows without techGadgets
                    body = self.resources(f"{kind[0]}{culture}{gw}", culture, gw == "postGW")
                    self.u.insert(e, None,
                                  f'<gadget name="{name}-{gw}" type="gadget"{hidden} size1024="{rect(s["bar"])}" z="12">{body}</gadget>')
        # the population box, right of the age bar
        x1, y1, x2, y2 = s["pop"]
        edges = (x1 + 3, x1 + 84, x1 + 137, x2 - 3)     # the first is wider: "200 / 200" fits at 1024 x 768 too
        three = [(edges[k], y1 + 4, edges[k + 1] - (k < 2), y2 - 5) for k in range(3)]
        body = []
        for r, icon, value, tip in zip(three, ("building", None, "heavy_infantry"),
                                       ("{totalPop} / {popcap}", "{uhcVillagerPop}", "{uhcMilitaryPop}"),
                                       ("$$32714$$", "Population used by villagers. Idle: {numIdle(AbstractVillager)}", "Population used by the military. Click: selects an idle soldier")):
            if icon is None:
                body.append(self.chip("uhcPop-villagers", r, 12, "villagers"))
            else:
                body.append(art(f"uhcPop-{icon}Back", r, 12, SMALL, (565, 611, 670, 645)))
                w = round((r[3] - r[1] - 2) * 0.75)
                body.append(f'<gadget name="uhcPop-{icon}" type="gadget" transparent="" size1024="{rect((r[0] + 3, r[1] + 1, r[0] + 3 + w, r[3] - 1))}" z="13" background="{STAT}{icon}"/>')
            body.append(text(f"uhcPop-{icon or 'villagers'}Value", (r[0] + (20 if icon == "building" else 39 if icon is None else 24), r[1], r[2], r[3]), 14,
                             value, font="NumbersFont", tip=tip))
            if icon != "building":  # as the villager row of today's panel; the military as the Find Idle Military hotkey
                body.append(click(f"uhcPop-{icon or 'villagers'}Idle", r, 15,
                                  'uiFindIdleType("ValidIdleVillager")' if icon is None else 'uiFindIdleType("Military")', tip))
        # in the minimap's file, which only the minimized interface loads (uimainnew.xml is the normal one's too)
        self.u.insert(self.get("uiminimappanelnewmin", "minimapPanel").parent, 0, art("uhcPopulation", s["pop"], 11, *frame(None), inner="".join(body), solid=True))
        # the age bar
        old, new = (374, 0, 600, 40), s["age"]
        sx, sy = (new[2] - new[0]) / (old[2] - old[0]), (new[3] - new[1]) / (old[3] - old[1])
        for name in ("uimain-Score", "titleBarPanel-text2", "uimain-AgeAdvBG", "uimain-AgeAdvFG"):
            r = self.u.rect(self.get(main, name))
            self.place(main, name, (new[0] + round((r[0] - old[0]) * sx), new[1] + round((r[1] - old[1]) * sy),
                                    new[0] + round((r[2] - old[0]) * sx), new[1] + round((r[3] - old[1]) * sy)))

        # the home city's header has the age bar's place: it follows it, and the city's name goes under the population
        header, dx = "uihomecitytransportpanelheader", new[0] - old[0]
        n = "homecitytransportpanel-"
        for name in ("header", "homecityAge", "AgeAdvFG", "homecityLevel", "homecityxpbar", "homecityxpbarfill", "homecityExp"):
            r = self.u.rect(self.get(header, n + name))
            self.place(header, n + name, (r[0] + dx, r[1], r[2] + dx, r[3]))
        self.place(header, n + "homecityName", (s["pop"][0] + 4, s["pop"][3] + 3, s["pop"][0] + 213, s["pop"][3] + 25))
        # the objectives of a campaign mission: under the population and the clock
        self.place(main, "objectivesDialogButton", (s["pop"][0], 54, s["pop"][0] + 144, 78))

    # ------------------------------------------------------------ home city, minimap, banners, queue
    def left(self):
        s, m = self.s, "uiminimappanelnewmin"
        panel = self.get(m, "minimapPanel")
        for a in ("background", "clickthrufile", "texturecoords", "clickthrucoords"):
            self.u.set_attr(panel, a, None)
        self.u.set_attr(panel, "size1024", rect((0, 550, 212, 768)))
        pos = [c for c in panel.elements() if c.name_lower == "position"][0]
        self.u.set_attr(pos, "size1024", rect(s["map"]))
        cx = (s["map"][0] + s["map"][2]) // 2
        self.place(m, "minimapPanel-map", (cx - 65, 632, cx + 65, 765))
        whole = self.s is SIZES["B"]
        for name, key, crop in (("chat", "chat", (2, 20, 21, 37)), ("flareButton", "flare", (20, 38, 40, 58)),
                                ("explorerButton", "corner", (25, 40, 44, 59)), ("FilterToggle", "corner", (25, 40, 44, 59))):
            q = s[key]
            if whole:
                self.place(m, "minimapPanel-" + name, q)
                continue
            self.place(m, "minimapPanel-" + name, (q[0] + 3, q[1] + 4, q[2] - 3, q[3] - 4), texturecoords=uv(*crop, 64))
            if name != "FilterToggle":
                self.u.insert(panel, 0, art("uhcMap-" + name, q, 0, PANEL, (439, 370, 475, 405), 512))
        f = s["flag"]
        self.place(m, "uimain-homeCityToggle", f)
        b = self.ship_box
        shown = (b[0] + 20, b[1], b[2], b[3] - 5)
        self.place(m, "shipsDisplay", shown, textfont="NumbersFont")
        self.place(m, "shipsDisplayBG", b, background=SMALL, texturecoords=uv(565, 611, 670, 645))
        for name in ("shipsTimerBG", "shipsTimerFG"):
            self.place(m, name, (b[0] + 1, b[3] - 5, b[2] - 1, b[3]), z="21" if name.endswith("BG") else "22")
        self.u.insert(panel.parent, 0, f'<gadget name="uhcShipsIcon" type="gadget" transparent="" size1024="{rect((b[0] + 3, b[1], b[0] + 3 + round((b[3] - b[1] - 5) * 0.75), b[3] - 5))}" z="20" background="ui\\ingame\\ingame_shipment_button"/>')
        y, h, w = s["banner"]
        self.place("uiarmybanners", "idleVillagerBanner", (0, y, w, y + h))
        k = 0
        while True:
            try:
                self.place("uiarmybanners", f"armyBanner-unfurled{k}", ((w + 9) * (k + 1), y, (w + 9) * (k + 1) + w, y + h))
            except SystemExit:
                break
            k += 1
        x, bottom, w, h = s["queue"]
        q = "uiunittrainingpanelmin"
        self.place(q, "unitTrainingPanel", (x, bottom - 10 * h, x + w, bottom))
        self.place(q, "unitTrainingPanel-trainingPanel", (x, bottom - h, x + w, bottom))
        for i in range(10):
            self.place(q, f"unittrainpanel-unitButton{i}", (x, bottom - (i + 1) * h, x + w, bottom - i * h))
        self.place(q, "queuedPop", (x, bottom, x + 120, bottom + 16))

    # ------------------------------------------------------------ the unit panel
    def unit(self):
        s, p = self.s, "uiunitselectionmin"
        n = "unitselectionpanel-"
        root = self.get(p, "unitselectionpanel")
        st, band, names, por, hp, col = (s[k] for k in ("stats", "band", "names", "portrait", "hp", "columns"))
        whole = (st[0], band[1], col[2], 768)
        self.u.set_attr(root, "size1024", rect(whole))
        for name in ("showCommands", "showStats"):
            self.place(p, n + name, OFF)
        unit = self.get(p, n + "unit")
        for a in ("background", "texturecoords"):
            self.u.set_attr(unit, a, None)
        self.u.set_attr(unit, "size1024", rect(whole))
        self.place(p, n + "unitPortrait", por, z="110")
        for c in self.children(self.get(p, n + "unitPortrait")) + [self.get(p, "TrainTime"), self.get(p, "TrainTimeinfo")]:
            self.u.remove(c)
        # the strip of the names: the unit, the resource it holds or pays, what acts on it, its owner
        width = names[2] - names[0]
        mid = names[0] + width * 0.52, names[0] + width * 0.70
        held = names[0] + width * 0.33
        self.place(p, n + "unitTypeName", (names[0] + 6, names[1], held, names[3]), textcenterhoriz=None, textwrapon=None,
                   textfont="StatUnitNameSmall" if s is SIZES["A"] else "SmallIngame", textfontsize="14" if s is SIZES["A"] else "12")
        self.place(p, n + "unitPlayerName", (mid[1], names[1], names[2] - 6, names[3]), textcenterhoriz=None, textwrapon=None, textjustifyright="")
        for name in ("unitHitPointsLabel", "unitResistsLabel", "unitResistsValue", "StackLabel0", "StackLabel1", "StackLabel2",
                     "unitPortraitCount", "unitPortraitCountBackground"):
            self.place(p, n + name, OFF)
        for c in self.children(self.get(p, n + "unitResistsValue")):
            self.u.remove(c)
        self.place(p, n + "unitHitPointsValue", hp, z="112", textcenterhoriz="", textfont="NumbersFont", textfontsize="12", textwrapon=None)
        for colour in ("Green", "Yellow", "Red"):
            e = self.place(p, n + "unitHealthBar" + colour, hp)
            for c in self.children(e):
                self.u.remove(c)
        body_y = names[3]
        # a mine's amount and a trickle's rate
        cut = held + (mid[0] - held) * 0.52
        for kind in ("Resource", "ResourceRate"):
            self.place(p, f"{n}unit{kind}Label", (held, names[1], cut, names[3]))
            self.place(p, f"{n}unit{kind}Value", (cut + 2, names[1], mid[0], names[3]))
        # the frame, today's pieces: the band with its corners, the cloth, ropes between the regions
        rope = (440, 500, 454, 729)
        deco = [
            art("uhcFrame-band", (band[0] if s is SIZES["B"] else band[0], band[1], band[2], band[3]), 105, PANEL, (0, 0, 353, 45), 512, solid=True),
            art("uhcFrame-names", (names[0], names[1], names[2], names[3]), 104, PANEL, (8, 46, 345, 62), 512, solid=True),
            art("uhcFrame-body", (names[0], names[3], names[2], 768), 104, PANEL, (8, 62, 345, 138), 512, solid=True),
            art("uhcFrame-stats", st, 104, SMALL, (12, 463, 200, 729), solid=True),
            art("uhcFrame-ropeStats", (st[2] - 3, st[1], st[2] + 2, 768), 106, SMALL, rope),
            art("uhcFrame-ropeStatsLeft", (st[0], st[1], st[0] + 4, 768), 106, SMALL, rope),
            art("uhcFrame-ropeRight", (col[2] - 4, names[1], col[2], 768), 106, SMALL, rope),
            art("uhcFrame-ropeNames", (names[0], names[3] - 2, names[2], names[3] + 2), 106, SMALL, (454, 530, 670, 536)),
        ]
        if s is SIZES["A"]:
            deco.append(art("uhcFrame-ropeStatsTop", (st[0], st[1] - 3, st[2], st[1] + 3), 106, SMALL, (454, 489, 670, 500)))
        four = cells((col[0] + 2, names[3] + 2, col[2] - 4, 768), 4, 2)
        for k, r in enumerate(four[1:]):
            deco.append(art(f"uhcFrame-column{k}", (r[0] - 3, names[3] + 2, r[0], 768), 106, SMALL, (204, 14, 209, 226)))
        # special stats, from the bottom up
        rows = 7
        step = (768 - st[1] - 3) / rows
        grid = []
        for k in range(rows):
            y2 = 767 - round(step * k)
            grid += pair(f"{n}uhcStat{k}", (st[0] + 7, y2 - round(step), st[2] - 4, y2), 108)
        grid.append(text(n + "uhcStatus", (mid[0], names[1], mid[1], names[3]), 108, colour="255 220 90", align="c"))
        # the attack columns: a title, the damage, four traits, four multipliers
        for c, r in enumerate(four):
            one = s is SIZES["A"]
            n_rows = 8 if one else 6
            h = (767 - r[1]) / n_rows
            y = [r[1] + round(h * k) for k in range(n_rows + 1)]
            half = (r[0] + r[2]) // 2 + 1
            grid.append(text(f"{n}uhcAttack{c}Name", (r[0] + 4, y[0], r[2], y[1]), 108, font="StatAreaText"))
            grid += pair(f"{n}uhcAttack{c}Damage", (r[0] + 4, y[1], r[2], y[2]), 108, colour="110 200 255")
            for i in range(4):
                x = (r[0] + 4, half) if i % 2 == 0 else (half, r[2])
                grid += pair(f"{n}uhcAttack{c}Trait{i}", (x[0], y[2 + i // 2], x[1], y[3 + i // 2]), 108, colour="150 235 130")
                b = (r[0] + 4, y[4 + i], r[2], y[5 + i]) if one else (x[0], y[4 + i // 2], x[1], y[5 + i // 2])
                grid += pair(f"{n}uhcAttack{c}Bonus{i}", b, 108, colour="255 180 80")
        for x in reversed(deco + grid):
            self.u.insert(unit, 0, x)
        # the selection's portraits: the game centres them in buttonArea
        big = band[3] - band[1] - 4
        small = big - 8
        self.place(p, n + "stackQueue", band)
        self.place(p, n + "buttonArea", (band[0] + 20, band[1], band[2] - 20, band[3]))
        k34 = 0.75
        for i in range(9):
            self.place(p, f"{n}unitStackButton{i}", (band[0] + 20, band[1] + 9, band[0] + 20 + round(small * k34), band[1] + 9 + small))
        self.place(p, n + "unitStackButtonBig0", (band[0] + 20, band[1] + 2, band[0] + 20 + round(big * k34), band[1] + 2 + big))
        self.place(p, n + "unitStackButtonBigBackground", (band[0] + 18, band[1], band[0] + 22 + round(big * k34), band[3]))

    # ------------------------------------------------------------ the grid and the wonder powers
    def right(self):
        s, c = self.s, "uicommandpanelnewmin"
        g, o = s["grid"], s["commands"]
        root = self.place(c, "commandpanel2", (o[0], o[1], 1024, 768))
        # the DLL's minUILayout does its work (map to the bottom, grid below the commands, nothing without a selection)
        # only in a layout that has this gadget
        self.u.insert(root, 0, f'<gadget name="uhcMinUILayout" type="gadget" transparent="" size1024="{OFF}"/>')
        self.place(c, "commandpanel2-main", g, texturecoords=uv(200, 0, 657, 228))
        self.place(c, "commandpanel2commands", o, texturecoords=uv(200, 348, 657, 393))
        # the grid's bars in the texture: x 206 + 73 k of 200..657, y 12 + 73 k of 0..228
        kx, ky = (g[2] - g[0]) / 457, (g[3] - g[1]) / 228
        bh = 73 * ky - 5
        bw = bh * 0.75
        cols = [g[0] + (207 - 200 + 73 * k) * kx + (73 * kx - bw) / 2 - 1 for k in range(6)]
        lines = [g[1] + (14 + 72 * k) * ky for k in range(3)]
        for i in range(3):
            for j in range(6):
                r = (round(cols[j] + 1), round(lines[i]), round(cols[j] + 1 + bw), round(lines[i] + bh))
                self.place(c, f"commandpanel2-button{i}{j}", r)
                self.place(c, f"ageOverlay2-button{i}{j}", (r[2] - 12, r[3] - 14, r[2], r[3] - 2))
            self.place(c, f"commandpanel2-rowLabel{i}", OFF)
        self.place(c, "commandpanel2commands-Label", OFF)
        for j in range(6):
            h = o[3] - o[1] - 6
            x = cols[j] + 1 + (bw - h * 0.75) / 2
            self.place(c, f"commandpanel2commands-Button{j}", (round(x), o[1] + 3, round(x) + round(h * 0.75), o[3] - 3))
        half = (cols[2] + bw + cols[3]) / 2
        self.place(c, "commandpanel2-bigbutton3", (cols[0], lines[0], cols[2], g[3] - 4))
        self.place(c, "commandpanel2-bigbutton2", (cols[2], lines[0], cols[4], g[3] - 4))
        self.place(c, "commandpanel2-bighugebutton", (cols[0], lines[0], g[2] - 6, g[3] - 4))
        # the wooden stat panel the game shows for a unit without buttons: all it says is in the unit panel
        self.place("uiunitstatpanel3min", "unitstatpanel3", OFF)
        self.place("uiunitstatpanel3min", "unitstatpanel3-back", OFF)
        # what a trading post site or a treasure says, in the grid's place: the title, then the portrait over the two
        # first columns and the text over the other four
        side = cols[1] + bw
        body = (round(cols[2]), lines[0] + 18, g[2] - 7, g[3] - 5)
        for panel in ("SocketPanel2", "TreasurePanel"):
            self.place(c, panel, g, z="7")  # its own framed wood
            self.place(c, f"{panel}-portrait", (round(cols[0]), body[1], round(side), body[1] + round((side - cols[0]) / 0.75)))
            self.place(c, f"{panel}-textUnitLabel", (g[0] + 5, g[1] + 3, g[2] - 5, body[1] - 1), textfont="StatText", textfontsize="12")
        self.place(c, "SocketPanel2-textDescription", body, textfont="StatText", textfontsize="12")
        self.place(c, "TreasurePanel-textTreasure", OFF)  # "Treasure:", what the title says already
        y = body[1]
        for name, tall in (("TreasureItem", 30), ("Guardian", 14), ("Guard0", 14), ("Guard1", 14), ("Guard2", 14)):
            self.place(c, f"TreasurePanel-text{name}", (body[0], y, body[2], y + tall), textfont="StatText", textfontsize="12")
            y += tall
        # the row of what a building trains and holds, on top of the commands: the game puts its bottom there
        q, h = "uitrainsandcontainsmin", 41
        row = (g[0], o[1] - h, 1024, o[1])
        self.place(q, "trainsandcontains", row)
        for i in range(3):
            self.place(q, f"trainsandcontains-row{i}", row, texturecoords=uv(200, 0, 657, 78))
            self.place(q, f"trainsandcontains-rowLabel{i}", OFF)
            for j in range(6):
                x = round(cols[j] + 1)
                self.place(q, f"trainsandcontains-button{i}{j}", (x, row[1] + 5, x + round(bw), row[1] + 5 + round(bh)))
        # the panels of a trading post, on a trade route and on a native settlement: the grid's place, the portrait and
        # the name over its two first columns and the buttons in the other four
        for q, root, portrait, name in (("uitraderoutepanel2min", "traderoutepanel2", "TradeRoutePortrait", "CurrentLevel"),
                                        ("uinativecommandpanel2min", "nativecommandpanel2", "NativePortrait", "NativeName")):
            self.place(q, root, g, background=SMALL, texturecoords=uv(200, 0, 657, 228), z="7")
            wide = cols[1] + bw - cols[0]
            for end in ("Back", ""):
                self.place(q, f"{root}-{portrait}{end}", (cols[0], lines[0], cols[0] + wide, lines[0] + wide / 0.75))
            self.place(q, f"{root}-{name}", (g[0] + 4, lines[2] + 2, cols[2] - 3, g[3] - 3))
            for i in range(3):
                for j in range(4):
                    r = (round(cols[j + 2] + 1), round(lines[i]), round(cols[j + 2] + 1 + bw), round(lines[i] + bh))
                    self.place(q, f"{root}-button{i}{j}", r)
                    if root == "nativecommandpanel2":
                        self.place(q, f"ageOverlay2-button{i}{j}", (r[2] - 12, r[3] - 14, r[2], r[3] - 2))
        w = "uiwonderpowerpanelmin"
        x, y = s["wonder"]
        size = (36, 48)
        self.place(w, "uiwonderpowerpanel", (x, y, x + 5 * (size[0] + 3), y + size[1]))
        for i in range(5):
            slot = max(0, i - 1) if i else 0
            self.place(w, f"WonderPowerPanel-Button{i}", (x + slot * (size[0] + 3), y, x + slot * (size[0] + 3) + size[0], y + size[1]))

    def run(self, folder):
        self.top(); self.left(); self.unit(); self.right()
        os.makedirs(folder, exist_ok=True)
        for stem, d in self.docs.items():
            with open(os.path.join(folder, stem + ".xml"), "wb") as fh:
                fh.write(d.data())
        return self


# ---------------------------------------------------------------------------------- the scenes
def cell(gadget, icon, value):
    return {gadget + "Icon": {"background": icon}, gadget: {"text": value}}


DAMAGE = {"siege": "siege", "ranged": "ranged", "hand": "attack"}
TARGETS = {"abstractcavalry": "cavalry", "abstractheavyinfantry": "heavy_infantry", "abstractinfantry": "infantry",
           "abstractvillager": "villager", "abstractartillery": "artillery", "building": "building", "ship": "ship",
           "guardian": "guardian", "huntable": "huntable", "abstractpet": "pet", "abstractwagon": "wagon",
           "abstractlightinfantry": "skirmisher", "mercenary": "informers", "hero": "inspiration"}


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def attack_cells(attacks, strings, targets):
    """{gadget: value} of the four columns: siege, ranged, hand, special; an attack whose column is taken goes to special."""
    slots, extra = {}, 0
    for a in attacks:
        k = {"siege": 0, "ranged": 1, "hand": 2}.get(a["type"], 3)
        if k in slots:
            k = 3
        if k in slots:
            extra += 1
            continue
        slots[k] = a
    out = {}
    for c in range(4):
        g = f"unitselectionpanel-uhcAttack{c}"
        a = slots.get(c)
        if not a:
            continue
        label = strings.get(a["label"], (a["name"],))[0] if a.get("label") else a["name"]
        title = ("Siege", "Ranged", "Hand")[c] if c < 3 else re.sub(r"\s*ATK$", "", label)
        out[g + "Name"] = {"text": title + (f" +{extra}" if c == 3 and extra else "")}
        out.update(cell(g + "Damage", STAT + DAMAGE.get(a["type"], "attack"), num(a["damage"])))
        traits = []
        if a["maxrange"] and a["type"] != "hand":
            traits.append(("range", num(a["maxrange"])))
        if a["rof"]:
            traits.append(("rof", num(a["rof"])))
        if a["area"]:
            traits.append(("area", num(a["area"])))
        for i, (t, v) in enumerate(traits[:4]):
            out.update(cell(f"{g}Trait{i}", STAT + t, v))
        bonuses = [(t, m) for t, m in a["bonuses"] if t.lower() in targets and m > 0.001 and m != 1]
        bonuses.sort(key=lambda b: -abs(b[1] - 1))
        for i, (t, m) in enumerate(bonuses[:4]):
            out.update(cell(f"{g}Bonus{i}", targets[t.lower()], num(m) + "x"))
    return out


def unit_values(game, unitpanel, name, targets, hp=None):
    u = game.unit(name)
    att = unitpanel.attacks(u, game.tactics(u["tactics"]))
    if "Building" in u["types"]:
        att = [a for a in att if a["damage"]]
    out = attack_cells(att, game.strings, targets)
    res = {"food": "food", "wood": "wood", "gold": "gold", "fame": "fame", "trade": "trade"}
    kind, armor = max(u["armor"], key=lambda a: a[1], default=("Hand", 0))
    against = STAT + DAMAGE.get(kind.lower(), "attack")
    stats = [(STAT + "armor", f'{num(armor * 100)}% <icon="(16)({against})">') if armor else None,
             (STAT + "los", num(u["los"])),
             (STAT + "speed", num(u["speed"])) if u["speed"] else None,
             (STAT + "traintime", num(u["train"])) if u["train"] else None,
             ("ui\\cursors\\cursor_garrison", f"0 / {u['contain']}") if u["contain"]
             else (STAT + "building", num(u["pop"])) if u["pop"] else None]
    stats = [x for x in stats if x] + [("ui\\uhc\\cost_" + res[t.lower()], num(v)) for t, v in u["cost"] if v and t.lower() in res]
    for i, (picture, value) in enumerate(stats[:7]):
        out.update(cell(f"unitselectionpanel-uhcStat{i}", picture, value))
    return out, u


def square_costs(game, folder):
    """The cost pictures (32 x 16, two times wider than tall) fitted in a square, so that the square cells keep their shape."""
    import numpy as np
    from core.airepaint import resize
    from core.pngio import encode_png
    os.makedirs(folder, exist_ok=True)
    for name in ("food", "wood", "gold", "fame", "trade"):
        a = game.texture("ui\\ingame\\resource_" + name)[0].astype(np.float32)
        ys, xs = np.nonzero(a[:, :, 3] > 24)
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k = 30 / max(a.shape[:2])
        h, w = max(1, round(a.shape[0] * k)), max(1, round(a.shape[1] * k))
        a[:, :, :3] *= a[:, :, 3:] / 255
        a = np.dstack([resize(a[:, :, :3], h, w), resize(np.repeat(a[:, :, 3:], 3, 2), h, w)[:, :, :1]])
        a[:, :, :3] *= 255 / np.maximum(a[:, :, 3:], 1)
        out = np.zeros((32, 32, 4), np.float32)
        y, x = (32 - h) // 2, (32 - w) // 2
        out[y:y + h, x:x + w] = a
        with open(os.path.join(folder, f"cost_{name}.png"), "wb") as fh:
            fh.write(encode_png(np.clip(out + 0.5, 0, 255).astype(np.uint8)))


def scenes(version, sizes, build, game, unitpanel, base):
    samples = os.path.join(HERE, "samples").replace("\\", "/") + "/"
    targets = {k: STAT + v for k, v in TARGETS.items()}
    args = game.keys()[0].get("attacktypeicons", [])
    targets.update({args[k].lower(): args[k + 2] for k in range(0, len(args) - 2, 3)})
    m = sizes["map"]
    cx = (m[0] + m[2]) / 2
    disc = {"file": samples + "minimap.png", "rect": [cx - 79.5, 556, cx + 79.5, 766.6], "round": True}
    hidden = {f"armyBanner-unfurled{k}": {"show": k in (0, 1)} for k in range(9)}
    none = {"unitselectionpanel": {"show": False}, "commandpanel2": {"show": False}}
    base_g = {"idleVillagerBanner": {"show": True}, "titleBarPanel-text2": {"text": "1: Enlightenment Age"}, **hidden}
    for c in ("Eur", "Asi", "Nat"):
        base_g[f"SettlerCountDialog-defaultPanel{c}Min-preGW"] = {"show": False}
    texts = {"resource(food)": "1250", "resource(wood)": "840", "resource(gold)": "12500", "resource(fame)": "300", "resource(trade)": "620",
             "resource(ships)": "2", "numgatherers(food)": "18", "numgatherers(wood)": "12", "numgatherers(gold)": "10", "numgatherers(fame)": "4",
             "numgatherers(trade)": "0", "numdancers": "8", "dancequickvalue": "+15%", "totalpop": "87", "popcap": "110",
             "uhcvillagerpop": "45", "uhcmilitarypop": "42"}
    flag = [sizes["flag"][0] + 2, sizes["flag"][1] + 2, sizes["flag"][2] - 2, sizes["flag"][3] - 2]
    defaults = {"extra": ["uiarmybanners", "uiwonderpowerpanelmin"], "texts": texts, "gadgets": base_g, "moments": {"training": False},
                "under": [{"file": samples + "ground.jpg", "rect": [0, 0, 1024, 768]}]}
    banner = [{"file": f"icons/banner_{b}.png", "gadget": f"armyBanner-unfurled{k}", "crop": [0, 0, 32, 80]} for k, b in enumerate(("explorer", "infantry"))]
    small = banner + [disc, {"file": samples + "flag.png", "rect": flag}]
    cmds = [{"file": f"{samples}cmd{i}.png", "gadget": f"commandpanel2commands-Button{i}"} for i in range(5)]
    n = "unitselectionpanel-"

    def portraits(names):
        """The portraits centred as the game does (0x4C8F49): two pixels between them, the first one big."""
        big = build.u.rect(build.get("uiunitselectionmin", n + "unitStackButtonBig0"))
        little = build.u.rect(build.get("uiunitselectionmin", n + "unitStackButton0"))
        band = sizes["band"]
        bw, lw = big[2] - big[0], little[2] - little[0]
        total = bw + (len(names) - 1) * (lw + 1)
        x, over, g = (band[0] + band[2] - total) / 2, [], {}
        for i, (name, count) in enumerate(names):
            r = [x, big[1], x + bw, big[3]] if i == 0 else [x, little[1], x + lw, little[3]]
            over.append((name, r, count))
            x = r[2] + 1
        return over
    out = []

    def add(name, unit=None, civ="Romanians", hp=None, stack=(), commands=True, **more):
        g, over = dict(more.pop("gadgets", {})), list(small) + more.pop("over", [])
        scene = {"name": f"{version}-{name}", **more}
        if unit is None:
            g.update(none)
        else:
            values, _u = unit_values(game, unitpanel, unit, targets)
            if not any("uhcAttack" in k for k in values):
                g.update({f"uhcFrame-column{k}": {"show": False} for k in range(3)})
            g = {**values, **g}
            scene.update(unit=unit, state={"civ": civ, "hp": hp})
            stack = stack or ((unit, 1),)
            for i, (who, r, count) in enumerate(portraits(stack)):
                w = game.unit(who)
                over.append({"file": f"icons/{who}.png", "rect": r})
                need.add(who)
            if commands:
                over += cmds
        g.update({n + "unitStackButtonBigBackground": {"show": False}})
        scene.update(gadgets=g, over=over)
        out.append(scene)
    need = set()
    queue = [{"file": f"icons/{w}.png", "gadget": f"unittrainpanel-unitButton{i}"}
             for i, w in enumerate(("Settler", "Musketeer", "Musketeer", "Falconet", "Escopetero"))]
    need.update(("Settler", "Musketeer", "Falconet", "Escopetero"))
    add("01-nothing-selected")
    add("02-soldier", "Escopetero", hp=78)
    add("03-hero-many-attacks", "AFRICANmenelik", "Ethiopians", over=queue, moments={"training": True})

    def cells_of(names):
        need.update(names)
        return [{"file": f"icons/{w}.png", "gadget": f"commandpanel2-button{i // 6}{i % 6}"} for i, w in enumerate(names)]
    add("05-building", "Barracks", "British", commands=False, over=cells_of(["Pikeman", "Longbowman", "Musketeer"]))
    add("04-villager", "Settler", "British", over=cells_of(["TownCenter", "House", "Market", "Mill", "Barracks", "Stable", "Dock"]))
    add("06-ship", "Caravel", "Portuguese")
    nine = [(w, 1) for w in ("Escopetero", "Musketeer", "Settler", "Falconet", "AFRICANmenelik", "Hussar", "Dragoon", "Skirmisher", "Pikeman")]
    add("07-nine-types", "Escopetero", stack=nine)
    powers = ["ui\\abilities\\ability_good_fortune", "ui\\abilities\\ability_informers", "ui\\abilities\\ability_ceasefire", "WoL\\ui\\abilities\\golden_age\\golden_age_1"]
    wonder = {f"WonderPowerPanel-Button{i + 1}": {"show": True, "background": p} for i, p in enumerate(powers)}
    add("08-asian-wonder-powers", "Escopetero", "Chinese", culture="Asi", gadgets=wonder, moments={"wonder": True})
    add("09-native-resources", "Escopetero", "Lakota", culture="Nat")
    pre = {}
    for c in ("Eur", "Asi", "Nat"):
        pre[f"SettlerCountDialog-defaultPanel{c}Min-preGW"] = {"show": True}
        pre[f"SettlerCountDialog-defaultPanel{c}Min-postGW"] = {"show": False}
    add("10-before-great-war", "Escopetero", gadgets=pre)
    add("11-1024x768", "Escopetero", size=[1024, 768])
    add("12-1366x768", "Escopetero", size=[1366, 768])
    square_costs(game, os.path.join(base, "art", "ui", "uhc"))
    icons = os.path.join(base, "icons")
    os.makedirs(icons, exist_ok=True)
    from core.pngio import encode_png
    for who in sorted(need):
        u = game.unit(who)
        hit = game.texture(u["icon"] or u["portrait"]) or game.texture(u["portrait"])
        with open(os.path.join(icons, who + ".png"), "wb") as fh:
            fh.write(encode_png(hit[0]))
    for b in ("explorer", "infantry"):
        with open(os.path.join(icons, f"banner_{b}.png"), "wb") as fh:
            fh.write(encode_png(game.texture("ui\\banners\\banner_" + b)[0]))
    with open(os.path.join(base, f"scenes-{version}.json"), "w", encoding="utf-8") as fh:
        json.dump({"defaults": defaults, "scenes": out}, fh, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for p in ("", "tools", "aoe3_blender_tools"):
        sys.path.insert(0, os.path.join(a.tools, p))
    from aoe3game import uilayout, unitpanel
    import hud_shot
    game = hud_shot.Copy(a.game)
    for version, sizes in SIZES.items():
        b = Build(uilayout, game, sizes).run(os.path.join(a.out, version, "data"))
        scenes(version, sizes, b, game, unitpanel, a.out)


if __name__ == "__main__":
    main()
