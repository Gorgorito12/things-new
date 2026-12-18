THE LATEST CHANGES BOX OF THE HOME SCREEN, IN THE LOOK OF THE MAP DESCRIPTIONS (2026-12-18)
==========================================================================================

What it does
------------
The box at the bottom right of the home screen ("Current Version: ..." and "What's new: ...") gets the look of the map
descriptions on the loading screen:
  - the same dark panel (ui\core_ui\shaded_dark) instead of the purple bar and the light shade;
  - the same frame with its four corners (ui\core_ui\faded_trim_*);
  - the same fonts: the version as a gold title (SPCLoadingTitle 40) and the changes in SPLoadingScreenText 14.
The box stands 8 units from the right and bottom edges, corners included (in the layout's 1024 x 768 space), and clear of
the main menu's submenus. The menus now open over it: WoL's box is drawn over them.

The texts are WoL's own strings, 5000040 (the version) and 5000041 (the changes): write them as until now. At 1920 x 1080
the box holds 18 rows of changes, of about 810 pixels each.

Installing
----------
  python apply_fix.py "<WoL folder>"             applies it, with a backup in <WoL folder>\changelog-box-backup
  python apply_fix.py "<WoL folder>" --check     says whether it is applied
  python apply_fix.py "<WoL folder>" --restore   puts the box back as it was (byte for byte)

File it changes: data\uipregamenew.xml, the three gadgets "Current version", "latest changes" and "latest changes
background" only. It adds no art: every texture and font is one the game has. It needs no DLL key.

With the campaign pack, which replaces this file whole: apply the campaign pack first, then this one. Engine Ext Manager
does it in that order.
