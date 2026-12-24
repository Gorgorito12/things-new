Armoured Cannon animations, for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Armoured Cannon animations and press Apply. The unit is the
mod's own Fahrpanzer; its statistics and cost stay the same.

When it fires, the barrel goes back into the turret by almost half of what
shows of it, and comes out again on its own, more slowly. The muzzle has a flash and
smoke, which it did not have. The rate of fire is the same.

In tow, the horse, the bed and the front wheels turn together, joined by two
shafts that the model did not have, and the turret follows them. When the
horse falls, the shafts drop with it.

The manager turns on towBend for it. With the key the turret rolls behind the
hitch as a real trailer does, bent by up to 65 degrees at any frame rate, and
the horse keeps walking until the turn ends. Without the key it bends less and
is straight again at once, as the game's own falconet. The key changes only
what is drawn.

The pack replaces Fahrpanzer.xml, the unit's anim file. If your copy of it has
other changes, the pack refuses it and writes nothing; MANUAL.md says what to
do by hand.

Remove in Engine Ext Manager puts the previous file back and takes the key
out.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. The script does not write the key: add the line
towBend Fahrpanzer to engine-ext/engine-ext.cfg.
