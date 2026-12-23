"""Install the returning boomerang in a Wars of Liberty test copy: its projectile, its way back and the empty hand."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile


HERE = Path(__file__).resolve().parent
FILES = HERE / "files"
BACKUP = "boomerang-backup"
EXT_CFG = "engine-ext/engine-ext.cfg"
UNIT = "WOLBoomerang"
KEY = "returningProjectile"
PROTO = "data/protoy.xml"
TACTICS = "data/tactics/wolboomerang.tactics"
ANIM = "art/WoL/units/infantry/boomerang/boomerang.xml"
OLD_TACTICS, NEW_TACTICS = "nativeBolas.tactics", "wolboomerang.tactics"
TEMPLATE, PROJECTILE = "Knife", "WOLBoomerangProjectile"
SPEED = "19.0000"  # the boomerang's <MaxVelocity>, out and back: it sets the size of the oval (the knife's is 30)
PROJECTILE_ANIM = "WoL\\units\\infantry\\boomerang\\boomerang_projectile.xml"
HAND_CLIPS = (("Volley_standing_attack", "WoL\\units\\infantry\\boomerang\\boomerang_throw"),
              ("Volley_standing_reload", "WoL\\units\\infantry\\boomerang\\boomerang_catch"))
THROW = "animation_library\\natives\\tomahawk\\iroquois\\volley_ranged_attack"
RELOAD = "animation_library\\natives\\tomahawk\\iroquois\\volley_reload"  # he bends down for a new weapon
CATCH = "WoL\\units\\infantry\\boomerang\\boomerang_reload"  # he catches the one that comes back


def encoding(raw):
    for bom, codec in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be"),
                       (b"\xef\xbb\xbf", "utf-8")):
        if raw.startswith(bom):
            return bom, codec
    return b"", "utf-8"


def edit_xml(path, edit):
    """The file's text edited, its byte order mark, encoding and every untouched byte kept."""
    raw = path.read_bytes()
    bom, codec = encoding(raw)
    text = raw[len(bom):].decode(codec, errors="surrogateescape")
    return bom + edit(text).encode(codec, errors="surrogateescape")


def one(pattern, text, what, flags=re.S | re.I):
    found = list(re.finditer(pattern, text, flags))
    if len(found) != 1:
        raise ValueError(f"{what}: found {len(found)} times, the pack needs exactly one")
    return found[0]


def unit_block(text, name):
    return one(rf'<Unit\b[^>]*\bname\s*=\s*["\']{name}["\'][^>]*>.*?</Unit>', text, f"unit {name} in {PROTO}")


def swap_line(block, tag, old, new, what):
    """One <tag>old</tag> of the block made <tag>new</tag>; already new is left alone."""
    values = re.findall(rf"<{tag}>([^<]*)</{tag}>", block)
    if len(values) != 1:
        raise ValueError(f"{what} has {len(values)} {tag} lines in {PROTO}")
    if values[0].strip().lower() == new.lower():
        return block
    if values[0].strip().lower() != old.lower():
        raise ValueError(f"{what} has {tag} {values[0].strip()} in {PROTO}, not {old}")
    return block.replace(f"<{tag}>{values[0]}</{tag}>", f"<{tag}>{new}</{tag}>")


def edit_proto(text):
    """The thrower's tactics and projectile pointed at the pack's, and the projectile's proto added at the end of
    the table as a copy of the copy's own thrown knife with the pack's anim file. Every other byte is kept."""
    unit = unit_block(text, UNIT)
    block = swap_line(unit.group(), "Tactics", OLD_TACTICS, NEW_TACTICS, UNIT)
    block = swap_line(block, "ProjectileProtoUnit", TEMPLATE, PROJECTILE, UNIT)
    action = one(r"<ProtoAction>(?:(?!</ProtoAction>).)*?<Name>VolleyAttack</Name>.*?</ProtoAction>", block,
                 f"VolleyAttack of {UNIT} in {PROTO}")
    block = (block[:action.start()] + swap_line(action.group(), "Projectile", TEMPLATE, PROJECTILE,
                                                f"VolleyAttack of {UNIT}") + block[action.end():])
    text = text[:unit.start()] + block + text[unit.end():]
    if re.search(rf'<Unit\b[^>]*\bname\s*=\s*["\']{PROJECTILE}["\']', text, re.I):
        return text
    template = unit_block(text, TEMPLATE).group()
    newline = "\r\n" if "\r\n" in template else "\n"
    new_id = max(int(n) for n in re.findall(r'<Unit\b[^>]*\bid\s*=\s*["\'](\d+)["\']', text)) + 1
    head = one(r"<Unit\b[^>]*>", template, "the template's first line")
    copy = f'<Unit id="{new_id}" name="{PROJECTILE}">' + template[head.end():]
    copy = re.sub(r"<DBID>[^<]*</DBID>", f"<DBID>{new_id}</DBID>", copy, count=1)
    anim = re.findall(r"<AnimFile>([^<]*)</AnimFile>", copy)
    if len(anim) != 1:
        raise ValueError(f"{TEMPLATE} has {len(anim)} AnimFile lines in {PROTO}")
    copy = copy.replace(f"<AnimFile>{anim[0]}</AnimFile>", f"<AnimFile>{PROJECTILE_ANIM}</AnimFile>")
    copy, speeds = re.subn(r"<MaxVelocity>[^<]*</MaxVelocity>", f"<MaxVelocity>{SPEED}</MaxVelocity>", copy)
    if speeds != 1:
        raise ValueError(f"{TEMPLATE} has {speeds} MaxVelocity lines in {PROTO}")
    end = one(r"</Proto>\s*\Z", text, f"the end of {PROTO}")
    return text[:end.start()] + "\t" + copy + newline + text[end.start():]


def edit_anim(text):
    """The unit's anim file: the weapon's attachment plays the pack's clip during the throw and the reload (in the
    hand until the release, away until the catch); the throw keeps its first variation only, because the weapon
    leaves the hand at one fixed moment; and the body's reload is the pack's catch."""
    attachment = one(r"<attachment>\s*boomerang\s.*?</attachment>", text, f"the boomerang attachment in {ANIM}")
    block = attachment.group()
    idle = one(r"([ \t]*)<anim>\s*Idle\s.*?</anim>(\r?\n)", block, "the attachment's Idle")
    indent, newline = idle.group(1), idle.group(2)
    added = ""
    for name, clip in HAND_CLIPS:
        if re.search(rf"<anim>\s*{name}\s", block):
            continue
        lines = ["<anim>", "\t" + name, '\t<assetreference type="GrannyAnim">', f"\t\t<file>{clip}</file>",
                 "\t</assetreference>", "\t<component>boomerang</component>", "</anim>"]
        added += "".join(indent + line + newline for line in lines)
    block = block[:idle.end()] + added + block[idle.end():]
    text = text[:attachment.start()] + block + text[attachment.end():]
    throw = one(r"<anim>\s*Volley_standing_attack\s(?:(?!</anim>).)*?<component>ModelComp</component>.*?</anim>", text,
                f"the body's Volley_standing_attack in {ANIM}")
    refs = re.findall(r"[ \t]*<assetreference type=\"GrannyAnim\">.*?</assetreference>\r?\n", throw.group(), re.S)
    first = [r for r in refs if re.search(re.escape(f"<file>{THROW}</file>"), r, re.I)]
    if len(first) != 1:
        raise ValueError(f"the body's Volley_standing_attack in {ANIM} has {len(first)} clips named {THROW}")
    kept = throw.group()
    for ref in refs:
        if ref is not first[0]:
            kept = kept.replace(ref, "", 1)
    text = text[:throw.start()] + kept + text[throw.end():]
    reload = one(r"<anim>\s*Volley_standing_reload\s(?:(?!</anim>).)*?<component>ModelComp</component>.*?</anim>", text,
                 f"the body's Volley_standing_reload in {ANIM}")
    clip = one(r"<file>([^<]*)</file>", reload.group(), f"the clip of the body's Volley_standing_reload in {ANIM}")
    if clip.group(1).strip().lower() not in (RELOAD.lower(), CATCH.lower()):
        raise ValueError(f"the body's Volley_standing_reload in {ANIM} plays {clip.group(1).strip()}, not {RELOAD}")
    start = reload.start() + clip.start(1)
    return text[:start] + CATCH + text[start + len(clip.group(1)):]


def desired_files(root):
    desired = {PROTO: edit_xml(root / PROTO, edit_proto), ANIM: edit_xml(root / ANIM, edit_anim)}
    for path in sorted(FILES.rglob("*")):
        if path.is_file():
            rel = path.relative_to(FILES).as_posix()
            data = path.read_bytes()
            if (root / rel).exists() and (root / rel).read_bytes() != data:
                raise ValueError(f"{rel} already exists with different data")
            desired[rel] = data
    # Loose XML must win over any previously compiled copies.
    for rel in (PROTO, TACTICS, ANIM):
        desired[rel + ".xmb"] = None
    return desired


def read_optional(path):
    return path.read_bytes() if path.is_file() else None


def plan_cfg(root, managed):
    rel = EXT_CFG if managed or (root / "engine-ext").is_dir() else "Startup/wol.cfg"
    old = read_optional(root / rel) or b""
    text = old.decode("latin-1")
    for line in text.splitlines():
        words = line.split("//", 1)[0].replace("=", " ", 1).lower().split()
        if words[:1] == [KEY.lower()]:
            return rel, old
    newline = "\r\n" if "\r\n" in text or not text else "\n"
    return rel, (text.rstrip("\r\n") + (newline if text else "") + KEY + newline).encode("latin-1")


def write_atomic(path, data):
    fd, name = tempfile.mkstemp(prefix=".bm-", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def restore(root, backup, no_cfg=False):
    common = runpy.run_path(str(HERE.parent / "_common/zipfix.py"))
    path = backup / "manifest.json"
    if no_cfg and path.is_file():
        manifest = json.loads(path.read_text(encoding="utf-8"))
        groups = ("changed", "added", "removed")
        cfgs = {EXT_CFG, "Startup/wol.cfg"}
        if any(cfgs.intersection(manifest[key]) for key in groups):
            for key in groups:
                manifest[key] = [rel for rel in manifest[key] if rel not in cfgs]
            path = backup / "restore-without-cfg.json"
            write_atomic(path, json.dumps(manifest).encode("utf-8"))
    return common["restore"](root, backup, path)


def apply(root, backup, desired):
    before = {rel: read_optional(root / rel) for rel in desired}
    changed = {rel: data for rel, data in desired.items() if data != before[rel]}
    manifest = {"changed": [], "added": [], "removed": [], "folders": []}
    backup.mkdir()
    try:
        for rel, data in changed.items():
            original = before[rel]
            if original is None:
                manifest["added"].append(rel)
                parent = (root / rel).parent
                while not parent.exists():
                    folder = parent.relative_to(root).as_posix()
                    if folder not in manifest["folders"]:
                        manifest["folders"].append(folder)
                    parent = parent.parent
            else:
                saved = backup / rel
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_bytes(original)
                manifest["removed" if data is None else "changed"].append(rel)
        write_atomic(backup / "manifest.json", json.dumps(manifest, indent=1).encode("utf-8"))
    except Exception:
        shutil.rmtree(backup)
        raise
    try:
        for rel, data in changed.items():
            dst = root / rel
            if data is None:
                dst.unlink()
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                write_atomic(dst, data)
    except OSError:
        restore(root, backup)
        raise
    print(f"applied the returning boomerang; {len(changed)} files changed, backup in {backup}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--no-cfg", action="store_true")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--check", action="store_true")
    operation.add_argument("--restore", action="store_true")
    args = parser.parse_args()
    root = args.folder.resolve()
    if any(part.lower() == "steamapps" for part in root.parts) and not args.force:
        raise ValueError("this is a Steam folder; work on a copy, or add --force")
    backup = root / BACKUP
    if args.restore:
        return restore(root, backup, no_cfg=args.no_cfg)
    if backup.exists() and not args.check:
        raise ValueError("already applied; run --restore first")
    desired = desired_files(root)
    if not args.no_cfg or not args.check:
        cfg = plan_cfg(root, managed=args.no_cfg)
        if not args.no_cfg:
            desired[cfg[0]] = cfg[1]
    if args.check:
        done = all(read_optional(root / rel) == data for rel, data in desired.items())
        print("Returning boomerang: " + ("applied" if done else "not applied"))
        return 0 if done else 1
    apply(root, backup, desired)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"apply_fix: {error}")
