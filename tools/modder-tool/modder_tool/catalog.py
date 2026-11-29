"""The keys the Options tab offers: catalog.json, written by ../make_catalog.py from the repository's sources."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


class Catalog:
    def __init__(self, data):
        self.data = data
        self.version = data.get("version")
        self.groups = data.get("groups", [])
        self.keys = data.get("keys", [])
        self.by_key = {e["key"].lower(): e for e in self.keys}
        for e in self.keys:
            for alias in e.get("aliases", []):
                self.by_key.setdefault(alias.lower(), e)

    @classmethod
    def load(cls, path=None):
        return cls(json.loads(pathlib.Path(path or HERE / "catalog.json").read_text(encoding="utf-8")))

    def group(self, name):
        return [e for e in self.keys if e["group"] == name]

    def recommended(self):
        return [e for e in self.keys if e.get("recommended")]

    def get(self, key):
        return self.by_key.get(key.lower())
