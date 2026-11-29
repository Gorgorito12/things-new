"""Writes modder_tool/catalog.json: every key of the DLL, with its group, its description and its example arguments.

    python -I tools/modder-tool/make_catalog.py [--check]

Sources (all in this repository):
- examples/Startup/uhc.cfg: each key's comment (the lines above it in its paragraph) and the example line;
- src/features.h, kHandledKeys: the full list of keys; the run fails if one of them is neither in the example cfg
  nor a known exception (EXCLUDED, ALIASES);
- docs/modding-guide.md and docs/bug-fixes.md: the group of each key, from the table of its theme;
- CMakeLists.txt: the version.
--check compares with the catalog.json on disk and fails when it is out of date.

Known exceptions of the example cfg, handled here:
- several keys under one comment (rofFix, stunMovingTargetFix, ...): each gets the shared comment;
- the titles (# --- Paths ---): only a fallback group, since one title (New keys) holds most keys;
- a key on several lines (dodgeChance): one entry, every line kept as an example;
- the arguments of the example lines are examples, not defaults: they are kept as "example", and an
  Options tab line starts with no arguments.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent / "modder_tool" / "catalog.json"

# Keys for measuring, documented only in docs/performance.md: never offered.
EXCLUDED = {"perfstats", "perfautoexec", "perfexecfile", "perffilelog", "progresspiedemo"}
# Second names of a key: read by the DLL, offered under the main name.
ALIASES = {"enabletechrenameeffect": "techRenameEffect"}
# The Options tab's "Recommended" button: local performance keys that change no game rule.
RECOMMENDED = {"bufferedFileReads": "64", "fastVertexFill": "", "fastLastInLine": "", "modelCacheLimit": "0"}
# Keys that only the dinput8.dll build reads.
DINPUT8_ONLY = {"preloaddll"}
# The Options tab shows these in a group of their own.
OWN_GROUPS = {"rendereroption": "Vulkan", "modelcachelimit": "Performance"}  # the preset sits together
GROUP_ORDER = ["Recommended", "Performance", "Vulkan", "Bug fixes", "Game files and startup",
               "Population, decks and limits", "New data and scripting", "Civs", "Healing and hit points", "Combat",
               "Gathering and farms", "Buildings and training", "Techs and transforms", "Interface"]
TITLE_GROUPS = {"Paths": "Game files and startup", "Limits": "Population, decks and limits",
                "Home city, politicians and revolutions": "Civs", "Units": "Combat"}


def handled_keys():
    src = (ROOT / "src" / "features.h").read_text(encoding="utf-8")
    m = re.search(r"kHandledKeys\[\]\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        sys.exit("make_catalog: no kHandledKeys in src/features.h")
    return re.findall(r'"([^"]+)"', m.group(1))


def version():
    m = re.search(r"project\(UHC VERSION (\d+\.\d+\.\d+)", (ROOT / "CMakeLists.txt").read_text(encoding="utf-8"))
    return m.group(1) if m else "0.0.0"


def themes():
    """{lowercase key: (group, guide file, anchor)} from the theme tables of the two guides."""
    out = {}
    for name in ("modding-guide.md", "bug-fixes.md"):
        top = theme = None
        for line in (ROOT / "docs" / name).read_text(encoding="utf-8").splitlines():
            m = re.match(r"^## (.+)", line)
            if m:
                top, theme = m.group(1).strip(), None
            m = re.match(r"^### (.+)", line)
            if m:
                theme = m.group(1).strip()
            m = re.match(r"^\|\s*(\[[^|]*)\|", line)
            if not m or not top:
                continue
            cell = m.group(1)
            anchor = re.search(r"\]\(([^)]*)\)", cell)
            if name == "bug-fixes.md":
                group = "Performance" if top == "Performance" else "Bug fixes"
            elif theme:
                group = theme
            else:
                continue
            for key in re.findall(r"`([A-Za-z0-9]+)`", cell):
                out.setdefault(key.lower(), (group, name, anchor.group(1) if anchor else ""))
    return out


def first_sentence(text, limit=170):
    """The first sentence (a full stop followed by a space ends it), cut at a word near `limit` characters."""
    s = re.split(r"(?<=[.!?])\s+(?=[A-Z<\"(])", text.strip(), maxsplit=1)[0]
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return s if s.endswith((".", "!", "?", "...")) else s + "."


def simulation(text):
    t = text.lower()
    if re.search(r"every player needs|changes the simulation|changes combat|changes the data", t):
        return True
    if re.search(r"local only|display only|does not change the simulation|players may set it differently|"
                 r"no effect on the game|changes nothing in the game", t):
        return False
    return None


def parse_cfg(keys):
    """{lowercase key: {...}} from the example cfg."""
    lines = (ROOT / "examples" / "Startup" / "uhc.cfg").read_text(encoding="utf-8").splitlines()
    out, title, comment, last_was_key = {}, None, [], False
    exceptions = {"shared": [], "repeated": [], "titles": []}
    for n, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s:
            comment, last_was_key = [], False
            continue
        m = re.match(r"^# --- (.+?) -+$", s)
        if m:
            title, comment = m.group(1), []
            exceptions["titles"].append(title)
            continue
        active = not s.startswith("#")
        body = s if active else s[1:]
        first = body.split()[0].split("=")[0] if body.split() else ""
        is_key = first.lower() in keys and (active or not s.startswith("# "))
        if not is_key:
            if last_was_key:  # a comment after a key line, in the same paragraph: the next key's own
                comment = []
            comment.append(s.lstrip("#").strip())
            last_was_key = False
            continue
        key = first.lower()
        example = body.split("//")[0].strip()[len(first):].strip()
        text = " ".join(comment).strip()
        if key in out:
            out[key]["examples"].append(example)
            exceptions["repeated"].append(out[key]["key"])
        else:
            out[key] = {"key": first, "description": text, "examples": [example], "title": title, "line": n,
                        "example_active": active}
            if last_was_key:
                exceptions["shared"].append(first)
        last_was_key = True
    return out, exceptions


def build():
    keys = handled_keys()
    cfg, exceptions = parse_cfg(set(keys))
    groups = themes()
    missing = [k for k in keys if k not in cfg and k not in EXCLUDED and k not in ALIASES]
    if missing:
        sys.exit(f"make_catalog: keys of kHandledKeys missing from examples/Startup/uhc.cfg: {', '.join(missing)}")
    entries = []
    for k in keys:
        if k in EXCLUDED or k in ALIASES:
            continue
        c = cfg[k]
        group, guide, anchor = groups.get(k, (None, None, ""))
        group = OWN_GROUPS.get(k) or group or TITLE_GROUPS.get(c["title"], "Other")
        text = c["description"]
        entries.append({
            "key": c["key"],
            "group": group,
            "summary": first_sentence(text) if text else "",
            "description": text,
            "example": [e for e in c["examples"] if e],
            "recommended": c["key"] in RECOMMENDED,
            "recommended_args": RECOMMENDED.get(c["key"]),
            "dinput8_only": k in DINPUT8_ONLY,
            "simulation": simulation(text),
            "guide": (guide + anchor) if guide and anchor.startswith("#") else (anchor or ""),
            "aliases": [a for a, main in ALIASES.items() if main.lower() == k],
        })
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    entries.sort(key=lambda e: (order.get(e["group"], 99), e["group"]))
    stats = {
        "handled_keys": len(keys),
        "in_catalog": len(entries),
        "excluded": sorted(EXCLUDED),
        "aliases": ALIASES,
        "shared_comments": exceptions["shared"],
        "repeated": sorted(set(exceptions["repeated"])),
        "titles": exceptions["titles"],
        "group_from_title": sorted(e["key"] for e in entries if groups.get(e["key"].lower()) is None
                                   and e["key"].lower() not in OWN_GROUPS),
        "no_description": sorted(e["key"] for e in entries if not e["description"]),
    }
    return {"version": version(), "groups": [g for g in GROUP_ORDER if any(e["group"] == g for e in entries)]
            + sorted({e["group"] for e in entries} - set(GROUP_ORDER)),
            "keys": entries, "stats": stats}


def main():
    data = build()
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            sys.exit("make_catalog: catalog.json is out of date; run tools/modder-tool/make_catalog.py")
        print("catalog.json is up to date")
        return
    OUT.write_text(text, encoding="utf-8", newline="\n")
    s = data["stats"]
    print(f"{s['in_catalog']} keys of {s['handled_keys']} ({len(s['excluded'])} excluded, {len(s['aliases'])} alias); "
          f"shared comments {len(s['shared_comments'])}, repeated {s['repeated']}, "
          f"group from a title {len(s['group_from_title'])}, no description {s['no_description']}")


if __name__ == "__main__":
    main()
