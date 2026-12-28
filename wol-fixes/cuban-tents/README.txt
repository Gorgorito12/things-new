CUBAN TENTS: A STABLE, A BARRACKS AND A HOUSE OF CANVAS
=======================================================

What it does
------------
Adds three buildings to Wars of Liberty, for the Cuban civilization:

  WoLCubanTentStable      a stable:  3 x 5, trains what WoLTentStable trains
  WoLCubanTentBarracks    a barracks: 4 x 4, trains what Barracks2 trains
  WoLCubanTentHouse       a house:   3 x 3, gives 5 population, in three looks

They are copies of the three Colombian tents of your own files (WoLTentStable, Barracks2 and Housebrazil2), with other
art: cost, hitpoints, age, units and upgrades are the same. Colombia keeps its tents: their files and their units are
not touched.

The house is one building with three looks. The game picks one when the house is placed, as it does with every house
(the Variation logic of the anim file), and that house keeps it. It stands on 3 x 3 metres: 0.56 of the ground of a
normal house (4 x 4). In WoL's files the Colombian tent house already gives half of what a normal house gives and costs
half (5 population for 50 wood, 600 hitpoints), so none of those numbers was changed. Houses placed in a row touch, and
their ropes and boxes go into the next one, as the roofs of the normal houses do.

Each is built as the game's own buildings are: the game's shared stages 1 and 2 (2x2, 3x5 and 4x4 in
buildings\constructions), then the game's stage 3 with the one building stage of the tent inside it (the file that ends in
_con), then the finished tent. After that, a damaged model with 4 impact points (3 in each look of the house; 4 or 5 loose
pieces a point), and a collapse of 2 seconds. The band along the edge of the canvas takes the player's colour, and the pole
of the stable and of the barracks flies the flag of the civilization.

No DLL key is needed.

How to use it
-------------
Close the game first. With Engine Ext Manager: tick the pack, fill in the two boxes below if you need them, apply.
From the console:

  python apply_fix.py "<WoL folder>" --civ-tech NAME --builders A,B
  python apply_fix.py "<WoL folder>" --check
  python apply_fix.py "<WoL folder>" --restore

  --civ-tech NAME   the age 0 tech of the Cuban civilization in data\techtreey.xml (for example Age0Cuban). That
                    tech enables the three new buildings. If it enables Barracks2, WoLTentStable or Housebrazil2
                    today, the Cuban ones take their place.
  --builders A,B    the units that build them, when they are not units that already build the Colombian tents.

Without --civ-tech the buildings are in the game and in the Scenario Editor, and no civilization has them. So the
pack can go in before the civilization is ready: restore it and apply it again with the name of the tech.

What it changes
---------------
- Adds art\War of the Triple Alliance\Buildingsets\Cuban\ and five collision shapes in data\physics\.
- data\protoy.xml: the three units at the end, with the next free numbers, and one button beside each button of a
  Colombian tent. The game shows only the button of the building the player has.
- data\techtreey.xml: three home city cards name Barracks2 (HCCheapBarracksTeam, HCBarracksHPTeam and
  YPHCCheapWarAcademyTeam). They now also change WoLCubanTentBarracks.
- A backup goes to cuban-tents-backup\ and --restore puts every file back.

To know
-------
- The AI scripts name buildings one by one. An AI that plays Cuba needs the three new names in them. It also needs
  buildinglarge.xml in the <PlacementFile> of the stable and the barracks: with the 50 m of tent.xml it finds no place
  for them in its base. The guide has the lines.
- WoL does not let the Colombian tents be built within 50 metres of your own Town Center (data\placementrules, tent.xml),
  and the copies keep that rule, the house too. To place the Cuban house like any house, change its <PlacementFile> to
  buildingsmall.xml.
- One look for all the ages. To give another cloth to an age, put a Tech logic (the one the other houses use for their
  ages) round the Variation one of the finished house in cuban_tent_house.xml, with the new models.
- In multiplayer every player needs the pack, as with any change of protoy.xml.
- The buildings use the names and descriptions of the Colombian ones (Tent Stable, Tent Barracks, Tent House).
- MANUAL.md says how to do the same by hand.
