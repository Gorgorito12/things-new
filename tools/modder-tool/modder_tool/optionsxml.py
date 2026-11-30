"""The entries of the game's options screen that keys need, as fields of data\\options.xml (docs/bug-fixes.md,
"rendererOption" and "menuOptions"): OptionRenderer for rendererOption, and OptionBufferedReads, OptionFastVertexFill
and OptionFastLastInLine for the keys a menuOptions line names (displayedRange's check box is the options-menu pack's).

A field goes in the Graphics Options group, after the first field of its "after" list that the file has (Anti-alias
Quality at the latest), else at the end of that group's first section; in the file's own indentation, line ends and
encoding. It is removed as it was added, field by field, so another field in the same file (the options-menu pack's
OptionDisplayedRange) stays, whichever came first.
"""
import re
from xml.etree import ElementTree

REL = "data/options.xml"
NAME = "OptionRenderer"
AFTER = "OptionGrfxAAQuality"
TOOLTIP = ("Vulkan draws the game through DXVK (the dxvk folder): usually more frames per second. Takes effect when "
           "the game starts again.")


def _dropdown(label, tooltip, values=("Off", "On")):
    return {"label": label, "values": list(values), "tooltip": tooltip}


FIELDS = {
    "OptionRenderer": dict(_dropdown("Renderer", TOOLTIP, ("DirectX 9", "Vulkan (DXVK)")),
                           after=["OptionGrfxAAQuality"]),
    "OptionBufferedReads": dict(_dropdown("Buffered file reads", "Reads the game's files through a buffer instead of "
                                          "many tiny reads: faster loading, shorter stutters. Takes effect when the "
                                          "game starts again."),
                                after=["OptionRenderer", "OptionGrfxAAQuality"]),
    "OptionFastVertexFill": dict(_dropdown("Fast flag drawing", "Draws the waving flags without reading back from "
                                           "video memory: more frames per second with flags on screen. Takes effect "
                                           "when the game starts again."),
                                 after=["OptionBufferedReads", "OptionRenderer", "OptionGrfxAAQuality"]),
    "OptionFastLastInLine": dict(_dropdown("No freeze on shipments", "Removes the short freeze after each home city "
                                           "shipment. Takes effect when the game starts again."),
                                 after=["OptionFastVertexFill", "OptionBufferedReads", "OptionRenderer",
                                        "OptionGrfxAAQuality"]),
}
# menuOptions: the field of each key it may name (displayedRange's is the options-menu pack's, on another page)
MENU_FIELDS = {"bufferedfilereads": "OptionBufferedReads", "fastvertexfill": "OptionFastVertexFill",
               "fastlastinline": "OptionFastLastInLine"}
SHOWN = {"OptionGrfxAAQuality": "Anti-alias Quality", "OptionRenderer": "Renderer",
         "OptionBufferedReads": "Buffered file reads", "OptionFastVertexFill": "Fast flag drawing"}
LABELS = {"OptionRenderer": "the Renderer entry", "OptionBufferedReads": "the Buffered file reads entry",
          "OptionFastVertexFill": "the Fast flag drawing entry", "OptionFastLastInLine": "the No freeze on shipments entry"}


class NotTheGames(Exception):
    """options.xml is missing, or is not the game's (no Graphics Options group with its fields)."""


def read(path):
    raw = path.read_bytes()
    if raw[:2] == b"\xff\xfe":
        return raw[2:].decode("utf-16-le"), "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8"), "utf-8-sig"
    return raw.decode("utf-8"), "utf-8"


def encode(text, encoding):
    if encoding == "utf-16":
        return b"\xff\xfe" + text.encode("utf-16-le")
    if encoding == "utf-8-sig":
        return b"\xef\xbb\xbf" + text.encode("utf-8")
    return text.encode("utf-8")


def has_field(text, name=NAME):
    return re.search(r"<name>\s*%s\s*</name>" % re.escape(name), text, re.I) is not None


def block(indent, newline, name=NAME):
    f = FIELDS[name]
    inner = indent + ("\t" if "\t" in indent or not indent else "    ")
    lines = [f"{indent}<field>", f"{inner}DropDown", f"{inner}<name>{name}</name>", f"{inner}<label>{f['label']}</label>"]
    lines += [f"{inner}<value>{v}</value>" for v in f["values"]]
    lines += [f"{inner}<tooltip>{f['tooltip']}</tooltip>", f"{indent}</field>"]
    return newline.join(lines) + newline


def _check_game_file(text):
    try:
        root = ElementTree.fromstring(text.encode("utf-8"))
    except ElementTree.ParseError as e:
        raise NotTheGames(f"data\\options.xml is not valid XML ({e})") from None
    groups = root.findall(".//group")
    graphics = [g for g in groups if "graphics" in (g.text or "").lower() or g.find(".//name") is not None
                and any((n.text or "").strip().startswith("OptionGrfx") for n in g.iter("name"))]
    if not groups or not graphics:
        raise NotTheGames("data\\options.xml does not look like the game's: it has no Graphics Options group")


def add(text, name=NAME):
    """(options.xml with the field `name`, where it went). Raises NotTheGames."""
    _check_game_file(text)
    newline = "\r\n" if "\r\n" in text else "\n"
    m = None
    for after in FIELDS[name]["after"]:
        m = re.search(r"<name>\s*%s\s*</name>" % after, text, re.I)
        if m is not None:
            break
    if m is not None:
        end = text.index("</field>", m.end()) + len("</field>")
        start = text.rfind("\n", 0, text.rfind("<field>", 0, m.start())) + 1
        indent = re.match(r"[ \t]*", text[start:]).group(0)
        eol = text.index("\n", end) + 1
        where = f"after {SHOWN.get(after, after)} (Graphics Options)"
    else:
        g = re.search(r"<group>\s*\$\$\d+\$\$Graphics", text) or re.search(r"<group>[^<]*Graphics", text, re.I)
        if g is None:
            raise NotTheGames("data\\options.xml does not look like the game's: no Graphics Options group to put "
                              "the Renderer entry in")
        section = text.find("</section>", g.end())
        eol = text.rfind("\n", 0, section) + 1
        first = text.rfind("<field>", g.end(), section)
        line = text.rfind("\n", 0, first) + 1
        indent = re.match(r"[ \t]*", text[line:]).group(0) if first >= 0 else "\t\t\t"
        where = "at the end of Graphics Options' first section"
    out = text[:eol] + block(indent, newline, name) + text[eol:]
    root = ElementTree.fromstring(out.encode("utf-8"))
    if [(n.text or "").strip() for n in root.iter("name")].count(name) != 1:
        raise NotTheGames(f"{LABELS[name]} could not be added cleanly")
    return out, where


def remove(text, name=NAME):
    """options.xml without the field `name` (the whole <field> block, its lines and line ends), or None when the
    file has no such field."""
    m = re.search(r"<name>\s*%s\s*</name>" % re.escape(name), text, re.I)
    if m is None:
        return None
    start_tag = text.rfind("<field>", 0, m.start())
    end = text.index("</field>", m.end()) + len("</field>")
    start = text.rfind("\n", 0, start_tag) + 1
    nl = text.find("\n", end)
    stop = len(text) if nl < 0 else nl + 1
    return text[:start] + text[stop:]
