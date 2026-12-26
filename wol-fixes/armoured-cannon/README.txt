Armoured Cannon animations, for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Armoured Cannon animations and press Apply. The unit is the
mod's own Fahrpanzer; its statistics and cost stay the same.

When it fires, the barrel goes back into the turret by almost half of what
shows of it, and comes out again on its own, more slowly. The muzzle has a flash and
smoke, which it did not have. The rate of fire is the same.

The horse never leaves the cannon. To fire, it stops and steps aside with the
front wheels and the shafts, and only the turret goes round. On the way back
into tow the turret looks to the rear again and the horse walks to the front.
Deployed and on the move, it draws the cannon at a slow walk. When it falls,
the shafts, which the model did not have, drop with it.

In tow, the horse, the bed and the front wheels turn together, and the turret
follows them. Long straight marches no longer jerk: the carriage used to surge
a little every two seconds, out of step with the horse.

The manager turns on towBend for it. With the key the turret rolls behind the
hitch as a real trailer does, bent by up to 65 degrees at any frame rate, and
the horse keeps walking until the turn ends. Ready to fire, the carriage stays
as it stopped while the turret aims, and the horse steps out of the barrel's
way. Without the key it bends less, and to aim the carriage and the horse turn
with the turret. The key changes only what is drawn.

The pack replaces Fahrpanzer.xml, the unit's anim file. If your copy of it has
other changes, the pack refuses it and writes nothing; MANUAL.md says what to
do by hand.

Remove in Engine Ext Manager puts the previous file back and takes the key
out.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. The script does not write the key: add the line
towBend Fahrpanzer to engine-ext/engine-ext.cfg.
