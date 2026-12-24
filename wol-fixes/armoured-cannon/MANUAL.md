# Install the Armoured Cannon animations by hand

Work on a copy of Wars of Liberty with the game closed. Back up `art/units/artillery/Fahrpanzer/Fahrpanzer.xml` and the
configuration first.

1. Copy the ten `armoured_*.gr2` files of
   [`files/art/units/artillery/Fahrpanzer/`](files/art/units/artillery/Fahrpanzer/) into the game's
   `art/units/artillery/Fahrpanzer/`.
2. Replace [`Fahrpanzer.xml`](files/art/units/artillery/Fahrpanzer/Fahrpanzer.xml) with the pack's. Every animation of
   the file changes, so if yours has other changes, add yours to the pack's file. Keep its Windows line endings: with Unix
   line endings the game shows no unit.
3. Rebuild any compiled `.xmb` file beside it, or move the stale copy out of the game folder.
4. Install Engine Extensions beside WoL's DLL and add this line to `engine-ext/engine-ext.cfg`:

   ```cfg
   towBend Fahrpanzer
   ```

The bend is in the `<linksection>` entries of the two components, `tow` and `gun`: the turret, the barrel and the rear
wheels are behind the hitch, and the bed, the shafts and the front wheels turn with the horse. Both models use the same
mesh names, so that the one that unhitches starts as bent as the towed one was.

Place the unit from the Scenario Editor to try it, and check the launch log for `towBend: applied`. Without the DLL
everything else works, and the carriage bends less.

To remove a manual install, restore the anim file and the configuration, and delete the `armoured_*.gr2` files.
