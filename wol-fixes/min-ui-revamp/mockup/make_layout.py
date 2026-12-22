"""Builds the layouts of the minimized UI revamp (WoL #150) from WoL's CURRENT ones, and the scenes that draw them.

    <aoe3-blender-tools>\\venv\\Scripts\\python -I make_layout.py --tools <aoe3-blender-tools> --game <WoL copy> --out <folder>

Writes <out>\\B\\data (the layout files) and <out>\\scenes-B.json, for aoe3-blender-tools' tools\\hud_shot.py.
The copy is only read. Every rectangle is in the game's 1024 x 768 layout space, whole numbers.

The sizes follow the rules that check_layout.py checks: an icon is a BUTTON or a DATA picture and nothing else, 3n x 4n
units, a square on a 16:9 screen; the space between two buttons is the same both ways (6 x 8 units); the left half of
the screen and the right one mirror each other about x = 512.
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

# ---------------------------------------------------------------------------------- the two versions
BUTTON = (27, 36)        # what one clicks to give an order: 51 x 51 px at 1920 x 1080
DATA = (15, 20)          # the picture beside a number: 28 x 28 px
AIR = (6, 8)             # between two buttons, 11 px both ways
SIZES = {
    "B": dict(bar=(0, 0, 348, 28), flag=(352, 1, 395, 34), age=(399, 0, 625, 40), ships=(629, 1, 672, 34), pop=(676, 0, 874, 28),
              banner=(31, 73, 22), queue=(4, 508), map=(10, 566, 202, 758),
              chat=(1, 708, 65, 772), flare=(1, 708, 65, 772), corner=(146, 708, 210, 772),
              stats=(244, 616, 318, 768), band=(244, 576, 780, 616), names=(318, 616, 780, 636),
              portrait=(320, 638, 401, 746), hp=(320, 748, 401, 767), columns=(404, 636, 780, 768),
              commands=(814, 576, 1024, 628), grid=(814, 628, 1024, 768), wonder=(512, 536)),
    # 140 units tall as WoL's own panels: the orders in two columns beside the grid, the names in the portraits' band
    "C": dict(bar=(0, 0, 348, 28), flag=(352, 1, 395, 34), age=(399, 0, 625, 40), ships=(629, 1, 672, 34), pop=(676, 0, 874, 28),
              banner=(31, 73, 22), queue=(4, 508), map=(32, 566, 224, 758),
              chat=(23, 708, 87, 772), flare=(23, 708, 87, 772), corner=(168, 708, 232, 772),
              stats=(265, 628, 339, 768), band=(339, 628, 759, 668), names=(339, 628, 759, 668),
              portrait=(341, 670, 401, 750), hp=(341, 752, 401, 767), columns=(404, 668, 759, 768),
              commands=(769, 628, 837, 768), grid=(837, 628, 1024, 768), wonder=(512, 588)),
    # 140 units tall too, the orders in a low row over the grid, in the shape their pictures were drawn for (twice as wide
    # as tall), and every button 45 x 45 px
    "D": dict(bar=(0, 0, 348, 28), flag=(352, 1, 395, 34), age=(399, 0, 625, 40), ships=(629, 1, 672, 34), pop=(676, 0, 874, 28),
              banner=(31, 73, 22), queue=(4, 508), map=(10, 566, 202, 758),
              chat=(1, 708, 65, 772), flare=(1, 708, 65, 772), corner=(146, 708, 210, 772),
              stats=(244, 628, 310, 768), band=(310, 628, 780, 668), names=(310, 628, 780, 668),
              portrait=(312, 670, 372, 750), hp=(312, 752, 372, 767), columns=(375, 668, 780, 768),
              commands=(822, 628, 1024, 655), grid=(822, 655, 1024, 768), wonder=(512, 592),
              button=(24, 32), order=(30, 20)),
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


def frame(r):
    """The rope-framed dark board of the commands row, the container of the two bars at the top."""
    return (SMALL, (0, 237, 657, 316))


class Build:
    def __init__(self, uilayout, game, sizes):
        self.u, self.game, self.s, self.docs = uilayout, game, sizes, {}
        self.button = sizes.get("button", BUTTON)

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
        self.place(header, n + "homecityName", (s["pop"][0] + 4, s["pop"][3] + 6, s["pop"][0] + 213, s["pop"][3] + 28))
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
        f = s["flag"]
        self.place(m, "uimain-homeCityToggle", f)
        # the shipments, the flag's mirror at the other side of the age bar: the picture, the number, the bar below
        b = s["ships"]
        self.u.insert(panel.parent, 0, art("uhcShips", b, 18, *frame(b)))
        mid = (b[0] + 3, b[1] + 3, b[2] - 3, b[1] + 3 + DATA[1])
        self.place(m, "shipsDisplay", (mid[0] + DATA[0] + 4, mid[1], mid[2], mid[3]), textfont="NumbersFont")
        self.place(m, "shipsDisplayBG", (b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3), background=SMALL, texturecoords=uv(565, 611, 670, 645))
        for name in ("shipsTimerBG", "shipsTimerFG"):
            self.place(m, name, (b[0] + 4, b[3] - 9, b[2] - 4, b[3] - 4), z="21" if name.endswith("BG") else "22")
        self.u.insert(panel.parent, 0, self.data("uhcShipsIcon", mid, 20, "ui\\ingame\\ingame_shipment_button"))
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
        st, band, names, por, hp, col = (s[k] for k in ("stats", "band", "names", "portrait", "hp", "columns"))
        whole = (st[0], band[1], col[2], 768)
        low = s["names"] == s["band"]     # the names share the portraits' band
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
                   textfont="SmallIngame", textfontsize="12")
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
        if low:     # two lines at each side of the portraits: the name over what it does, the owner over what it holds
            top, half_, low_ = names[1] + 1, names[1] + 20, names[3] - 1
            self.place(p, n + "unitTypeName", (names[0] + 5, top, 495, half_))
            owner = names[2] - (19 if "order" in s else 6)
            self.place(p, n + "unitPlayerName", (545, top, owner, half_))
            if "order" in s:    # a player's colour can be too dark to read on wood: the name is white, the DLL is to colour this
                self.u.insert(unit, 0, f'<gadget name="{n}uhcOwnerColour" type="gadget" transparent="" size1024="{rect((names[2] - 15, top + 3, names[2] - 6, top + 15))}" z="108"/>')
            # nine portraits leave 80 px for the name at their left and 210 at their right: from five types on, the DLL is
            # to write it here, under the owner (of 2079 English names, 1205 are wider than 80 px and 39 than 210)
            aside = text(n + "uhcNameAside", (512 + (9 * self.button[0] + 8) // 2 + 4, half_, owner, low_), 108, font="SmallIngame", align="r")
            self.u.insert(unit, 0, aside)     # not by hiding unitTypeName: the owner and the hit points are inside it
        body_y = names[3]
        # a mine's amount and a trickle's rate
        cut = held + (mid[0] - held) * 0.52
        for kind in ("Resource", "ResourceRate"):
            self.place(p, f"{n}unit{kind}Label", (names[2] - 199, half_, names[2] - 109, low_) if low else (held, names[1], cut, names[3]))
            self.place(p, f"{n}unit{kind}Value", (names[2] - 107, half_, names[2] - 6, low_) if low else (cut + 2, names[1], mid[0], names[3]))
        # the frame, today's pieces: the band with its corners, the cloth, ropes between the regions
        rope = (440, 500, 454, 729)
        deco = [
            art("uhcFrame-band", band, 105, PANEL, (0, 0, 353, 45), 512, solid=True),
            art("uhcFrame-names", (names[0], names[1], names[2], names[3]), 104, PANEL, (8, 46, 345, 62), 512, solid=True),
            art("uhcFrame-body", (names[0], names[3], names[2], 768), 104, PANEL, (8, 62, 345, 138), 512, solid=True),
            art("uhcFrame-stats", st, 104, SMALL, (12, 463, 200, 729), solid=True),
            art("uhcFrame-ropeStats", (st[2] - 3, st[1], st[2] + 2, 768), 106, SMALL, rope),
            art("uhcFrame-ropeStatsLeft", (st[0], st[1], st[0] + 4, 768), 106, SMALL, rope),
            art("uhcFrame-ropeRight", (col[2] - 4, names[1], col[2], 768), 106, SMALL, rope),
            art("uhcFrame-ropeNames", (names[0], names[3] - 2, names[2], names[3] + 2), 106, SMALL, (454, 530, 670, 536)),
        ]
        if low:     # plain wood under the names, and the board's rope over the whole panel
            deco = [d for d in deco if "uhcFrame-band" not in d and "uhcFrame-names" not in d]
            deco += [art("uhcFrame-names", names, 104, PANEL, (8, 62, 345, 100), 512, solid=True),
                     art("uhcFrame-ropeTop", (whole[0], whole[1], whole[2], whole[1] + 5), 107, SMALL, (120, 1, 540, 10))]
        four = cells((col[0] + 2, names[3] + (0 if low else 2), col[2] - 4, 768), 4, 2)
        for k, r in enumerate(four[1:]):
            deco.append(art(f"uhcFrame-column{k}", (r[0] - 3, names[3] + 2, r[0], 768), 106, SMALL, (204, 14, 209, 226)))
        # special stats, from the bottom up
        rows = 7
        step = (768 - st[1] - (0 if low else 3)) / rows
        grid = []
        for k in range(rows):
            y2 = (768 if low else 767) - round(step * k)
            grid += pair(f"{n}uhcStat{k}", (st[0] + 7, y2 - round(step), st[2] - 4, y2), 108)
        grid.append(text(n + "uhcStatus", (names[0] + 5, half_, 495, low_) if low else (mid[0], names[1], mid[1], names[3]), 108,
                         colour="255 220 90", align="" if low else "c"))
        # the attack columns: a title, the damage, four traits, four multipliers
        for c, r in enumerate(four):
            n_rows = 5 if low else 6
            h = 20 if low else (767 - r[1]) / n_rows
            y = [r[1] + round(h * k) for k in range(n_rows + 1)]
            left = r[0] + (1 if low else 4)
            half = (left + r[2]) // 2 + (8 if r[2] - r[0] > 95 else 0) if low else (r[0] + r[2]) // 2 + 1
            if low:     # the title and the damage share the first line
                y.insert(1, y[0])
            grid.append(text(f"{n}uhcAttack{c}Name", (left, y[0], half - 1 if low else r[2], y[2] if low else y[1]), 108, font="StatAreaText"))
            grid += pair(f"{n}uhcAttack{c}Damage", (half if low else left, y[1], r[2], y[2]), 108, colour="110 200 255")
            for i in range(4):
                x = (left, half) if i % 2 == 0 else (half, r[2])
                grid += pair(f"{n}uhcAttack{c}Trait{i}", (x[0], y[2 + i // 2], x[1], y[3 + i // 2]), 108, colour="150 235 130")
                b = (x[0], y[4 + i // 2], x[1], y[5 + i // 2])
                grid += pair(f"{n}uhcAttack{c}Bonus{i}", b, 108, colour="255 180 80")
        for x in reversed(deco + grid):
            self.u.insert(unit, 0, x)
        # the selection's portraits: the game centres them in buttonArea
        self.place(p, n + "stackQueue", band)
        self.place(p, n + "buttonArea", (band[0], band[1], 1024 - band[0], band[3]) if low else (band[0] + 20, band[1], band[2] - 20, band[3]))
        x, y = band[0] + 20, band[1] + (band[3] - band[1] - self.button[1]) // 2
        for i in range(9):
            self.place(p, f"{n}unitStackButton{i}", (x, y, x + self.button[0], y + self.button[1]))
        self.place(p, n + "unitStackButtonBig0", (x, y, x + self.button[0], y + self.button[1]))
        self.place(p, n + "unitStackButtonBigBackground", (x - 2, y - 2, x + self.button[0] + 2, y + self.button[1] + 2))

    # ------------------------------------------------------------ the grid and the wonder powers
    def right(self):
        s, c = self.s, "uicommandpanelnewmin"
        g, o = s["grid"], s["commands"]
        root = self.place(c, "commandpanel2", (o[0], o[1], 1024, 768))
        # the DLL's minUILayout does its work (map to the bottom, grid below the commands, nothing without a selection)
        # only in a layout that has this gadget
        self.u.insert(root, 0, f'<gadget name="uhcMinUILayout" type="gadget" transparent="" size1024="{OFF}"/>')
        # the board: the same six cells in every row, from the texture's grid (its seven bars at x 205 + 73 k, the ones
        # across at y 7 + 73 k), and the panel's own two ropes, the left one and the right one
        board = (192, 7, 656, 240)
        low, row = s is SIZES["C"], "order" in s
        main_ = self.place(c, "commandpanel2-main", g, texturecoords=uv(*board))
        orders = self.place(c, "commandpanel2commands", o, texturecoords=uv(192, 0, 656, 80))
        if low:
            for e, r, name, k1, k2 in ((orders, o, "Orders", 0, 2), (main_, g, "Grid", 2, 8)):
                for a in ("background", "texturecoords"):
                    self.u.set_attr(e, a, None)
                x1, x2 = o[0] + 7.5 + 30 * k1, o[0] + 7.5 + 30 * k2
                for x, crop in ((r[0], (0, 112, 9, 226)), (r[2] - 7, (649, 112, 658, 226))):
                    if x in (o[0], g[2] - 7):
                        self.u.insert(e, 0, art(f"uhcFrame-{name}Side", (x, r[1], x + 7, r[3]), 2, SMALL, crop))
                for end, y in (("Top", r[1]), ("Bottom", r[3] - 11)):
                    self.u.insert(e, 0, art(f"uhcFrame-{name}{end}", (r[0], y, r[2], y + 11), 2, SMALL, (120, 1, 540, 10)))
                self.u.insert(e, 0, art(f"uhcFrame-{name}Board", (round(x1) - 1, o[1] + 10, round(x2) + 1, o[1] + 131), 1, SMALL,
                                        (205 - 2, 7, 205 + 73 * (k2 - k1) + 3, 228), solid=True))
        elif row:
            for e, r, name in ((orders, o, "Orders"), (main_, g, "Grid")):
                for a in ("background", "texturecoords"):
                    self.u.set_attr(e, a, None)
            whole, x1, x2 = (o[0], o[1], g[2], g[3]), o[0] + 5, g[2] - 5
            deco = [art("uhcFrame-GridBoard", (x1 - 1, g[1] - 1, x2 + 1, g[1] + 112), 1, SMALL, (203, 5, 645, 228)),
                    art("uhcFrame-OrdersBoard", (x1 - 1, o[1] + 4, x2 + 1, g[1] + 1), 1, SMALL, (203, 78, 645, 155)),
                    art("uhcFrame-GridTop", (x1 - 1, g[1] - 2, x2 + 1, g[1] + 3), 2, SMALL, (203, 76, 645, 84)),
                    art("uhcFrame-GridEnd", (o[0], o[1], g[2], o[1] + 5), 3, SMALL, (120, 1, 540, 10))]
            for side, x, crop in (("Left", o[0], (0, 112, 9, 226)), ("Right", g[2] - 5, (649, 112, 658, 226))):
                deco.append(art(f"uhcFrame-Grid{side}", (x, o[1], x + 5, 768), 2, SMALL, crop))
            deco.append(art("uhcFrame-GridBack", whole, 0, SMALL, (212, 14, 272, 74), solid=True))
            for x in deco:
                self.u.insert(root, 0, x)
        else:
            self.ropes(main_, g, "Grid", "bottom")
            self.ropes(orders, o, "Orders")
        if not low and not row:
            self.u.insert(main_, 0, art("uhcFrame-GridTop", (g[0] + 3, g[1] - 2, g[2] - 3, g[1] + 3), 1, SMALL, (199, 76, 650, 84)))
        bw, bh = self.button
        cols = [g[0] + 9 + (bw + AIR[0]) * k for k in range(6)]
        lines = [g[1] + 4 + (bh + AIR[1]) * k for k in range(3)]
        spots = [(x, o[1] + 12) for x in cols]
        if low:     # 3 x 4 units between buttons, eight columns: two of orders, six of the grid
            cols = [o[0] + 9 + 30 * (k + 2) for k in range(6)]
            lines = [g[1] + 12 + 40 * k for k in range(3)]
            spots = [(o[0] + 9 + 30 * (k % 2), lines[k // 2]) for k in range(6)]
        ow, oh = s.get("order", (bw, bh))
        if row:     # six columns 32 apart from rope to rope, rows 37 apart; the board is as far from the unit panel as the map
            cols = [o[0] + 9 + 32 * k for k in range(6)]
            lines = [g[1] + 2 + 37 * k for k in range(3)]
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
        if row:     # the orders have no place there: the panel takes theirs too
            low_g, low_lines, g, lines = g, lines, (o[0], o[1], g[2], g[3]), [o[1] + 4] + lines[1:]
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
        if row:
            g, lines = low_g, low_lines
        # the row of what a building trains and holds, on top of the commands: the game puts its bottom there
        q, h = "uitrainsandcontainsmin", 52
        row_at = (g[0], o[1] - h, g[2], o[1])
        self.place(q, "trainsandcontains", row_at)
        for i in range(3):
            line = self.place(q, f"trainsandcontains-row{i}", row_at, texturecoords=uv(192, 0, 656, 80))
            if not row:
                self.ropes(line, row_at, f"Queue{i}")
            self.place(q, f"trainsandcontains-rowLabel{i}", OFF)
            for j in range(6):
                self.place(q, f"trainsandcontains-button{i}{j}", (cols[j], row_at[1] + 12, cols[j] + bw, row_at[1] + 12 + bh))
        if row:     # in the unit panel, over the two last attack columns: what a building trains, what it holds.
            # Of 725 buildings, 10 that train or hold have an attack there: the DLL is to pack a building's attacks at the left;
            # only Bunker has three, and its third one is to be a "+1" in the second title
            col = s["columns"]
            box = (col[2] - 4 - 200, col[1] + 2, col[2] - 4, 768)
            self.place(q, "trainsandcontains", box, z="120")
            for i, picture in enumerate((STAT + "traintime", "ui\\cursors\\cursor_garrison", EMPTY)):
                line = (box[0], box[1] + 11 + 36 * min(i, 1), box[2], box[1] + 11 + 36 * min(i, 1) + bh)
                holder = self.get(q, f"trainsandcontains-row{i}")
                for a in ("background", "texturecoords"):
                    self.u.set_attr(holder, a, None)
                self.place(q, f"trainsandcontains-row{i}", line, z="120")
                for x in self.children(holder):
                    if "uhcFrame" in (self.u.attr(x, "name") if hasattr(self.u, "attr") else str(x)):
                        self.u.remove(x)
                y = line[1] + (bh - DATA[1]) // 2
                self.u.insert(holder, 0, f'<gadget name="uhcQueueIcon{i}" type="gadget" transparent="" size1024="{rect((box[0] + 14, y, box[0] + 14 + DATA[0], y + DATA[1]))}" z="121" background="{picture}"/>')
                for j in range(6):
                    x = box[2] - 4 - 159 + 27 * j
                    self.place(q, f"trainsandcontains-button{i}{j}", (x, line[1], x + bw, line[1] + bh), z="122")
        # the panels of a trading post, on a trade route and on a native settlement: the grid's place, the portrait and
        # the name over its two first columns and the buttons in the other four
        for q, root, portrait, name in (("uitraderoutepanel2min", "traderoutepanel2", "TradeRoutePortrait", "CurrentLevel"),
                                        ("uinativecommandpanel2min", "nativecommandpanel2", "NativePortrait", "NativeName")):
            self.ropes(self.place(q, root, g, background=SMALL, texturecoords=uv(*board), z="7"), g, root, "bottom")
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
        x, y = s["wonder"][0] - (4 * step - 3) // 2, s["wonder"][1]      # the four powers centred over the unit panel
        self.place(w, "uiwonderpowerpanel", (x, y, x + 5 * step, y + size[1]))
        for i in range(5):
            slot = max(0, i - 1)
            self.place(w, f"WonderPowerPanel-Button{i}", (x + slot * step, y, x + slot * step + size[0], y + size[1]))

    def ropes(self, holder, r, name, ends="top"):
        """The ropes of a board's sides, one the other's mirror as in today's panel, and the plain one of its top or
        bottom, without the ornament that the texture has at one end only."""
        y = r[1] if ends == "top" else r[3] - 5
        self.u.insert(holder, 0, art(f"uhcFrame-{name}End", (r[0], y, r[2], y + 5 + (ends == "top")), 1, SMALL, (120, 1, 540, 10)))
        for side, x, crop in (("Left", r[0], (0, 112, 9, 226)), ("Right", r[2] - 5, (649, 112, 658, 226))):
            self.u.insert(holder, 0, art(f"uhcFrame-{name}{side}", (x, r[1], x + 5, r[3]), 1, SMALL, crop))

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

    def orders(*names):
        return [{"file": f"{samples}{'orderwide' if 'order' in sizes else 'order'}_{w}.png", "gadget": f"commandpanel2commands-Button{i}"} for i, w in enumerate(names)]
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
                over.append({"file": f"icons/{who}.png", "rect": r})
                need.add(who)
            if "order" in sizes:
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
        return [{"file": f"icons/{w}.png", "gadget": f"trainsandcontains-button{i}{j}"} for i, r in enumerate((trains, holds)) for j, w in enumerate(r)]
    if "order" in sizes:
        town = orders("panel_gather_point_economy01", "panel_gather_point_military01", "garrison_out", "town_bell", "kill_unit", "command_repair_stop")
        shown = {"trainsandcontains": {"show": True}, "trainsandcontains-row0": {"show": True}, "trainsandcontains-row1": {"show": True},
                 "trainsandcontains-row2": {"show": False}, "uhcFrame-column2": {"show": False}, n + "uhcStat1": {"text": "3 / 50"}}
        add("14-town-center-queue", "TownCenter", "British", commands=False, extra=["uiarmybanners", "uiwonderpowerpanelmin", "uitrainsandcontainsmin"], gadgets=shown,
            over=cells_of(["Settler", "Explorer", "Musketeer"]) + town + held(["Settler", "Settler", "Settler", "Musketeer", "Musketeer"], ["Settler", "Pikeman", "Hussar"]))
    add("04-villager", "Settler", "British", over=cells_of(["TownCenter", "House", "Market", "Mill", "Barracks", "Stable", "Dock"]))
    add("06-ship", "Caravel", "Portuguese")
    nine = [(w, 1) for w in ("Escopetero", "Musketeer", "Settler", "Falconet", "AFRICANmenelik", "Hussar", "Dragoon", "Skirmisher", "Pikeman")]
    aside = lambda name: {n + "unitTypeName": {"text": " "}, n + "uhcNameAside": {"text": name}} if sizes["names"] == sizes["band"] else {}
    add("07-nine-types", "Escopetero", stack=nine, gadgets=aside("Escopetero"))
    add("13-nine-types-long-name", "Escopetero", stack=nine, gadgets=aside("Mapuche Ironwood Clubman"))
    powers = ["ui\\abilities\\ability_good_fortune", "ui\\abilities\\ability_informers", "ui\\abilities\\ability_ceasefire", "WoL\\ui\\abilities\\golden_age\\golden_age_1"]
    wonder = {f"WonderPowerPanel-Button{i + 1}": {"show": True, "background": p} for i, p in enumerate(powers)}
    add("08-asian-wonder-powers", "Escopetero", "Chinese", culture="Asi", gadgets=wonder, over=queue, moments={"wonder": True, "training": True})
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
