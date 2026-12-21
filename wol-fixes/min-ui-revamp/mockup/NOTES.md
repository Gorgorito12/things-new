# Min UI revamp: decisions so far (2026-12-21)

- Version B (compact). Version A stays in the generator for comparison only.
- Only the minimized interface.
- No picture is squeezed: every icon keeps its own proportions on a 16:9 screen, 26 px, with air around it.
- New armor, line of sight, speed and training time icons, chosen by the user (options 11A, 12A, 13A and 14A), in `../art/ui/ingame/`. The ranged cavalry icon (Maneuver, `AbstractRangedCavalry`) is a rider aiming a carbine, copper coat, whole horse (option 31B, the first version), in `../art/WoL/ui/ingame/staticons/stat_icon_ranged.ddt`; it replaces the winged bullet. No other icon is redrawn.
- Still to check in game: the training queue, clicks on the map beside the panels, the Golden Age in the power panel.
