# Install the Returning Boomerang by hand

Work on a copy of Wars of Liberty with the game closed. Before editing, back up `data/protoy.xml`,
`art/WoL/units/infantry/boomerang/boomerang.xml` and the configuration.

1. Copy [`files/art/`](files/art/) into the game's `art/` directory, keeping its subdirectories, and
   [`wolboomerang.tactics`](files/data/tactics/wolboomerang.tactics) to `data/tactics/`.
2. In `data/protoy.xml`, copy the unit `Knife` to the end of the table as a new unit `WOLBoomerangProjectile`, with an
   `id` and a `DBID` no other unit has, and `<AnimFile>WoL\units\infantry\boomerang\boomerang_projectile.xml</AnimFile>`.
3. In the unit `WOLBoomerang`, change `<Tactics>nativeBolas.tactics</Tactics>` to
   `<Tactics>wolboomerang.tactics</Tactics>`, `<ProjectileProtoUnit>Knife</ProjectileProtoUnit>` to
   `<ProjectileProtoUnit>WOLBoomerangProjectile</ProjectileProtoUnit>`, and in its `VolleyAttack` ProtoAction
   `<Projectile>Knife</Projectile>` to `<Projectile>WOLBoomerangProjectile</Projectile>`.
4. In `art/WoL/units/infantry/boomerang/boomerang.xml`, in the attachment `boomerang`, add after its `Idle` anim:

   ```xml
   <anim>
       Volley_standing_attack
       <assetreference type="GrannyAnim">
           <file>WoL\units\infantry\boomerang\boomerang_throw</file>
       </assetreference>
       <component>boomerang</component>
   </anim>
   <anim>
       Volley_standing_reload
       <assetreference type="GrannyAnim">
           <file>WoL\units\infantry\boomerang\boomerang_catch</file>
       </assetreference>
       <component>boomerang</component>
   </anim>
   ```

   and in the body's `Volley_standing_attack` remove the two `assetreference` blocks of `volley_ranged_attack2` and
   `volley_ranged_attack3`, keeping `volley_ranged_attack`. Keep the file's Windows line endings: saved with Unix
   line endings, the game shows no unit at all.
5. Rebuild any compiled `.xmb` file of `protoy.xml`, of the tactics and of the anim file, or move the stale copies out
   of the game folder so the game reads the loose data. Keep them with your backup for removal.
6. Install Engine Extensions beside WoL's DLL and add this line to `engine-ext/engine-ext.cfg`:

   ```cfg
   returningProjectile
   ```

The tag that makes the boomerang come back is in `wolboomerang.tactics`:
`<ReturnProjectile time="1.73" out="0.5" arc="0.2" height="1.4">WOLBoomerangProjectile</ReturnProjectile>`. `time` is
the seconds from the throw to the catch; 1.73 fits the unit's rate of fire of 3. `out="0.5"` makes the way out take
half of it, so the boomerang flies out and back at the same pace.

Place the unit from the Scenario Editor to try it. With Engine Extensions, check the launch log for
`returningProjectile: applied`.

To remove a manual install, restore the backed-up table, anim file, XMBs and configuration, and remove the files you
added.

## What it looks like

The throw, the way back and the same scene without the key are filmed in the modding guide, under
`returningProjectile`.
