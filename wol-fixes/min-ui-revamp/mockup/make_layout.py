"""Builds the layouts of the minimized UI revamp (WoL #150) from WoL's CURRENT ones, and the scenes that draw them.

    <aoe3-blender-tools>\\venv\\Scripts\\python -I make_layout.py --tools <aoe3-blender-tools> --game <WoL copy> --out <folder>

Writes <out>\\F\\data (the layout files) and <out>\\scenes-F.json, for aoe3-blender-tools' tools\\hud_shot.py.
The copy is only read. Every rectangle is in the game's 1024 x 768 layout space, whole numbers.

The sizes follow the rules that check_layout.py checks: a button is 24 x 32 units, an order 30 x 20 (their pictures are
twice as wide as tall) and the picture beside a number 15 x 20, on a 16:9 screen squares and a 2 to 1; the left half of
the screen and the right one mirror each other about x = 512. The frames are pieces of WoL's own texture at its own
scale: jute and copper bands at a panel's corners, knots where two ropes meet.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = "ui\\ingame\\ingame_ui_small_01_ypack"          # wood, ropes, the grid, the resource rows (1024 x 1024)
PANEL = "ui\\ingame\\ingame_ui_small_02_ypack"          # the unit panel (512 x 512)
STAT = "ui\\ingame\\stat_icon_"
PICTURE = {"food": "ui\\uhc\\cost_food", "wood": "ui\\uhc\\cost_wood", "gold": "ui\\uhc\\cost_gold", "oil": "ui\\uhc\\cost_fame",
           "export": "ui\\uhc\\cost_trade", "dance": "ui\\uhc\\dance"}
TRANSPARENT = ' transparent=""'
EMPTY = "ui\\uhc\\empty"                                  # nothing: a cell's picture until the DLL gives it one

# ---------------------------------------------------------------------------------- the version
DATA = (15, 20)          # the picture beside a number: 28 x 28 px at 1920 x 1080
SIZES = {
    # 140 units tall as WoL's own panels; the orders under the grid and the queue over it, where the game puts them
    "F": dict(bar=(0, 0, 348, 28), top=(352, 0, 672, 40), flag=(564, 5, 600, 32), age=(352, 0, 578, 40), ships=(606, 4, 640, 31),
              pop=(676, 0, 874, 28), banner=(31, 73, 22), queue=(4, 508), map=(10, 566, 202, 758),
              chat=(1, 708, 65, 772), flare=(1, 708, 65, 772), corner=(146, 708, 210, 772),
              stats=(244, 628, 310, 768), names=(310, 628, 780, 668),
              portrait=(312, 670, 372, 750), hp=(312, 752, 372, 767), columns=(375, 668, 780, 768),
              grid=(822, 628, 1024, 741), commands=(822, 741, 1024, 768), wonder=(512, 592), button=(24, 32), order=(30, 20)),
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


def pair(name, r, z, **k):
    """A cell with a picture and its value: the picture square on a 16:9 screen, centred, two units of air before the value."""
    w, h = DATA
    y = r[1] + (r[3] - r[1] - h) // 2
    return [f'<gadget name="{name}Icon" type="gadget" background="{EMPTY}" size1024="{rect((r[0], y, r[0] + w, y + h))}" z="{z}"/>',
            text(name, (r[0] + w + 2, r[1], r[2], r[3]), z, **k)]


def bands(name, r, z, tail="top"):
    """The ropes of a panel that stands on the screen's bottom: jute with its copper band at the corners, plain between."""
    x1, y1, x2, y2 = r
    w, h = min(55, (x2 - x1) // 3), min(52, (y2 - y1) // 2)
    out = [art(f"uhcFrame-{name}Top", (x1 + w, y1, x2 - w, y1 + 5), z, SMALL, (120, 1, 540, 10)),
           art(f"uhcFrame-{name}TopLeft", (x1, y1, x1 + w, y1 + 5), z, SMALL, (0, 1, 2 * w + 2, 10)),
           art(f"uhcFrame-{name}TopRight", (x2 - w, y1, x2, y1 + 5), z, SMALL, (656 - 2 * w, 1, 658, 10))]
    for side, x, crop in (("Left", x1, (0, 9)), ("Right", x2 - 5, (649, 658))):
        out += [art(f"uhcFrame-{name}{side}", (x, y1 + 5, x + 5, y1 + 5 + h), z, SMALL, (crop[0], 10, crop[1], 112)),
                art(f"uhcFrame-{name}{side}Low", (x, y1 + 5 + h, x + 5, y2), z, SMALL, (crop[0], 114, crop[1], 226))]
    return out


def knots(name, r, z, low=True, t=5):
    """The ropes of a bar, a knot at each corner: the commands row of WoL's texture, its ends at their own width.
    low=False: no rope at the bottom, where another bar or a panel has its own. t: how thick the rope is."""
    x1, y1, x2, y2 = r
    out = []
    for end, y, crop in (("Top", y1, (236, 245)), ("Bottom", y2 - t, (308, 318)))[:1 + low]:
        out += [art(f"uhcFrame-{name}{end}", (x1 + 8, y, x2 - 8, y + t), z, SMALL, (16, crop[0], 640, crop[1])),
                art(f"uhcFrame-{name}{end}Left", (x1, y, x1 + 8, y + t), z, SMALL, (0, crop[0], 16, crop[1])),
                art(f"uhcFrame-{name}{end}Right", (x2 - 8, y, x2, y + t), z, SMALL, (642, crop[0], 658, crop[1]))]
    out += [art(f"uhcFrame-{name}Left", (x1, y1 + t, x1 + 5, y2 - t * low), z, SMALL, (0, 247, 10, 306)),
            art(f"uhcFrame-{name}Right", (x2 - 5, y1 + t, x2, y2 - t * low), z, SMALL, (650, 247, 658, 306))]
    return out


def knot(name, x, y, z):
    """The knot of two ropes that cross at x, y."""
    return art(f"uhcFrame-{name}Knot", (x - 4, y - 4, x + 4, y + 4), z, SMALL, (670, 484, 685, 499))


# a layout can only use the names and sizes that fonts2.xml defines: 18 px tall at 1920 x 1080, and 26
NAME, BIG_NAME = ("SmallIngame", 12), ("TimerDisplays", 18)
WOOD = (SMALL, (565, 613, 670, 643))        # the red wood of the resource rows
BLACK = (SMALL, (214, 248, 640, 305))       # the black wood of the commands row


class Build:
    def __init__(self, uilayout, game, sizes):
        self.u, self.game, self.s, self.docs = uilayout, game, sizes, {}
        self.button = sizes["button"]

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
    def data(self, name, r, z, picture):
        """A DATA picture at the left of r, centred up and down."""
        x, y = r[0] + 2, r[1] + (r[3] - r[1] - DATA[1]) // 2
        return f'<gadget name="{name}" type="gadget" transparent="" size1024="{rect((x, y, x + DATA[0], y + DATA[1]))}" z="{z}" background="{picture}"/>'

    def resources(self, variant, culture, oil, gatherers=True):
        x1, y1, x2, y2 = self.s["bar"]
        inner = (x1 + 4, y1 + 4, x2 - 4, y2 - 4)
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
        for k, r in zip(kinds, cells(inner, len(kinds))):
            out.append(self.data(f"uhcRes-{k}{variant}", r, 12, PICTURE[k]))
            left = r[0] + 2 + DATA[0] + 3
            out.append(text(f"minimapPanel-{k}", (left, r[1], r[2], r[3]), 13, "{" + value[k] + "}"
                            + ("" if not gatherers else ' ({' + count.get(k, f"numGatherers({k})") + "})"),
                            font="SmallNumbers", size=10))
            out.append(click(f"uhcRes-{k}Who{variant}", (r[0], r[1], left - 1, r[3]), 14, who.get(k, tribute), tips[k]))
            out.append(click(f"uhcRes-{k}More{variant}", (left - 1, r[1], r[2], r[3]), 14,
                             "uiSelectFirepit" if k == "dance" else tribute, "{danceDescription}" if k == "dance" else tips[k], plain=True))
        return "".join(out)

    def top(self):
        s, main = self.s, "uimainnew"
        for culture in ("Eur", "Asi", "Nat"):
            for kind in ("default", "advanced"):
                name = f"SettlerCountDialog-{kind}Panel{culture}Min"
                # not transparent: under a transparent holder the clicks of the buttons go through to the map
                e = self.place(main, name, s["bar"], background=BLACK[0], texturecoords=uv(*BLACK[1]), z="11", transparent=None)
                for c in self.children(e):
                    self.u.remove(c)
                self.u.insert(e, None, "".join(knots(f"Res{kind[0]}{culture}", s["bar"], 16)))
                for gw in ("preGW", "postGW"):
                    hidden = ' hidden=""' if gw == "preGW" else ""   # what shows without techGadgets
                    body = self.resources(f"{kind[0]}{culture}{gw}", culture, gw == "postGW")
                    self.u.insert(e, None,
                                  f'<gadget name="{name}-{gw}" type="gadget"{hidden} size1024="{rect(s["bar"])}" z="12">{body}</gadget>')
        # the population box, right of the age bar
        x1, y1, x2, y2 = s["pop"]
        three = cells((x1 + 4, y1 + 4, x2 - 4, y2 - 4), 3)
        body = [art("uhcPop-plank", (x1 + 4, y1 + 4, x2 - 4, y2 - 4), 11, SMALL, (565, 613, 670, 643))]
        for r, icon, value, tip in zip(three, ("building", "villager", "heavy_infantry"),
                                       ("{totalPop} / {popcap}", "{uhcVillagerPop}", "{uhcMilitaryPop}"),
                                       ("$$32714$$", "Population used by villagers. Idle: {numIdle(AbstractVillager)}", "Population used by the military. Click: selects an idle soldier")):
            body.append(self.data(f"uhcPop-{icon}", r, 13, STAT + icon))
            body.append(text(f"uhcPop-{icon}Value", (r[0] + 2 + DATA[0] + 3, r[1], r[2], r[3]), 14, value, font="SmallNumbers", size=10, tip=tip))
            if icon != "building":  # as the villager row of today's panel; the military as the Find Idle Military hotkey
                body.append(click(f"uhcPop-{icon}Idle", r, 15,
                                  'uiFindIdleType("ValidIdleVillager")' if icon == "villager" else 'uiFindIdleType("Military")', tip))
        # in the minimap's file, which only the minimized interface loads (uimainnew.xml is the normal one's too)
        # and inside the minimap: the DLL hides the copy of it that the game leaves when the option changes in a match
        self.u.insert(self.get("uiminimappanelnewmin", "minimapPanel"), 0, art("uhcPopulation", s["pop"], 11, *BLACK, inner="".join(knots("Pop", s["pop"], 16) + body), solid=True))
        # the age bar
        old, new = (374, 0, 600, 40), s["age"]
        sx, sy = (new[2] - new[0]) / (old[2] - old[0]), (new[3] - new[1]) / (old[3] - old[1])
        for name in ("uimain-Score", "titleBarPanel-text2", "uimain-AgeAdvBG", "uimain-AgeAdvFG"):
            r = self.u.rect(self.get(main, name))
            self.place(main, name, (new[0] + round((r[0] - old[0]) * sx), new[1] + round((r[1] - old[1]) * sy),
                                    new[0] + round((r[2] - old[0]) * sx), new[1] + round((r[3] - old[1]) * sy)))

        # the age bar's container made longer at its right, for the flag and the shipments; the whole of it is centred. In
        # the minimap's file: only the minimized interface has it, and the normal one keeps its age bar
        tex, (x1, y1, x2, y2) = "ui\\ingame\\ingame_ui_02x_ypack", s["top"]
        for side, r, crop in (("RightWood", (new[2] - 26, y1, x2 - 15, y2), (780, 394, 991, 468)), ("Right", (x2 - 15, y1, x2, y2), (992, 394, 1022, 468))):
            self.u.insert(self.get("uiminimappanelnewmin", "minimapPanel"), 0, art(f"uhcAge{side}", r, 16, tex, crop))
        # the menu and its buttons in the panels' dark wood. This file is the normal interface's too: the menu changes there as well
        for e in [x for top in self.doc(main).elements() for x in (top, *top.walk())]:
            if e.name_lower == "stateentry":
                was = (e.get("background") or "").lower()
                if was.startswith("ui\\ingame\\button"):
                    self.u.set_attr(e, "background", "ui\\uhc\\menu_" + {"": "normal", "_clicked": "clicked", "_rollover": "rollover"}.get(was[16:], "disabled"))

        # the home city's header has the age bar's place: it follows it, and the city's name goes under the population
        header, dx = "uihomecitytransportpanelheader", new[0] - old[0]
        n = "homecitytransportpanel-"
        for name in ("header", "homecityAge", "AgeAdvFG", "homecityLevel", "homecityxpbar", "homecityxpbarfill", "homecityExp"):
            r = self.u.rect(self.get(header, n + name))
            self.place(header, n + name, (r[0] + dx, r[1], r[2] + dx, r[3]))
        self.place(header, n + "homecityName", (s["pop"][0] + 4, s["pop"][3] + 6, s["pop"][0] + 213, s["pop"][3] + 28))
        # and the player's, its mirror image, under the resources
        self.place(header, n + "homecityPlayer", (1024 - s["pop"][0] - 213, s["pop"][3] + 6, 1024 - s["pop"][0] - 4, s["pop"][3] + 28))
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
        for name, key in (("chat", "chat"), ("flareButton", "flare"), ("explorerButton", "corner"), ("FilterToggle", "corner")):
            q = s[key]
            self.place(m, "minimapPanel-" + name, q)
        # its help text goes under it: over it is outside the screen
        self.place(m, "uimain-homeCityToggle", s["flag"], z="20", anchortooltiptopright=None, anchortooltipbottomleft="")
        # the shipments beside the flag, which is their picture. The bar of the next one runs around the flag: the DLL fills
        # uhcShipsRing (a pie, as the one of a train button) and the flag covers all of it but its edge
        b, f = s["ships"], s["flag"]
        self.place(m, "shipsDisplayBG", OFF)
        self.place(m, "shipsDisplay", b, textfont=BIG_NAME[0], textfontsize=str(BIG_NAME[1]))
        for name in ("shipsTimerBG", "shipsTimerFG"):
            self.place(m, name, OFF)
        ring = (f[0] - 3, f[1] - 4, f[2] + 3, f[3] + 4)
        self.u.insert(panel.parent, 0, f'<gadget name="uhcShipsRing" type="gadget" transparent="" size1024="{rect(ring)}" z="18" background="{EMPTY}"/>')
        # the DLL gives the age bar the picture of the player's age in a layout that has this gadget
        self.u.insert(panel.parent, 0, f'<gadget name="uhcAgeBar" type="gadget" transparent="" size1024="{OFF}"/>')
        middle, off = s["wonder"][0], OFF.split()
        self.u.insert(panel.parent, 0, f'<gadget name="uhcPowersMiddle" type="gadget" transparent="" size1024="{middle - 12} 780 {middle + 12} 790"/>')
        # the game's notice in the middle of the screen ends there, over the wonder powers
        self.u.insert(panel.parent, 0, f'<gadget name="uhcNoticeBottom" type="gadget" transparent="" size1024="{off[0]} 588 {off[2]} 589"/>')
        y, h, w = s["banner"]
        self.place("uiarmybanners", "idleVillagerBanner", (0, y, w, y + h))
        k = 0
        while True:
            try:
                self.place("uiarmybanners", f"armyBanner-unfurled{k}", ((w + 9) * (k + 1), y, (w + 9) * (k + 1) + w, y + h))
            except SystemExit:
                break
            k += 1
        x, bottom = s["queue"]
        w, h = self.button[0], self.button[1] + 4
        q = "uiunittrainingpanelmin"
        self.place(q, "unitTrainingPanel", (x, bottom - 10 * h, x + w, bottom))
        self.place(q, "unitTrainingPanel-trainingPanel", (x, bottom - h, x + w, bottom))
        for i in range(10):
            self.place(q, f"unittrainpanel-unitButton{i}", (x, bottom - i * h - self.button[1], x + w, bottom - i * h))
        self.place(q, "queuedPop", (x, bottom, x + 120, bottom + 16))

    # ------------------------------------------------------------ the unit panel
    def unit(self):
        s, p = self.s, "uiunitselectionmin"
        n = "unitselectionpanel-"
        root = self.get(p, "unitselectionpanel")
        st, names, por, hp, col = (s[k] for k in ("stats", "names", "portrait", "hp", "columns"))
        whole = (st[0], names[1], col[2], 768)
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
        # the strip of the names, two lines at each side of the selection's portraits: the unit's name over what acts on it,
        # its owner over what it holds or pays
        top, half_, low_ = names[1] + 5, names[1] + 21, names[3] - 1
        owner = names[2] - 24
        self.place(p, n + "unitTypeName", (names[0] + 6, top - 1, 495, top + 21), textcenterhoriz=None, textwrapon=None,
                   textfont=BIG_NAME[0], textfontsize=str(BIG_NAME[1]))
        self.place(p, n + "unitPlayerName", (545, top, owner, half_), textcenterhoriz=None, textwrapon=None, textjustifyright="")
        for name in ("unitHitPointsLabel", "unitResistsLabel", "unitResistsValue", "StackLabel0", "StackLabel1", "StackLabel2",
                     "unitPortraitCount", "unitPortraitCountBackground"):
            self.place(p, n + name, OFF)
        for c in self.children(self.get(p, n + "unitResistsValue")):
            self.u.remove(c)
        # wider than the bar: at 1024 x 768 a building's four figures are
        self.place(p, n + "unitHitPointsValue", (hp[0] - 5, hp[1], hp[2] + 5, hp[3]), z="112", textcenterhoriz="", textfont="NumbersFont", textfontsize="12", textwrapon=None)
        for colour in ("Green", "Yellow", "Red"):
            e = self.place(p, n + "unitHealthBar" + colour, hp)
            for c in self.children(e):
                self.u.remove(c)
        # a player's colour can be too dark to read on wood: the name is white and the DLL colours the square beside it
        c = (names[2] - 19, top + 2, names[2] - 10, top + 14)
        for x in (art(n + "uhcOwnerBoard", (c[0] - 3, c[1] - 4, c[2] + 3, c[3] + 4), 107, *BLACK),
                  f'<gadget name="{n}uhcOwnerColour" type="gadget" transparent="" size1024="{rect(c)}" z="108"/>'):
            self.u.insert(unit, None, x)
        # the names that the DLL writes when the big one has no room: at today's size, and, from five types on (nine
        # portraits leave 80 px at their left and 270 at their right), under the owner in either size
        low_line = (512 + (9 * self.button[0] + 8) // 2 + 4, half_ - 1, names[2] - 8, low_ + 1)
        for name, r, font, side in (("uhcNameSmall", (names[0] + 6, top - 1, 495, top + 21), NAME, ""), ("uhcNameAside", low_line, BIG_NAME, "r"),
                                    ("uhcNameAsideSmall", low_line, NAME, "r")):
            self.u.insert(unit, 0, text(n + name, r, 108, font=font[0], size=font[1], align=side))
        body_y = names[3]
        # a mine's amount, a trickle's rate or a gatherer's
        # one line that ends under the owner's name: the DLL writes the label and the value together, so that several
        # trickles fit
        for kind in ("Resource", "ResourceRate"):
            self.place(p, f"{n}unit{kind}Label", OFF)
            self.place(p, f"{n}unit{kind}Value", (names[2] - 235, half_, names[2] - 10, low_), textjustifyright="", textfont="StatText", textfontsize="12")
        # the frame: the woods, the ropes with their jute and knots, and the copper rods between the columns
        rope = (440, 500, 454, 729)
        deco = [
            art("uhcFrame-names", names, 104, PANEL, (8, 62, 345, 100), 512, solid=True),
            art("uhcFrame-body", (names[0], names[3], names[2], 768), 104, PANEL, (8, 62, 345, 138), 512, solid=True),
            art("uhcFrame-stats", st, 104, SMALL, (12, 463, 200, 729), solid=True),
            art("uhcFrame-ropeStats", (st[2] - 3, st[1] + 5, st[2] + 2, 768), 106, SMALL, rope),
            art("uhcFrame-ropeNames", (names[0], names[3] - 2, names[2] - 4, names[3] + 2), 106, SMALL, (454, 530, 670, 536)),
        ] + bands("Unit", whole, 109) + [knot("Stats", st[2], st[1] + 4, 110), knot("Names", st[2], names[3], 110)]
        four = cells((col[0] + 2, names[3], col[2] - 4, 768), 4, 2)
        for k, r in enumerate(four[1:]):
            deco.append(art(f"uhcFrame-column{k}", (r[0] - 3, names[3] + 2, r[0], 768), 106, SMALL, (204, 14, 209, 226)))
        # special stats, from the bottom up; an eighth value (three resources, or two armor types) goes beside the second,
        # third or fourth one: the line of sight beside the population, else the train time beside the line of sight
        grid = [t for k in range(7) for t in pair(f"{n}uhcStat{k}", (st[0] + 7, 748 - 19 * k, st[2] - 4, 768 - 19 * k), 108)]
        for k in (1, 2, 3):
            grid += pair(f"{n}uhcStatSide{k}", (st[0] + 36, 748 - 19 * k, st[2], 768 - 19 * k), 108)
        grid.append(text(n + "uhcStatus", (names[0] + 6, top + 19, 495, low_ + 1), 108, colour="255 220 90"))
        # the attack columns: a title and the damage in the first line, four traits, four multipliers; the DLL puts the
        # fifth and sixth multipliers in the traits that the attack does not have
        for c, r in enumerate(four):
            y = [r[1], r[1]] + [r[1] + 20 * k for k in range(1, 6)]
            left = r[0] + 1
            half = (left + r[2]) // 2 + 8
            grid.append(text(f"{n}uhcAttack{c}Name", (left, y[0], half - 1, y[2]), 108, font="StatAreaText"))
            # a title too long for that line, in two smaller ones: the Spanish "Cuerpo a cuerpo"
            grid.append(text(f"{n}uhcAttack{c}NameSmall", (left, y[0], half - 1, y[2]), 108, font="StatAreaText", size=8))
            grid += pair(f"{n}uhcAttack{c}Damage", (half, y[1], r[2], y[2]), 108, colour="110 200 255")
            for i in range(4):
                x = (left, half) if i % 2 == 0 else (half, r[2])
                grid += pair(f"{n}uhcAttack{c}Trait{i}", (x[0], y[2 + i // 2], x[1], y[3 + i // 2]), 108, colour="150 235 130")
                grid += pair(f"{n}uhcAttack{c}Bonus{i}", (x[0], y[4 + i // 2], x[1], y[5 + i // 2]), 108, colour="255 180 80")
        for x in reversed(deco + grid):
            self.u.insert(unit, 0, x)
        # the selection's portraits: the game centres them in buttonArea
        self.place(p, n + "stackQueue", names)
        self.place(p, n + "buttonArea", (names[0], names[1] + 4, 1024 - names[0], names[3]))
        x, y = names[0] + 20, names[1] + 5 + (names[3] - names[1] - 6 - self.button[1]) // 2
        for i in range(9):
            self.place(p, f"{n}unitStackButton{i}", (x, y, x + self.button[0], y + self.button[1]))
        self.place(p, n + "unitStackButtonBig0", (x, y, x + self.button[0], y + self.button[1]))
        self.place(p, n + "unitStackButtonBigBackground", (x - 2, y - 2, x + self.button[0] + 2, y + self.button[1] + 2))

    # ------------------------------------------------------------ the grid and the wonder powers
    def right(self):
        s, c = self.s, "uicommandpanelnewmin"
        g, o = s["grid"], s["commands"]
        whole = (g[0], g[1], 1024, 768)
        root = self.place(c, "commandpanel2", whole)
        # the DLL's minUILayout does its work (the map to the bottom, nothing without a selection) only in a layout that
        # has this gadget
        self.u.insert(root, 0, f'<gadget name="uhcMinUILayout" type="gadget" transparent="" size1024="{OFF}"/>')
        main_, orders = self.place(c, "commandpanel2-main", g), self.place(c, "commandpanel2commands", o)
        for e in (main_, orders):
            for a in ("background", "texturecoords"):
                self.u.set_attr(e, a, None)
        # the board: the texture's grid, its seven bars at x 205 + 73 k and the ones across at y 7 + 73 k
        x1, x2 = g[0] + 4, g[2] - 4
        deco = [art("uhcFrame-GridBack", whole, 0, *BLACK, solid=True),
                art("uhcFrame-GridBoard", (x1, g[1] + 3, x2, g[3] + 2), 1, SMALL, (203, 5, 645, 228))]
        deco += [art(f"uhcFrame-OrderRod{k}", (g[0] + 5 + 32 * k, o[1] + 2, g[0] + 7 + 32 * k, 768), 1, SMALL, (204, 14, 209, 74)) for k in range(1, 6)]
        deco += [art("uhcFrame-Orders", (o[0] + 8, o[1], o[2] - 8, o[1] + 4), 3, SMALL, (16, 308, 640, 318)),
                 *bands("Grid", whole, 2), knot("OrdersLeft", o[0] + 4, o[1] + 2, 4), knot("OrdersRight", o[2] - 4, o[1] + 2, 4)]
        for x in deco:
            self.u.insert(root, 0, x)
        bw, bh = self.button
        ow, oh = s["order"]
        # six columns 32 apart from rope to rope, rows 37 apart
        cols = [g[0] + 9 + 32 * k for k in range(6)]
        lines = [g[1] + 6 + 37 * k for k in range(3)]
        spots = [(x - (ow - bw) // 2, o[1] + 5) for x in cols]
        for i in range(3):
            for j in range(6):
                r = (cols[j], lines[i], cols[j] + bw, lines[i] + bh)
                self.place(c, f"commandpanel2-button{i}{j}", r)
                self.place(c, f"ageOverlay2-button{i}{j}", (r[2] - 12, r[3] - 16, r[2], r[3]))
            self.place(c, f"commandpanel2-rowLabel{i}", OFF)
        self.place(c, "commandpanel2commands-Label", OFF)
        for j in range(6):
            self.place(c, f"commandpanel2commands-Button{j}", (*spots[j], spots[j][0] + ow, spots[j][1] + oh))
        self.place(c, "commandpanel2-bigbutton3", (cols[0], lines[0], cols[2], g[3] - 4))
        self.place(c, "commandpanel2-bigbutton2", (cols[2], lines[0], cols[4], g[3] - 4))
        self.place(c, "commandpanel2-bighugebutton", (cols[0], lines[0], g[2] - 6, g[3] - 4))
        # the wooden stat panel the game shows for a unit without buttons: all it says is in the unit panel
        self.place("uiunitstatpanel3min", "unitstatpanel3", OFF)
        self.place("uiunitstatpanel3min", "unitstatpanel3-back", OFF)
        # what a trading post site or a treasure says, in the grid's place: the title, then the portrait over the two
        # first columns and the text over the other four
        g, post = whole, g
        side = cols[1] + bw
        body = (cols[2], lines[0] + 20, g[2] - 7, g[3] - 5)
        for panel in ("SocketPanel2", "TreasurePanel"):
            self.place(c, panel, g, z="7")  # its own framed wood
            self.place(c, f"{panel}-portrait", (cols[0], body[1], side, body[1] + round((side - cols[0]) / 0.75)))
            self.place(c, f"{panel}-textUnitLabel", (g[0] + 5, g[1] + 5, g[2] - 5, body[1] - 1), textfont="StatText", textfontsize="12")
        self.place(c, "SocketPanel2-textDescription", body, textfont="StatText", textfontsize="12")
        self.place(c, "TreasurePanel-textTreasure", OFF)  # "Treasure:", what the title says already
        y = body[1]
        for name, tall in (("TreasureItem", 30), ("Guardian", 14), ("Guard0", 14), ("Guard1", 14), ("Guard2", 14)):
            self.place(c, f"TreasurePanel-text{name}", (body[0], y, body[2], y + tall), textfont="StatText", textfontsize="12")
            y += tall
        # what a building trains and holds, up to three rows on top of the grid: the game stacks them from there up
        # (FUN_009B821A). As tall as today's rows (38), with the grid's buttons in the grid's columns and no words
        g, q, h = post, "uitrainsandcontainsmin", 38
        for i in range(3):
            row = (g[0], g[1] - h * (2 - min(i, 1)), g[2], g[1] - h * (1 - min(i, 1)))
            if i == 0:
                self.place(q, "trainsandcontains", (row[0], g[1] - h, row[2], g[1]))
            holder = self.place(q, f"trainsandcontains-row{i}", row)
            for a in ("background", "texturecoords"):
                self.u.set_attr(holder, a, None)
            for x in [art(f"uhcFrame-Queue{i}Back", row, 6, *BLACK, solid=True),
                      art(f"uhcFrame-Queue{i}Board", (g[0] + 4, row[1] + 3, g[2] - 4, row[3]), 7, SMALL, (203, 5, 645, 78))] + knots(f"Queue{i}", row, 9, low=False):
                self.u.insert(holder, 0, x)
            self.place(q, f"trainsandcontains-rowLabel{i}", OFF)
            for j in range(6):
                self.place(q, f"trainsandcontains-button{i}{j}", (cols[j], row[1] + 6, cols[j] + bw, row[1] + 6 + bh))
        # the panels of a trading post, on a trade route and on a native settlement: the grid's place, the portrait and
        # the name over its two first columns and the buttons in the other four
        for q, root, portrait, name in (("uitraderoutepanel2min", "traderoutepanel2", "TradeRoutePortrait", "CurrentLevel"),
                                        ("uinativecommandpanel2min", "nativecommandpanel2", "NativePortrait", "NativeName")):
            holder = self.place(q, root, g, background=SMALL, texturecoords=uv(192, 5, 656, 228), z="7")
            for x in bands(root, (*g[:3], g[3] + 2), 8):
                self.u.insert(holder, 0, x)
            wide = cols[1] + bw - cols[0]
            for end in ("Back", ""):
                self.place(q, f"{root}-{portrait}{end}", (cols[0], lines[0], cols[0] + wide, lines[0] + wide / 0.75))
            self.place(q, f"{root}-{name}", (g[0] + 4, lines[2] + 2, cols[2] - 3, g[3] - 3))
            for i in range(3):
                for j in range(4):
                    r = (cols[j + 2], lines[i], cols[j + 2] + bw, lines[i] + bh)
                    self.place(q, f"{root}-button{i}{j}", r)
                    if root == "nativecommandpanel2":
                        self.place(q, f"ageOverlay2-button{i}{j}", (r[2] - 12, r[3] - 16, r[2], r[3]))
        w = "uiwonderpowerpanelmin"
        size, step = self.button, self.button[0] + 3
        # five places centred over the unit panel, one per power (in WoL's the first two are in the same one); the DLL
        # moves the row so that the powers there are stay centred on uhcPowersMiddle
        x, y = s["wonder"][0] - (5 * step - 3) // 2, s["wonder"][1]
        self.place(w, "uiwonderpowerpanel", (x, y, x + 5 * step, y + size[1]))
        for i in range(5):
            self.place(w, f"WonderPowerPanel-Button{i}", (x + i * step, y, x + i * step + size[0], y + size[1]))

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


COSTS = ("ships", "fame", "trade", "gold", "wood", "food")        # JTMaston's order, from the bottom up ("fame" is oil, "trade" export)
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
        # from the fifth on, the largest ones go up to the traits that this attack does not have
        free = [f"{g}Trait{i}" for i in (2, 3, 1) if i >= len(traits)][:max(0, len(bonuses) - 4)]
        for where, (t, m) in zip(free + [f"{g}Bonus{i}" for i in range(4)], bonuses):
            out.update(cell(where, targets[t.lower()], num(m) + "x"))
            if "Trait" in where:
                out[where]["colour"] = [255, 180, 80]
    return out


def unit_values(game, unitpanel, name, targets, hp=None):
    u = game.unit(name)
    att = unitpanel.attacks(u, game.tactics(u["tactics"]))
    if "Building" in u["types"]:
        att = [a for a in att if a["damage"]]
    out = attack_cells(att, game.strings, targets)
    stats = [(STAT + DAMAGE.get(k.lower(), "attack"), f"{num(v * 100)}%") for k, v in u["armor"] if v]      # the type's picture alone
    people = ("ui\\cursors\\cursor_garrison", f"0 / {u['contain']}") if u["contain"] else (STAT + "building", num(u["pop"])) if u["pop"] else None
    stats += [people] if people else []
    at = len(stats)                 # the line of sight's row
    stats += [(STAT + "los", num(u["los"]))] + [(STAT + k, num(v)) for k, v in (("speed", u["speed"]), ("traintime", u["train"])) if v]
    cost = {t.lower(): v for t, v in u["cost"] if v}
    stats += [("ui\\uhc\\cost_" + t, num(cost[t])) for t in COSTS if t in cost]
    if len(stats) > 7:
        shared = bool(u["pop"]) and not u["contain"]        # "0 / 50" leaves no room beside it
        row = at - 1 if shared else at
        out.update(cell(f"unitselectionpanel-uhcStatSide{row}", *stats.pop(at if shared else at + 2)))
    for i, (picture, value) in enumerate(stats[:7]):
        out.update(cell(f"unitselectionpanel-uhcStat{i}", picture, value))
    return out, u


def square_costs(game, folder):
    """The cost pictures (32 x 16, two times wider than tall) fitted in a square, so that the square cells keep their shape."""
    import numpy as np
    from core.airepaint import resize
    from core.pngio import encode_png
    os.makedirs(folder, exist_ok=True)
    for name in COSTS + ("skill",):
        source = {"ships": "shipment", "skill": "resource_skill_64"}.get(name, "resource_" + name)
        a = game.texture("ui\\ingame\\" + source)[0].astype(np.float32)
        if name == "skill":        # the medal, on black: a building that gives experience shows its rate (a Church)
            a[:, :, 3] = np.clip((a[:, :, :3].max(2) - 24) * 4, 0, 255)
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
    # the dancers' fire, cut from today's row of the resource panel: what is brighter than its board
    a = game.texture(SMALL)[0][535:566, 515:556, :3].astype(np.float32)
    light = np.clip((a.max(2) - 70) / 60, 0, 1)[..., None]
    k = 32 / 41
    alpha = np.clip(resize(np.repeat(light, 3, 2), round(31 * k), 32)[..., :1], 0, 1)
    rgb = resize(a * light, round(31 * k), 32) / np.maximum(alpha, 1e-3)
    out = np.zeros((32, 32, 4), np.float32)
    y = (32 - alpha.shape[0]) // 2
    out[y:y + alpha.shape[0]] = np.dstack([rgb, alpha * 255])
    with open(os.path.join(folder, "dance.png"), "wb") as fh:
        fh.write(encode_png(np.clip(out + 0.5, 0, 255).astype(np.uint8)))


# the age bar's colour in each age, JTMaston's: green, gold, coppery orange, red, metallic gray
AGES = [("Enlightenment Age", (70, 150, 60)), ("National Age", (205, 160, 35)), ("Capital Age", (200, 105, 50)),
        ("Industrial Age", (185, 45, 40)), ("Imperial Age", (150, 156, 166))]


def age_bars(game, folder, share=1.0):
    """The filling of the age bar, WoL's own with its shading, in the colour of each age."""
    import numpy as np
    from core.pngio import encode_png
    a = game.texture("ui\\ingame\\ingame_ui_02x_ypack")[0][311:347, 625:961]
    light = a[:, :, :3].max(2, keepdims=True).astype(np.float32) / a[:, :, :3].max()
    for k, (_age, colour) in enumerate(AGES):
        b = np.dstack([np.clip(light * colour, 0, 255), a[:, :, 3:]]).astype(np.uint8)
        b[:, round(b.shape[1] * share):] = 0        # the game cuts the bar itself; a picture has to come cut
        with open(os.path.join(folder, f"age_{k + 1}.png"), "wb") as fh:
            fh.write(encode_png(b))


def ring(file, share, size=(79 * 2, 49 * 2), edge=(11, 11)):
    """The shipments' bar around the flag: dark, and green clockwise from the top as far as the next one has come."""
    import numpy as np
    from core.pngio import encode_png
    w, h = size
    y, x = np.mgrid[0:h, 0:w]
    turn = (np.arctan2(x + .5 - w / 2, h / 2 - y - .5) / (2 * np.pi)) % 1
    out = np.zeros((h, w, 4), np.uint8)
    out[:] = (18, 10, 8, 255)
    depth = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    glow = np.clip(1.15 - abs(depth - edge[0] / 2) / edge[0], 0, 1)[..., None]
    on = (turn < share) & (depth >= 2) & (depth < edge[0] - 1)
    out[on, :3] = (np.array((40, 205, 40)) * glow)[on]
    with open(file, "wb") as fh:
        fh.write(encode_png(out))


# the pictures that stand together: their visible parts get the group's average size
GROUPS = [["ui\\ingame\\stat_icon_" + k for k in ("los", "speed", "traintime", "building")] + ["ui\\cursors\\cursor_garrison"]
          + ["ui\\uhc\\cost_" + k for k in COSTS],
          ["ui\\ingame\\stat_icon_" + k for k in ("siege", "ranged", "attack", "range", "rof", "area", "projectiles")],
          ["ui\\ingame\\stat_icon_" + k for k in ("villager", "heavy_infantry", "cavalry", "infantry", "artillery", "ship", "guardian", "huntable",
                                                "pet", "wagon", "skirmisher", "informers", "inspiration")]
          + ["WoL\\ui\\ingame\\staticons\\stat_icon_" + k for k in ("heavy_cavalry", "ranged", "standing_unit")] + ["ui\\minimap\\native_settlement_16x16"]]


def even_icons(game, folder):
    """The same pictures, not redrawn: each group's visible parts scaled to one size, in the middle of a square."""
    import numpy as np
    from core.airepaint import resize
    from core.pngio import encode_png
    from aoe3game import ddt
    here = os.path.dirname(HERE)

    def read(path):
        rel = path.replace("\\", "/")
        made = os.path.join(folder, rel + ".png")
        if "cost_" in rel and os.path.exists(made):
            from core.pngio import read_png
            with open(made, "rb") as fh:
                return read_png(fh.read())
        # the new icons as drawn, never the pack's own art: make_pack.py writes there what this function makes
        for source in (os.path.join(HERE, "samples", "icons"), os.path.join(os.path.dirname(here), "min-ui", "art")):
            file = os.path.join(source, rel + ".ddt")
            if os.path.exists(file):
                with open(file, "rb") as fh:
                    return ddt.decode(fh.read(), 0)
        return game.texture(path)[0]
    for group in GROUPS:
        parts = {}
        for path in group:
            a = np.asarray(read(path)).astype(np.float32)
            whole = a.shape
            ys, xs = np.nonzero(a[:, :, 3] > 40)
            a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            parts[path] = (a, a.shape[1] / whole[1], a.shape[0] / whole[0])     # in cells: one of 24 x 16 fills a square too
        size = sum((w * h) ** .5 for _a, w, h in parts.values()) / len(parts)
        for path, (a, w, h) in parts.items():
            k = min(size / (w * h) ** .5, .97 / max(w, h))
            tw, th = max(1, round(w * k * 64)), max(1, round(h * k * 64))
            a = a.copy()
            a[:, :, :3] *= a[:, :, 3:] / 255
            a = np.dstack([resize(a[:, :, :3], th, tw), resize(np.repeat(a[:, :, 3:], 3, 2), th, tw)[:, :, :1]])
            a[:, :, :3] *= 255 / np.maximum(a[:, :, 3:], 1)
            out = np.zeros((64, 64, 4), np.float32)
            y, x = (64 - th) // 2, (64 - tw) // 2
            out[y:y + th, x:x + tw] = a
            file = os.path.join(folder, path.replace("\\", "/") + ".png")
            os.makedirs(os.path.dirname(file), exist_ok=True)
            with open(file, "wb") as fh:
                fh.write(encode_png(np.clip(out + .5, 0, 255).astype(np.uint8)))


def menu_buttons(game, folder):
    """The menu's buttons in the panels' dark wood with their rope and knots: normal, under the mouse, pressed, disabled."""
    import numpy as np
    from core.airepaint import resize
    from core.pngio import encode_png
    a = game.texture(SMALL)[0][:, :, :3].astype(np.float32)
    w, h = 424, 88              # the part of a 512 x 128 picture that the layout shows (0.83 x 0.69); a button is 144 x 26 units
    out = np.zeros((128, 512, 4), np.float32)

    def put(crop, r):
        x1, y1, x2, y2 = (round(v * k) for v, k in zip(r, (w / 144, h / 26) * 2))
        out[y1:y2, x1:x2, :3] = resize(a[crop[1]:crop[3], crop[0]:crop[2]], y2 - y1, x2 - x1)
    out[:, :, 3] = 255
    put((565, 613, 670, 643), (0, 0, 144, 26))
    for y, crop in ((0, (236, 245)), (22, (308, 318))):
        put((16, crop[0], 316, crop[1]), (7, y, 137, y + 4))
        put((0, crop[0], 16, crop[1]), (0, y, 7, y + 4))
        put((642, crop[0], 658, crop[1]), (137, y, 144, y + 4))
    put((0, 247, 10, 284), (0, 4, 4, 22))
    put((650, 247, 658, 284), (140, 4, 144, 22))
    os.makedirs(folder, exist_ok=True)
    for state, k in (("normal", 1.0), ("rollover", 1.6), ("clicked", 0.6), ("disabled", 0.8)):
        b = out.copy()
        b[:, :, :3] *= k
        if state == "disabled":
            b[:, :, :3] = b[:, :, :3].mean(2, keepdims=True)
        with open(os.path.join(folder, f"menu_{state}.png"), "wb") as fh:
            fh.write(encode_png(np.clip(b + 0.5, 0, 255).astype(np.uint8)))


def targets_of(game):
    """{unit type: icon} of the multipliers: the pack's, then those of WoL's own cfg."""
    targets = {k: STAT + v for k, v in TARGETS.items()}
    args = game.keys()[0].get("attacktypeicons", [])
    targets.update({args[k].lower(): args[k + 2] for k in range(0, len(args) - 2, 3)})
    return targets


def fill(game, unit, civ, rects, orders):
    """What the DLL will write for a unit chosen by hand in aoe3-blender-tools' studio (a review's "fill"):
    {"gadgets", "over"}. `rects`: {gadget, lower case: its rectangle}; `orders`: the small row's entries."""
    from aoe3game import unitpanel
    n = "unitselectionpanel-"
    gadgets, u = unit_values(game, unitpanel, unit, targets_of(game))
    if not any("uhcAttack" in k for k in gadgets):
        gadgets.update({f"uhcFrame-column{k}": {"show": False} for k in range(3)})
    gadgets[n + "unitPlayerName"] = {"text": f"Player 1 ({civ})" if civ else "Player 1", "colour": [255, 255, 255]}
    gadgets[n + "unitStackButtonBigBackground"] = {"show": False}
    samples = os.path.join(HERE, "samples").replace("\\", "/") + "/"
    over = [{"file": samples + "owner.png", "gadget": n + "uhcOwnerColour"}]
    big, band = rects.get((n + "unitStackButtonBig0").lower()), rects.get((n + "buttonArea").lower())
    portrait = u["portrait"] or u["icon"]
    if big and band and portrait:
        x = (band[0] + band[2] - big[2] + big[0]) / 2
        over.append({"texture": portrait, "rect": [x, big[1], x + big[2] - big[0], big[3]]})
    for i, e in enumerate(orders):
        wide = os.path.join(HERE, "samples", "orderwide_" + e["icon"].split("\\")[-1].lower() + ".png")
        if os.path.exists(wide):
            over.append({"file": wide.replace("\\", "/"), "gadget": f"commandpanel2commands-Button{i}"})
        elif e["icon"]:
            over.append({"texture": e["icon"], "gadget": f"commandpanel2commands-Button{i}"})
    return {"gadgets": gadgets, "over": over}


# the situations' names in the studio's review; the first ones have a button of their own
TITLES = {"01-nothing-selected": ("Nothing selected", "Nada seleccionado"), "02-soldier": ("One soldier", "Un soldado"),
          "04-villager": ("Villager", "Aldeano"), "07-nine-types": ("Group (9 types)", "Grupo (9 tipos)"),
          "05-building": ("Building", "Edificio"), "14-town-center-queue": ("Queue and contents", "Cola y contenido"),
          "03-hero-many-attacks": ("Hero, 4 attacks", "Héroe, 4 ataques"), "06-ship": ("Ship", "Barco"),
          "30-age": ("Age bar: age 1", "Barra de edad: edad 1"), "19-menu-open": ("Menu open", "Menú abierto"),
          "08-asian-wonder-powers": ("Asian, wonder powers", "Asiática, poderes de maravillas"), "09-native-resources": ("Native", "Nativa"),
          "15-gatherer": ("Gatherer's rate", "Ritmo de un recolector"), "16-three-costs": ("Three costs", "Tres costes"),
          "17-six-multipliers": ("Six multipliers", "Seis multiplicadores"), "18-two-armors": ("Two armors", "Dos armaduras"),
          "21-two-armors-ship": ("Ship with two armors", "Barco con dos armaduras"), "25-shipment-cost": ("A unit that costs a shipment", "Unidad que cuesta un envío"), "22-inventory": ("Building with an inventory", "Edificio con inventario"),
          "23-trickle": ("One trickle", "Un goteo"), "24-trickles": ("Three trickles", "Tres goteos"),
          "31-age": ("Age bar: age 2", "Barra de edad: edad 2"), "32-age": ("Age bar: age 3", "Barra de edad: edad 3"),
          "33-age": ("Age bar: age 4", "Barra de edad: edad 4"), "34-age": ("Age bar: age 5", "Barra de edad: edad 5"),
          "20-long-name": ("Long name", "Nombre largo"), "13-nine-types-long-name": ("Group with a long name", "Grupo con nombre largo"),
          "10-before-great-war": ("Before the Great War", "Antes de la Gran Guerra"), "11-1024x768": ("1024 x 768 screen", "Pantalla de 1024 x 768"),
          "12-1366x768": ("1366 x 768 screen", "Pantalla de 1366 x 768")}
MAIN = 12


def scenes(version, sizes, build, game, unitpanel, base):
    samples = os.path.join(HERE, "samples").replace("\\", "/") + "/"
    targets = targets_of(game)
    m = sizes["map"]
    cx = (m[0] + m[2]) / 2
    disc = {"file": samples + "minimap.png", "rect": [cx - 79.5, 556, cx + 79.5, 766.6], "round": True}
    hidden = {f"armyBanner-unfurled{k}": {"show": k in (0, 1)} for k in range(9)}
    none = {"unitselectionpanel": {"show": False}, "commandpanel2": {"show": False}}
    # the map's filter: the game gives this button its picture, one per filter
    base_g = {"minimapPanel-FilterToggle": {"background": "ui\\ingame\\ingame_minimap_small_all_normal_ypack"}, "idleVillagerBanner": {"show": True}, "titleBarPanel-text2": {"text": "1: Enlightenment Age"}, **hidden}
    for c in ("Eur", "Asi", "Nat"):
        base_g[f"SettlerCountDialog-defaultPanel{c}Min-preGW"] = {"show": False}
    texts = {"resource(food)": "1250", "resource(wood)": "840", "resource(gold)": "12500", "resource(fame)": "300", "resource(trade)": "620",
             "resource(ships)": "2", "numgatherers(food)": "18", "numgatherers(wood)": "12", "numgatherers(gold)": "10", "numgatherers(fame)": "4",
             "numgatherers(trade)": "0", "numdancers": "8", "dancequickvalue": "+15%", "totalpop": "87", "popcap": "110",
             "uhcvillagerpop": "45", "uhcmilitarypop": "42"}
    defaults = {"extra": ["uiarmybanners", "uiwonderpowerpanelmin"], "texts": texts, "gadgets": base_g, "moments": {"training": False},
                "under": [{"file": samples + "ground.jpg", "rect": [0, 0, 1024, 768]}]}
    banner = [{"file": f"icons/banner_{b}.png", "gadget": f"armyBanner-unfurled{k}", "crop": [0, 0, 32, 80]} for k, b in enumerate(("explorer", "infantry"))]
    f = sizes["flag"]
    small = banner + [disc, {"file": "icons/ring.png", "rect": [f[0] - 3, f[1] - 4, f[2] + 3, f[3] + 4]}, {"file": samples + "flag.png", "rect": list(f)}]

    def orders(*names):
        return [{"file": f"{samples}orderwide_{w}.png", "gadget": f"commandpanel2commands-Button{i}"} for i, w in enumerate(names)]
    cmds = orders("garrison_out", "command_stop", "kill_unit", "command_patrol", "command_guard")
    n = "unitselectionpanel-"

    def portraits(names):
        """The portraits centred as the game does (0x4C8F49): two pixels between them, the first one big."""
        big = build.u.rect(build.get("uiunitselectionmin", n + "unitStackButtonBig0"))
        little = build.u.rect(build.get("uiunitselectionmin", n + "unitStackButton0"))
        band = build.u.rect(build.get("uiunitselectionmin", n + "buttonArea"))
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
                over.append({"file": f"icons/{who}_portrait.png", "rect": r})
                need.add(who)
            g[n + "unitPlayerName"] = {"text": f"Player 1 ({civ})", "colour": [255, 255, 255]}
            over.append({"file": samples + "owner.png", "gadget": n + "uhcOwnerColour"})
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
    add("05-building", "Barracks", "British", commands=False, over=cells_of(["Pikeman", "Longbowman", "Musketeer"])
        + orders("panel_gather_point_economy01", "panel_gather_point_military01", "garrison_out", "town_bell", "kill_unit", "command_repair_stop"))
    def held(trains, holds):
        need.update(trains + holds)
        return [{"file": f"icons/{w}{'_portrait' * i}.png", "gadget": f"trainsandcontains-button{i}{j}"} for i, r in enumerate((trains, holds)) for j, w in enumerate(r)]
    town = orders("panel_gather_point_economy01", "panel_gather_point_military01", "garrison_out", "town_bell", "kill_unit", "command_repair_stop")
    shown = {"trainsandcontains": {"show": True}, "trainsandcontains-row0": {"show": True}, "trainsandcontains-row1": {"show": True},
             "trainsandcontains-row2": {"show": False}, n + "uhcStat0": {"text": "3 / 50"}}
    add("14-town-center-queue", "TownCenter", "British", commands=False, extra=["uiarmybanners", "uiwonderpowerpanelmin", "uitrainsandcontainsmin"], gadgets=shown,
        over=cells_of(["Settler", "Explorer", "Musketeer"]) + town + held(["Settler", "Settler", "Settler", "Musketeer", "Musketeer"], ["Settler", "Pikeman", "Hussar"]))
    rate = {n + "unitResourceRateValue": {"show": True, "text": 'Gather rate: 0.84/s <icon="(16)(ui\\uhc\\cost_food)">'}}
    add("15-gatherer", "Settler", "British", gadgets=rate, over=cells_of(["TownCenter", "House", "Market", "Mill", "Barracks", "Stable", "Dock"]))
    add("16-three-costs", "AFRICANmamluk", "Egyptians")
    add("17-six-multipliers", "Choiquero", "Argentines")
    add("18-two-armors", "HonorGuard", "Hungarians")
    add("21-two-armors-ship", "Frigate", "British")

    def pic(k):
        return f'<icon="(16)(ui\\uhc\\cost_{k})">'

    def line(kind, value):
        return {f"{n}unit{kind}Value": {"show": True, "text": value}}
    add("25-shipment-cost", "Privateer", "British")
    add("22-inventory", "WOLGuanera", "Peruvians", commands=False, over=town, gadgets=line("Resource", f'640 / 1000 {pic("gold")}'))
    add("23-trickle", "Factory", "British", commands=False, over=town, gadgets=line("ResourceRate", f'5.5/s {pic("gold")}'))
    add("24-trickles", "Church", "Italians", commands=False, over=town,
        gadgets=line("ResourceRate", f'1.2/s {pic("food")}  0.8/s {pic("wood")}  0.5/s {pic("gold")}'))
    # the age bar while the player advances: a colour per age
    for k, (age, _c) in enumerate(AGES):
        add(f"3{k}-age", "Escopetero", moments={"ageup": True}, gadgets={"titleBarPanel-text2": {"text": f"{k + 1}: {age}"},
            "uimain-AgeAdvFG": {"background": f"ui\\uhc\\age_{k + 1}"}})
    add("19-menu-open", "Escopetero", gadgets={"mainGameMenu": {"show": True}})
    add("20-long-name", "Escopetero", gadgets={n + "unitTypeName": {"text": "Mapuche Ironwood Clubman"}})
    add("04-villager", "Settler", "British", over=cells_of(["TownCenter", "House", "Market", "Mill", "Barracks", "Stable", "Dock"]))
    add("06-ship", "Caravel", "Portuguese")
    nine = [(w, 1) for w in ("Escopetero", "Musketeer", "Settler", "Falconet", "AFRICANmenelik", "Hussar", "Dragoon", "Skirmisher", "Pikeman")]
    aside = lambda name, size="": {n + "unitTypeName": {"text": " "}, n + "uhcNameAside" + size: {"text": name}}
    add("07-nine-types", "Escopetero", stack=nine, gadgets=aside("Escopetero"))
    add("13-nine-types-long-name", "Escopetero", stack=nine, gadgets=aside("Mapuche Ironwood Clubman", "Small"))
    powers = ["ui\\abilities\\ability_good_fortune", "ui\\abilities\\ability_informers", "ui\\abilities\\ability_ceasefire", "WoL\\ui\\abilities\\golden_age\\golden_age_1"]
    wonder = {f"WonderPowerPanel-Button{i + 1}": {"show": True, "background": p} for i, p in enumerate(powers)}
    add("08-asian-wonder-powers", "Escopetero", "Chinese", culture="Asi", gadgets=wonder, over=queue, moments={"wonder": True, "training": True})
    add("09-native-resources", "Escopetero", "Lakota", culture="Nat", texts={"resource(food)": "12500", "resource(wood)": "18400", "resource(fame)": "10300"})
    pre = {}
    for c in ("Eur", "Asi", "Nat"):
        pre[f"SettlerCountDialog-defaultPanel{c}Min-preGW"] = {"show": True}
        pre[f"SettlerCountDialog-defaultPanel{c}Min-postGW"] = {"show": False}
    add("10-before-great-war", "Escopetero", gadgets=pre)
    add("11-1024x768", "Escopetero", size=[1024, 768])
    add("12-1366x768", "Escopetero", size=[1366, 768])
    menu_buttons(game, os.path.join(base, "art", "ui", "uhc"))
    square_costs(game, os.path.join(base, "art", "ui", "uhc"))
    age_bars(game, os.path.join(base, "art", "ui", "uhc"), 0.6)
    even_icons(game, os.path.join(base, "art"))
    icons = os.path.join(base, "icons")
    os.makedirs(icons, exist_ok=True)
    from core.pngio import encode_png
    for who in sorted(need):
        u = game.unit(who)
        for end, first in (("", u["icon"]), ("_portrait", u["portrait"])):
            hit = (first and game.texture(first)) or game.texture(u["portrait"] or u["icon"])
            with open(os.path.join(icons, who + end + ".png"), "wb") as fh:
                fh.write(encode_png(hit[0]))
    ring(os.path.join(icons, "ring.png"), 0.7)
    for b in ("explorer", "infantry"):
        with open(os.path.join(icons, f"banner_{b}.png"), "wb") as fh:
            fh.write(encode_png(game.texture("ui\\banners\\banner_" + b)[0]))
    with open(os.path.join(base, f"scenes-{version}.json"), "w", encoding="utf-8") as fh:
        order = [f"{version}-{k}" for k in TITLES]
        out.sort(key=lambda s: order.index(s["name"]))
        for k, scene in enumerate(out):
            en, es = TITLES[scene["name"][len(version) + 1:]]
            scene.update(title={"en": en, "es": es}, main=k < MAIN)
        json.dump({"defaults": defaults, "free": {"over": small}, "scenes": out}, fh, indent=1)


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
