Map descriptions in one standard format (all 208 random maps)
=============================================================

JTMaston asked for map descriptions in a standard format, shown in the lobby (when you hover the
minimap) and on the loading screen. This folder holds new descriptions for all 208 random maps in
English and Spanish, the facts behind them (read from the map scripts and checked in game), a script
that installs them, screenshots, and the problems we found in the maps' data on the way.

Status (2026-11-18): format v2 (JTMaston's second request, below) is done. All 208 maps have a v2
description in English and Spanish, written from kept-from-original.csv. The final review
screenshots are in final\ (start with final\README.txt), taken again on 2026-11-19 with one fact per
line on the loading screen. They show 38 maps in game:
- 37 in English at 1920x1080;
- 17 of them also at 1024x768;
- 4 in Spanish (Great Barrier Reef only in Spanish);
- an 8-player loading screen at both sizes.
Every capture passed the checks (continuous lines, bold coloured keys, nothing cut off, the creator
last, no "random" outlaws, one fact per line). The "King of the Hill" line follows
the King of the Hill pack (wol-fixes\maps-koth): Yes on 200 maps, No on the 8 maps the pack skips
(WOLsahara, lead 8, is now in the pack). Install that pack's .xs files together with these texts.

2026-12-29: the script also writes the maps' new sums in data\resources.xml. Until 0.14.0 it did not, and
every multiplayer match went out of sync in seconds: the game sums each map's .xs and .xml. Every player
needs the same maps and the same data\resources.xml (by hand: tools\map_sums.py update <game folder>).

2026-11-19: the loading screen puts one fact per line, like the lobby (JTMaston: "Can the loading
screen ones also have line breaks after each key value pair like the lobby ones do?"). See "Loading
screen: one fact per line" below.


Format v2 (2026-11-18)
----------------------
The request (JTMaston): the "+X random" are mercenaries, not outlaws, so remove that string; keep the
relevant data of the original descriptions; a horizontal line between outlaws and hunts, between the
description and the region, and before the map size and the creator; colour the keys (hunts reddish
or brown, mines gold, berries a green that is not too saturated, the rest whiter than the text and
never yellow), bold if possible; keys in the plural except Region, Trade route and King of the Hill;
the map size after the resources; the creator, if any, always at the bottom.

What changed:
- Outlaws: only the fixed outlaws of the map's mapspecifictechs.xml block. The block's <randomtech>
  draws ("+3 random") are mercenaries and are no longer listed. 9 maps have no fixed outlaws and say
  "Outlaws: none" (dansil_Micronesia, dansilFiji, everglades, WOLhawaii, WOLnewzealand, WOLnlnz,
  WOLnzwc, WOLpolynesianatoll, WolTahiti).
- Keys in the plural: Hunts, Herds, Mines, Berries, Fish (was Sea; whales and dolphins are listed
  there too). Spanish: Animales de caza, Rebaños, Minas, Bayas, Peces. Region, Trade route and King
  of the Hill stay singular.
- Map size, in metres per side for 2, 4 and 8 players ("X x Z" on a rectangular map, "a-b" where the
  script picks the size at random), read from each script by mapfacts.py (all 208 maps; see "Map
  size" below).
- Creator: the last line, after its own horizontal line, never trimmed. From three sources: the old
  texts, texts.csv's credit and the comments at the top of each .xs (10 maps credit their author only
  there: Arabia, whiteshell, GANPunjab, GANVolta, GANWakhan, NEWHinduKush, vividlyKolkata, WOLcongo,
  WOLeasterisland, WOLvandiemansland). 90 maps have one (credits.csv). "Creator: X" or "Creators: A, B";
  "(original)" where the source says "Original map by". Ensemble Studios' own maps carry only staff
  initials (PJJ, JSB, JH, KSW) in their scripts: no creator line. "Observer UI by Aizamk" belongs to
  ESOC's observer mode, which Wars of Liberty does not have: dropped.
- The facts of the original texts: kept-from-original.csv lists every fact of every map's old texts
  (1194 rows, all 208 maps) with a category (gameplay rule, variant, geography-history, credit,
  observer-ESOC, other) and keep yes/no with the reason. Gameplay rules and variants are always kept.
  Every row is resolved (844 yes, 350 no).
- The layout and markup below, tested in game first (the "format test bench").

The layout (── is a thin horizontal line; one fact per line in both places since 2026-11-19):
    Lobby                                         Loading screen
    <Name>: <description>                         <description>   (the name is above the box)
    ──                                            ──
    Region: ...                                   Region: ...
    Trade route: Yes/No                           Trade route: Yes/No
    King of the Hill: Yes/No                      King of the Hill: Yes/No
    Natives: ...                                  Natives: ...
    Outlaws: ...                                  Outlaws: ...
    ──                                            ──
    Hunts: ...                                    Hunts: ...
    Herds: ...                                    Herds: ...
    Mines: ...                                    Mines: ...
    Berries: ...                                  Berries: ...
    Fish: ...                                     Fish: ...
    ──                                            ──
    Map size: 311 / 440 / 622 m                   Map size: 311 / 440 / 622 m (2 / 4 / 8 players)
    (2 / 4 / 8 players)                           ──
    ──                                            Creator: ...
    Creator: ...
In the lobby every line is at most 44 characters, so the rollover stays narrow (see v1 below).
One description per map (texts.csv, desc_en / desc_es) serves both places. If a description does
not fit the loading box at 1024x768 or 1920x1080, make_descriptions.py drops its last sentences on
the loading screen only (the lobby keeps all of it); the facts and the creator always stay.
make_descriptions.py --report lists what it dropped: today one sentence of one map, in Spanish only
(see "Loading screen: one fact per line").


Loading screen: one fact per line (2026-11-19)
----------------------------------------------
JTMaston asked for the loading screen to break the line after each fact, as the lobby does. The
loading text now has the lobby's order, one fact per row: Region, Trade route, King of the Hill,
Natives, Outlaws; a line; Hunts, Herds, Mines, Berries, Fish; a line; Map size; a line; Creator. No
"|" is left. The lines, colours and bold keys are as before; the player list stays where it was
(below the box, with its 208 rows for 8 players).

Room at 1024x768. One fact per row costs 3 to 5 more rows. Measured in game (a copy of the layout
with a taller box, so nothing was cut): a description row is 17 pixels, a fact row 15, a line 5, and
with the old facts fonts the longest texts ran 6 to 25 pixels past the 326-pixel box (Manicouagan
Basin by 25, Zavkhan 23, Van Diemen's Land and Western Territory 6). So the facts got their own
smaller fonts, MapDescFact and MapDescFactKey (apply_fix.py adds them to FONTS\fonts3.xml): copies of
PostgameTableEntrySmall 12 (values) and AgeUpgradeSmall 12 (bold keys), whose TypeFace they take, 2
pixels smaller at 1024x768 and at 800x600 (1 at 640x480), and the same as before at 1280 and above.
A fact row is then 12 pixels at 1024x768 and stays readable (final\*-loading-768.jpg). Found on the
way: the game ignores a ResolutionOverride with ResX="1024" (1024x768 takes the entry's own size), and
at 1920x1080 it takes the ResX="1280" sizes (16 for the description, 14 for the facts), not 1600's.
With them every English text fits whole at 1024x768 (the tightest, Manicouagan Basin, with 9 pixels
to spare) and at 1920x1080 (at least 121 pixels to spare). In Spanish one text was still 3 pixels too
tall at 1024x768, so it loses its last sentence on the loading screen only (the lobby keeps it):
    dansil_greatbarrierreef (Great Barrier Reef), ES, drops: "Los naufragios son la principal fuente de
    monedas y una economía marítima es vital para tener recursos estables, mientras que la ruta
    comercial puede volverse pronto tu única fuente de madera."
Nothing else is trimmed, in English or Spanish.

How make_descriptions.py knows what fits: it no longer counts characters. It wraps each text as the
game does, word by word, with the advance width of every letter of the loading screen's typeface
(Formal436 BT, read from the game's own font; at 1024x768 its sums matched the measured lines to the
pixel), the row heights above and the box's wrap width (324 pixels for the description at 1024x768,
318 for the facts, which keeps 4 pixels for rounding; a bold key counts one pixel more per letter).
Every text keeps 4 pixels free at the bottom of the box. The estimate matched the measured heights
of the four tallest texts within a few pixels (the old character count was off by up to one row).

The format test bench (in game, WoL copy with the English string table, 1920x1080 and 1024x768;
screenshots in media\v2-bench):
- Horizontal line. An underscore draws as a space. Underline over plain spaces draws nothing. These
  draw a continuous line in both places: underline over no-break spaces (U+00A0), em dashes
  (U+2014), box-drawing lines (U+2500, from the fallback font), strikethrough <st> over no-break
  spaces. Each costs a full text row, and a run of em dashes wraps when it is longer than the box
  (about 22 fit at 1024x768). Chosen: an underline over 150 no-break spaces (130 in the lobby) in a
  4-pixel font entry, MapDescRule 4: a sharp 1-pixel line that costs about 5 pixels, a third of a row.
  Its width: 300 of 328 pixels at 1024x768, about 450 of 615 at 1920x1080 (the font has its own size
  per resolution). <icon=(N)(path)> draws a square icon, not a line. Underlining the last row of a
  block with no-break spaces after it costs nothing at 1920x1080 but wraps to a row of its own at
  1024x768: rejected. <bgcolor=...> draws nothing behind spaces.
- Bold. <b> and <i> do nothing. <font=Name Size>...</font> works in both places and takes any entry
  of FONTS\fonts3.xml; a font tag ends at its </font> or at the end of the line, so every piece has its
  own tag. Loading screen: HelpHelp 14 is SPLoadingScreenText 14 in bold at every resolution (same
  heights); ButtonFont 14 and PregameRollover 14 are bold but of other sizes. The facts use the
  smaller pair AgeUpgradeSmall 12 (bold, keys) and PostgameTableEntrySmall 12 (values): same heights
  at every resolution, a row of 15 pixels instead of 17 at 1024x768, and about 52 characters per row
  instead of 46. Lobby: the rollover's font is Tooltips_UI (Franklin Gothic Medium) and no bold entry
  of it exists; a new entry, MapDescTipKey (Tooltips_UI with Bold="true"), gives bold keys of the same
  face and size. A Formal436 BT entry there (HelpHelp 14) is bold but larger and of another face.
- Colours. Keys: white 1,1,1. Hunts 0.80,0.45,0.32 (reddish brown), Mines 0.90,0.75,0.35 (gold),
  Berries 0.55,0.85,0.50 (green). Values: in the lobby the rollover's own light grey; on the loading
  screen the text is already pure white, so the values are off-white 0.85,0.85,0.85 and the keys
  stand out by being white and bold. All read well on the dark rollover and on the map background.
  Named colours (<color=White>) draw black: use numbers.
- A space right after a closing tag (</color>, </font>, </u>) is dropped: every space that must
  stay goes inside the tag ("<color=..>Region: </color>", "South America | </color>").
- Room on the loading screen. The facts block alone takes 135 to 230 pixels of the 216-pixel box at
  1024x768, even with the cheap lines and the "A | B" pairs: most maps would keep at most one sentence
  of description, many none. So the box is taller now (the last resort of the request): apply_fix.py
  installs data\uirmsetup.xml, a loose copy of WoL's own layout (DataP.bar, the version the game uses:
  its player list is in SPLoadingScreenText) with the description box 110 rows of the 1024 layout
  taller (624 145 952 471, was 624 145 952 361) and the player list moved below it (624 479 952 687,
  the same 208 rows; the bottom edge is where WoL's alternative list already ends). The alternative
  pair RMSetup-MapDetailAlt / TeamInfo1Alt gets 60 more rows. The box then holds 326 pixels at
  1024x768 and about 458 at 1920x1080.

Map size: tools\mapfacts.py runs each script's main() as a small numeric program up to its first
rmSetMapSize(x, z), once for 2, 4 and 8 players: global declarations first (the ESOC maps' PlayerNum),
then the assignments, if/else, for and while, with 2 teams of equal size, no FFA, no King of the Hill
and the normal map size (cMapSize 0). A condition it cannot read (rmAllocateSubCivs, ...) is skipped
and what it sets becomes unknown; a random number (rmRandInt, rmRandFloat) is tried at its lowest and
highest value, so a size the script draws at random shows as a range ("309-357": Land Unknown;
"655 x 655-720": Archipelago). A rectangle that the script only turns one way or the other counts as
one size. The game builds the map of 2-metre cells, rounded up (311 m -> 312), and so does the tool.
All 208 maps evaluated, none left over.
Checked in game (the scenario editor, startRandomGame2, 2 teams, seed 1; the world's size read from
the game): the tool's values matched exactly:
    acre               312 / 440 / 622 m
    DansilAlaska       276 x 400 / 400 x 800 / 400 x 1600 m   (a rectangle)
    ESOC_Adirondacks   296 / 410 / 566 m                       (ESOC: global PlayerNum)
for 2 / 4 / 8 players. Not checked in game: the maps with a random size (Land Unknown, Archipelago).

The pilot (in game, English, 1920x1080, 2 players; media\v2-pilot): Acre (river), Appalachians
(variants: 1-2 trade routes, 4 skins), Red Beach, ESOC Adirondacks (an old ESOC text with an observer
block), Alaska (a rectangular map, "original" credit) and Hawai'i (no fixed outlaws). The six were
installed with apply_fix.py: every lobby rollover and loading text showed in full, with the lines,
the bold keys and the colours, the player list below the taller box. At 1024x768 the two longest
(Alaska, Appalachians) also fit whole. With 8 players (Acre) the game keeps the same box
(RMSetup-MapDetail, not the "Alt" one) and the 8 names fit below it.

The fonts: apply_fix.py adds MapDescTipKey, MapDescRule 4 and (2026-11-19) MapDescFact and
MapDescFactKey to FONTS\fonts3.xml (UTF-16) before </Fonts>, only when no entry of that name exists: it
never changes other entries and a second run adds nothing. Each one takes its TypeFace from the entry
it copies (Tooltips_UI, SPLoadingScreenText 14, PostgameTableEntrySmall 12, AgeUpgradeSmall 12), so it
follows the fonts pack (wol-fixes\fonts) whichever runs first; a pack that renames font families
afterwards should rename these too, as the fonts pack does. The texts need all four entries: without
them (not tested) the lines, the keys and the facts would most likely fall back to the gadget's own
font, a full row of underlined spaces that may wrap, keys that are not bold and facts too large for
the box at 1024x768.
Two copies of the game at once share one profile: a capture that sets 1024x768 or a skirmish home
city for its launch puts them back, but a copy started meanwhile writes back what it loaded.


What the game shows (tested in game, v1)
----------------------------------------
- Lobby rollover: the map's "details" (string ID) or "detailsText" (literal text).
  Loading screen: "loadDetails" (string ID) or "loadDetailsText".
- When a map has both an ID and literal text, the ID wins, in both places.
- Attribute names do not care about case: "detailstext" and "loadDetailsTEXT" work. The fix writes the
  standard names anyway.
- "\n" (a backslash and an n) starts a new line, in both places. A real line break in the XML does not.
- Markup that works: <color=r,g,b>text</color> (r, g, b from 0 to 1), <icon=(20)(path)>, <u>text</u>.
  <b> does nothing. A space right after </color> is dropped, so a label keeps its space inside the tag.
- Room in the lobby: the rollover grows with the text; at 1920x1080 it is about 55 characters wide
  (22 lines still fit), at 1024x768 the font is smaller and it is wider in characters. No limit was hit.
- Room on the loading screen: the box keeps the font size and shrinks with the screen.
    1920x1080: about 80 characters per line, 15 lines
    1024x768:  about 45 characters per line, 12 lines
  Anything after the last line is cut off. Every loading text here fits the 1024x768 box.


The format (v1, replaced by format v2 above; kept for the history)
------------------------------------------------------------------
Lobby (one fact per line, every line at most 44 characters):
    <Name>: <one line: the landscape and what it rewards>
    Region: ...
    Trade route: Yes/No
    King of the Hill: Yes/No
    Natives: ...
    Outlaws: ...
    Hunt: ...
    Herd: ...
    Mines: ...
    Berries: ...
    Sea: ...                      (only on maps with fish or whales)
    Map by <author>               (when the old text credited one)
The rollover opens to the right of the mouse and grows up to about 55 characters; hovering the right
half of the minimap, the screen edge then cuts long lines. With 44-character lines the box stays
narrow enough for most of the minimap.

Loading screen (the map's name is already shown above the box):
    <2-3 sentences: the landscape, the chokepoints, what the map rewards> [Map by <author>.]
    Region: ... | Trade route: ... | King of the Hill: Yes   (only when the map has it)
    Natives: ...
    Outlaws: ...
    Hunt: ... | Herd: ...
    Mines: ... | Berries: ...
    Sea: ...
with lists of at most 3.

To fit the 1024x768 box, make_descriptions.py drops, in this order and only as far as needed: the
author credit (it stays in the lobby), the story's last sentences (one sentence is always kept),
and on a few maps the "Sea" line. The facts always stay. At 1920x1080 the box would hold more, but
one text has to serve both.

The labels are drawn in gold with <color=0.95,0.78,0.42>.
Regions: North America, South America, Europe, Africa, Middle East, Asia, Oceania, Indian
Subcontinent, Space, Other.
"Outlaws" listed the fixed outlaws of the map plus how many are drawn at random each game (v2: the
fixed outlaws only).
Lists longer than 5 (v1: 3 on the loading screen) end in "…". Where the natives change from game to game
the line says "A, B or C (varies)". WoL's African trade sites (the AUR<resource> buildings) are listed
as "African trade sites: Cocoa, Salt, ...".

The facts follow the GAME, not only the script: every map was generated twice in game and the
descriptions use what the game really placed (see "Checked in game").

Every text is a string ID, so it can be translated. The IDs are 6170000-6170415, two per map (lobby,
loading), listed in string-ids.csv. This range is free in data\stringtabley.xml,
translations\_originals\stringtabley.xml, translations\ES-LA\stringtabley.xml,
randommapstringsy.xml and unithelpstringsy.xml.


Leads for the WoL team (facts and suggestions)
-----------------------------------------------
Every item with its file and line is in leads.csv (kind, file, line, name, detail).

1. mapspecifictechs.xml: 108 dead blocks.
   Fact (game code and in game): the game takes the FIRST <map name="..."> block, in file order, whose
   name is one of the map's types (rmSetMapType); "default" (the last block) counts for every map. A
   name that is not a <type> in data\maptypes.xml becomes "no type", and that block is never used.
   108 of the 157 blocks are named after map FILES (DansilChupat, ESOC_Arizona, WOLhawaii, ...) and
   do nothing; only WOLcave works, because WolCave is a map type.
   Tested in game: DansilChupat has its own block (Pistolero, Comanchero), but its type is
   "araucania", so its saloon trains Hired Proscrito, Hampon and Hired Cuatrero (+3 random).
   Suggestion: to give a map its own outlaws, add a <type> to maptypes.xml, call rmSetMapType with it
   in the map, and name the block after that type.

2. mapspecifictechs.xml: "Arabia" (line 214) hides "arabia" (line 10514).
   Fact: names ignore upper and lower case, so every map of type "arabia" gets the first block,
   "Arabia" (Pistolero, Renegado); the "arabia" block (Muharib, Sariq, Khali) is never used.
   Tested in game: Arabia's saloon trains Pistolero and Renegado.
   Suggestion: rename one of the two (and its map type), or merge them.

3. data\civs.xml, line 14772: a comment that never closes.
   Fact: the AURCattle entry opens with "<!-- civ>" and ends with "</civ>", not "</civ -->", so the
   comment runs on to the next "-->" at line 15128 and holds 20 more entries: AURCocoa, AURManioc,
   AURSalt, AURCoffee, AURVanilla, AURTimber, AURRubber, AURIvory, AURTextiles, AURPalmOil, AURGold,
   AURDiamonds, AURTreasures, AUROil, AURFigurines, AURLiterature, AURSlaves, AURIncense, AURSilk,
   AURGems. For an XML reader these civs do not exist. In game the trade-site buildings still appear
   on maps that place them through groupings (Atlas, Niger River, Azores, Bioko, ...), so we could not
   tell what the game does with these entries. Blue Nile (file "Desert Flood") placed no trade site in
   2 games.
   Suggestion: close the AURCattle comment with "</civ -->" (or remove the comment), then check that
   an African trade site can be allied in game.

4. 36 maps ask for grouping files that do not exist (no RM4\groupings\<name>.xml).
   Fact: nothing is placed for them, with no error. Examples: Hawai'i's Jesuit and Sufi villages use
   groupings named "1" to "5"; Alps' three European camps use "EURNShunters med",
   "EURNSlumberjacks med" and "EURNSstonemasons east" (the files are named "european fur trappers
   med", ...). All 36 maps, with the missing names and the lines of the calls, are in leads.csv and in
   the column missing_groupings of mapfacts.csv.
   Suggestion: fix the names, or remove the calls.

5. 29 maps define resources they never place (34 cases).
   Fact: rmAddObjectDefItem adds a resource to an object definition, but the line that would place it
   is commented out or missing. Examples: Irrawaddy River's starting berry bushes, Alps' grape vines.
   Listed in leads.csv (with lines) and in the column defined_not_placed.
   Suggestion: place them, or remove the definitions.

6. Hawai'i (RM4\WOLhawaii.xs, lines 313-387): the trade route places no trading post.
   Fact: the script builds a "water" trade route with SocketTradeRoute sites, but no site appeared in
   2 games (2 players). The description says "Trade route: No".
   Suggestion: check the route in game; place its sockets on land.

7. 21 maps whose natives never appeared in 2 games: Blue Nile (Desert Flood), Dunas, ESOC Kamchatka,
   Pohnpei (everglades), "NEW" Dinarides, "NEW" Ferghana, "NEW" Iranian Plateau, Alps, Aegean
   (WOLbalkans), British Isles, Cave, Ecruteak, Fjord, Hawai'i, Iberian Peninsula, Iceland, The Moon,
   Scandinavia, Socotra, Tuscany, Verdon Gorge. Their descriptions say "Natives: none". Several of
   them are explained by item 4.

8. WOLsahara (RM4\WOLsahara.xs): no King of the Hill. Fixed on 2026-11-18.
   Fact: the script includes ypKOTHInclude.xs (line 6) and keeps objects away from a "ypKingsHill"
   (line 195), but never calls rmGetIsKOTH or ypKingsHillPlacer, so no hill is placed in a King of the
   Hill game. The King of the Hill pack counted it among the maps that already had it.
   Fix: the pack now adds the placement (wol-fixes\maps-koth\RM4\WOLsahara.xs, tested like its other
   maps) and its description says "King of the Hill: Yes". The screenshots WOLsahara-lobby-after.jpg
   and WOLsahara-loading-after.jpg were taken before this change.


The outlaw rule in more detail
------------------------------
We checked it in the game's code (the loader of mapspecifictechs.xml, the name lookup in the map-type
table built from maptypes.xml, the rmSetMapType command, and the function that picks the block) and in
game with two maps. The order of a map's rmSetMapType calls does not matter; an unknown type in
rmSetMapType is ignored with the message "'...' is not a valid map type. Ignoring.".


Current texts that were broken or missing
-----------------------------------------
- No lobby text: saskatchewan, whiteshell, WOLFjord. No text at all: WOLGibraltar.
- WOLsocotra put its text in "details" and "loadDetails", which expect a string ID.
- mongolia: loadDetails="70027 " (a space after the ID).
- Misspelt names (they still worked, as names ignore case): detailstext in ESOC_Herald Island,
  ESOC_Malaysia and ESOC_Thar Desert; loadDetailsTexT in ESOC_Manchac; loadDetailsTEXT in
  WOLblackforest.
The new .xml files (RM4\) replace all of these with string IDs.


Files
-----
  README.txt              this file
  descriptions.csv        the finished texts, all 208 maps (what goes into the string tables)
  strings-en.xml          the new English <String> lines, to paste by hand if you prefer
  strings-es.xml          the same in Spanish
  RM4\*.xml               the 208 maps' .xml files after the change (details / loadDetails IDs)
  uirmsetup.xml           the loading screen's layout with the taller description box (v2), a loose
                          copy of WoL's data\uirmsetup.xml from DataP.bar; apply_fix.py puts it in
                          data\
  apply_fix.py            installs everything into a WoL folder (see below), also the four font
                          entries (v2)
  texts.csv               the written texts per map: desc_en / desc_es (v2: one description for the
                          lobby and the loading screen; all 208 maps), summary_* and story_* (v1,
                          used only where desc_* is empty), the v1 author credit, and a column per
                          fact where a fact needed a hand correction
  credits.csv             the creator of each map (v2): creator_en, creator_es, people, source
  kept-from-original.csv  every fact of the original texts, with category, keep and reason (v2):
                          the worksheet the v2 descriptions were written from
  make_descriptions.py    rebuilds descriptions.csv and strings-*.xml from texts.csv, credits.csv and
                          mapfacts
  mapfacts.csv            the facts of all 208 maps (see "The facts table"); mapfacts.json is the
                          same for make_descriptions.py
  string-ids.csv          the two string IDs of every map
  leads.csv               the problems found in the data, with file and line
  final\                  the final v2 review screenshots: 38 maps, with overview sheets, the
                          pass/fail table and the list of maps (final\README.txt)
  media\                  older screenshots: the v2 format bench and pilot, and v1 (see "Media")


The facts table (mapfacts.csv)
------------------------------
One row per map, read from the map's .xs (without comments) and the game data, then compared with
what the game placed. Main columns:
  name_en / name_es          the name the game shows
  region, region_note        region; a note where another region could also fit
  trade_route                Yes / No / "Yes (...)" when the script builds it only in some setups
                             (trade_route_conditions has the script's conditions)
  koth                       Yes when the map's script places a King of the Hill (read from the
                             scripts of the King of the Hill pack)
  natives, natives_source    the natives of the script: from the villages' grouping files, or from
                             rmSetSubCiv; natives_varies when they change from game to game
  hunt, herd, mine, berry,   resources the script places, by unit type; "(varies)" = in some games
  fish, whale                only; *_en and *_es are the names the game shows
  outlaws                    the fixed outlaws of the block the game really uses (v2: without the
                             random mercenaries; outlaws_random keeps how many the block draws)
  size_2, size_4, size_8,    the map size in metres per side for 2, 4 and 8 players (v2), and the
  map_size_en / _es          line the descriptions show; size_note when it could not be evaluated
  outlaw_block               that block and why; dead_block_for_file = a block written for this map
                             that the game never uses
  unresolved, defined_not_placed, missing_groupings
                             names the data does not define, resources never placed, grouping
                             files that do not exist
  lobby_en / loading_en      the old texts
  seen_*, game_*             what the game placed in 2 games (game_* is what the descriptions use)
  check                      where script and game disagree; empty = they agree


Checked in game
---------------
Facts: every one of the 208 maps was generated twice (2 players, seeds 1 and 2), and the units on the
map at the start were listed and compared with the script facts.

  maps where script and game agree on everything      163
  maps with at least one difference (column "check")   45

The differences, by kind (a map can have several):
  21  natives in the script, no village in either game (lead 7).
  17  a fish, whale, hunt, herd or berry the script places that neither game showed: mostly placed
      only with more players, or in water a 2-player map does not have.
  16  a gaia animal or plant seen that the script does not place (Badger, ypIGCBird, Hen, Cow, ...):
      spawned by something else (triggers, treasures).
   4  natives: one nation of several missing in both games, or a village the tool could not read.
   1  Hawai'i's trade route without a trading post (lead 6).
The descriptions follow the game in all of these.

Two runs crashed (WOLethiopianhighlands seed 1, WOLFjord seed 2), both while generating the map,
after about 80 maps in the same game process. Run again in a fresh game, both were fine: we think
the long session, not the maps, caused them.

Texts: installed with apply_fix.py in a test copy and shown in game, English table, for 27 maps
across all regions and kinds (the 5 pilot maps and 22 more: river, island, desert, mountain, water,
no trade route, King of the Hill, the Moon, a random-terrain map). In every one the lobby rollover
and the loading text showed in full, with the colours and line breaks. At 1024x768, 8 maps with the
longest loading texts (Transcontinental, Archipelago, Silk Road, Marajo, New Zealand, Anatolia,
Hispaniola, Deccan): all fit the 12-line box. In Spanish, 5 maps at 1920x1080 and 2 at 1024x768: the
same. Of the 208 loading texts in English, 82 keep one sentence of the story, 89 two and 37 three;
54 lose the author credit (it stays in the lobby) and 3 the "Sea" line.

Seen on the way: on 4 of the 5 pilot maps (Hawai'i, Atacama, Rockies, Alps) the OLD lobby text, a
string ID such as details="28829", did not open any rollover in our tests (both languages), while the
old literal texts and all the new IDs did. We did not look into why.


Media
-----
The final v2 screenshots (all 208 texts written; 38 maps shown, at 1920x1080 and 1024x768 and in
Spanish; retaken on 2026-11-19 with one fact per line on the loading screen) are in final\, with
final\README.txt. They replace the v1 screenshots that were there. The
v1 shots below stay in media\ for the history.

Format v2 (2026-11-18, English, WoL copy with the pack applied):
  media\v2-bench\         the format test bench, each round in the lobby and on the loading screen:
      r1-markup-*-1080.jpg    every candidate: underlines, em dashes, U+2500, <bgcolor>, <st>, icons,
                              bold font entries, <b>/<i>, colours, named colours (row by row, numbered)
      r2-lines-*-1080.jpg, r2-lines-*-768.jpg
                              what a line costs: rows in the 4-pixel font, an em-dash row, an
                              underlined last row (it wraps at 1024x768), nested font and colour
      r3-fonts-*-1080.jpg, r3-fonts-*-768.jpg
                              the smaller facts font, where a font tag ends, the lobby's bold keys
  media\v2-pilot\         the 6 pilot maps, 1920x1080, 2 players:
      <map>-lobby.jpg, <map>-loading.jpg     acre, appalachians, dansilRed Beach, ESOC_Adirondacks,
                                              DansilAlaska, WOLhawaii
      DansilAlaska-*-768.jpg, appalachians-*-768.jpg
                              the two longest pilot texts at 1024x768
      acre-loading-8players.jpg
                              8 players, to see the player list under the taller box
      v2-pilot-overview.jpg   all six: the lobby rollover and the loading text side by side

Format v1 (2026-11-17):
All in English unless the name ends in "-es" (Spanish, as a check). The lobby is the skirmish setup
with the mouse on the minimap; the loading screen is the screen while the map loads.

The pilot, before and after (1920x1080):
  Irrawaddy River (DansilIrrawaddyRiver):
      DansilIrrawaddyRiver-lobby-before.jpg
      DansilIrrawaddyRiver-lobby-after.jpg
      DansilIrrawaddyRiver-loading-before.jpg
      DansilIrrawaddyRiver-loading-after.jpg
  Hawai'i (WOLhawaii):
      WOLhawaii-lobby-before.jpg
      WOLhawaii-lobby-after.jpg
      WOLhawaii-loading-before.jpg
      WOLhawaii-loading-after.jpg
  Atacama (atacama):
      atacama-lobby-before.jpg
      atacama-lobby-after.jpg
      atacama-loading-before.jpg
      atacama-loading-after.jpg
  Rockies (rockies):
      rockies-lobby-before.jpg
      rockies-lobby-after.jpg
      rockies-loading-before.jpg
      rockies-loading-after.jpg
  Lrg Alps (WOLAlps):
      WOLAlps-lobby-before.jpg
      WOLAlps-lobby-after.jpg
      WOLAlps-loading-before.jpg
      WOLAlps-loading-after.jpg

The re-test sample after the change (1920x1080), across regions and map types:
  Amazonia (amazonia):
      amazonia-lobby-after.jpg
      amazonia-loading-after.jpg
  Anatolia (anatolia):
      anatolia-lobby-after.jpg
      anatolia-loading-after.jpg
  Arabia (Arabia):
      Arabia-lobby-after.jpg
      Arabia-loading-after.jpg
  Ceylon (Ceylon):
      Ceylon-lobby-after.jpg
      Ceylon-loading-after.jpg
  Deccan (deccan):
      deccan-lobby-after.jpg
      deccan-loading-after.jpg
  Gold Coast (Gold Coast):
      Gold Coast-lobby-after.jpg
      Gold Coast-loading-after.jpg
  Great Lakes (great lakes):
      great lakes-lobby-after.jpg
      great lakes-loading-after.jpg
  Hispaniola (Hispaniola):
      Hispaniola-lobby-after.jpg
      Hispaniola-loading-after.jpg
  Honshu (honshu):
      honshu-lobby-after.jpg
      honshu-loading-after.jpg
  Mongolia (mongolia):
      mongolia-lobby-after.jpg
      mongolia-loading-after.jpg
  Pampas (pampas):
      pampas-lobby-after.jpg
      pampas-loading-after.jpg
  Texas (texas):
      texas-lobby-after.jpg
      texas-loading-after.jpg
  Transcontinental (Transcontinental TAD):
      Transcontinental TAD-lobby-after.jpg
      Transcontinental TAD-loading-after.jpg
  Lrg Australia (WOLaustralia):
      WOLaustralia-lobby-after.jpg
      WOLaustralia-loading-after.jpg
  British Isles (WOLbritishislands):
      WOLbritishislands-lobby-after.jpg
      WOLbritishislands-loading-after.jpg
  Lrg Congo (WOLcongo):
      WOLcongo-lobby-after.jpg
      WOLcongo-loading-after.jpg
  The Moon (WOLmoon):
      WOLmoon-lobby-after.jpg
      WOLmoon-loading-after.jpg
  Lrg Sahara (WOLsahara):
      WOLsahara-lobby-after.jpg
      WOLsahara-loading-after.jpg
  Tahiti (WolTahiti):
      WolTahiti-lobby-after.jpg
      WolTahiti-loading-after.jpg
  Tuscany (WOLtuscany):
      WOLtuscany-lobby-after.jpg
      WOLtuscany-loading-after.jpg
  Yukon (yukon):
      yukon-lobby-after.jpg
      yukon-loading-after.jpg
  Yungas (Yungas):
      Yungas-lobby-after.jpg
      Yungas-loading-after.jpg

At 1024x768 (the smallest loading box):
  Anatolia (anatolia):
      anatolia-lobby-after-768.jpg
      anatolia-loading-after-768.jpg
  Deccan (deccan):
      deccan-lobby-after-768.jpg
      deccan-loading-after-768.jpg
  Hispaniola (Hispaniola):
      Hispaniola-lobby-after-768.jpg
      Hispaniola-loading-after-768.jpg
  Lrg Marajo (marajo):
      marajo-lobby-after-768.jpg
      marajo-loading-after-768.jpg
  Lrg Silk Road (silkRoadLarge):
      silkRoadLarge-lobby-after-768.jpg
      silkRoadLarge-loading-after-768.jpg
  Archipelago (Team Archipelago Asian):
      Team Archipelago Asian-lobby-after-768.jpg
      Team Archipelago Asian-loading-after-768.jpg
  Transcontinental (Transcontinental TAD):
      Transcontinental TAD-lobby-after-768.jpg
      Transcontinental TAD-loading-after-768.jpg
  New Zealand (WOLnewzealand):
      WOLnewzealand-lobby-after-768.jpg
      WOLnewzealand-loading-after-768.jpg

Spanish checks:
  Anatolia (anatolia):
      anatolia-lobby-after-es.jpg
      anatolia-loading-after-es.jpg
  Honshu (honshu):
      honshu-lobby-after-es.jpg
      honshu-loading-after-es.jpg
  Rockies (rockies):
      rockies-lobby-after-es.jpg
      rockies-loading-after-es.jpg
  Lrg Congo (WOLcongo):
      WOLcongo-lobby-after-es.jpg
      WOLcongo-loading-after-es.jpg
  Tahiti (WolTahiti):
      WolTahiti-lobby-after-es.jpg
      WolTahiti-loading-after-es.jpg
  Lrg Marajo (marajo):
      marajo-lobby-after-768-es.jpg
      marajo-loading-after-768-es.jpg
  Lrg Silk Road (silkRoadLarge):
      silkRoadLarge-lobby-after-768-es.jpg
      silkRoadLarge-loading-after-768-es.jpg
  The pilot's old texts in Spanish: atacama-lobby-before-es.jpg / -loading-before-es.jpg, DansilIrrawaddyRiver-lobby-before-es.jpg / -loading-before-es.jpg, rockies-lobby-before-es.jpg / -loading-before-es.jpg, WOLAlps-lobby-before-es.jpg / -loading-before-es.jpg, WOLhawaii-lobby-before-es.jpg / -loading-before-es.jpg

King of the Hill re-check (2026-11-18, English, with the King of the Hill pack's facts): a map the
pack added (Amazonia: "King of the Hill: Yes"), a map it skipped (British Isles: "No") and a map that
already had it (Anatolia: "Yes"):
  amazonia-lobby-after.jpg, amazonia-loading-after.jpg
  WOLbritishislands-lobby-after.jpg, WOLbritishislands-loading-after.jpg
  anatolia-lobby-after.jpg, anatolia-loading-after.jpg

Also: format-test-lobby.jpg (colour tag, line breaks, long text in the rollover) and
format-test-loading.jpg (the loading box cuts the text after 15 lines at 1920x1080).


Applying it
-----------
    python apply_fix.py "<WoL folder>"            (backs up every file it changes first)
    python apply_fix.py "<WoL folder>" --restore  (puts the backups back)
    python apply_fix.py "<WoL folder>" --out <folder>   (writes the changed files there instead)

It adds or replaces the strings in translations\_originals\stringtabley.xml (English),
translations\ES-LA\stringtabley.xml (Spanish) and data\stringtabley.xml (in whichever language that
file holds), and sets details="<ID>" and loadDetails="<ID>" in every map's .xml, removing its literal
detailsText / loadDetailsText (also the misspelt ones). The RM4\ folder here holds the same .xml files
already changed, if you prefer to copy them. Format v2 also needs: the font entries MapDescTipKey,
MapDescRule 4, MapDescFact and MapDescFactKey in FONTS\fonts3.xml (added only if missing) and
data\uirmsetup.xml (the taller loading box; a new file: --restore deletes it again).

To change a text: edit texts.csv (desc_en / desc_es, or a correction column such as natives_en) or
credits.csv, then run
    python make_descriptions.py [--report]
and apply again. --report lists the sentences dropped on the loading screen to make a text fit.
--stock-box fits the texts to WoL's old, shorter box instead (if data\uirmsetup.xml is not installed).

Writing or changing a v2 description: one paragraph, the most important sentence
first (on the loading screen the last sentences go first when a text is too long). Keep every row of
kept-from-original.csv marked yes or review that you judge relevant: gameplay rules and variants
always (number of trade routes, skins, seasons, what replaces a missing resource, what a native site
gives). Leave out what a fact line already says word for word, ESOC's observer-mode setup and the
credits (credits.csv has them).
