New minimised interface (WoL request #150, JTMaston's "Min UI revamp", 2026-12-21)
=================================================================================

Another design of the minimised in-game interface, with WoL's own wood, borders and icons. Only the minimised
interface changes (Options > minimised interface). The normal one shares two things with it: the age bar and the home
city's header stand a little more to the right there too. The observer's interface stays as it is.

What it does
------------
- The resources are a bar at the top left: each resource with its amount and, in brackets, who gathers it, then the
  shipments with their progress bar and the home city's flag. Oil comes in with the Great War, export only for the
  Asian panel, dancers only for the native one.
    click an icon: selects who gathers it (dancers: the ones at the fire pit)
    click an amount: the tribute screen (dancers: the fire pit)
- The population is a box of its own at the top right: used / housing, villagers, military. The last two are
  population, not a count of units (a click selects an idle one).
- The minimap has no box around it.
- The training queue of all buildings is a column beside the minimap.
- The unit panel: the unit's cost, population, train time, speed, line of sight and armor in a column; its portrait
  and hit points; and its attacks in four columns, Siege, Ranged, Hand and a fourth one for a special attack or a
  second one of a type. Each has the damage, range, rate of fire, area and projectiles, then the four multipliers
  farthest from 1 ("+N": more of them; the help text of any cell lists them all).
- The unit's orders are a row above the grid of buttons.
- With nothing selected, the unit panel and the grid of buttons are gone and the map fills the screen.

What it needs
-------------
Our DLL (dinput8.dll beside WoL's own uhc.dll, or our UHC.dll) with these lines, which apply_fix.py writes:
    minUIStats      fills the unit panel (minuirows.xml says how)
    multiplierDecimals   the multipliers as the data has them, 0.25x and not 0.3x (WoL's own DLL does it already)
    minUILayout     the map behind the panels, the grid's place, the panels hidden with nothing selected, and the
                    two populations
    techGadgets     six lines: the bar with oil from the Great War on, without it before

Installing
----------
    python apply_fix.py "<WoL folder>"              apply (backup in <WoL folder>\min-ui-revamp-backup\)
    python apply_fix.py "<WoL folder>" --check      what is applied
    python apply_fix.py "<WoL folder>" --restore    everything back as it was, byte for byte
Or from Engine Ext Manager's Packs tab.

With other packs
----------------
- Minimised unit panel (min-ui), Oil panel and Faith panel edit the same panels: use this pack or those. Engine Ext
  Manager takes them out first. This pack has no faith row and no income per second yet.
- Select fattened livestock adds a button to uimainnew.xml: apply it after this pack.
- Culture UI works on top: the layouts keep the names of WoL's own textures.

Files
-----
    data\*.xml       the twelve layouts, made from WoL's current ones by mockup\make_layout.py (do not edit them by
                     hand: change the script and run it again)
    originals.json   the SHA-256 of WoL's own copy of each (null: WoL has none, the game's own is used)
    minuirows.xml    what goes in the unit panel, for minUIStats
    art\             the icons: armor, line of sight, speed and train time (new), rate of fire and projectiles (from
                     min-ui), the ranged cavalry's, the five of a cost, and an empty one
