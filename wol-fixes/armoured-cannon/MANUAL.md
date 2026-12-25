# Install the Armoured Cannon animations by hand

Work on a copy of Wars of Liberty with the game closed. Back up `art/units/artillery/Fahrpanzer/Fahrpanzer.xml` and the
configuration first.

1. Copy `armoured_horse.xml` and the 16 `armoured_*.gr2` files of
   [`files/art/units/artillery/Fahrpanzer/`](files/art/units/artillery/Fahrpanzer/) into the game's
   `art/units/artillery/Fahrpanzer/`.
2. Replace [`Fahrpanzer.xml`](files/art/units/artillery/Fahrpanzer/Fahrpanzer.xml) with the pack's. Every animation of
   the file changes, so if yours has other changes, add yours to the pack's file. Keep its Windows line endings: with Unix
   line endings the game shows no unit. WoL's `horse.xml` stays as it is, but this file no longer uses it.
3. Rebuild any compiled `.xmb` file beside it, or move the stale copy out of the game folder.
4. Install Engine Extensions beside WoL's DLL and add this line to `engine-ext/engine-ext.cfg`:

   ```cfg
   towBend Fahrpanzer
   ```

The bend is in the `<linksection>` entries of the model's component: the bed, the turret, the barrel and the rear wheels
are behind the hitch, and the front axle, the shafts and the front wheels turn with the horse. The key finds three bones
by their names, `bone_hold` (the carriage), `bone_dome` (the turret) and `bone_fore` (the front axle), and turns them as
the unit aims. Keep those names if you export the model again.

Place the unit from the Scenario Editor to try it, and check the launch log for `towBend: applied`. Without the DLL
everything else works, but the carriage bends less, and it turns with the turret to aim.

To remove a manual install, restore the anim file and the configuration, and delete `armoured_horse.xml` and the
`armoured_*.gr2` files.
