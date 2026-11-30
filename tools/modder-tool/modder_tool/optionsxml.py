"""The Renderer entry of the game's options screen: the OptionRenderer field in data\\options.xml, which
rendererOption's Vulkan choice needs (docs/bug-fixes.md, "rendererOption").

The field goes in the Graphics Options group, right after the Anti-alias Quality field (OptionGrfxAAQuality), else at
the end of that group's first section; in the file's own indentation, line ends and encoding. It is removed as it was
added, field by field, so another field in the same file (the options-menu pack's OptionDisplayedRange) stays,
whichever was added first.
"""
import re
from xml.etree import ElementTree

REL = "data/options.xml"
NAME = "OptionRenderer"
AFTER = "OptionGrfxAAQuality"
TOOLTIP = ("Vulkan draws the game through DXVK (the dxvk folder): usually more frames per second. Takes effect when "
           "the game starts again.")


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


def block(indent, newline):
    inner = indent + ("\t" if "\t" in indent or not indent else "    ")
    lines = [f"{indent}<field>", f"{inner}DropDown", f"{inner}<name>{NAME}</name>", f"{inner}<label>Renderer</label>",
             f"{inner}<value>DirectX 9</value>", f"{inner}<value>Vulkan (DXVK)</value>",
             f"{inner}<tooltip>{TOOLTIP}</tooltip>", f"{indent}</field>"]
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


def add(text):
    """(options.xml with the Renderer field, where it went). Raises NotTheGames."""
    _check_game_file(text)
    newline = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"<name>\s*%s\s*</name>" % AFTER, text, re.I)
    if m is not None:
        end = text.index("</field>", m.end()) + len("</field>")
        start = text.rfind("\n", 0, text.rfind("<field>", 0, m.start())) + 1
        indent = re.match(r"[ \t]*", text[start:]).group(0)
        eol = text.index("\n", end) + 1
        where = "after Anti-alias Quality (Graphics Options)"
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
    out = text[:eol] + block(indent, newline) + text[eol:]
    root = ElementTree.fromstring(out.encode("utf-8"))
    if [(n.text or "").strip() for n in root.iter("name")].count(NAME) != 1:
        raise NotTheGames("the Renderer entry could not be added cleanly")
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
