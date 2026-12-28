# Add the Cuban tents by hand

Work on a copy of Wars of Liberty with the game closed. Back up `data/protoy.xml` and `data/techtreey.xml` first.

1. Copy [`files/art/`](files/art/) and [`files/data/`](files/data/) into the game folder, keeping their subdirectories. No file of
   the mod is replaced.
2. In `data/protoy.xml`, copy the whole `<Unit>` of `WoLTentStable`, of `Barracks2` and of `Housebrazil2` to the end of the file, before `</Proto>`, and
   change these lines. The two numbers, `id` and `<DBID>`, are the same number and must be free.

   | Line | Copy of `WoLTentStable` | Copy of `Barracks2` | Copy of `Housebrazil2` |
   |---|---|---|---|
   | `name` | `WoLCubanTentStable` | `WoLCubanTentBarracks` | `WoLCubanTentHouse` |
   | `<AnimFile>` | `War of the Triple Alliance\Buildingsets\Cuban\cuban_tent_stable.xml` | `War of the Triple Alliance\Buildingsets\Cuban\cuban_tent_barracks.xml` | `War of the Triple Alliance\Buildingsets\Cuban\cuban_tent_house.xml` |
   | `<ObstructionRadiusX>` | 3.0000 | as it is | 1.5000 |
   | `<ObstructionRadiusZ>` | 5.0000 | as it is | 1.5000 |
   | `<DeadReplacement>` | `BuildingRubble5x3` | as it is | as it is |
   | `<PhysicsInfo>` | `stable` | as it is | as it is |

3. In the units that build them, add a `<Train>` line for each: copy the line of the Colombian tent and change the name. A button
   shows only when the player has the building.
4. In `data/techtreey.xml`, enable the three in the age 0 tech of the civilization:

   ```xml
   <Effect type ='Data' amount ='1.00' subtype ='Enable' relativity ='Absolute'>
   	<Target type ='ProtoUnit'>WoLCubanTentStable</Target></Effect>
   <Effect type ='Data' amount ='1.00' subtype ='Enable' relativity ='Absolute'>
   	<Target type ='ProtoUnit'>WoLCubanTentBarracks</Target></Effect>
   <Effect type ='Data' amount ='1.00' subtype ='Enable' relativity ='Absolute'>
   	<Target type ='ProtoUnit'>WoLCubanTentHouse</Target></Effect>
   ```

   If that tech enables `Barracks2`, `WoLTentStable` or `Housebrazil2`, take those out.
5. In the same file, the techs `HCCheapBarracksTeam`, `HCBarracksHPTeam` and `YPHCCheapWarAcademyTeam` have an effect on `Barracks2`.
   Copy each of those effects with `WoLCubanTentBarracks` as its target.

Keep the Windows line endings of the files. Rebuild `protoy.xml.xmb` and `techtreey.xml.xmb` if your folder has them, or move the
old ones out of the game folder.

To remove a manual install, restore the two files, and delete the `Cuban` folder and the five `cuban_tent_*.shp` files.
