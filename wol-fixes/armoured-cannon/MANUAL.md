# Install the Armoured Cannon animations by hand

Work on a copy of Wars of Liberty with the game closed. Back up `art/units/artillery/Fahrpanzer/Fahrpanzer.xml`,
`data/protoy.xml`, `data/techtreey.xml` and the configuration first.

1. Copy the `armoured_*` files of [`files/art/units/artillery/Fahrpanzer/`](files/art/units/artillery/Fahrpanzer/) into the game's
   `art/units/artillery/Fahrpanzer/`.
2. Replace [`Fahrpanzer.xml`](files/art/units/artillery/Fahrpanzer/Fahrpanzer.xml) with the pack's. Every animation of
   the file changes, so if yours has other changes, add yours to the pack's file. Keep the Windows line endings of the `.xml`
   files: with Unix line endings the game shows no unit. WoL's `horse.xml` stays as it is, but this file no longer uses it.
3. Copy [`fahrpanzer.tactics`](files/data/tactics/fahrpanzer.tactics) into `data/tactics/`. It is `cannon.tactics` with a speed of 0
   in `Bombard` and 4 seconds from `Limber` to `Bombard`, 2 in the mod's.
4. In `data/protoy.xml`, in the unit `Fahrpanzer`, change `<Tactics>cannon.tactics</Tactics>` to
   `<Tactics>fahrpanzer.tactics</Tactics>`, `<MaxVelocity>3.0000</MaxVelocity>` to `<MaxVelocity>4.0000</MaxVelocity>` and
   `<MaxRunVelocity>5.0000</MaxRunVelocity>` to `<MaxRunVelocity>6.0000</MaxRunVelocity>`, the speeds of the `Falconet`.
5. In `data/techtreey.xml`, add this effect to `GuardFahrpanzer`, `GuardFahrpanzerRo`, `GuardFahrpanzerBu`,
   `ImperialFahrpanzerGr`, `ImperialFahrpanzerSe`, `ImperialFahrpanzerRo` and `ImperialFahrpanzerBu`. It makes the cannons already
   built change their gunner:

   ```xml
   <Effect type ='Data' amount ='0.00' subtype ='UpdateVisual' unittype ='Fahrpanzer' relativity ='Absolute'>
   	<Target type ='Player' /></Effect>
   ```
6. Rebuild any compiled `.xmb` file beside them, or move the stale copies out of the game folder.
7. Install Engine Extensions beside WoL's DLL and add these lines to `engine-ext/engine-ext.cfg`:

   ```cfg
   towBend Fahrpanzer
   towTurn Fahrpanzer 250 2.33 Trot_left Trot_right
   hitchToMove Fahrpanzer
   keepModeChange Fahrpanzer
   modeCheer
   fadeAttached Fahrpanzer Bombard_unlimber Bone_horse 1 0 2.85 3.85
   fadeAttached Fahrpanzer Bombard_limber Bone_horse 0 1 0 0.55
   ```

   The four in the middle, from `towTurn` to `modeCheer`, count in the simulation, so in multiplayer every player needs the same
   lines. If the file already has `towTurn Fahrpanzer 70 2.33 Trot_left Trot_right`, from the pack as it was before 2026-12-31, change
   its 70 to 250 (with two lines for the cannon the first one counts), and delete `groupKeepsPace Fahrpanzer`: they make the cannon
   turn slowly and keep a group's rows apart.

The bend is in the `<linksection>` entries of the model's component: the bed, the doors, the turret, the barrel and the rear
wheels are behind the hitch, and the front axle, the shafts and the front wheels turn with the horse. The key finds two bones
by their names, `bone_hold` (the carriage) and `bone_dome` (the turret), and turns them as the unit aims. Keep those names if you
export the model again.

Place the unit from the Scenario Editor to try it, and check the launch log for `applied` after each of the six keys. Without the
DLL the new models and clips work, but the horse vanishes and appears at once, the carriage bends less, it turns with the turret to aim, and a cannon in Bombard stands
still when it is sent less than 50 m away: press Limber first.

To remove a manual install, restore the four files and delete the `armoured_*` files and `fahrpanzer.tactics`.
