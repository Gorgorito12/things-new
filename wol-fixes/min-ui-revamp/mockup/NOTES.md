# Min UI revamp: decisions so far (2026-12-21)

- Version B (compact). Version A stays in the generator for comparison only.
- Only the minimized interface.
- No picture is squeezed: every icon keeps its own proportions on a 16:9 screen, 26 px, with air around it.
- New line of sight and training time icons (options 12A and 14A), in `../art/ui/ingame/`; the speed icon is the min-ui pack's and there is no armor icon: each armor row shows its type's picture (JTMaston, 2026-12-22, fourth round). Ranged cavalry keeps his winged bullet, the min-ui pack's. No other icon is redrawn.
- Fifth message (2026-12-22): the shipment cost uses the ship of the rollovers, `ui\ingame\shipment` (0x5383E3 puts it beside a cost in `Ships`); then put it in the game.
- Fourth round (2026-12-22): the wide patrol and guard pictures are accepted; the age bar is green, gold, coppery orange, red, metallic gray; costs from the bottom up: shipments, oil, export, gold, wood, food. A shipment cost uses the game's `ingame_shipment_button_active` (77 units cost one).
- Still to check in game: the training queue, clicks on the map beside the panels, the Golden Age in the power panel.
- Version F (2026-12-22, JTMaston's third round): flag, its bar around it (`uhcShipsRing`, a pie that the DLL fills) and the number together at the right of the age container; the age bar's colour by age (`ui\uhc\age_1..5`); queue rows as tall as today's (38 units) in the grid's columns, no words; portraits for contained units and groups; population between armor and line of sight, a row per armor type, `uhcStatSide1..3` for an eighth value; amounts and trickles in one line under the owner; every group of icons at its average size (`even_icons`).
- To check in game for F: that the pie draws around the flag, that the age bar's picture can be changed by age, and which picture the game gives a contained unit.

## Reviewing it in the studio

`make_review.py --out <folder>` builds the same layouts and scenes as a review for aoe3-blender-tools' studio
(`python -m studio --review <folder>`): every situation, any unit or building with what it trains and researches, and
comments, drawings and moved pieces kept in the folder. `tools/hud_review.py <folder> list` reads them; after taking
moved pieces into `make_layout.py`, run its `taken` and build the review again. The review in use is
`rea/min-ui-review` (local, not in git).
