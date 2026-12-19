"""The search boxes of the Options and Packs tabs: pure functions, no window (tests/test_search.py).

A query is split into words; every word must match (AND). Matching ignores case and accents, and a name is also
split at its camelCase humps, so "last line" finds fastLastInLine and "LastInLine" does too. A key is found by its
name and aliases, its summary, its group, its description and the packs its "needs" name; it ranks by where its
words match: the name first, then the summary (or the group), then the description (or a pack it needs). The
catalog's order breaks ties. A query that is a key's whole name puts that key first (then a key it is an alias of).
"""
import re
import unicodedata

NAME, SUMMARY, DESCRIPTION = 100, 10, 1  # the weight of a word by the field it matches best
EXACT, EXACT_ALIAS = 10000, 5000  # the query is the whole name (or an alias): that key first

_HUMP = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def fold(text):
    """Lower case, without accents: "Économie" -> "economie"."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def split_humps(text):
    """"fastLastInLine" -> "fast Last In Line"; "AIChat" -> "AI Chat"."""
    return _HUMP.sub(" ", str(text or ""))


def tokenize(text):
    """The words of a query or a field: humps split, accents and case folded, punctuation dropped."""
    return [w for w in re.split(r"[^0-9a-z]+", fold(split_humps(text))) if w]


def _compact(text):
    """"Fast Last-In-Line" -> "fastlastinline": a name whole, for the exact match."""
    return re.sub(r"[^0-9a-z]+", "", fold(text))


def _field(*parts):
    """A field's searchable text: its words, and each part whole (so "lastinline" matches fastLastInLine too)."""
    words = []
    for p in parts:
        words += tokenize(p)
        words.append(_compact(p))
    return " ".join(w for w in words if w)


def fields(key):
    """{weight: text} of a catalog entry."""
    packs = [n.get("pack", "") for n in key.get("needs", []) if isinstance(n, dict) and n.get("kind") == "pack"]
    return [(NAME, _field(key.get("key", ""), *[str(a) for a in key.get("aliases", [])])),
            (SUMMARY, _field(key.get("summary", ""), key.get("group", ""))),
            (DESCRIPTION, _field(key.get("description", ""), *packs))]


def score(key, query):
    """0 when a word of the query matches nowhere; else the sum, over the words, of the best field each matches."""
    words = tokenize(query)
    if not words:
        return 0
    texts = fields(key)
    whole = _compact(query)
    if whole == _compact(key.get("key", "")):
        total = EXACT
    elif any(whole == _compact(a) for a in key.get("aliases", [])):
        total = EXACT_ALIAS
    else:
        total = 0
    for w in words:
        best = max((weight for weight, text in texts if w in text), default=0)
        if not best:
            return 0
        total += best
    return total


def rank(keys, query):
    """The entries of `keys` that match, best first (the catalog's order breaks ties)."""
    scored = [(score(k, query), i) for i, k in enumerate(keys)]
    return [keys[i] for s, i in sorted((-s, i) for s, i in scored if s > 0)]


def group_counts(results):
    """{group: how many results it holds}."""
    out = {}
    for k in results:
        out[k.get("group", "")] = out.get(k.get("group", ""), 0) + 1
    return out


def pack_text(name, title="", description="", keys=()):
    return _field(name, title, description, *keys)


def filter_packs(packs, query):
    """The names of the packs that match, in their order. packs: [{"name", "title", "description", "keys"}]. An empty
    query shows them all."""
    words = tokenize(query)
    out = []
    for p in packs:
        text = pack_text(p.get("name", ""), p.get("title", ""), p.get("description", ""), p.get("keys", ()))
        if all(w in text for w in words):
            out.append(p.get("name", ""))
    return out


def hidden_ticked(ticked, shown):
    """The ticked packs the search hides (they stay ticked)."""
    shown = set(shown)
    return [n for n in ticked if n not in shown]
