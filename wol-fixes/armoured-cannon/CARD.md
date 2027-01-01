# Armoured Cannon (`Fahrpanzer`)

[`README.txt`](README.txt) says it for the modder. This is what must not be lost when something else of it is changed.

## What it does

| What | It depends on | See it |
|---|---|---|
| In tow, the horse bends its body into a turn and steps to that side | `towTurn`, the two names at its end; clips `Trot_left`, `Trot_right` of `armoured_horse.xml`, as long as the trot | `towBend-wol` |
| It turns as fast as the falconet: half a turn in about 1 s, in an arc of 1.4 m | `towTurn`, its 250 (degrees a second) and 2.33 (metres from the unit to the horse) | `armouredCannon-turn-wol` |
| The bed, the shafts and the front wheels turn with the horse; the rest rolls behind, bent by up to 65 degrees. With that bend the inner front wheel goes under the turret: the user saw it and it stays | `towBend`; the two `<linksection>`s of `Fahrpanzer.xml` | `towBend-wol` |
| Where it stops, it stands straight behind its horse, never beside it | `towBend` and `towTurn` | the end of `hitchToMove-wol` |
| Killed in a turn, it stays bent | `towBend` | not filmed |
| The horse goes on walking until the turn ends, and its clip does not start again at each change of pace | `towBend` | `armouredCannon-turn-wol` |
| A group stands and marches as close as the falconets, overlapping a little (JTMaston, the user) | **no** `groupKeepsPace` line; its `ObstructionRadius` in WoL's `protoy.xml` | `armouredCannon-turn-wol` |
| It goes at 4 m/s, as the falconet, and at 6 when it is left behind; nobody waits for it | `MaxVelocity`, `MaxRunVelocity` in `protoy.xml` (`SPEEDS` in `apply_fix.py`); `towTurn` | `armouredCannon-turn-wol` |
| The horse trots, and canters to catch up. Horse, piece and gunner keep one beat, with no jerk on long marches, and the wheels turn as fast as it goes | clips `armoured_march`, `_jog`, `_run`, with their `armoured_horse_*` and `armoured_man_*` | `armouredCannon-turn-wol` |
| To fire, in 4 s: the gunner gets up, opens the doors, goes in and shuts them | clips `armoured_deploy`, `armoured_man_deploy`; `<length>` of `Limber` in `fahrpanzer.tactics` | `armouredCannon-wol` |
| Meanwhile the horse leaves the shafts, turns to its left between two rows, trots off and fades | clip `armoured_horse_deploy`; `fadeAttached ... Bombard_unlimber` | `fadeAttached-wol` |
| Back in tow, in 4 s: it comes from behind through the gap beside the wheels, stands before the cannon and backs it; the gunner comes out and sits down. JTMaston had asked for a shorter way back and the user for 4 s | clips `armoured_hitch`, `_horse_hitch`, `_man_hitch`; `<length>` of `Bombard`; `fadeAttached ... Bombard_limber` | `fadeAttached-wol` |
| In `Bombard` there is no horse and no gunner in sight, and the cannon does not leave its place (JTMaston) | the `Bombard_*` animations, without `<attach>`; `<speedmodifier>` 0 | `armouredCannon-wol` |
| To aim, only the turret goes round; the carriage stays as it stopped | `towBend`; the bones `bone_hold` and `bone_dome`, by their names | `towBend-aim-wol` |
| Back in tow, the barrel goes on looking where it last aimed, forwards too, until the next time it deploys. A new cannon has it to the rear | `towBend` (`towstand.cpp`, `aim`) | `hitchToMove-wol` |
| The barrel goes into the turret by 48 % of what shows, in 0.1 s, and comes out by itself in 1.3 s. The user tried 25 % and asked for this one | clip `armoured_shot` | `armouredCannon-wol` |
| Fire and smoke at the muzzle, the way the barrel points | tag `Particles` (`smallcannonmuzzle`) in `Bombard_ranged_attack`. The game blows it level, the way the unit faces: right here because this barrel is level | `towBend-aim-wol` |
| The shot is heard, and so are both deaths: cart, horse, blows on the ground | tags `SpecificSoundSet` in `Fahrpanzer.xml` and, for the horse, in `armoured_horse.xml` | by ear |
| An order to go somewhere, or to attack something out of range, hitches it up by itself, and it deploys again to fire | `hitchToMove`; a tactic named `Limber`, the first of the file; `<automatic>` | `hitchToMove-wol` |
| Deployed, the pointer shows the sword over a far enemy | `hitchToMove` | not filmed |
| Several clicks do not start the change of mode again | `keepModeChange` | `keepModeChange-wol` |
| A battle won in tow: the gunner celebrates on his seat and his hat goes with his head | clips `armoured_man_cheer`, `armoured_hat_2_cheer` to `_4_cheer` | the sheets of `testbed.py states` |
| A battle won in `Bombard`: nothing moves, since he is inside | `modeCheer`; `Bombard_cheer` with the clip of its rest | the sheets of `testbed.py states` |
| Waiting in tow, the horse moves its head and legs in five ways, by chance, its hooves on the ground | clips `armoured_horse_idle_b`, `_c`, `_d`, `_f`, `_g` | the end of `hitchToMove-wol` |
| After half a minute in tow, now and then, the gunner wipes his brow with his sleeve | `Bored` of `armoured_crew.xml`, clip `armoured_man_bored`; the cannon and the horse go on with the clips of their rest | the sheets of `testbed.py states`, when it comes: it is by chance |
| Destroyed in tow, the horse falls, the shafts drop with it and the gunner falls. In `Bombard` a wheel comes off and lies flat, the cannon leans to that side and a door swings open. No explosion | clips `armoured_march_death`, `_horse_deathA`, `_man_march_death`; `armoured_ready_death` | the sheets of `testbed.py states` |
| The gunner is WoL's recruit with his hat: veteran, guard and imperial, on the cannons already built too | `<logic type="Tech">` in `armoured_crew.xml`; `UpdateVisual` in seven improvements (`TECHS` in `apply_fix.py`) | by hand, with the improvements |
| Plain steel doors, with no black window (JTMaston); the turret's band, the gunner and the harness in the owner's colour | `armoured_body.ddt`, `armoured_horse.gr2` | `armouredCannon-wol` |
| The wheels are flat discs cut out by the texture: a fifth of the triangles | `armoured_wheel.ddt`, its alpha | `armouredCannon-wol` |
| The ring and the shadow cover the cannon, and the horse has a shadow of its own | the two `<decal>`s | every film |
| Life, damage, range, rate of fire and cost are WoL's | nothing of them in `apply_fix.py`; the attack in `fahrpanzer.tactics` is a copy of `cannon.tactics` | |
| No other cannon changes | its own `fahrpanzer.tactics`: some 30 cannons share WoL's `cannon.tactics` | |
| It goes over an older version of itself and over WoL's own files, and comes out whole | `originals.json`; `OLD_LINES` and `if_present` in `apply_fix.py`, `_common/zipfix.py` | `tools/modder-tool/check.py` |

Without our DLL it still works, with less: the horse vanishes and appears at once, the carriage bends less and turns with the turret.

## How it was made

The model, its textures and every clip come from `tools/armoured_cannon_unit.py` of aoe3-blender-tools, with `armoured_cannon_look.py` (doors
and wheels), `_driver.py` (the gunner) and `_horse.py`, from WoL's Fahrpanzer and recruit and the game's covered wagon horse. They are on
its branch `claude/shoulder-launcher`, still only on the author's PC. The horse's near fore leg is the mirror of the far one: the game's own
goes out to the side.

What the next towed piece can take from it:

- A turn is judged on film, with the animal's own clips looked at, and never by its times alone. A unit with a horse ahead of it needs
  `towTurn` for those clips: no other key plays them.
- Bones named `bone_hold` and `bone_dome` give a turret that turns on a carriage that stays.
- A change of mode with several beats needs its real time: at 2 s both looked rushed. `<length>` takes whole seconds.
- The tactic for the road is called `Limber` and comes first in the file.

To look at it: a turn, a group of twelve beside twelve falconets, each change of mode and the aim, in a LAN match; and
`testbed.py states Fahrpanzer`, every sheet, since a match does not show a celebration or both deaths by itself. Its camera leaves before the
horse lies down and half cuts the celebration in tow: look at those two in its `states.mp4`, or film them in a match.

Not faults of this unit, since the falconet does them too: as it stops at its range, now and then it turns right round in one step and comes
back to its target, or it stays hitched there until the next order.

## Changes

- 2027-01-01: in tow it turns at 250 degrees a second (70 before), and `groupKeepsPace` went out, so that it turns and stands as the falconet.
  The user chose it on 2026-12-31 from three, after seeing that with no `towTurn` line the horse turned stiff. Gone with it, and agreed: the wide curve of
  4.8 m and the rows 7.4 m deep. Only two lines of the cfg change: no model, clip, texture or tactic.
  Looked at again that day, between two players: the turn, the group beside falconets, hitching and deploying, several clicks, the aim, the
  shot, the canter and both deaths; and every state but the gunner's bored gesture, which did not come.
