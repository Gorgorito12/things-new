THE SEVENTH COLUMN OF THE COMMAND GRID IN WARS OF LIBERTY'S OWN INTERFACES (2026-12-28)
======================================================================================

What it does
------------
Room for three more buttons in the command grid, for the DLL key `commandPages`: a column at the left of the first cells,
joined to the grid, that shows only while a unit or building has more buttons than the grid has cells (19 to 21, or up to
three more than the cells that a big button leaves).

It is for WoL's normal interface and for its minimized one. The new minimized interface (the pack min-ui-revamp) has the
column in its own files: there this pack changes only the normal interface.

  - The first 18 buttons do not move.
  - The panel stays as wide as it is: the column takes a part of the wood where "Train" and "Improve" are, and those names
    go to the middle of the wood that is left. On a screen under 900 lines they are a size smaller while it shows.
  - Without the key, or with 18 buttons or fewer, nothing changes.

Installing
----------
  python apply_fix.py "<WoL folder>"             applies it, with a backup in <WoL folder>\command-column-backup
  python apply_fix.py "<WoL folder>" --check     says what is applied
  python apply_fix.py "<WoL folder>" --restore   puts WoL's own files back, byte for byte

The key goes in the cfg by hand (Startup\wol.cfg, or engine-ext\engine-ext.cfg with our dinput8.dll):

  commandPages

Files it changes
----------------
  data\uicommandpanelnew.xml      one new gadget, commandpanel2row3, before commandpanel2commands
  data\uicommandpanelnewmin.xml   the same one, unless the file has the column already

What is in it: the board (a piece of the grid's own picture), commandpanel2-button30 to 32, ageOverlay2-button30 to 32, and
the names of the rows in two sizes, uhcSeventhRow0 to 2 and uhcSeventhRowSmall0 to 2. The game knows a fourth row by those
names and hides it at every refresh; the DLL shows it.

A pack or a hand edit that changed the size or the picture of commandpanel2-main stops it, with nothing written.
With min-ui-revamp, any order works to apply them. Take out first the one applied last.
