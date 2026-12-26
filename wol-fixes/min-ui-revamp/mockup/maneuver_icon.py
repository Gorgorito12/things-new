"""The Maneuver units' icon with a thinner bullet and thicker wings, as JTMaston asked on 2026-12-22.

    <venv python with Pillow> -I maneuver_icon.py --tools <aoe3-blender-tools> --out <file.png>

The bullet is WoL's own (../../min-ui/art, the winged Minie), only made narrower, with its dark outline as thick as the
others'. The wings are drawn here: three feathers a side, one side the other's mirror. `--ddt` also writes the source that
make_layout.py reads, samples/icons/WoL/ui/ingame/staticons/stat_icon_ranged.ddt.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = os.path.join("WoL", "ui", "ingame", "staticons", "stat_icon_ranged.ddt")
DARK = (35, 22, 19, 255)
K = 8                   # drawn eight times bigger
BULLET = (22, 42)       # its columns of the 64, outline apart

# half of the wings, at the right of the bullet: (outline of a feather, its colours above and below)
FEATHERS = [([(40, 23), (50, 19), (62, 9), (61, 19), (56, 27), (48, 31), (40, 32)], (247, 244, 238), (205, 201, 199)),
            ([(40, 32), (48, 31), (57, 27), (56, 34), (50, 40), (40, 42)], (238, 234, 228), (188, 184, 184)),
            ([(40, 42), (50, 40), (50, 45), (46, 50), (40, 52)], (226, 221, 216), (170, 165, 167))]


def draw(bullet):
    big = Image.new("RGBA", (64 * K, 64 * K))
    for points, high, low in FEATHERS:
        for mirror in (False, True):
            p = [((64 - x if mirror else x) * K, y * K) for x, y in points]
            mask = Image.new("L", big.size)
            ImageDraw.Draw(mask).polygon(p, fill=255)
            top, bottom = min(y for _x, y in p), max(y for _x, y in p)
            shade = np.clip((np.arange(big.height) - top) / (bottom - top), 0, 1)[:, None, None]
            body = np.broadcast_to(np.array(high) * (1 - shade) + np.array(low) * shade, (big.height, big.width, 3))
            big.paste(Image.fromarray(body.astype(np.uint8), "RGB"), (0, 0), mask)
            ImageDraw.Draw(big).line(p + p[:2], fill=DARK, width=int(1.6 * K), joint="curve")
    # the outline around both wings
    a = big.getchannel("A")
    for _ in range(3):
        a = a.filter(ImageFilter.MaxFilter(9))
    out = Image.composite(Image.new("RGBA", big.size, DARK), Image.new("RGBA", big.size), a)
    out.alpha_composite(big)
    # the bullet without its outline, narrower, on a dark shape of its own
    inner = bullet.crop((9, 1, 23, 31)).convert("RGBA")
    x1, x2 = BULLET
    body = inner.resize(((x2 - x1) * K, 60 * K), Image.LANCZOS)
    shape = Image.new("L", big.size)
    light = np.asarray(inner)[:, :, :3].astype(int).max(2) > 62
    solid = Image.new("L", inner.size)
    solid.putdata([255 if v else 0 for row in fill_rows(light) for v in row])
    solid = solid.resize(body.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(K)).point(lambda v: 255 if v > 127 else 0)
    shape.paste(solid, (x1 * K, 2 * K))
    edge = shape
    for _ in range(4):
        edge = edge.filter(ImageFilter.MaxFilter(9))
    out.paste(DARK, (0, 0), edge)
    layer = Image.new("RGBA", big.size)
    layer.paste(body, (x1 * K, 2 * K))
    out.paste(layer, (0, 0), shape)
    return out.resize((64, 64), Image.LANCZOS)


def fill_rows(light):
    """Each row solid between its first and last light pixel: the dark bands belong to the bullet."""
    rows = []
    last = None
    for row in light:
        at = np.nonzero(row)[0]
        if len(at) >= 2:
            last = [at[0] <= k <= at[-1] for k in range(len(row))]
        rows.append(last or [False] * len(row))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ddt", action="store_true")
    a = ap.parse_args()
    for p in (a.tools, os.path.join(a.tools, "aoe3_blender_tools")):
        sys.path.insert(0, p)
    from aoe3game import ddt
    with open(os.path.join(HERE, "..", "..", "min-ui", "art", NAME), "rb") as fh:
        source = np.asarray(ddt.decode(fh.read(), 0)).astype(np.uint8)
    icon = draw(Image.fromarray(source, "RGBA"))
    icon.save(a.out)
    if a.ddt:
        file = os.path.join(HERE, "samples", "icons", NAME)
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, "wb") as fh:
            fh.write(ddt.write_bgra(np.asarray(icon)))
        print(file)


if __name__ == "__main__":
    main()
