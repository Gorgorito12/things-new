"""The mock-up as a review that aoe3-blender-tools' studio opens: its situations, comments and drawings on them.

    <aoe3-blender-tools>\\venv\\Scripts\\python -I make_review.py --tools <aoe3-blender-tools> --game <WoL copy> --out <review folder>

Builds the layouts and the scenes with make_layout.py into the review folder and writes its review.json. What the
studio keeps there (comments.json, shots, edits) is not touched: `tools\\hud_review.py <folder> list` reads it.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.dirname(os.path.dirname(HERE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "make_layout.py"), "--tools", a.tools, "--game", a.game, "--out", out])
    if r.returncode:
        return r.returncode
    review = {"name": "Interfaz minimizada nueva (versión F)", "game": a.game, "data": ["F/data"],
              "art": [os.path.join(PACKS, p, "art").replace("\\", "/") for p in ("min-ui", "min-ui-revamp")] + ["art"],
              "scenes": "scenes-F.json", "fill": {"file": os.path.join(HERE, "make_layout.py").replace("\\", "/"), "function": "fill"},
              "rows": os.path.join(os.path.dirname(HERE), "minuirows.xml").replace("\\", "/"),
              "names": os.path.join(HERE, "piece_names.json").replace("\\", "/"),
              "rules": os.path.join(HERE, "rules.md").replace("\\", "/"), "check": os.path.join(HERE, "check_layout.py").replace("\\", "/"),
              "sometimes": ["Chieftain"], "skins": {"Asi": ["Korean"], "Nat": ["Mapuche", "Incan", "Tupi", "Polynesian"]}}
    with open(os.path.join(out, "review.json"), "w", encoding="utf-8") as fh:
        json.dump(review, fh, indent=1, ensure_ascii=False)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
