Plasencia Mountain Gun for Wars of Liberty

In Engine Ext Manager, install the latest Engine Extensions DLL, then open
Packs, select Plasencia Mountain Gun and press Apply. The unit is the mod's
own IMPlasenciaCannon: the pack gives it its own art and tactics, the
culverin's times and the falconet's speed, and leaves its other statistics,
cost and roster as the mod has them. It goes at 4 (it was 3) and runs at 6 (it
was 5), pushed by hand too. It fires every 6 s (it was 5), goes into Bombard in 2 s and back into
Limber in 4 (it was 2). A speed or a rate of fire the team has changed since
is kept.

The pack installs a 500-triangle gun with one gunner and a pack mule. The
gunner stands at the gun's left, between the wheel and the end of the trail,
breathing, his weight going from one leg to the other. In Bombard mode the
barrel points about 20 degrees up; it rises by itself while the gun is
unhitched and comes down while it is hitched. To fire he pays a cord
out of his fist to the gun, jerks it and ducks from the shot. The gun rolls back
until its wheel is at his foot, its trail lifts and falls; he takes the wheel
and pushes the gun home with his body. To reload he opens the breech by its
handle, takes a charge out of the pouch on his belt, rams it and shuts the
breech. To move he goes round to the trail's end, lifts it and pushes the gun
at a jog, both hands on the trail, which rises and falls with his steps; when he
stops he sets it down and goes back to his place. Told to move in the middle
of a fight, he drops what he is at and runs to the trail. In Limber mode the mule tows the
gun: it walks in to be hitched and walks out again, at its full size. It is
the game's own Missionary's mule, with its blanket in the player's colour and
its textures read from the game. On the move the mule trots and the gunner jogs
at its side with a hand on the harness. Standing still they breathe, the mule moves its
tail, and now and then he pats it on the back. In a turn the gun bends at the hitch, up to 90
degrees when the mule turns back on itself, and follows it. The gun
has a death for each mode (the gun tips over; in tow the mule rears and
falls), a bored gesture and a cheer.
The selection ellipse is centred on the gun and reaches back to the gunner.
The gun's metal is worn: a dull shine, with a little rust, grime and damage.

The gunner wears the striped uniform with blue cuffs, shoulder flaps and
trouser stripes, a belt with no braces, and JTMaston's jipijapa straw hat:
yellow, with a satin band and the red, yellow and red cockade high on the
right side of its crown.

The manager turns on moveStartAnimation for this unit, with its start and stop
clips, a quick start for a fight, and blend. The gun waits 0.9 s, while he takes
the trail, before it moves, and 0.55 s in a fight. Where the game moves the gun
by itself, blend makes him walk to the trail and back, and step round with the
gun when it turns on the spot to aim; the mule steps until its turn ends, and
the gun bends at the hitch the same at any frame rate. The key takes one line per unit, so another unit's line stays as it is. Without the key
the unit still works: he is behind the trail at once when the gun moves.

It also turns on groupKeepsPace for it: several guns chosen together walk on
after an order without going round each other first, and one that is left behind
hurries to its place while the others keep their pace. In tow their rows are
farther apart, so that no mule walks in the gun before it. It changes how the
unit moves, so in multiplayer every player needs it.

Remove in Engine Ext Manager restores the previous files and its managed
configuration. Any superseded XMB caches are backed up with the original XML.
To update an installed pack, use Remove, then Apply the updated pack.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation. Use --no-cfg when installing only the art and data.

See MANUAL.md for the file paths and the one line of protoy.xml for a fully
manual install.
