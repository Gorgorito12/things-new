"""The keys the Options tab offers: catalog.json, written by ../make_catalog.py from the repository's sources.

The program carries one (the bundled catalog). The repository at a release's tag also holds one: when that one is
newer, the program uses it (after its SHA-256 matched packs-index.json), so an older program shows the keys of a newer
DLL. Every entry is normalised here, so a newer catalog with fields this program does not know, or without some
it expects, cannot break the window: an entry without a key is dropped, a missing field gets its default.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DEFAULTS = {"group": "Other", "summary": "", "description": "", "example": [], "recommended": False,
            "recommended_args": None, "dinput8_only": False, "simulation": None, "guide": "", "perf": "",
            "aliases": [], "needs": []}
NEED_KINDS = {"pack", "art", "options-field", "dxvk", "manual"}


def normalise(e):
    if not isinstance(e, dict) or not isinstance(e.get("key"), str) or not e["key"].strip() or \
            " " in e["key"].strip():
        return None
    out = dict(DEFAULTS)
    out.update({k: v for k, v in e.items() if k in DEFAULTS or k == "key"})
    out["key"] = out["key"].strip()
    for k in ("group", "summary", "description"):
        out[k] = str(out[k] or DEFAULTS[k])
    if not isinstance(out["example"], list):
        out["example"] = [str(out["example"])]
    out["example"] = [str(x) for x in out["example"]]
    if not isinstance(out["aliases"], list):
        out["aliases"] = []
    if out["recommended_args"] is not None:
        out["recommended_args"] = str(out["recommended_args"])
    out["recommended"] = bool(out["recommended"])
    for k in ("guide", "perf"):  # a page of docs/, "bug-fixes.md#menuoptions"; anything else is no link
        v = out[k]
        page = v.split("#")[0] if isinstance(v, str) else ""
        ok = isinstance(v, str) and ".md#" in v and "/" not in page and ".." not in v and \
            v.endswith(tuple("abcdefghijklmnopqrstuvwxyz0123456789-_"))
        out[k] = v if ok else ""
    out["needs"] = [n for n in out["needs"] if isinstance(n, dict) and n.get("kind") in NEED_KINDS] \
        if isinstance(out["needs"], list) else []
    if not out["summary"]:
        out["summary"] = out["description"][:170] or out["key"]
    return out


class Catalog:
    def __init__(self, data, origin="bundled"):
        self.data = data
        self.origin = origin
        self.version = str(data.get("version") or "0.0.0")
        seen, keys = set(), []
        for e in data.get("keys", []) if isinstance(data.get("keys"), list) else []:
            n = normalise(e)
            if n and n["key"].lower() not in seen:
                seen.add(n["key"].lower())
                keys.append(n)
        self.keys = keys
        groups = [g for g in data.get("groups", []) if isinstance(g, str)] if isinstance(data.get("groups"), list) \
            else []
        for e in keys:
            if e["group"] not in groups:
                groups.append(e["group"])
        self.groups = [g for g in groups if any(e["group"] == g for e in keys)] or ["Other"]
        self.by_key = {e["key"].lower(): e for e in self.keys}
        for e in self.keys:
            for alias in e.get("aliases", []):
                self.by_key.setdefault(str(alias).lower(), e)

    @classmethod
    def load(cls, path=None, origin="bundled"):
        return cls(json.loads(pathlib.Path(path or HERE / "catalog.json").read_text(encoding="utf-8")), origin)

    def group(self, name):
        return [e for e in self.keys if e["group"] == name]

    def recommended(self):
        return [e for e in self.keys if e.get("recommended")]

    def get(self, key):
        return self.by_key.get(key.lower())


BUNDLED_VERSION = Catalog.load().version  # the program's own version
