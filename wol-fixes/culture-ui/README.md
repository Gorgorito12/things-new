# Interface per culture

The in-game interface (minimised) takes its own textures for each family of civs (European, Asian, Middle Eastern
and the others: nine in all), and a second look from the Great War on. Only textures change; the layout stays.

## What it installs

- `data\uhc\cultureui.xml`: the nine families and the suffix of each (`eu`, `an`, `la`, `ns`, `af`, `as`, `me`, `na`,
  `po`), with a Great War stage (`<suffix>_gw`) on the tech `GreatWarizeALL`. Beside our `dinput8.dll` it goes to
  `engine-ext\cultureui.xml` instead.
- The key `cultureUI` (Engine Ext Manager writes it in its own block of `engine-ext\engine-ext.cfg`).
- With the option **Folder with the style textures**: the textures of that folder's `ui\ingame\` (named
  `<texture>_<suffix>.ddt` or `<texture>_<suffix>_gw.ddt`) are copied to `art\ui\ingame\`. A family with no
  textures keeps today's interface, so the pack can be applied before any art is ready.

## The art

The textures are made with aoe3-blender-tools' templates (`templates\` here lists them). `make_test_styles.py` makes
provisional recoloured textures for a test, not art for the mod; `A3_test_styles_preview.png` shows them.
`inventory.md` lists the interface textures, and `feasibility-20261127.md` how the key was worked out.

## Apply and remove

In Engine Ext Manager: Packs, then Apply (Remove undoes it). From the console:

```
python apply_fix.py "<WoL folder>" [--styles <folder>]
python apply_fix.py "<WoL folder>" --check
python apply_fix.py "<WoL folder>" --restore
```

A backup of every file it changes goes to `<WoL folder>\culture-ui-backup\` first.
