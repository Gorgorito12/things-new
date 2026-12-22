# Min UI revamp: decisions so far (2026-12-21)

- Version B (compact). Version A stays in the generator for comparison only.
- Only the minimized interface.
- No picture is squeezed: every icon keeps its own proportions on a 16:9 screen, 26 px, with air around it.
- New armor, line of sight, speed and training time icons, chosen by the user (options 11A, 12A, 13A and 14A), in `../art/ui/ingame/`. JTMaston is asked whether to keep the min-ui pack's ones instead (round 3, 2026-12-22). Ranged cavalry keeps his winged bullet, the min-ui pack's (2026-12-22; option 31B is dropped). No other icon is redrawn.
- Still to check in game: the training queue, clicks on the map beside the panels, the Golden Age in the power panel.
- Version F (2026-12-22, JTMaston's third round): flag, its bar around it (`uhcShipsRing`, a pie that the DLL fills) and the number together at the right of the age container; the age bar's colour by age (`ui\uhc\age_1..5`); queue rows as tall as today's (38 units) in the grid's columns, no words; portraits for contained units and groups; population between armor and line of sight, a row per armor type, `uhcStatSide1..3` for an eighth value; amounts and trickles in one line under the owner; every group of icons at its average size (`even_icons`).
- To check in game for F: that the pie draws around the flag, that the age bar's picture can be changed by age, and which picture the game gives a contained unit.

## Reviewing it in the studio

`make_review.py --out <folder>` builds the same layouts and scenes as a review for aoe3-blender-tools' studio
(`python -m studio --review <folder>`): every situation, any unit or building with what it trains and researches, and
comments, drawings and moved pieces kept in the folder. `tools/hud_review.py <folder> list` reads them; after taking
moved pieces into `make_layout.py`, run its `taken` and build the review again. The review in use is
`rea/min-ui-review` (local, not in git).
