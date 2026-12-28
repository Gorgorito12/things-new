# Min UI revamp: decisions so far (2026-12-21)

- Version B (compact). Version A stays in the generator for comparison only.
- Only the minimized interface.
- No picture is squeezed: every icon keeps its own proportions on a 16:9 screen, 26 px, with air around it.
- New line of sight and training time icons (options 12A and 14A), in `../art/ui/ingame/`; the speed icon is the min-ui pack's and there is no armor icon: each armor row shows its type's picture (JTMaston, 2026-12-22, fourth round). Ranged cavalry keeps his winged bullet, the min-ui pack's. No other icon is redrawn.
- Fifth message (2026-12-22): the shipment cost uses the ship of the rollovers, `ui\ingame\shipment` (0x5383E3 puts it beside a cost in `Ships`); then put it in the game.
- Fourth round (2026-12-22): the wide patrol and guard pictures are accepted; the age bar is green, gold, coppery orange, red, metallic gray; costs from the bottom up: shipments, oil, export, gold, wood, food. 77 units cost a shipment.
- Still to check in game: the training queue, clicks on the map beside the panels, the Golden Age in the power panel.
- Version F (2026-12-22, JTMaston's third round): flag, its bar around it (`uhcShipsRing`, a pie that the DLL fills) and the number together at the right of the age container; the age bar's colour by age (`ui\uhc\age_1..5`); queue rows as tall as today's (38 units) in the grid's columns, no words; portraits for contained units and groups; population between armor and line of sight, a row per armor type, `uhcStatSide1..3` for an eighth value; amounts and trickles in one line under the owner; every group of icons at its average size (`even_icons`).
- To check in game for F: that the pie draws around the flag, that the age bar's picture can be changed by age, and which picture the game gives a contained unit.
- Seventh message (2026-12-22, after the merge of F): each resource bar as long as its resources (64 units each); the banners hang from it; the population as wide as its content, in the middle between the age and the menu; the unit's name in the middle of its strip, up while there is a line under it (`<unitName strip under>`); the grid's pictures fill their cells, 30 x 33 units, a fifth wider than tall (WoL's are a third): the exception to "no picture is squeezed"; the range as big as the clock's dial (`range_icon`).
- Eighth message (2026-12-22): that was approved; the Maneuver icon with a thinner bullet and thicker wings (`maneuver_icon.py`). The training column was seen in game: units in training green, shipments yellow, units mustered blue. It shows ten; the game leaves out the rest, and only with the option "Show Unit Training Queue". Chat lines and notices cross the column; WoL's own file has a row above the minimap (0 521 320 553). Asked JTMaston which one to keep.
- Tenth message (2026-12-23): the round corners are approved, in the menu that the normal interface shares too. The area's target as wide as the range's cross, with the same black edge (`dial_icons`). "Minimal buttons", read as the minimap's (chat, flare, filter, explorer): the panels' wood and rope (`map_buttons`), WoL's own shape and its pictures from the big minimap, and 1 unit further out so that both pairs mirror round the map. JTMaston approved them; then, asked for more contrast, the pictures got lighter with a thin black edge and darker wood behind, and the flare is orange, not red on red wood. The normal interface has the same four pictures, so these have their own names (`ui\ingame\uhc_map_*`); the game gives the filter's button its picture (`MinimapFilter…Min` in `buttonsets.xml`): the DLL must give it these in the minimized one.
- In the game (2026-12-23, my copy, not in `main` yet). What it changed in the layout: everything the layout adds is inside one of the game's own gadgets, as a switch to the normal interface left the rest on the screen; the population's box is 4 units wider at each side, or "188 / 200" was cut at 1024x768; the right-hand attack values reach 8 units further ("0.75x" at 4:3); the grid's big pictures stand over whole cells (`check_layout.py` checks it).
- "min UI panels and icons" (JTMaston, 2026-12-27; built 2026-12-28): the whole cell of a resource selects its gatherers, Shift for all (the
  game's own `uiFindResourceGatherers` does it), and no diplomacy window; the green shipment bar with bevel, sheen and a brass rim; the letters
  "XP" in place of the medal; the icons of resources and values brought to one sharpness and size with their colours kept; and "Legacy UI",
  an option of the player: resources beside the minimap, population and home city over them, no military population. Both arrangements
  are in the same files (`uhcBarOld...`, `uhc...Old`, `uhcLegacy-...`), so a change to one must be looked at in the other.
- An amount is one line tall: at 1024x768 the gatherers of a five-figure amount went to a second line, over the next resource.

## Reviewing it in the studio

`make_review.py --out <folder>` builds the same layouts and scenes as a review for aoe3-blender-tools' studio
(`python -m studio --review <folder>`): every situation, any unit or building with what it trains and researches, and
comments, drawings and moved pieces kept in the folder. `tools/hud_review.py <folder> list` reads them; after taking
moved pieces into `make_layout.py`, run its `taken` and build the review again. The review in use is
`rea/min-ui-review` (local, not in git).
