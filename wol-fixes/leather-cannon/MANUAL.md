# Install the Cuban Leather Cannon by hand

Work on a copy of Wars of Liberty with the game closed. Before editing, back up the XML tables,
configuration, and any cannon files that already exist in the copy.

1. Copy [`files/art/`](files/art/) into the game's `art/` directory, keeping its subdirectories. Copy
   [`leather_cannon.tactics`](files/data/tactics/leather_cannon.tactics) to `data/tactics/`.
2. Merge the two `Unit` nodes from [`leather-cannon-protos.xml`](files/data/merge/leather-cannon-protos.xml)
   under `Proto` in `data/protoy.xml`. Use the names `LeatherCannon` and `LeatherCannonball` to find existing
   entries. Check that IDs and DBIDs `25000` and `25001` are available for those two units before merging.
3. Merge the three `String` nodes from
   [`leather-cannon-strings-en.xml`](files/data/merge/leather-cannon-strings-en.xml) under the active `Language`
   in `data/stringtabley.xml`. Keep the table's encoding. If your launcher switches languages, update the
   corresponding `translations/*/stringtabley.xml` tables too. Check IDs `9000091` to `9000093` first.
4. Rebuild any compiled `.xmb` files for the edited XML and tactics, or move the stale copies out of the game
   folder so the game can read the loose data. Keep them with your backup for removal.
5. For the half-second rammer stow, the pickup on arrival and groups that keep their pace, install Engine Extensions
   beside WoL's DLL. Add these lines to `engine-ext/engine-ext.cfg`. In multiplayer every player needs the second one.

   ```cfg
   moveStartAnimation LeatherCannon Bombard Bombard_push_start Bombard_push_stop
   groupKeepsPace LeatherCannon
   ```

Place **Leather Cannon** from the Scenario Editor to try it. If using Engine Extensions, right-click open terrain
with the idle cannon selected and check the launch log for `moveStartAnimation: applied` and `groupKeepsPace: applied`. Civilization training
requires the receiving mod to add the unit to a roster.

To remove a manual install, restore the backed-up tables, tactics, XMBs and configuration. Remove the files you
added under the cannon's art directory and restore any files you replaced there.

## Death animations

The regular death (99%) plays without flames or an explosion. The alternate death (1%) keeps the explosion.
The WoL test forced each variant to show it. The regular death is shown first, including 20 cannons dying
together. The alternate death begins at 0:11 in the full video. The footage was recorded on 2026-12-07
using the previous hat mesh and band texture.

![Death animation comparison](../../docs/media/leatherCannonDeaths-wol.gif)
[Full video (MP4)](../../docs/media/leatherCannonDeaths-wol.mp4)

## Shared cream hat

The standard white uniform and the green `FieldGun` uniform share a cream hat with a fixed black band.
The brim has 12 sides and the mesh has 48 triangles. In the WoL test, two allied players' cannons
receive the uniform upgrade, then the selected cannon plays the forced alternate death and its hat detaches.

![Shared hat before and after FieldGun](../../docs/media/leather-cannon-cream-hat-review.gif)
[Full video (MP4)](../../docs/media/leather-cannon-cream-hat-review.mp4)
