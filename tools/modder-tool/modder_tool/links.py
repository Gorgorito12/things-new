"""The pages the program links to, on GitHub at the release's tag (the tag the packs and the key list come from, so a
page always matches what the program shows): the guides of the keys, the pack folders, their README and MANUAL.md.

The tag is fetch.Source.tag; with no release (a run from the source code, a zip), the program's own version, which is
the tag it is released with.
"""
import urllib.parse

from . import fetch

REPO_URL = "https://github.com/" + fetch.REPO


def tag_for(source, version):
    return source.tag if source is not None and getattr(source, "tag", None) else version


def _q(path):
    return urllib.parse.quote(path, safe="/#")


def doc(tag, guide):
    """A key's section: guide is "bug-fixes.md#menuoptions" (catalog.json "guide" or "perf")."""
    return f"{REPO_URL}/blob/{_q(tag)}/docs/{_q(guide)}" if guide else ""


def pack_page(tag, pack):
    return f"{REPO_URL}/tree/{_q(tag)}/wol-fixes/{_q(pack)}"


def pack_file(tag, pack, rel):
    return f"{REPO_URL}/blob/{_q(tag)}/wol-fixes/{_q(pack)}/{_q(rel)}" if rel else ""


def release_page(tag):
    """A release's page (its notes and assets)."""
    return f"{REPO_URL}/releases/tag/{_q(tag)}"
