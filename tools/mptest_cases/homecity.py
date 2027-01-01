"""The home city on the screen during a match: how fast it moves (`homeCityFullSpeed`).

Nothing of the city is in the state the two games compare, so the checks read it in the memory of each copy. The people and
vehicles of a city wait and play their clips by timers that the city's update adds to: [action+58h], milliseconds. Two looks at
the same timers, against the clock the frames are made from ([game+188h]), give the city's speed: 1.00 is the real one.

Madrid also has a timetable of 300 s (madrid_city.xs), kept by hidden units that wait, one from the opening of the city to
266.80 s: how long it has waited is the second of the round, and each vehicle's wait says which of its clips it plays and since
when. The pictures `city-...` show the same second in both copies: with the key, each vehicle is where the timetable has it.

Each scene is played at the highest frame rate and at 60 frames a second (DXVK's own limit: the game has none). At 60 every
frame may be a step, and then the control is at full speed too: `same`.
"""
import importlib.util
import pathlib
import re
import statistics
import struct
import time

import debugger as D
from mptest import CASES_DIR, REPO, Case

_spec = importlib.util.spec_from_file_location("mptest_cases_packs", CASES_DIR / "packs.py")
_packs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_packs)
city_picture = _packs.city_picture

KEY = {"homeCityFullSpeed": "homeCityFullSpeed"}
CAP = ["rendererOption vulkan conf=d3d9.maxFrameRate=60"]
FIGHT = ["size=120", "p{op}=Hussar*2@0.7,0.3"]
ROUND = 266800            # ms: the wait that begins when Madrid opens
SCRIPT = REPO / "wol-fixes" / "madrid-homecity" / "files" / "data" / "homecity" / "madrid_city.xs"


# --- a city in the memory of its copy -------------------------------------------------------------

def frame_clock(proc):
    return proc.u32(proc.u32(D.GAME) + 0x188)


def city(proc, player):
    """The home city that the update works on: the last of the chain at [hc+A4h]."""
    hc = D.home_city(proc, player)
    while hc and proc.u32(hc + 0xA4):
        hc = proc.u32(hc + 0xA4)
    return hc


def seen_player(proc):
    """The player whose city is on the screen, -1 with none."""
    return proc.i32(proc.u32(D.GAME) + 0x14C)


def timers(proc, player):
    """{(unit, action): (type, how long, how long so far, the frame clock)} of everything in the city that is on a timer."""
    hc, out = city(proc, player), {}
    n = proc.i32(hc + 0x138) if hc else 0
    for unit in struct.unpack(f"<{n}I", proc.read(proc.u32(hc + 0x134), 4 * n) or b"\0" * 4 * n) if 0 < n < 2000 else ():
        action = proc.u32(unit + 0xAC)
        now, raw = frame_clock(proc), proc.read(action, 0x5C) if action else None
        if raw:
            kind, (asked, past) = struct.unpack_from("<i", raw, 8)[0], struct.unpack_from("<2I", raw, 0x54)
            if 0 < past <= asked < 10_000_000:
                out[unit, action] = kind, asked, past, now
    return out


def rates(proc, seconds=1.0):
    """Frames and city updates a second."""
    hc = city(proc, proc.u32(proc.u32(D.GAME) + 0x14C))
    counts, last, end = [0, 0], [frame_clock(proc), proc.u32(hc + 0x508)], time.perf_counter() + seconds
    while time.perf_counter() < end:
        for i, v in enumerate((frame_clock(proc), proc.u32(hc + 0x508))):
            if v != last[i]:
                counts[i], last[i] = counts[i] + 1, v
    return [c / seconds for c in counts]


# --- orders ---------------------------------------------------------------------------------------

def kept(run, name):
    """What the orders of this file note down; mptest.py saves it with the run."""
    if not hasattr(run, "city"):
        run.city = {"opened": {}, "toggled": {}, "looks": {}, "speed": {}, "rates": {}, "crowd": {}, "shipment": {}}
    return run.city[name]


def toggle(run, copy):
    """Opens the home city of the copy's player, or closes it, and notes the clock when it is there."""
    before = seen_player(copy.proc())
    copy.exec("toggleHomeCityView()")
    for _ in range(200):
        if seen_player(copy.proc()) != before:
            break
        time.sleep(.01)
    else:
        raise RuntimeError(f"{copy.letter}: the home city does not open or close")
    now = frame_clock(copy.proc())
    kept(run, "toggled").setdefault(copy.letter, []).append(now)
    if before < 0:
        kept(run, "opened").setdefault(copy.letter, now)
    return []


def look(name):
    """Notes every timer of the city, the clock and the match's time, in both copies."""
    def order(run, copy):
        for c in run.copies:
            proc = c.proc()
            kept(run, "looks").setdefault(c.letter, {})[name] = {
                "clock": frame_clock(proc), "match": proc.u32(D.world(proc) + 0x108), "timers": timers(proc, c.player)}
        return []
    return order


def measure(seconds):
    """The city's speed over these seconds in both copies, how many frames and updates a second there are, and how many units (people,
    vehicles and animals) it holds at the end."""
    def order(run, copy):
        sums, last, end = {c.letter: {} for c in run.copies}, {c.letter: {} for c in run.copies}, time.time() + seconds
        while time.time() < end:
            for c in run.copies:
                now = timers(c.proc(), c.player)
                for key, (kind, asked, past, clock) in now.items():
                    then = last[c.letter].get(key)
                    if then and then[:2] == (kind, asked) and past >= then[2]:
                        total = sums[c.letter].setdefault(key, [0, 0])
                        total[0] += past - then[2]
                        total[1] += clock - then[3]
                last[c.letter] = now
            time.sleep(.1)
        for c in run.copies:
            long = [a / b for a, b in sums[c.letter].values() if b > 900]
            kept(run, "speed").setdefault(c.letter, []).append((statistics.median(long) if long else None, len(long)))
            kept(run, "rates").setdefault(c.letter, []).append(rates(c.proc()))
            kept(run, "crowd").setdefault(c.letter, []).append(c.proc().i32(city(c.proc(), c.player) + 0x138))
        return []
    return order


def send_and_follow(card, seconds=90):
    """Sends a card of "me" and notes, in both copies, its progress and the match's time when it has arrived."""
    def order(run, copy):
        proc = copy.proc()
        hc = D.home_city(proc, copy.player)
        want = copy.tb.tech_indices(copy.bed)[card.lower()]
        deck = [proc.i32(proc.u32(hc + 0x244) + 0x28 * i) for i in range(proc.i32(hc + 0x248))]
        copy.exec(f"homeCityTrain2({copy.player}, {deck.index(want)})")
        note = {c.letter: {} for c in run.copies}
        end = time.time() + seconds
        while time.time() < end and not all("arrived" in n for n in note.values()):
            for c in run.copies:
                p, n = c.proc(), note[c.letter]
                owner = D.home_city(p, copy.player)
                now, waiting, queue = p.u32(D.world(p) + 0x108), p.i32(owner + 0x28C), p.u32(owner + 0x288)
                if waiting > 0:
                    n.setdefault("first", (now, p.f32(queue + 0xC)))
                    n["last"], n["total"] = (now, p.f32(queue + 0xC)), p.f32(queue + 8)
                elif "first" in n:
                    n.setdefault("arrived", now)
            time.sleep(.002)
        kept(run, "shipment").update(note)
        return []
    return order


# --- checks ---------------------------------------------------------------------------------------

def numbers(run):
    """{letter: speed} and a line of text."""
    speed, text = {}, []
    for c in run.copies:
        found = [(s, n) for s, n in kept(run, "speed").get(c.letter, ()) if s]
        if not found:
            raise RuntimeError(f"{c.letter}: no timer of the city to measure")
        speed[c.letter] = statistics.fmean(s for s, _ in found)
        fps, steps = (statistics.fmean(r[i] for r in kept(run, "rates")[c.letter]) for i in (0, 1))
        crowd = run.city.get("crowd", {}).get(c.letter, ())
        text.append(f"{c.letter}: speed {speed[c.letter]:.3f} ({sum(n for _, n in found)} timers; {fps:.0f} frames and {steps:.0f} updates a second"
                    + (f"; {', '.join(map(str, crowd))} units in the city" if crowd else "") + ")")
    return speed, "; ".join(text)


def full_speed(run, *more):
    """The city of every copy with the key goes at its real speed. In `mixed` the other copy's must not."""
    speed, text = numbers(run)
    text = "; ".join([text, *(m(run) for m in more)])
    for c in run.copies:
        if run.mode != "mixed" or c.player == run.me:
            run.need(.98 <= speed[c.letter] <= 1.02, f"not at its real speed. {text}")
        else:
            run.need(speed[c.letter] < .9, f"the copy without the key is at full speed too. {text}")
    if run.mode != "off":
        run.seen(r"hook reached: homeCityFullSpeed")
    return text


def timetable():
    """{how long a clip lasts, ms: [(vehicle's clip, the second of the round it begins)]} from the script."""
    script = SCRIPT.read_text(encoding="utf-8", errors="replace")
    read = lambda name: {int(i): float(v) for body in re.findall(rf"float {name}_\d\(int i = 0\)\s*\{{(.*?)\n\}}", script, re.S)  # noqa: E731
                         for i, v in re.findall(r"if \(i == (\d+)\) return\(([\d.]+)\);", body)}
    begins, out = read("begins"), {}
    for i, lasts in read("lasts").items():
        out.setdefault(round(lasts * 1000), []).append((i, begins[i]))
    return out


def second_of_round(look_):
    return next((past / 1000 for _, asked, past, _ in look_["timers"].values() if abs(asked - ROUND) <= 2), None)


def on_time(run):
    """Madrid: at the last look the round is as old as the city's opening, and every vehicle's clip is where the timetable has it. A
    copy without the key gets its numbers too, and nothing is asked of them."""
    table, out = timetable(), []
    for c in run.copies:
        last = list(kept(run, "looks")[c.letter].values())[-1]
        second = second_of_round(last)
        if second is None:
            raise RuntimeError(f"{c.letter}: the round's own wait is not in the city")
        real = (last["clock"] - kept(run, "opened")[c.letter]) / 1000
        off = []
        for _, asked, past, _ in last["timers"].values():
            clips = [begin + past / 1000 - second for name, begin in table.get(asked, ()) if asked > 1000]
            if clips:
                off.append(min(clips, key=abs))
        out.append(f"{c.letter}: {real:.1f} s after it was opened the timetable is at {second:.1f} s, "
                   f"{len(off)} vehicles within {max(map(abs, off), default=0):.2f} s of it")
        if run.mode in ("on", "swap") or run.mode == "mixed" and c.player == run.me:
            run.need(abs(real - second) < 1 and off and max(map(abs, off)) < .5, f"not on its timetable. {out[-1]}")
    return "; ".join(out)


def arrives(run):
    """The shipment takes the time it says, of the match, and arrives at the same moment in both copies."""
    note = kept(run, "shipment")
    times = {k: n.get("arrived") for k, n in note.items()}
    if None in times.values() or len(times) < 2:
        raise RuntimeError(f"the shipment did not arrive: {note}")
    apart = max(times.values()) - min(times.values())
    # Sent when its progress was 0. The control is judged here too, so a wrong time is an error of the match, not a missing effect.
    took = {k: n["arrived"] / 1000 - (n["first"][0] / 1000 - n["first"][1]) for k, n in note.items()}
    total = next(iter(note.values()))["total"]
    if apart > 60 or any(abs(t - total) > .06 for t in took.values()):
        raise RuntimeError(f"the shipment of {total:.1f} s takes {took} and arrives {apart} ms apart: {note}")
    return (f"shipment of {total:.1f} s, arrived " + " and ".join(f"{t:.3f}" for t in took.values()) + " s of the match after it was sent, at "
            + " and ".join(f"{t / 1000:.3f}" for t in times.values()) + " s")


def stands_still(run):
    """Through a pause and with the city closed it must not move: what the round moved between two looks, against the time in
    which the match ran and the city was on the screen."""
    out = []
    for c in run.copies:
        looks, (_, closed, again) = kept(run, "looks")[c.letter], kept(run, "toggled")[c.letter]
        for what, a, b in (("a pause", "before the pause", "after the pause"), ("6 s closed", "before closing", "after closing")):
            a, b = looks[a], looks[b]
            moved, clock = second_of_round(b) - second_of_round(a), (b["clock"] - a["clock"]) / 1000
            shown = (b["match"] - a["match"]) / 1000 if what == "a pause" else clock - (again - closed) / 1000
            out.append(f"{c.letter}: in {clock:.2f} s with {what} the city was on the screen of a running match for {shown:.2f} s and moved {moved:.2f} s")
            run.need(moved < shown + .15, f"the city leaps through {what}: {out[-1]}")
    return "; ".join(out)


def key(*more):
    return {"homeCityFullSpeed": lambda run: full_speed(run, *more)}


# --- the cases ------------------------------------------------------------------------------------

OPEN = (4, "both", [toggle])
PICTURES = [(s, "both", [city_picture(s)]) for s in (20, 40, 60)]
MADRID = dict(packs=("madrid-homecity",), packs_in_control=True, civs=("Spanish", "Spanish"),
              unlocked={"op": ["Western_ElectricTram"]})
SHIP = dict(MADRID, unlocked={}, cards={"me": ["HCShipSettlers1"], "op": ["HCShipSettlers1"]})


def dxvk(data):
    """DXVK beside the game, for its frame limit; without `rendererOption vulkan` nothing reads it."""
    data.write_bytes("dxvk/d3d9.dll", pathlib.Path(r"C:\AoE3-UHC-WoLReal\dxvk\d3d9.dll").read_bytes())


def scene(name, map_, expect, orders, secs, modes, note, **more):
    """A case at the highest frame rate and, with the same orders, at 60 a second."""
    at60 = tuple(m for m in modes if m in ("on", "off"))
    return [Case(name, KEY, map_, expect, orders=orders, secs=secs, modes=modes, note=note, **more),
            Case(f"{name}-60", KEY, map_, expect, orders=orders, secs=secs, modes=at60, extra=CAP, data=dxvk, same=("homeCityFullSpeed",),
                 note=f"{name} at 60 frames a second.", **more)]


CASES = [
    *scene("homecity-madrid", FIGHT, key(on_time), [OPEN, (10, "me", [measure(8)]), *PICTURES, (66, "me", [measure(8)]), (76, "me", [look("end")])],
           82, ("on", "mixed", "off"),
           "Each looks at their own Madrid from second 4 to the end; \"op\" has the electric tram. Look at the pictures: the same second in both.",
           **MADRID),
    # Few people there wait for something, and without the key they come later: three long measurements.
    *scene("homecity-london", FIGHT, key(), [OPEN, (8, "me", [measure(10)]), (20, "both", [city_picture(20)]), (22, "me", [measure(16)]),
                                             (40, "both", [city_picture(40)]), (42, "me", [measure(16)])],
           62, ("on", "off"), "London and Paris, the game's own scripts.", civs=("British", "French")),
    *scene("homecity-shipment", [*FIGHT, "at2=Grant Resources;PlayerID={me};ResName=Ships;Amount=5"], key(arrives),
           [OPEN, (8, "me", [measure(6)]), (18, "me", [send_and_follow("HCShipSettlers1")]), (19, "both", [city_picture(19)])],
           90, ("on", "swap", "off"),
           "\"me\" sends settlers with the city open: they arrive at the same moment of the match with the key and without it, in both copies.",
           **SHIP),
    Case("homecity-pause", KEY, FIGHT, key(stands_still),
         orders=[OPEN, (8, "me", [measure(6)]), (19, "me", [look("before the pause")]), (21, "me", [look("after the pause")]),
                 (26, "me", [look("before closing")]), (26, "both", [toggle]), (32, "both", [toggle]), (32, "me", [look("after closing")]),
                 (36, "me", [measure(6)])],
         snaps=(20,), secs=48, modes=("on", "off"),
         note="The look at second 20 pauses the match for some seconds; from 26 to 32 the city is closed. It must go on from where it stood.",
         **MADRID),
]
