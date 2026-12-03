"""Fix a folder of scenarios after civs.xml changed: give every player its civ back by name.

Usage:
    python -I tools/scnremap.py <scenario folder> <new data folder> <output folder> --old-civs <old civs.xml>
        [--old-scenariocivs <old scenariocivs.xml>] [--civ-rename OLD=NEW ...]
        [--proto-rename OLD=NEW ...] [--tech-rename OLD=NEW ...] [--dry-run] [--json]

<scenario folder> is searched recursively for .age3Yscn files; any other file is skipped (and
listed). <new data folder> is the data folder the scenarios will be played with (or a game folder
that holds one): its civs.xml, its scenariocivs.xml when there is one (the key scenarioCivs numbers
those civs after civs.xml's), and, when present, protoy.xml and techtreey.xml for the checks below.
<output folder> receives a copy of every scenario at the same relative path: changed ones rewritten,
the others copied byte for byte. The input files are never written; the output folder may be
neither the input folder nor inside it (nor the reverse).

Why: a scenario saves its proto, unit-type and tech name tables, and the game re-maps them by name
when it loads, so shifted unit and tech indices are harmless. A player's civ, though, is saved as a
NUMBER (in its "BP" record, 17 bytes after the player's name): the civ's place in civs.xml when the
scenario was saved (0 is Mother Nature, the <civ> entries count from 1), and it is not re-mapped.
Inserting, removing or moving a <civ> therefore changes the civ of players in existing scenarios.
This tool reads each player's number, finds the civ NAME it had in the OLD civs.xml (--old-civs,
plus --old-scenariocivs), and writes that name's number in the NEW files.

The scenario's own civ table ("SH" records) cannot replace --old-civs: it is not the civ list by
ID. It holds one record per home city the game offered when the scenario was saved (the visible
civs, named after their home city file's civ: a civ on another civ's home city appears under that
civ's name), so it is shorter than civs.xml (TAD's campaign: 15 records for 60 civs) and players
store IDs past its end. The tool uses it only as a check: when its records do not appear in the
old civs.xml in the same order, the old civs.xml is probably not the one the scenario was saved
with (or the players were edited after the save), and the report says so.

Per scenario the report gives each player's old civ (number and name) and new civ, and whether
the player's home city file is the old civ's. Problems (exit code 1):
- a player's number outside the old civs, or its civ name missing from the new civs: the player
  is left as it is; --civ-rename OLD=NEW names the civ to use instead;
- civ table records whose name is missing from the new civs.xml: the game refuses to load the
  whole scenario. --civ-rename OLD=NEW renames them (any length);
- names of the saved proto table (only the placed units' matter) or of the saved tech table (only
  the trigger parameters' matter) missing from the new protoy.xml / techtreey.xml, and trigger
  proto parameters missing there. --proto-rename OLD=NEW: placed units of OLD become NEW (NEW
  already in the saved table: the units point at it; else the table entry is renamed, which needs
  the same length) and trigger proto parameters OLD become NEW (any length). --tech-rename OLD=NEW:
  trigger tech parameters point at NEW when the saved tech table has it, else the table entry is
  renamed (same length). The edits are tools/scnfix.py's.

--dry-run writes nothing. --json prints the report as JSON instead of text. A rename map may also
be read from a file: @FILE, one argument per line (# starts a comment).
"""
import argparse
import contextlib
import io
import json
import re
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campaigncheck  # noqa: E402
import scnfix  # noqa: E402

EXT = ".age3yscn"


def find_data(folder):
    """The folder that holds civs.xml: the folder itself or its data subfolder."""
    folder = Path(folder)
    for d in (folder, folder / "data"):
        if (d / "civs.xml").is_file():
            return d
    sys.exit(f"scnremap: no civs.xml in {folder} or {folder / 'data'}")


def civ_list(civs_xml, scenariocivs_xml=None):
    """[(name, home city file)] by ID - 1 (scnfix.civ_ids' order, with each civ's home city)."""
    out = [(c["name"], c["homecity"]) for c in campaigncheck.read_civs(Path(civs_xml))]
    if scenariocivs_xml and Path(scenariocivs_xml).is_file():
        out += [(c["name"], c["homecity"]) for c in campaigncheck.read_civs(Path(scenariocivs_xml))]
    names = [n for n, _ in out]
    assert names == scnfix.civ_ids(civs_xml, scenariocivs_xml)
    return out


def pairs(values, what):
    out = {}
    for v in values or []:
        old, sep, new = v.partition("=")
        if not sep or not old or not new:
            sys.exit(f"scnremap: {what} wants OLD=NEW, got {v!r}")
        out[old] = new
    return out


def quiet(fn, *args):
    """Runs a scnfix edit: (result, its printed lines, error text or None). scnfix exits on a
    problem; here that is one scenario's problem, not the run's."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            result = fn(*args)
        return result, buf.getvalue().splitlines(), None
    except SystemExit as e:
        return None, buf.getvalue().splitlines(), str(e.code)


def civ_table(raw):
    """[(name, home city file)] of the scenario's civ table, in file order."""
    out = []
    for name_at, name in campaigncheck.civ_records(raw):
        rec = name_at - 14
        end = rec + 6 + struct.unpack_from("<I", raw, rec + 2)[0]
        hc = next((s for _, s in campaigncheck.utf16_strings(raw[name_at:end])
                   if re.fullmatch(r"(?i)homecity\w*\.xml", s)), None)
        out.append((name, hc))
    return out


def table_fits(table, old):
    """How many civ table records appear in the old civ list in the same order (a record matches a
    civ of its name or of its home city file; greedy, so the count is the best possible), and the
    first record that does not."""
    prev, fits, first_miss = 0, 0, None
    for k, (name, hc) in enumerate(table, 1):
        ids = [i for i, (n, h) in enumerate(old, 1)
               if i > prev and (n.lower() == name.lower() or (hc and h and h.lower() == hc.lower()))]
        if ids:
            prev = ids[0]
            fits += 1
        elif first_miss is None:
            first_miss = f"record {k} {name} ({hc})"
    return fits, first_miss


def process(path, rel, old, new, new_data, renames, args):
    """One scenario: returns (report dict, new bytes or None when unchanged)."""
    rep = {"file": str(rel), "players": [], "civ_table": {}, "problems": [], "notes": [], "edits": []}
    try:
        raw = scnfix.read_scenario(path) if path.read_bytes()[:4] == b"l33t" else None
    except Exception as e:  # noqa: BLE001 - a broken file is this scenario's problem
        raw, rep["problems"] = None, [f"cannot read: {e}"]
    if raw is None:
        rep["problems"] = rep["problems"] or ["not an l33t scenario: copied unchanged"]
        return rep, None
    before = bytes(raw)
    civ_map, proto_map, tech_map = renames
    new_names = [n for n, _ in new]
    new_index = {n.lower(): i for i, n in reversed(list(enumerate(new_names, 1)))}

    # Players: old number -> old name -> (renamed) -> new number.
    slots = campaigncheck.player_slots(bytes(raw))
    if not slots:
        rep["problems"].append("no player records found (an older layout?): nothing changed")
    for p in slots:
        entry = {"player": p["player"], "name": p["name"], "old_id": p["civ"], "old_civ": None,
                 "new_id": p["civ"], "new_civ": None, "homecity": p["homecity"], "changed": False}
        rep["players"].append(entry)
        if p["civ"] == 0:
            entry["old_civ"] = entry["new_civ"] = "(Mother Nature)"
            continue
        if not 1 <= p["civ"] <= len(old):
            rep["problems"].append(f"player {p['player']} {p['name']}: civ {p['civ']} is not in the old civs "
                                   f"({len(old)}): left as it is")
            continue
        name, old_hc = old[p["civ"] - 1]
        entry["old_civ"] = name
        entry["homecity_fits_old"] = bool(p["homecity"] and old_hc and p["homecity"].lower() == old_hc.lower())
        target = civ_map.get(name, name)
        nid = new_index.get(target.lower())
        if nid is None:
            rep["problems"].append(f"player {p['player']} {p['name']}: civ {name} is not in the new civs: left as "
                                   f"{p['civ']} ({new_names[p['civ'] - 1] if p['civ'] <= len(new) else '-'}); "
                                   f"--civ-rename {name}=<civ> picks one")
            continue
        entry["new_id"], entry["new_civ"] = nid, new_names[nid - 1]
        if nid != p["civ"]:
            struct.pack_into("<i", raw, p["civ_at"], nid)
            entry["changed"] = True

    # The civ table: names the new civs.xml lacks fail the whole load.
    table = civ_table(bytes(raw))
    fits, first_miss = table_fits(table, old)
    rep["civ_table"] = {"records": len(table), "in_old_order": fits, "first_out_of_order": first_miss}
    if table and fits < len(table):
        rep["notes"].append(f"civ table: {fits} of {len(table)} records follow the old civs.xml's order (first "
                            f"not: {first_miss}): the scenario was saved with another civs.xml, or its players "
                            "were edited after; check that --old-civs is right")
    for name, _ in table:
        if name.lower() in new_index:
            continue
        if name in civ_map:
            res, lines, err = quiet(scnfix.rename_civ_record, raw, name, civ_map[name], True)
            if err:
                rep["problems"].append(f"civ table {name} -> {civ_map[name]}: {err}")
            else:
                raw = res
                rep["edits"] += [f"civ table: {ln}" for ln in lines]
                if civ_map[name].lower() not in new_index:
                    rep["problems"].append(f"civ table: {civ_map[name]} (renamed from {name}) is not in the new civs.xml")
        else:
            rep["problems"].append(f"civ table: {name} is not in the new civs.xml: the game refuses the whole "
                                   f"scenario; --civ-rename {name}=<civ> renames it")

    # Saved name tables and trigger parameters against the new protoy.xml / techtreey.xml.
    if new_data["protos"] is not None or new_data["techs"] is not None:
        raw = check_names(raw, rep, new_data, proto_map, tech_map)

    if bytes(raw) == before:
        return rep, None
    return rep, raw


def check_names(raw, rep, new_data, proto_map, tech_map):
    tables = campaigncheck.name_tables(bytes(raw))
    protos_t = tables[0][2] if tables else []
    techs_t = tables[2][2] if len(tables) > 2 else []
    trig = campaigncheck.triggers(bytes(raw))
    if new_data["protos"] is not None:
        protos, unittypes = new_data["protos"]
        placed = campaigncheck.unit_protos(bytes(raw))
        gone = [n for n in protos_t if n.lower() not in protos]
        gone_placed = {protos_t[i]: c for i, c in placed.items() if i < len(protos_t) and protos_t[i] in gone}
        if gone:
            rep["notes"].append(f"saved proto table: {len(gone)} of {len(protos_t)} names not in the new protoy.xml "
                                "(only placed units matter)")
        for name, count in sorted(gone_placed.items()):
            if name not in proto_map:
                rep["problems"].append(f"placed units: {count} {name}, not in the new protoy.xml; "
                                       f"--proto-rename {name}=<proto>")
        trig_gone = sorted({v for _, _, params in trig for pn, _, _, v, _ in params
                            if pn.lower() in ("protoname", "protounit", "proto", "unittype") and v
                            and v.lower() not in protos and v.lower() not in unittypes and "," not in v})
        for v in trig_gone:
            if v not in proto_map:
                rep["problems"].append(f"trigger parameters: proto {v} is not in the new protoy.xml; "
                                       f"--proto-rename {v}=<proto>")
        for old, new in proto_map.items():
            if old in gone_placed:
                if new in protos_t:
                    _, lines, err = quiet(scnfix.set_player_units, raw, None, old, new)
                elif len(new) != len(old):
                    lines, err = [], (f"{new} is not in the saved proto table and {old} cannot be renamed to a name of "
                                      "another length: pick a name of the same length or one the table has")
                else:
                    _, lines, err = quiet(scnfix.rename_proto, raw, old, new)
                if err:
                    rep["problems"].append(f"placed units {old} -> {new}: {err}")
                rep["edits"] += lines
            if old in trig_gone:
                res, lines, err = quiet(scnfix.edit_trigger_params, raw, [("proto", old, new, "")])
                if err:
                    rep["problems"].append(f"trigger parameters {old} -> {new}: {err}")
                else:
                    raw = res
                    rep["edits"] += lines
    if new_data["techs"] is not None:
        techs = {t.lower() for t in new_data["techs"]}
        gone = [n for n in techs_t if n.lower() not in techs]
        if gone:
            rep["notes"].append(f"saved tech table: {len(gone)} of {len(techs_t)} names not in the new techtreey.xml "
                                "(only the techs that trigger parameters name matter)")
        used = sorted({techs_t[int(v)] for _, _, params in trig for pn, _, _, v, _ in params
                       if pn.lower().startswith("tech") and re.fullmatch(r"\d+", v or "")
                       and int(v) < len(techs_t) and techs_t[int(v)] in gone})
        for name in used:
            if name not in tech_map:
                rep["problems"].append(f"trigger parameters: tech {name} is not in the new techtreey.xml; "
                                       f"--tech-rename {name}=<tech>")
        for old, new in tech_map.items():
            if old not in used:
                continue
            if new in techs_t:
                res, lines, err = quiet(scnfix.edit_trigger_params, raw, [("tech", old, new, "")])
                raw = res if res is not None else raw
            elif len(new) != len(old):
                lines, err = [], (f"{new} is not in the saved tech table and {old} cannot be renamed to a name of "
                                  "another length: pick a name of the same length or one the table has")
            else:
                _, lines, err = quiet(scnfix.rename_table_entry, raw, 2, old, new)
            if err:
                rep["problems"].append(f"tech {old} -> {new}: {err}")
            rep["edits"] += lines
    return raw


def text_report(rep, written):
    out = [f"== {rep['file']}"]
    for p in rep["players"]:
        if p["old_id"] == 0:
            continue
        old = f"{p['old_id']} {p['old_civ'] or '?'}"
        new = f"{p['new_id']} {p['new_civ'] or '?'}"
        what = "CHANGED" if p["changed"] else "same"
        hc = ""
        if p.get("homecity_fits_old") is False:
            hc = f"  (home city {p['homecity']}: not the one of {p['old_civ']})"
        out.append(f"   player {p['player']} {p['name']}: {old} -> {new}  {what}{hc}")
    ct = rep["civ_table"]
    if ct:
        out.append(f"   civ table: {ct['records']} records, {ct['in_old_order']} in the old civs.xml's order")
    out += [f"   edit: {e}" for e in rep["edits"]]
    out += [f"   note: {n}" for n in rep["notes"]]
    out += [f"   PROBLEM: {p}" for p in rep["problems"]]
    out.append(f"   -> {written}")
    return "\n".join(out)


def expand(argv):
    out = []
    for a in argv:
        if a.startswith("@") and Path(a[1:]).is_file():
            out += [ln.strip() for ln in Path(a[1:]).read_text(encoding="utf-8").splitlines()
                    if ln.strip() and not ln.lstrip().startswith("#")]
        else:
            out.append(a)
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenarios")
    ap.add_argument("new_data")
    ap.add_argument("output")
    ap.add_argument("--old-civs", required=True)
    ap.add_argument("--old-scenariocivs")
    ap.add_argument("--civ-rename", action="append", default=[])
    ap.add_argument("--proto-rename", action="append", default=[])
    ap.add_argument("--tech-rename", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(expand(argv))

    src, dst = Path(a.scenarios).resolve(), Path(a.output).resolve()
    if not src.is_dir():
        sys.exit(f"scnremap: {src} is not a folder")
    if src == dst or src in dst.parents or dst in src.parents:
        sys.exit("scnremap: the output folder must be outside the scenario folder (and not contain it)")
    data = find_data(a.new_data)
    old = civ_list(a.old_civs, a.old_scenariocivs)
    new = civ_list(data / "civs.xml", data / "scenariocivs.xml")
    new_data = {"protos": campaigncheck.read_protos(data / "protoy.xml") if (data / "protoy.xml").is_file() else None,
                "techs": campaigncheck.read_techs(data / "techtreey.xml") if (data / "techtreey.xml").is_file() else None}
    renames = (pairs(a.civ_rename, "--civ-rename"), pairs(a.proto_rename, "--proto-rename"),
               pairs(a.tech_rename, "--tech-rename"))
    for k, v in renames[0].items():
        if v.lower() not in {n.lower() for n, _ in new}:
            sys.exit(f"scnremap: --civ-rename {k}={v}: {v} is not in the new civs")
    if new_data["protos"] is not None:
        for k, v in renames[1].items():
            if v.lower() not in new_data["protos"][0] | new_data["protos"][1]:
                sys.exit(f"scnremap: --proto-rename {k}={v}: {v} is not in the new protoy.xml")
    if new_data["techs"] is not None:
        for k, v in renames[2].items():
            if v.lower() not in {t.lower() for t in new_data["techs"]}:
                sys.exit(f"scnremap: --tech-rename {k}={v}: {v} is not in the new techtreey.xml")

    files = sorted(f for f in src.rglob("*") if f.is_file())
    scns = [f for f in files if f.suffix.lower() == EXT]
    skipped = [str(f.relative_to(src)) for f in files if f.suffix.lower() != EXT]
    summary = {"scenarios": len(scns), "changed": 0, "players": 0, "players_changed": 0, "problems": 0,
               "skipped_files": skipped, "old_civs": len(old), "new_civs": len(new),
               "new_data": str(data), "dry_run": a.dry_run}
    reports = []
    for f in scns:
        rel = f.relative_to(src)
        rep, raw = process(f, rel, old, new, new_data, renames, a)
        out = dst / rel
        if a.dry_run:
            written = "would be rewritten" if raw is not None else "unchanged"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            if raw is not None:
                scnfix.write_scenario(raw, out)
                written = f"rewritten: {out}"
            else:
                shutil.copyfile(f, out)
                written = f"copied unchanged: {out}"
        rep["output"] = written
        summary["changed"] += raw is not None
        summary["players"] += sum(1 for p in rep["players"] if p["old_id"] != 0)
        summary["players_changed"] += sum(p["changed"] for p in rep["players"])
        summary["problems"] += len(rep["problems"])
        reports.append(rep)
        if not a.json:
            print(text_report(rep, written))
    if a.json:
        print(json.dumps({"summary": summary, "scenarios": reports}, indent=1, ensure_ascii=False))
    else:
        print(f"\n{summary['scenarios']} scenarios, {summary['changed']} "
              f"{'to rewrite' if a.dry_run else 'rewritten'}; {summary['players']} players, "
              f"{summary['players_changed']} with a new civ number; {summary['problems']} problems.")
        print(f"old civs: {len(old)}, new civs: {len(new)} ({data})")
        if skipped:
            print(f"skipped {len(skipped)} files that are not .age3Yscn: " + ", ".join(skipped[:10])
                  + (" ..." if len(skipped) > 10 else ""))
    return 1 if summary["problems"] else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
