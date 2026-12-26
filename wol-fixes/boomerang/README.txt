Returning Boomerang for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Returning Boomerang and press Apply. The unit is the mod's own
WOLBoomerang: the pack changes what it throws and how, and leaves its
statistics, cost and roster as the mod has them.

Today the unit throws a knife and its boomerang never leaves the hand. With
the pack it throws the boomerang itself, spinning about its own centre and
leaning to one side. It flies a narrow oval at one pace, out to the target
and back. The thrower watches it come, steps towards it with the arm
stretched out, catches it, lets it swing on past the hip and comes round into
the next throw. The hand is empty from the release until the catch. The way back hits nothing and deals no damage, and the rate of fire
stays the same.

The pack adds one projectile unit, WOLBoomerangProjectile (a copy of the
copy's own Knife with the boomerang's model), gives the thrower its own
tactics file, wolboomerang.tactics (the mod's nativeBolas.tactics with the
projectile and the <ReturnProjectile> tag; the other units of that file are
not touched), adds two clips to the boomerang in the unit's anim file, and
gives the body a reload of its own, the catch, instead of the tomahawk
warriors', who bend down for another axe.
The throw keeps its first animation only: the boomerang leaves the hand at
one fixed moment, and the other two release at another time.

The manager turns on returningProjectile. The key changes the simulation
(one more projectile a throw): in multiplayer every player needs the pack
and the key. Without the key the boomerang flies out and does not come back.

Remove in Engine Ext Manager restores the previous files and its managed
configuration. Any superseded XMB caches are backed up with the original XML.
To update an installed pack, use Remove, then Apply the updated pack.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. Use --no-cfg when installing only the art and data.

See MANUAL.md for the file paths and the lines to change for a fully manual
install.
