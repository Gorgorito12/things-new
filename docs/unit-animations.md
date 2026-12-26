# The animations of a unit

Which animations a unit can have, when the game starts each one, and what cuts it. Read it before making or changing a unit:
with its card filled in ([below](#the-card)) you know how many clips to make, and none is found missing in the game.

`python -I tools/anim_states.py` checks this for every unit of our packs, inside `tools/check.py`: a mode with an animation missing
stops the commit.

Marks: **[O]** read in the exe or seen in the game. **[?]** not confirmed: ask REA before counting on it.

## Where the game takes a name from

An anim file is a list of `<anim>Name` with its clips. The game asks for a name; the anim file answers with a clip, one drawn by
weight when there are several (`docs/engine-symbols.md`, "Pick a clip of an animation"). Of two `<anim>` blocks with the same
name it keeps only the last [O]. The names come from four places:

| Place | Names | By mode? | Examples |
|---|---|---|---|
| The tactics file, per mode | 9 tags | **yes** | `<idleanim>`, `<boredanim>`, `<walkanim>`, `<joganim>`, `<runanim>`, `<deathanim>`; in an action `<anim>`, `<reloadanim>`; in a `<transition>` `<anim>` |
| The game's own table | 46 | no: used when the tactic has no tag | `Idle`, `Bored`, `Walk`, `Jog`, `Run`, `Death`, `Build`, `GatherMine` |
| A fixed name in the code | 14 | **no** | `Cheer`, `Knockout`, `LayDown`, `GetUp`, `Graze`, `TurnLeft`, `FlagPlant` |
| The data of one feature | any | no | treasures (`nuggets.xml`: `kidnap_hostagea_idle`), trigger scenes (`talknod`, `igc_walk`), doors (`opendoor`, `townbell`) |

The third row is where mistakes come from: the unit is in one mode and the game asks for a name that knows nothing of it.

- **The 46 of the table:** None, Attack, Idle, Bored, Build, Carry, Death, Decay, GatherChop, GatherFarm, GatherHunt, GatherMine,
  RangedAttack, Walk, PivotRight, PivotLeft, Birth, Flail, Cinematic, Pickup, Empower, Convert, Opened, Closed, Opening, Closing,
  GatherBush, TeleportIn, TeleportOut, GatherFish, Heal, Recover, Burning, BurnDeath, Destruct, Recoil, GatherCrate, Jog, Run,
  death_by_havoc, death_havoc_flail, BuildLifting, BuildSaw, BuildStaking, death_havoc_spin, DanceIdle.
- **The 14 in the code:** Blend, Reload, Knockout, KnockoutIdle, KnockoutRecover, Graze, TurnRight, TurnLeft, LayDown, LayDownIdle,
  LayDownBored, GetUp, Cheer, FlagPlant.
- WoL's 3,486 anim files hold 388 different names. 201 of them come from none of the first three rows: 44 are in the game's data
  files or its texts (treasures, doors, the town bell), and 157 in none that we searched, such as `Bombard_aim` (141 files) and
  `Bombard_recoil` (56) [?]. Triggers name some of these; the rest are most likely never played.

## When each one plays

From top to bottom, each state cuts the ones below it.

| State | Starts | Ends | By mode? | If the model lacks it |
|---|---|---|---|---|
| **Death** | no hit points left | the body stays, then goes | yes: `<deathanim>` | [?] |
| **Change of mode** | the button, or an order that needs the other mode | after the `<length>` of the `<transition>`, whole seconds; the clip's pace is set to fit [O] | yes: each direction has its own | the unit waits that time without moving [?] |
| **Attack, reload** | a target in range; the damage at the clip's `Attack` tag [O] | the target dies or a new order | yes: the action's `<anim>`, `<reloadanim>`; `<idleanim>` while it waits | no reload clip: it waits in the action's idle [O] |
| **Walk, jog, run** | an order to move | it arrives | yes | [?] |
| **Celebration** | [below](#the-celebration) | the clip's end, at 0.75 to 1.25 of its pace, drawn each time [O] | **no**: `Cheer`; with the key [`modeCheer`](bug-fixes.md#modecheer), `<Mode>_cheer` first | it stands idle: no celebration [O] |
| **Bored** | 20 to 35 s after the last one, always at the end of a loop of the idle clip [O]. In the films of our units: 17 to 40 s | the clip's end | yes: `<boredanim>` | it stays idle |
| **Idle** | nothing else to do | anything above | yes: `<idleanim>` | [?] |

- **Walk, jog or run** depends on the speed of each step: jog from a quarter of the way between the proto's `MaxVelocity` and
  `MaxRunVelocity`, run from three quarters [O].
- **Bombard is always slower than Limber.** Each mode's speed is the proto's `MaxVelocity` times the `<speedmodifier>` of its tactic,
  1.0 when it has none. The stock Falconet, Culverin and Howitzer have 0.4 in Bombard, and a piece that cannot move deployed has 0.
  Make the walk for the speed of its own mode. The game multiplies it in at a change of mode, not at birth [O]: `Limber` goes first
  in the file, as in those three, or a new unit goes deployed at its full speed until its first change. `tools/anim_states.py`
  fails when a unit of ours goes as fast deployed as in tow, or is born deployed.
- **One clip gives way to the next** over 0.25 s, so start and end every clip in the pose of the one beside it [O].
- **Killed during a change of mode**, the unit plays the death of the mode it was leaving [O].

### The celebration

At the end of a battle, a unit celebrates when all of these are true [O]:

1. **Ten or more** units that fought in it are still alive, on both sides together. One that stood near and never fought does not count.
2. **Its side killed 75 points or more**: the sum of the `<bounty>` of the enemies it killed. A Halberdier is 12, a Zamburak 20, a
   Falconet 50. Seven Halberdiers are enough, six are not.
3. **It is idle at that moment.** One that still walks or reloads does not celebrate later.

The battle ends 1 to 5 s after the last hit. The size of the battle also picks the shout: under 16 units, 16 to 23, 24 or more.

## Each kind of unit

What the units of WoL have. "Has" is the share of units whose anim file, among those in the mod's own art folder, holds the animation
(2026-12-26, 1,378 units); a low share means units of that kind do without it.

| Kind | Needs in every mode | Also | Seldom or never |
|---|---|---|---|
| **Cannon with two modes** (57) | Limber: idle, bored, walk, jog, run, death, `Cheer`. Bombard: idle, bored, attack, reload, death, `Bombard_cheer`. The two changes | `Bombard_walk`, `_jog`, `_run` (91 %): the tactics name them even when its speed there is 0 | `Bombard_cheer` 22 % |
| **Artillery with one mode** (34) | idle, bored, walk, jog, run, attack, reload, death, `Cheer` | | |
| **Foot** (450) | one set of idle, bored, walk, jog, run per posture: `Volley_*`, `Defend_*`, `Cover_*`, `Charge_*`. One `Death_by_melee`, `Death_by_range`, one `Cheer` | attack and reload of each action; `Raze_attack`, `Raze_idle` (buildings, 96 %); `death_by_havoc`, `death_havoc_flail` (thrown by a cannon, 90 %); getting in and out of cover | a cheer per posture: none |
| **Mounted** (283) | idle, bored, walk, jog, run, attack, death, `Cheer` | `Attack_trample` (42 %), `Raze_attack`, `Raze_idle` (96 %), `death_by_havoc` (95 %) | reload: only with a firearm |
| **Villager** (74) | idle, bored, walk, jog, run, death | a clip per job: `GatherChop`, `GatherMine`, `GatherFarm`, `GatherHunt`, `GatherBush`, `GatherCrate`, `Pickup`, `Build`, `BuildSaw`, `BuildLifting`, `BuildStaking`; `HandAttack`, `RangedAttack`, `Extinguish_fire`; treasure scenes (70 %) | `Cheer` 3 % |
| **Ship** (59) | idle, walk, death | `RangedAttack` (45 %), `GatherFish` (22 %) | bored, jog, run, `Cheer`: 2 to 4 % |
| **Wild animal** (49), **herd animal** (12) | idle, walk, death | run (about half), bored, `HandAttack` for those that bite. `LayDown`, `LayDownIdle`, `GetUp`: all three or none, as the game takes the idle when one is missing [O] | `Cheer` never |
| **Building** (360) | idle | death (65 %), `RangedAttack` (22 %) | everything else |

A cannon with two modes is then **18 animations**: 7 in Limber, 9 in Bombard with its three walks, and the 2 changes. The clips can
be fewer, as several names may share one.

**Models hung on the unit** (`<attach>`: a gunner, a gun, a horse) need every one of these in their own anim file too. One with a single
animation, such as a hat, keeps it. One that lacks the animation keeps the clip it had and follows the bone it hangs from [O].

## The card

Fill it in before the first clip, in words, and get it approved. Each cell is a clip, "the same as ..." or "none, because ...".

`python -I tools/anim_states.py --blank Limber Bombard` prints an empty one:

| State | Limber | Bombard |
|---|---|---|
| death |  |  |
| change to the other |  |  |
| attack |  |  |
| reload |  |  |
| walk |  |  |
| jog |  |  |
| run |  |  |
| cheer |  |  |
| bored |  |  |
| idle |  |  |

Two questions per row find most mistakes:

- **Who is where?** If the crew stands in another place in this mode, the clip of the other mode cannot be used: it makes them jump.
- **Does it make sense here?** If not, write the reason. `Fahrpanzer` has no celebration in Bombard, since its gunner is inside:
  its `Bombard_cheer` is the clip of its rest.

`--card NAME` prints the card of a unit of our packs, and `--files ANIMFILE TACTICS` that of any other.

## The check

**In the files:** `tools/anim_states.py` reads each pack's `"animations"` in `pack.json` ([the pack contract](../wol-fixes/README.md#pack-json))
and fails when a mode lacks an animation, or when a model hung on the unit does. What a unit does without on purpose goes in
`"not_needed"` with its reason.

**In the game:** `python -I tools/testbed.py --bed <copy> states PROTO` puts the unit through every state for real, in each mode, and saves
a sheet of pictures per state ([driving the game](developer-guide.md#driving-the-game-unattended)). The files say an animation is
there; only the sheet says it looks right. Look at every sheet before the unit is shown to anyone.
