# Install the Plasencia Mountain Gun by hand

Work on a copy of Wars of Liberty with the game closed. Before editing, back up `data/protoy.xml` and any file that already exists under `art/WoL/units/immigrants/plasencia/` in the copy.

1. Copy [`files/art/`](files/art/) into the game's `art/` directory, keeping its subdirectories. Copy
   [`plasencia500.tactics`](files/data/tactics/plasencia500.tactics) to `data/tactics/`.
2. In `data/protoy.xml`, in the unit `IMPlasenciaCannon`, change `<Tactics>dynamitecannon.tactics</Tactics>` to
   `<Tactics>plasencia500.tactics</Tactics>`. Nothing else of the unit changes: its `AnimFile` already names
   `WoL\units\immigrants\plasencia\cannon.xml`.
3. Rebuild any compiled `.xmb` file of `protoy.xml` and of the tactics, or move the stale copies out of the game
   folder so the game reads the loose data. Keep them with your backup for removal.
Keep the Windows line endings of `cannon.xml`: saved with Unix line endings, the game shows no unit at all (seen
on 2026-12-18).

Place the unit from the Scenario Editor to try it. The pack needs no key of the DLL.

To remove a manual install, restore the backed-up table and XMBs, and remove the files you added.

## What it looks like

The videos of this gun in the modding guide, under `moveStartAnimation`, show start, stop and side clips and
steps on a turn in place. The pack carried them until 2026-12-21 and no longer does: the gun moves and turns
with its march alone, and its gunner wears the uniform and stands where the README says.
