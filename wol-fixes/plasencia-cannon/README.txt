Plasencia Mountain Gun for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Plasencia Mountain Gun and press Apply. The unit is the mod's
own IMPlasenciaCannon: the pack gives it its own art and tactics, and leaves
its statistics, cost and roster as the mod has them.

The pack installs a 500-triangle gun with one gunner and a pack mule. In
Bombard mode the gunner fires, reloads, pushes the gun by hand, and turns it
on the spot with short steps. In Limber mode the mule tows the gun: it walks
in to be hitched and walks out again, at its full size. The gun has a death
for each mode (the gun tips over; in tow the mule rears and falls), a bored
gesture and a cheer.

The gunner wears the striped uniform with blue cuffs, shoulder flaps and
trouser stripes, a belt with no braces, and JTMaston's jipijapa straw hat:
yellow, with a satin band and the red, yellow and red cockade high on the
right side of its crown.

The manager turns on moveStartAnimation for this unit, with its start, stop,
left and right clips and pmSteps. The key takes one line per unit, so another
unit's line stays as it is. Without the key the unit still works: it starts
and stops without the short clips and turns without steps.

Remove in Engine Ext Manager restores the previous files and its managed
configuration. Any superseded XMB caches are backed up with the original XML.
To update an installed pack, use Remove, then Apply the updated pack.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. Use --no-cfg when installing only the art and data.

See MANUAL.md for the file paths and the one line of protoy.xml for a fully
manual install.
