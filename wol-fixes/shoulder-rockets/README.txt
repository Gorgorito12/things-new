Cohete and Mussak on the shoulder, for Wars of Liberty

In Engine Ext Manager, open Packs, select Cohete and Mussak on the shoulder
and press Apply. The pack needs no key and no DLL: it is art and one tactics
file.

Today the launcher of the Cohete and the Mussak stands unfolded beside the
gunner all the time, also when he walks. With the pack he carries it on his
right shoulder with its legs folded, as the Abus gunner carries his gun. To
fire, its two front legs stand on the ground, the tube rests on his shoulder
and points up 20 degrees. After the shot he lowers the tube, takes a rocket
from behind his hip, pushes it into the muzzle and lifts the tube again.
Standing, bored, cheering and dying have animations of their own too.

Damage, range, rate of fire, speed and cost stay the same: the shot and the
reload last what they lasted (3 seconds for the Cohete, 5 for the Mussak) and
the rocket leaves at the same moment.

The torch in his hand and the stick of dynamite are gone, because both hands
hold the tube. The third leg of the stand stays folded, because the shoulder
holds that end. The dark blotch under the unit is gone too.

The pack replaces cohete.xml, mussak.xml and coheteHowitzer.tactics, a tactics
file that only these two units use: its Limber tactic now names its own
animations instead of the ones of Bombard. If your copy of one of them has
other changes, the pack refuses it and writes nothing; MANUAL.md has the lines
to change by hand.

Remove in Engine Ext Manager puts the previous files back.

For console use, keep this folder beside wol-fixes/_common and run
python apply_fix.py <WoL folder>. Use --check to inspect or --restore to undo
the installation.
