"""Adds a "Decks" button to each player slot of Wars of Liberty's LAN game setup lobby, for the DLL key `lobbyDecks`:
the player's own slot shows it, and it opens the deck builder of the chosen home city.

    python apply_fix.py <WoL folder>              apply (a backup of every file it changes goes to
                                                  <WoL folder>\\lobby-decks-backup\\ first)
    python apply_fix.py <WoL folder> --restore    put the backed-up files back
    python apply_fix.py <WoL folder> --check      say what is applied, change nothing
    (a folder under steamapps is refused unless --force is given)
    --no-cfg (with any of them): leave every cfg file alone: the line is neither written nor backed up, --restore
    puts no cfg back and --check does not report it (for a program that writes the cfg itself)

What it changes (README.txt has the why):
- data\\uiMPGameSetupPage.xml: after each slot's Ready box (mpsetup-player<N>-Ready), a hidden button
  mpsetup-player<N>-Decks, under the Ready box (the only free place of the slot: the handicap box takes the space
  beside the team colour when handicaps are on). The DLL shows the local player's one;
- engine-ext\\engine-ext.cfg when the folder has an engine-ext folder (our dinput8.dll beside WoL's own uhc.dll), else
  Startup\\wol.cfg (our UHC.dll in place of WoL's): a line `lobbyDecks` when the file has none.
--restore takes the buttons out again (only them: the rest of the file stays byte for byte). The file keeps its
encoding and its line ends (WoL's layouts have Windows line ends).
"""
import json
import pathlib
import re
import shutil
import sys
from xml.etree import ElementTree

NO_CFG = "--no-cfg" in sys.argv


def not_cfg_or_kept(rel):
    """--restore with --no-cfg leaves a cfg file as it is, even one an earlier apply without it backed up."""
    return not (NO_CFG and str(rel).lower().endswith(".cfg"))


BACKUP = "lobby-decks-backup"
LAYOUT = "data/uiMPGameSetupPage.xml"
KEY = "lobbyDecks"
SLOTS = 8
LABEL = "Decks"
TOOLTIP = "Build and change the decks of your home city. Not while you are Ready."
READY = re.compile(r'<gadget\b[^>]*\bname="mpsetup-player(\d)-Ready"[^>]*\bsize1024="(\d+) (\d+) (\d+) (\d+)"[^>]*>',
                   re.I)


def cfg_rel(root):
    """The cfg the key goes in: engine-ext\\engine-ext.cfg when the folder has an engine-ext folder (our dinput8.dll
    beside WoL's own uhc.dll), else Startup\\wol.cfg (our UHC.dll in place of WoL's)."""
    return "engine-ext/engine-ext.cfg" if (root / "engine-ext").is_dir() else "Startup/wol.cfg"


def read_text(path):
    raw = path.read_bytes()
    if raw[:2] == b"\xff\xfe":
        return raw[2:].decode("utf-16-le"), "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8"), "utf-8-sig"
    return raw.decode("utf-8"), "utf-8"


def write_text(path, text, encoding):
    if encoding == "utf-16":
        path.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))
    elif encoding == "utf-8-sig":
        path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
    else:
        path.write_bytes(text.encode("utf-8"))


def button(slot, ready_y, indent, newline):
    """The slot's button, under its Ready box (x 585..667, from 25 px below the box's top, 20 px high)."""
    inner = indent + "\t"
    top = ready_y + 25
    lines = [
        f'{indent}<gadget name="mpsetup-player{slot}-Decks" type="stateButton" hidden="" statebuttonuseinternalstates="" '
        f'textfont="ScrollFont" textfontsize="14" textcolor="255 255 255" textcenterhoriz="" textcentervert="" '
        f'size1024="585 {top} 667 {top + 20}" z="12" mouseovertext="{TOOLTIP}" texturecoords="0 0 0.625 1">',
        f"{inner}{LABEL}",
        f'{inner}<stateentry background="ui\\core_ui\\button_large_normal"/>',
        f'{inner}<stateentry background="ui\\core_ui\\button_large_clicked"/>',
        f'{inner}<stateentry background="ui\\core_ui\\button_large_high"/>',
        f'{inner}<stateentry background="ui\\core_ui\\button_large_disable"/>',
        f"{indent}</gadget>",
    ]
    return newline.join(lines) + newline


def has_buttons(text):
    return re.search(r'name="mpsetup-player\d-Decks"', text, re.I) is not None


def insert_buttons(text):
    """The layout with one button after each slot's Ready box, checked before anything is written."""
    newline = "\r\n" if "\r\n" in text else "\n"
    found = list(READY.finditer(text))
    slots = sorted(int(m.group(1)) for m in found)
    if slots != list(range(1, SLOTS + 1)):
        sys.exit(f"apply_fix: the lobby layout has Ready boxes for slots {slots}, expected 1..{SLOTS}; nothing changed")
    out = text
    for m in reversed(found):
        line = out.rfind("\n", 0, m.start()) + 1
        indent = re.match(r"[ \t]*", out[line:]).group(0)
        eol = out.find("\n", m.end())
        if eol < 0:
            sys.exit("apply_fix: a Ready box is on the last line; nothing changed")
        eol += 1
        out = out[:eol] + button(int(m.group(1)), int(m.group(3)), indent, newline) + out[eol:]
    try:
        root = ElementTree.fromstring(out.encode("utf-8"))
    except ElementTree.ParseError as error:
        sys.exit(f"apply_fix: the layout would not be valid XML ({error}); nothing changed")
    names = [g.get("name", "") for g in root.iter("gadget")]
    for slot in range(1, SLOTS + 1):
        if names.count(f"mpsetup-player{slot}-Decks") != 1:
            sys.exit(f"apply_fix: unexpected result for slot {slot}; nothing changed")
    return out


def remove_buttons(text):
    """Takes out the buttons (their lines and line ends), as apply put them in."""
    pattern = re.compile(r'[ \t]*<gadget name="mpsetup-player\d-Decks"[^>]*>.*?</gadget>\r?\n', re.S)
    return pattern.sub("", text)


def has_key(text):
    return re.search(r"(?im)^[ \t]*lobbyDecks\b", text) is not None


def apply(root):
    backup = root / BACKUP
    if (backup / "manifest.json").exists():
        sys.exit(f"apply_fix: already applied ({backup} exists); run --restore first")
    layout = root / LAYOUT
    if not layout.exists():
        sys.exit(f"apply_fix: {layout} is missing: is this a Wars of Liberty folder?")
    text, enc = read_text(layout)
    if has_buttons(text):
        sys.exit("apply_fix: the lobby layout has Decks buttons already; nothing changed")
    out = insert_buttons(text)

    backup.mkdir()
    manifest = {"changed": [], "added": []}
    rel = cfg_rel(root)
    for name in [LAYOUT] + ([] if NO_CFG else [rel]):
        if (root / name).exists():
            (backup / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, backup / name)
            manifest["changed"].append(name)

    write_text(layout, out, enc)
    print(f"{LAYOUT}: a {LABEL!r} button under each slot's Ready box")

    path = root / rel
    if not NO_CFG:
        if path.exists():
            cfg, cfg_enc = read_text(path)
        else:
            cfg, cfg_enc = "", "utf-8"
            manifest["added"].append(rel)
        newline = "\r\n" if "\r\n" in cfg or not cfg else "\n"
        if has_key(cfg):
            print(f"{rel}: has a {KEY} line already")
        else:
            cfg = (cfg.rstrip("\r\n") + newline if cfg else "") + KEY + newline
            write_text(path, cfg, cfg_enc)
            print(f"{rel}: added `{KEY}`")

    (backup / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"applied; backup in {backup}")


def restore(root):
    backup = root / BACKUP
    manifest_path = backup / "manifest.json"
    if not manifest_path.exists():
        sys.exit(f"apply_fix: no backup at {backup}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel in filter(not_cfg_or_kept, manifest.get("added", [])):
        (root / rel).unlink(missing_ok=True)
    for rel in filter(not_cfg_or_kept, manifest["changed"]):
        if rel == LAYOUT:  # its own buttons only: what another tool changed since stays
            text, enc = read_text(root / rel)
            write_text(root / rel, remove_buttons(text), enc)
            print(f"{LAYOUT}: the {LABEL!r} buttons taken out")
        else:
            shutil.copy2(backup / rel, root / rel)
    shutil.rmtree(backup)
    print("restored")


def check(root):
    text, _ = read_text(root / LAYOUT)
    print(f"{LAYOUT}: Decks buttons {'present' if has_buttons(text) else 'missing'}")
    if NO_CFG:
        return
    rel = cfg_rel(root)
    path = root / rel
    cfg = read_text(path)[0] if path.exists() else ""
    print(f"{rel}: {'a' if has_key(cfg) else 'no'} {KEY} line")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    root = pathlib.Path(sys.argv[1])
    if "steamapps" in str(root).lower() and "--force" not in sys.argv:
        sys.exit("apply_fix: this is a Steam folder; work on a copy, or add --force to change it anyway")
    if "--restore" in sys.argv:
        restore(root)
    elif "--check" in sys.argv:
        check(root)
    else:
        apply(root)


if __name__ == "__main__":
    main()
