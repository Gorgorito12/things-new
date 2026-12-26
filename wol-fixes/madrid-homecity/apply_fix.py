"""The Spanish home city, from Seville to Madrid (test version of request #156). Only the Spanish civilization
changes: the new models are files of their own and only data\\homecityspanish.xml names them, so every civ that
shares Seville's cameras, props or buildings keeps them.

    python apply_fix.py <WoL folder>              apply (a backup of every file it changes goes to
                                                  <WoL folder>\\madrid-homecity-backup\\ first)
    python apply_fix.py <WoL folder> --check      say what is applied, change nothing
    python apply_fix.py <WoL folder> --restore    put the backed-up files back, byte for byte, and delete the
                                                  files it added
    (a folder under steamapps is refused unless --force is given)

Files it adds: art\\homecity\\WoL\\Spanish\\ (the models, their textures, the scene files and the cameras).
Files it changes: data\\homecityspanish.xml (the city's scene, walkable mesh, buildings and cameras, and what the
player can unlock), data\\homecityprops.xml (seven new props) and the string tables (the city's name and the six
new strings, 690970 to 690975, English).
"""
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = HERE / "files"
BACKUP = "madrid-homecity-backup"
FOLDER = "art/homecity/WoL/Spanish"
ART = "WoL\\Spanish\\"                       # beside art\homecity
CITY, PROPS = "data/homecityspanish.xml", "data/homecityprops.xml"
TABLES = ("data/stringtabley.xml", "translations/_originals/stringtabley.xml", "translations/ES-LA/stringtabley.xml")
NAME_ID = 36890                             # the city's name: only homecityspanish.xml uses it
OLD_NAMES = ("Seville", "Sevilla")
STRINGS = {
    690970: "Rojigualda Bunting",
    690971: "The citizens show their national pride by dressing the city in red and yellow.",
    690972: "Ermita de la Virgen del Puerto",
    690973: "The left hermitage takes exposed brick walls and a dark slate roof.",
    690974: "Ermita de San Isidro",
    690975: "The right hermitage takes white walls and Spanish shingle roofs.",
}
# building in homecityspanish.xml: (the visual it must have today or None, the new visual, the new camera)
BUILDINGS = {
    "Market": ("spanish\\spanish_tradecenter.xml", "madrid_palacio"),                 # Palacio Real
    "Academy": (None, "madrid_cuartel"),                                             # Cuartel de la Montana
    "Cathedral": ("spanish\\spanish_cathedral.xml", "madrid_ermitas"),                # the two hermitages
    "ManufacturingPlant": (None, "madrid_estacion"),                                 # Estacion del Norte
    "Dock": (None, "madrid_puerta"),                                                 # Puerta de San Vicente
}
# Seville's own props and colours: they stand where its buildings were
DROP = ("Spanish_AcadProp", "Church_RiderStatueProp", "Spanish_CathProp", "Spanish_NWCTProp", "Spn_FactProp",
        "Spn_DockProp", "Spanish_NWTCTexture", "Spanish_AcademyTexture", "Spanish_ManuPlantTexture",
        "Spanish_CathedralTexture", "Spanish_DockTexture")
# (prop, building, model, name string, icon, home city level)
NEW_PROPS = (
    ("Madrid_NWTCProp01", "Market", "madrid_palacio_banderas", 690970, "homecity\\home_city_props\\icons\\bunting", 5),
    ("Madrid_AcadProp01", "Academy", "madrid_cuartel_banderas", 690970, "homecity\\home_city_props\\icons\\bunting", 5),
    ("Madrid_CathProp01", "Cathedral", "madrid_ermitas_banderas", 690970, "homecity\\home_city_props\\icons\\bunting", 5),
    ("Madrid_FactProp01", "ManufacturingPlant", "madrid_estacion_banderas", 690970, "homecity\\home_city_props\\icons\\bunting", 5),
    ("Madrid_DockProp01", "Dock", "madrid_puerta_banderas", 690970, "homecity\\home_city_props\\icons\\bunting", 5),
    ("Madrid_ErmitaPuerto", "Cathedral", "madrid_ermita_puerto", 690972, "homecity\\WoL\\Spanish\\madrid_icono_puerto", 0),
    ("Madrid_ErmitaIsidro", "Cathedral", "madrid_ermita_isidro", 690974, "homecity\\WoL\\Spanish\\madrid_icono_isidro", 0),
)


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
    head = {"utf-16": b"\xff\xfe", "utf-8-sig": b"\xef\xbb\xbf"}.get(encoding, b"")
    path.write_bytes(head + text.encode({"utf-16": "utf-16-le", "utf-8-sig": "utf-8"}.get(encoding, encoding)))


def added_files():
    """(source, relative destination) of every file the pack adds."""
    return [(src, src.relative_to(FILES).as_posix()) for src in sorted(FILES.rglob("*")) if src.is_file()]


def once(text, old, new, where):
    if text.count(old) != 1:
        sys.exit(f"apply_fix: {where}: expected {old.strip()[:80]!r} once, found it {text.count(old)} times; "
                 "nothing changed")
    return text.replace(old, new)


def edit_city(text):
    where = CITY
    text = once(text, "<visual>spanish\\spanish_homecity.xml<", f"<visual>{ART}madrid_homecity.xml<", where)
    text = once(text, "<backgroundvisual>spanish\\spanish_background.xml<",
                f"<backgroundvisual>{ART}madrid_background.xml<", where)
    text = once(text, "<pathdata>spanish\\pathable_area_object.gr2<", f"<pathdata>{ART}madrid_pathable.gr2<", where)
    for name, (old, new) in BUILDINGS.items():
        m = re.search(r"<building>\s*<name>%s</name>.*?</building>" % name, text, re.S)
        if m is None:
            sys.exit(f"apply_fix: {where} has no building {name}; nothing changed")
        block = m.group(0)
        visual = re.search(r"<file>([^<]+)</file>", block)
        if visual is None or (old and visual.group(1).lower() != old):
            sys.exit(f"apply_fix: {where}: {name} does not have WoL's own visual; nothing changed")
        block = once(block, visual.group(0), f"<file>{ART}{new}.xml</file>", f"{where}, {name}")
        for tag, camera in (("camera", new), ("widescreencamera", new + "_wide")):
            block, n = re.subn(rf"<{tag}>[^<]+<", lambda _m: f"<{tag}>{ART}{camera}.cam<", block, count=1)
            if n != 1:
                sys.exit(f"apply_fix: {where}: {name} has no <{tag}>; nothing changed")
        text = text[:m.start()] + block + text[m.end():]
    i = text.index("<obtainableprops>")
    head, tail = text[:i], text[i:]
    for row in re.findall(r"[ \t]*<prop[^>]*>[^<]+</prop>\r?\n", tail):
        if re.search(r">(%s)" % "|".join(DROP), row):
            tail = once(tail, row, "", where)
    nl = "\r\n" if "\r\n" in text else "\n"
    rows = "".join(f"\t\t<prop>{p[0]}</prop>{nl}" for p in NEW_PROPS)
    return head + once(tail, "\t</obtainableprops>", rows + "\t</obtainableprops>", where)


def edit_props(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    out = []
    for name, building, model, string, icon, level in NEW_PROPS:
        if f"<name>{name}</name>" in text:
            sys.exit(f"apply_fix: {PROPS} has a prop {name} already; nothing changed")
        out += ["\t<prop>", f"\t\t<name>{name}</name>", "\t\t<type>Object</type>",
                f"\t\t<displayname>{STRINGS[string]}</displayname>",
                f"\t\t<displaynamestringid>{string}</displaynamestringid>",
                f"\t\t<description>{STRINGS[string + 1]}</description>",
                f"\t\t<descriptionstringid>{string + 1}</descriptionstringid>",
                f"\t\t<levelprereq>{level}</levelprereq>", f"\t\t<visual>homecity\\{ART}{model}.xml</visual>",
                "\t\t<position>", "\t\t\t<bone>bone_prop</bone>", f"\t\t\t<building>{building}</building>",
                "\t\t</position>", f"\t\t<icon>{icon}</icon>", "\t</prop>"]
    i = text.find("\t<exclusiveprops>")                            # the props come first, then the exclusive groups
    if i < 0:
        sys.exit(f"apply_fix: {PROPS} has no <exclusiveprops>; nothing changed")
    return text[:i] + nl.join(out) + nl + text[i:]


def has_string(text, number):
    return re.search(rf"_locID\s*=\s*['\"]{number}['\"]", text) is not None


def edit_strings(text, rel):
    taken = [i for i in STRINGS if has_string(text, i)]
    if taken:
        sys.exit(f"apply_fix: {rel} has the string {taken[0]} already; nothing changed")
    text, n = re.subn(rf"(_locID\s*=\s*['\"]{NAME_ID}['\"][^>]*>)({'|'.join(OLD_NAMES)})<", r"\g<1>Madrid<", text)
    if n != 1:
        print(f"  {rel}: the city's name (string {NAME_ID}) is not Seville there, left as it is")
    nl = "\r\n" if "\r\n" in text else "\n"
    add = "".join(f"\t\t<String _locID='{i}'>{s}</String>{nl}" for i, s in STRINGS.items())
    marker = text.find("<!-- DON'T WRITE STRINGS DOWN HERE -->")
    i = text.rfind("\n", 0, marker) + 1 if marker >= 0 else text.rindex("\t</Language>")
    return text[:i] + add + text[i:]


def apply(root):
    backup = root / BACKUP
    if (backup / "manifest.json").exists():
        sys.exit(f"apply_fix: already applied ({backup} exists); run --restore first")
    for rel in (CITY, PROPS):
        if not (root / rel).exists():
            sys.exit(f"apply_fix: {root} has no {rel}: is this a Wars of Liberty folder?")
        if (root / (rel + ".xmb")).exists():
            sys.exit(f"apply_fix: {root / (rel + '.xmb')} exists: the game would read it instead of the edited XML")
    files = added_files()
    for _src, rel in files:
        if (root / rel).exists():
            sys.exit(f"apply_fix: {root / rel} exists already; nothing changed")
    new = []                                # every edit first, so a file that is not WoL's own stops here
    for rel, edit in ((CITY, edit_city), (PROPS, edit_props)):
        text, encoding = read_text(root / rel)
        new.append((rel, edit(text), encoding))
    for rel in TABLES:
        if (root / rel).exists():
            text, encoding = read_text(root / rel)
            new.append((rel, edit_strings(text, rel), encoding))
    backup.mkdir()
    manifest = {"changed": [], "added": []}
    for rel, _t, _e in new:
        (backup / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, backup / rel)
        manifest["changed"].append(rel)
    manifest["added"] = [rel for _src, rel in files]
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    for src, rel in files:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, root / rel)
    for rel, text, encoding in new:
        write_text(root / rel, text, encoding)
    print(f"applied: {len(files)} files added, {len(new)} files changed; backup in {backup}")


def restore(root):
    backup = root / BACKUP
    manifest_path = backup / "manifest.json"
    if not manifest_path.exists():
        sys.exit(f"apply_fix: no backup at {backup}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel in manifest["added"]:
        (root / rel).unlink(missing_ok=True)
    for rel in manifest["changed"]:
        shutil.copy2(backup / rel, root / rel)
    for folder in (root / FOLDER, (root / FOLDER).parent):       # only the folders it leaves empty
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
    shutil.rmtree(backup)
    print("restored")


def check(root):
    present = [rel for _s, rel in added_files() if (root / rel).exists()]
    print(f"files: {len(present)} of {len(added_files())} present")
    text, _ = read_text(root / CITY)
    print(f"{CITY}: {'Madrid' if ART + 'madrid_homecity.xml' in text else 'as WoL ships it'}")
    text, _ = read_text(root / PROPS)
    print(f"{PROPS}: {sum(f'<name>{p[0]}</name>' in text for p in NEW_PROPS)} of {len(NEW_PROPS)} props")
    for rel in TABLES:
        if (root / rel).exists():
            text, _ = read_text(root / rel)
            print(f"{rel}: {sum(has_string(text, i) for i in STRINGS)} of {len(STRINGS)} strings")
    print(f"backup {BACKUP}: {'yes' if (root / BACKUP / 'manifest.json').exists() else 'no'}")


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
