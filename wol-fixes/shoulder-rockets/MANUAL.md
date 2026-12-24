# Install the Cohete and Mussak animations by hand

Work on a copy of Wars of Liberty with the game closed. Back up `art/WoL/units/artillery/cohete/cohete.xml`,
`art/WoL/units/artillery/Mussak/mussak.xml` and `data/tactics/coheteHowitzer.tactics` first.

1. Copy the `shoulder_*.gr2` files of [`files/art/`](files/art/) into the game's `art/` directory, keeping their
   subdirectories: eleven in `cohete`, eleven in `Mussak`.
2. Replace [`cohete.xml`](files/art/WoL/units/artillery/cohete/cohete.xml) and
   [`mussak.xml`](files/art/WoL/units/artillery/Mussak/mussak.xml) with the pack's. Every animation of the two files
   changes, so if yours have other changes, add yours to the pack's files.
3. In `data/tactics/coheteHowitzer.tactics`, in the `Limber` tactic (the one whose lines below name `Bombard_`
   animations; leave the `Bombard` tactic as it is), change

   ```xml
   <idleanim>Bombard_ranged_idle</idleanim>
   <boredanim>Bombard_bored</boredanim>
   <walkanim>Bombard_Walk</walkanim>
   <joganim>Bombard_Jog</joganim>
   <runanim>Bombard_Run</runanim>
   <deathanim>Bombard_Death</deathanim>
   ```

   to

   ```xml
   <idleanim>Idle</idleanim>
   <boredanim>Bored</boredanim>
   <walkanim>Walk</walkanim>
   <joganim>Jog</joganim>
   <runanim>Run</runanim>
   <deathanim>Death_by_melee</deathanim>
   ```

Keep the Windows line endings of the three files. With Unix line endings the game shows no unit, and a tactics file can
stop the AI from compiling. Rebuild any compiled `.xmb` file beside them, or move the stale copies out of the game folder.

Place a `Cohete` and a `Mussak` from the Scenario Editor to try it. No key is needed.

To remove a manual install, restore the three files and delete the `shoulder_*.gr2` files.
