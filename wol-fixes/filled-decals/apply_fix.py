"""Adds the filled selection circles and a "Player Color Circles" check box to Wars of Liberty (Options -> Game Options ->
In-Game), for the DLL key `filledDecals` through `menuOptions`: with it on, every player's unit always shows its circle in
its owner's colour, and a selected unit shows it filled. Off by default; a change takes effect at once, also during a match.

    python apply_fix.py <WoL folder>              apply (a backup of every file it changes goes to
                                                  <WoL folder>\\filled-decals-backup\\ first)
    python apply_fix.py <WoL folder> --restore    take the pictures, the check box and the cfg line out again
    python apply_fix.py <WoL folder> --check      say what is applied, change nothing
    (a folder under steamapps is refused unless --force is given)
    --no-cfg (with any of them): leave every cfg file alone: the line is neither written nor backed up, --restore
    takes no line out and --check does not report it (for a program that writes the cfg itself)

What it changes (README.txt has the why):
- art\\...\\<picture>_filled.ddt: the filled version of each selection picture (files\\art), all new files: WoL's own
  pictures stay as they are;
- data\\options.xml: a CheckBox field OptionFilledDecals, after "Overlapping Control Groups" (OptionOverlappingGroups) when
  it is there, else after "Enable Easy Drag Military" (OptionEasyDragMilitary), or at the end of the first section of the
  Game Options group when the mod has neither;
- engine-ext\\engine-ext.cfg when the folder has an engine-ext folder (our dinput8.dll beside WoL's own uhc.dll), else
  Startup\\wol.cfg (our UHC.dll in place of WoL's): a line `menuOptions filledDecals`, when no menuOptions line names it
  yet. No line `filledDecals` is added: without it the option starts off for a player who never chose.
--restore takes out those files, that field and that line only: what another tool added since stays. The files keep their
encoding and their line ends (WoL's options.xml has Windows line ends; a field written with Unix line ends in it is left
off the screen with no error).
"""
import json
import pathlib
import re
import shutil
import sys
from xml.etree import ElementTree

NO_CFG = "--no-cfg" in sys.argv

BACKUP = "filled-decals-backup"
OPTIONS = "data/options.xml"
FIELD_NAME = "OptionFilledDecals"
AFTER = ("OptionOverlappingGroups", "OptionEasyDragMilitary")  # the first one that is there
LABEL = "Player Color Circles"
TOOLTIP = ("Every player's unit always shows its circle in its owner's color, and a selected unit shows it filled. When this "
           "is off, only selected units show a circle. Takes effect at once.")
CFG_LINE = "menuOptions filledDecals"
FILES = pathlib.Path(__file__).resolve().parent / "files"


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
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def write_text(path, text, encoding):
    if encoding == "utf-16":
        path.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))
    elif encoding == "utf-8-sig":
        path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
    else:
        path.write_bytes(text.encode(encoding))


def field(indent, newline):
    """The field, in the file's own indentation (that of the <field> lines) and line ends."""
    inner = indent + ("\t" if "\t" in indent or not indent else "    ")
    lines = [f"{indent}<field>",
             f"{inner}CheckBox",
             f"{inner}<name>{FIELD_NAME}</name>",
             f"{inner}<label>{LABEL}</label>",
             f"{inner}<tooltip>{TOOLTIP}</tooltip>",
             f"{indent}</field>"]
    return newline.join(lines) + newline


def insert_field(text):
    """options.xml with the field: after the first field of AFTER that is there, else before the end of the first
    section of the Game Options group."""
    newline = "\r\n" if "\r\n" in text else "\n"
    after = next((name for name in AFTER if re.search(r"<name>\s*%s\s*</name>" % name, text, re.I)), None)
    if after is not None:
        m = re.search(r"<name>\s*%s\s*</name>" % after, text, re.I)
        end = text.index("</field>", m.end()) + len("</field>")
        start = text.rfind("\n", 0, text.rfind("<field>", 0, m.start())) + 1
        indent = re.match(r"[ \t]*", text[start:]).group(0)
        eol = text.index("\n", end) + 1
        where = f"after the {after} field"
    else:
        group = re.search(r"<group>\s*(?:\$\$\d+\$\$)?Game Options", text)
        section = text.find("</section>", group.end()) if group is not None else -1
        if section < 0:
            sys.exit("apply_fix: options.xml has no Game Options group; nothing changed")
        eol = text.rfind("\n", 0, section) + 1
        first = text.rfind("<field>", group.end(), section)
        line = text.rfind("\n", 0, first) + 1
        indent = re.match(r"[ \t]*", text[line:]).group(0) if first >= 0 else "\t\t\t"
        where = "at the end of the first section of Game Options"
    out = text[:eol] + field(indent, newline) + text[eol:]
    try:
        root = ElementTree.fromstring(out.encode("utf-8"))
    except ElementTree.ParseError as error:
        sys.exit(f"apply_fix: options.xml would not be valid XML ({error}); nothing changed")
    names = [(n.text or "").strip() for n in root.iter("name")]
    if names.count(FIELD_NAME) != 1:
        sys.exit(f"apply_fix: unexpected result: {names.count(FIELD_NAME)} {FIELD_NAME} fields; nothing changed")
    return out, where


def has_field(text):
    return re.search(r"<name>\s*%s\s*</name>" % FIELD_NAME, text, re.I) is not None


def names_key(text):
    return re.search(r"(?im)^[ \t]*menuOptions\b[^\r\n#]*\bfilledDecals\b", text) is not None


def has_key(text):
    return re.search(r"(?im)^[ \t]*filledDecals\b", text) is not None


def pictures():
    """The pack's pictures, as paths from the game's folder."""
    return sorted(p.relative_to(FILES).as_posix() for p in FILES.rglob("*.ddt"))


def apply(root):
    backup = root / BACKUP
    if (backup / "manifest.json").exists():
        sys.exit(f"apply_fix: already applied ({backup} exists); run --restore first")
    options = root / OPTIONS
    if not options.exists():
        sys.exit(f"apply_fix: {options} is missing: is this a Wars of Liberty folder?")
    text, enc = read_text(options)
    if has_field(text):
        sys.exit(f"apply_fix: options.xml has a {FIELD_NAME} field already; nothing changed")
    out, where = insert_field(text)  # made and checked before anything is written
    art = pictures()
    if not art:
        sys.exit(f"apply_fix: no pictures in {FILES}; nothing changed")
    there = [name for name in art if (root / name).exists()]
    if there:
        sys.exit(f"apply_fix: {there[0]} is there already ({len(there)} of the pack's files); nothing changed")

    rel = cfg_rel(root)
    path = root / rel
    cfg, cfg_enc = read_text(path) if path.exists() else ("", "utf-8")
    writes_cfg = not NO_CFG and not names_key(cfg)

    backup.mkdir()
    manifest = {"changed": [], "added": [], "pictures": art, "folders": new_folders(root, art)}
    for name in [OPTIONS] + ([rel] if writes_cfg else []):
        if (root / name).exists():
            (backup / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, backup / name)
            manifest["changed"].append(name)
        else:
            manifest["added"].append(name)
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    for name in art:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FILES / name, root / name)
    print(f"art: {len(art)} filled pictures")
    write_text(options, out, enc)
    print(f"data\\options.xml: the {LABEL!r} check box, {where}")
    if writes_cfg:
        newline = "\r\n" if "\r\n" in cfg or not cfg else "\n"
        if cfg and not cfg.endswith("\n"):
            cfg += newline
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, cfg + CFG_LINE + newline, cfg_enc)
        print(f"{rel}: added `{CFG_LINE}`")
    elif not NO_CFG:
        print(f"{rel}: has the line already")
    if not NO_CFG and has_key(cfg):
        print(f"{rel}: it has a `filledDecals` line, so the option starts on; remove that line for off")
    print(f"applied; backup in {backup}")


def new_folders(root, art):
    """The folders the pictures need and the game does not have, deepest first."""
    folders = {parent.as_posix() for name in art for parent in pathlib.PurePosixPath(name).parents}
    return sorted((f for f in folders if not (root / f).exists()), key=lambda f: -f.count("/"))


def restore(root):
    backup = root / BACKUP
    manifest_path = backup / "manifest.json"
    if not manifest_path.exists():
        sys.exit(f"apply_fix: no backup at {backup}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel in manifest["changed"] + manifest["added"]:
        path = root / rel
        if rel == OPTIONS:
            remove_field(path)
        elif not NO_CFG and path.exists():
            remove_line(path, backup / rel, rel)
    for name in manifest["pictures"]:
        (root / name).unlink(missing_ok=True)
    for name in manifest["folders"]:
        if (root / name).is_dir() and not any((root / name).iterdir()):
            (root / name).rmdir()
    print(f"art: {len(manifest['pictures'])} filled pictures taken out")
    shutil.rmtree(backup)
    print("restored")


def remove_field(path):
    """Takes out the field (its lines and line ends), as apply put it in; the rest of the file, a field another tool
    added after it included, stays byte for byte."""
    text, enc = read_text(path)
    m = re.search(r"<name>\s*%s\s*</name>" % FIELD_NAME, text, re.I)
    if m is None:
        print(f"data\\options.xml: no {FIELD_NAME} field left; nothing to take out")
        return
    start = text.rfind("\n", 0, text.rfind("<field>", 0, m.start())) + 1
    end = text.index("</field>", m.end()) + len("</field>")
    nl = text.find("\n", end)
    write_text(path, text[:start] + text[len(text) if nl < 0 else nl + 1:], enc)
    print(f"data\\options.xml: the {LABEL!r} check box taken out")


def remove_line(path, original, rel):
    """Takes the cfg line out; the file goes back to its backup, or away when apply made it, if nothing else
    changed in it since."""
    text, enc = read_text(path)
    left = re.sub(r"(?im)^%s[ \t]*(?:\r?\n|\Z)" % re.escape(CFG_LINE), "", text, count=1)
    if original.exists():
        before = read_text(original)[0]
        if left.rstrip("\r\n") == before.rstrip("\r\n"):
            shutil.copy2(original, path)
            print(f"{rel}: as it was")
            return
    elif not left.strip():
        path.unlink()
        print(f"{rel}: removed (it held only this line)")
        return
    write_text(path, left, enc)
    print(f"{rel}: the line taken out; what changed since stays")


def check(root):
    text, _ = read_text(root / OPTIONS)
    art = pictures()
    same = sum((root / name).is_file() and (root / name).read_bytes() == (FILES / name).read_bytes() for name in art)
    print(f"art: {same} of {len(art)} filled pictures present")
    print(f"data\\options.xml: {FIELD_NAME} {'present' if has_field(text) else 'missing'}")
    if NO_CFG:
        return
    rel = cfg_rel(root)
    path = root / rel
    cfg = read_text(path)[0] if path.exists() else ""
    print(f"{rel}: the menuOptions line is {'present' if names_key(cfg) else 'missing'}; the option starts "
          f"{'on (it has a filledDecals line)' if has_key(cfg) else 'off'}")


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
