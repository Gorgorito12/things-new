Armoured Cannon animations, for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Armoured Cannon animations and press Apply. The unit is the
mod's own Fahrpanzer; its damage, range, rate of fire and cost stay the
same. In tow it goes as fast as the Falconet: 4 metres a second instead of 3,
and up to 6 to catch up with its group.

To fire, the gunner gets up, goes in by the doors and shuts them, and the
horse leaves the shafts, turns to its left and trots off, where it fades from
view. In Bombard the cannon has no horse and does not move from its place:
only the turret goes round. Back to Limber, the horse comes from behind at a
trot, stands before the cannon and backs it, and the gunner comes out and sits
down. Each takes 4 seconds; the mod's own take 2 and 4. An order to move, or
to attack something out of range, does it by itself, and the cannon deploys
again to fire.

When it fires, the barrel goes back into the turret by almost half of what
shows of it, and comes out again on its own, more slowly. The muzzle has a
flash and smoke.

In tow, the horse, the bed and the front wheels turn together, and the turret
follows them. Told to go another way, the team turns as fast as the falconet
does, in a small arc, and the horse bends its body and steps to the side
meanwhile. In a group the cannons stand and move as the game's own do: as close
to each other as falconets, with their horses and guns overlapping a little.
When the cannon is destroyed in tow the horse falls and the shafts drop with it;
in Bombard it leans on a broken wheel. There is no explosion.

The gunner is the mod's own recruit: a veteran, a guard with the cannon's
Guard improvement and an imperial one with its Imperial improvement, on the
cannons already built too. The doors are plain steel, and the wheels are flat
discs cut out by the texture, which leaves the model with a fifth of its
triangles.

The manager turns on six keys for it.

towTurn: in tow the horse turns at 250 degrees a second and shows its two clips
of a turn, Trot_left and Trot_right; a cannon that is left behind canters until
it is in its place again. hitchToMove: an order from Bombard hitches the cannon
up when it has to go, and the pointer shows the sword over a far enemy in
Bombard too. keepModeChange: several clicks do not make it start hitching up
again each time. These three change how the unit moves: in multiplayer every
player needs them.

Until 2026-12-31 the towTurn line said 70, which made the horse turn slowly, in
a wide curve, and groupKeepsPace kept the rows farther apart. Applying the pack
changes the 70 to 250 and takes the groupKeepsPace line out when they are
exactly the pack's own; a line that lists other units too, or has other values,
stays.

modeCheer: after a battle won in Bombard, where the gunner is inside, it stays at
rest. Without the key he and his horse are there from nowhere to celebrate, and
go again. In multiplayer every player needs it too.

fadeAttached, twice, makes the horse fade away and come back little by little;
without it the horse is there or not from one moment to the next. It changes
only what is drawn, and so does towBend. With towBend the turret rolls behind the
hitch as a real trailer does, bent by up to 65 degrees at any frame rate, and
the horse keeps walking until the turn ends. Ready to fire, the carriage stays
as it stopped while the turret aims; back in tow, it follows the horse as soon
as the unit moves, and the barrel goes on looking where it last aimed. Where it
stops in tow, the cannon comes to stand straight behind the horse. Without the
key it bends less, and to aim the whole cannon turns with the turret.

The pack replaces Fahrpanzer.xml, the unit's anim file, and adds its own
tactics file, fahrpanzer.tactics, because some 30 cannons share the mod's. In
protoy.xml the Fahrpanzer names it and has its new speed, and in techtreey.xml its seven
improvements refresh the look of the unit. If your copy of one of these places
is not as the mod has it, the pack refuses it and writes nothing; MANUAL.md
says what to do by hand.

Remove in Engine Ext Manager puts the previous files back and takes the keys
out.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. The script brings those two old lines up to date but adds no
key: add these lines to engine-ext/engine-ext.cfg.

towBend Fahrpanzer
towTurn Fahrpanzer 250 2.33 Trot_left Trot_right
hitchToMove Fahrpanzer
keepModeChange Fahrpanzer
modeCheer
fadeAttached Fahrpanzer Bombard_unlimber Bone_horse 1 0 2.85 3.85
fadeAttached Fahrpanzer Bombard_limber Bone_horse 0 1 0 0.55
