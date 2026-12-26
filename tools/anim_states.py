"""Every animation a unit of our packs needs, mode by mode, against the ones its anim file has.

    python -I tools/anim_states.py                  checks every pack; exit code 1 and what is missing (check.py runs it)
    python -I tools/anim_states.py --card UNIT      the unit's card: a row per state, a column per mode, and its clips
    python -I tools/anim_states.py --blank A B      an empty card for a new unit with the modes A and B
    python -I tools/anim_states.py --files ANIMFILE TACTICS [--art FOLDER]   the card of any unit, such as one of the mod's

Which states there are, when the game starts each one and where it takes the name of the animation from is in
docs/unit-animations.md. A pack with a unit says so in its pack.json:

    "animations": [{"unit": "Fahrpanzer", "animfile": "art/.../Fahrpanzer.xml", "tactics": "data/tactics/fahrpanzer.tactics",
                    "not_needed": {"Bombard walk": "it cannot move in this mode"}}]

- "animfile", "tactics": files of the pack, or null when the unit keeps the mod's own (then its names are not checked).
- "not_needed": a state ("<mode> <state>", as the card names them) that this unit does without, and why. The reason is
  printed with the card. A line that is no longer true fails too, so the list never grows stale.

What it looks for:
- each mode's idle, bored, walk, jog, run and death, by the tactic's tags or the game's own names;
- each mode's celebration. The game asks for `Cheer` in every mode; with the key modeCheer, for `<Mode>_cheer` first. A mode
  the unit changes to with an animation (<transition> with <anim>) is another posture, so it needs its own, unless its idle
  is the plain `Idle`, whose celebration is `Cheer`;
- the attack and the reload of each action of the mode, and the change to another mode;
- the same animation in every model hung on it (<attach>): one that lacks it does not follow. A model with one animation
  only (a hat, a puff of smoke) keeps it and is left out;
- an animation written twice: the game keeps only the last one;
- the speed: a unit with the mode Limber goes slower in any mode it is deployed in (<speedmodifier>; none counts as 1).
  The game multiplies it in when the unit changes to the mode, so the first mode of the file, which it is born in, must have 1.
"""
import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKS = ROOT / "wol-fixes"
# state: the tactic's tag and the name the game uses when the tactic has none (its built-in table, docs/unit-animations.md)
TAGS = [("idle", "idleanim", "Idle"), ("bored", "boredanim", "Bored"), ("walk", "walkanim", "Walk"), ("jog", "joganim", "Jog"),
        ("run", "runanim", "Run"), ("death", "deathanim", "Death")]
ORDER = ["death", "change to", "attack", "reload", "aim idle", "aim bored", "walk", "jog", "run", "cheer", "bored", "idle"]


def text_of(path):
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig", errors="replace")


def tree_of(path):
    # the game's reader takes files that are no strict XML (a comment with --, a tag named by a number): only what breaks here
    text = re.sub(r"<!--.*?-->", "", text_of(path), flags=re.S)
    return ET.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", text))


def word(node, tag):
    found = node.find(tag)
    return (found.text or "").strip() if found is not None else ""


class Tactics:
    """The modes of a .tactics file: {mode: [(state, animation)]}."""

    def __init__(self, path):
        root = tree_of(path)
        actions = {word(a, "name"): a for a in root.findall("action")}
        self.modes, self.postures, self.speed = {}, set(), {}         # speed: the share of the unit's own in each mode
        for t in root.findall("tactic"):
            mode = (t.text or "").strip().split()[0]
            states = [(state, word(t, tag) or name) for state, tag, name in TAGS]
            self.speed[mode] = float(word(t, "speedmodifier") or 1)
            for ref in t.findall("action"):
                a = actions.get((ref.text or "").strip())
                if a is None or word(a, "active") == "0":
                    continue
                name = word(a, "name")
                for state, tag in (("attack", "anim"), ("reload", "reloadanim"), ("aim idle", "idleanim"), ("aim bored", "boredanim")):
                    if word(a, tag):
                        states.append((f"{state} ({name})", word(a, tag)))
            for change in t.findall("transition"):
                if word(change, "anim"):
                    states.append((f"change to {word(change, 'tactic')}", word(change, "anim")))
                    self.postures |= {mode, word(change, "tactic")}
            self.modes[mode] = states
        for mode, states in self.modes.items():
            plain = dict(states)["idle"].lower() == "idle"
            states.append(("cheer", f"{mode}_cheer" if mode in self.postures and not plain else "Cheer"))
            states.sort(key=lambda s: next((i for i, k in enumerate(ORDER) if s[0].startswith(k)), 0))


class AnimFile:
    """An anim file: {animation in lower case: its clips}, and what is hung on each one."""

    def __init__(self, path, art=None, seen=()):
        self.path, self.problems = path, []
        self.read(tree_of(path), art, seen)

    def read(self, root, art, seen):
        self.anims, self.names, self.hung = {}, {}, {}
        for a in root.findall("anim"):
            name = (a.text or "").strip()
            if name.lower() in self.anims:
                self.problems.append(f"{name} is written twice: the game keeps only the last one")
            self.anims[name.lower()] = [(f.text or "").strip() for f in a.iter("file")]
            self.names[name.lower()] = name
            self.hung[name.lower()] = [x.get("a") for x in a.findall("attach")]
        self.models = {}
        for x in root.findall("attachment"):
            name, include = (x.text or "").strip(), word(x, "include")
            if include:
                path = find_art(art, self.path, include)
                self.models[name] = AnimFile(path, art, (*seen, path)) if path is not None and path not in seen else None
            else:
                inner = AnimFile.__new__(AnimFile)
                inner.path, inner.problems = self.path, []
                inner.read(x, art, seen)
                self.models[name] = inner
        # hung on a component: there in every animation that shows it
        self.always = {x.get("a") for c in root.findall("component") for x in c.iter("attach")}

    def lacking(self, name):
        """The models hung on the animation `name` that have no such animation of their own."""
        out = []
        for model in [*self.hung.get(name.lower(), []), *sorted(self.always)]:
            f = self.models.get(model)
            if f is None:
                continue
            if name.lower() not in f.anims:
                if len(f.anims) > 1:        # a hat or a puff of smoke has one animation and keeps it
                    out.append(model)
            else:
                out += [f"{model} > {m}" for m in f.lacking(name)]
        return out


def find_art(art, path, include):
    """An <include> of an anim file, looked for in the pack's (or the mod's) art folder; None when it is not there."""
    base = art
    if base is None:
        parts = [p.lower() for p in path.parts]
        base = pathlib.Path(*path.parts[:len(parts) - parts[::-1].index("art")])
    wanted = base / include.replace("\\", "/")
    return next((p for p in (wanted, wanted.with_suffix(".xml")) if p.is_file()), None)


class Unit:
    def __init__(self, name, animfile, tactics, reasons=None, art=None):
        self.name, self.reasons = name, reasons or {}
        self.tactics, self.file = Tactics(tactics), AnimFile(animfile, art)

    def rows(self):
        """(mode, state, animation, "ok" / "missing" / the reason, what lacks it)"""
        for mode, states in self.tactics.modes.items():
            for state, anim in states:
                key = f"{mode} {state}"
                there = anim.lower() in self.file.anims
                lacking = self.file.lacking(anim) if there else []
                verdict = "ok" if there and not lacking else self.reasons.get(key) or "missing"
                yield mode, state, anim, verdict, lacking

    def problems(self):
        out, used = list(self.file.problems), set()
        for _name, f in self.file.models.items():
            out += [f"{f.path.name}: {p}" for p in f.problems] if f is not None else []
        for mode, state, anim, verdict, lacking in self.rows():
            key = f"{mode} {state}"
            if verdict == "ok":
                if key in self.reasons:
                    out.append(f"\"{key}\" is in not_needed, but {anim} is there: take it out")
            elif verdict == "missing":
                what = f"the model {', '.join(lacking)} hung on it has no {anim}" if lacking else f"no {anim} in {self.file.path.name}"
                out.append(f"{key}: {what}")
            used.add(key)
        out += [f"\"{k}\" in not_needed is no state of its modes" for k in self.reasons if k not in used]
        speed = self.tactics.speed
        out += [f"{mode} goes at {speed[mode]:g} of its speed and Limber at {speed['Limber']:g}: deployed, it must be the slower one"
                for mode in speed if "Limber" in speed and mode in self.tactics.postures - {"Limber"} and speed[mode] >= speed["Limber"]]
        born = next(iter(speed), None)
        if "Limber" in speed and speed[born] != 1:
            out.append(f"it is born in {born}, whose speed of {speed[born]:g} counts only from its first change of mode: put Limber first")
        return out

    def card(self):
        modes = list(self.tactics.modes)
        cells, order = {}, []
        for mode, state, anim, verdict, _l in self.rows():
            clips = len(self.file.anims.get(anim.lower(), []))
            note = {"ok": f" ({clips})" if clips > 1 else "", "missing": " MISSING"}.get(verdict, f" - {verdict}")
            cells[state, mode] = f"`{anim}`{note}"
            if state not in order:
                order.append(state)
        lines = [f"**{self.name}**", "", "| State | " + " | ".join(modes) + " |", "|---" * (len(modes) + 1) + "|"]
        order.sort(key=lambda s: next((i for i, k in enumerate(ORDER) if s.startswith(k)), 0))
        return "\n".join(lines + [f"| {s} | " + " | ".join(cells.get((s, m), "") for m in modes) + " |" for s in order])


def blank(modes):
    lines = ["| State | " + " | ".join(modes) + " |", "|---" * (len(modes) + 1) + "|"]
    for state in ORDER:
        if state.startswith("aim") or (state == "change to" and len(modes) < 2):
            continue
        lines.append(f"| {state}{' the other' if state == 'change to' else ''} | " + " | ".join("" for _ in modes) + " |")
    return "\n".join(lines)


def units():
    """(pack, unit or None, problem or None) of every pack that has a unit's anim file or a .tactics file."""
    for pack in sorted(PACKS.iterdir()):
        files = pack / "files"
        if not (pack / "pack.json").is_file() or not files.is_dir():
            continue
        entries = json.loads((pack / "pack.json").read_text(encoding="utf-8")).get("animations")
        tactics = {p.relative_to(files).as_posix() for p in files.rglob("*.tactics")}
        if entries is None:
            if tactics:
                yield pack.name, None, f"pack.json has no \"animations\" for {', '.join(sorted(tactics))}"
            continue
        named = set()
        for e in entries:
            named.add(e.get("tactics"))
            if not e.get("animfile") or not e.get("tactics"):
                continue
            absent = [e[k] for k in ("animfile", "tactics") if not (files / e[k]).is_file()]
            if absent:
                yield pack.name, None, f"{e['unit']}: {', '.join(absent)} is not in the pack"
            else:
                yield pack.name, Unit(e["unit"], files / e["animfile"], files / e["tactics"], e.get("not_needed")), None
        for left in sorted(tactics - named):
            yield pack.name, None, f"{left} is in no entry of \"animations\""


def main(argv):
    ap = argparse.ArgumentParser(description="The animations of our units, mode by mode.")
    ap.add_argument("--card", metavar="UNIT", help="the card of a unit of our packs (all: every one)")
    ap.add_argument("--blank", nargs="+", metavar="MODE", help="an empty card for a new unit")
    ap.add_argument("--files", nargs=2, metavar=("ANIMFILE", "TACTICS"), help="the card of any unit")
    ap.add_argument("--art", type=pathlib.Path, help="with --files: the art folder its <include> lines start at")
    args = ap.parse_args(argv)
    if args.blank:
        print(blank(args.blank))
        return 0
    if args.files:
        unit = Unit(pathlib.Path(args.files[0]).stem, *map(pathlib.Path, args.files), art=args.art)
        print(unit.card() + "\n\n" + "\n".join(unit.problems()))
        return 0
    failed = count = 0
    for pack, unit, problem in units():
        if args.card:
            if unit is not None and args.card.lower() in ("all", unit.name.lower()):
                print(unit.card() + "\n")
                count += 1
            continue
        count += unit is not None
        for p in [problem] if unit is None else unit.problems():
            failed += 1
            print(f"{pack}: {p}" if unit is None else f"{pack}, {unit.name}: {p}")
    if args.card:
        return 0 if count else f"no unit {args.card} in the packs"
    print(f"anim_states: {count} units, {failed} problems" + (" (docs/unit-animations.md says when each one plays)" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
