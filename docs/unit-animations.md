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

### A unit that breaks: the armoured cart

`CarretaBlindada` has the same clips in Stagger, Defend and Melee, so its card has one column. Only its death changes with the
damaged model (2026-12-28).

| State | Every mode |
|---|---|
| death | `carreta_blindada_wreck`, new, 4.67 s as the clip before it, on a model of its own (the wreck). 0 to 0.7 s: nothing of the cart moves, the men neither; only the plates that the game throws fall (the user asked for no shake while the metal falls, 2026-12-28). 0.7 to 1.15 s: the two left wheels come off, the cart drops on its left side in one movement, with no rebound. 0.8 to 1.6 s: the walls lean out, the front half of the roof slides down, three men are thrown out with the game's own death clips, blended from their kneeling pose, and lie still with their rifles flat on the ground. Then nothing moves: the burnt wreck stays until the body fades. The three deaths are the same clip. The horse dies as before, with its own |
| attack | Stagger and Defend: none, because the rifles fire from the standing or moving cart (`Idle`); their turn and their kick are the DLL's (`broadsideAim`). Melee: `attackR`, `attackL`, the stock ones plus the kick of the man who fires (`bone_aim_r02`, `bone_aim_l02`: 4 cm back at the shot, home in 0.25 s). Buildings: `Raze_attack`. As before |
| reload | none, because the rest pose is held (`Attack_ranged_reload` has no clip). As before |
| walk, jog, run | `walk`, as before. In a turn the horse has two clips of its own, `Canter_left` and `Canter_right` (`towTurn`, 2026-12-28): 0.6 s, the length and beats of its walk, stepping up to 28 degrees to a side. They only move the horse; the cart keeps `walk` and `towBend` bends it at the shafts |
| cheer, bored, idle | `idle_110`, `idle_120`, `idle_130`, as before |

The whole and the damaged model are two models of the same component, with the same bones: every clip plays on both. The whole
one shows only the four rifles, each on its `bone_aim_*`, which holds the muzzle bone; the four men are in the damaged model
alone, the legs on `bone_crew_*`, the torso and arms on `bone_aim_*` (JTMaston, 2026-12-28: a unit of which there are many
cannot carry about 1,000 triangles that nobody sees). The change of model is the first hit point lost, before any hole opens,
so nobody sees the men appear. No clip but the two attacks moves them.

What the game does with a `Destruction` logic and a `.dmg` on a unit (seen in game and read in the exe, 2026-12-28):

- The damaged model shows from the first hit point lost, and the whole one only at full hit points again, with every piece back.
- A piece falls at a shot, then at the first shot after each loss of half the hit points divided by the impact points (a
  sixth with 3), at most 200. The impact point is drawn at random, not the nearest. Damage from a trigger throws nothing.
- `disableafterdestruction="1"`, which the cart has, leaves the emptied points out of the draw, so each step opens a new hole. The
  unit's list of emptied points is not cleared by healing: a cart healed in full shows every piece again, but those it had lost
  stay on until its death. With `"0"` (or without it, as most of WoL's files) a healed cart loses them anew, but a point may be
  drawn again while it is empty, which gives only smoke: in one fight the roof fell at 70 of 500 hit points instead of near 330.
- The pieces turn with a body that a `linksection` turns only when their meshes are in that section too. A mesh of the wreck must
  not have a name of the section: it kept an old heading.
- A mesh of the game's `.gr2` may have several materials, and each is a draw of its own: joining the cart's eight textures in one
  sheet, with fewer pieces, took its damaged model from 59 draws to 6. The alpha of the sheet is the player's colour, so what
  must be seen through (the wheels' spokes) keeps a second material on the same sheet.
- One skinned mesh with 50 bones is drawn and animated (the wreck, seen in game 2026-12-28).
- A piece is thrown with the direction and force of the shot. A death with no attacker (seen with a trigger) has none: the
  pieces hang where they were until the game counts them as stopped, about 1.3 s, and only then do `motionstopfadedelay` and
  `motionstopfadetime` begin. No data moves them; a centre of mass set aside or another blueprint did not either. The cart hides
  most of it: 0.7 s in which nothing else falls, no delay for the roof piece (it hangs about 0.7 s over the falling cart, in the
  smoke), 0.5 s for the walls, which look like standing remains. In a fight the same numbers leave a plate about 1 s on the ground.
- Judge the pieces at an ordinary frame rate. In an empty scene at over 1,000 fps a roof piece once stopped in mid air in a fight
  too; at 120 to 150 fps it fell to the ground each time.

## The check

**In the files:** `tools/anim_states.py` reads each pack's `"animations"` in `pack.json` ([the pack contract](../wol-fixes/README.md#pack-json))
and fails when a mode lacks an animation, or when a model hung on the unit does. What a unit does without on purpose goes in
`"not_needed"` with its reason.

**In the game:** `python -I tools/testbed.py --bed <copy> states PROTO` puts the unit through every state for real, in each mode, and saves
a sheet of pictures per state ([driving the game](developer-guide.md#driving-the-game-unattended)). The files say an animation is
there; only the sheet says it looks right. Look at every sheet before the unit is shown to anyone.
