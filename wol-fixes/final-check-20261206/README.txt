Final check of the 2026-12-06 round (joint test, integrator)
===========================================================

Branch claude/round-20261206 (version 0.12.0) = origin/main f819eee7 (0.11.10) + claude/r1206-Q (REA 7 docs), -F
(freeUnitsPerBuilding #119; shipmentCounts and nurseryFactor beside WoL's DLL), -U (showButtonHotkeys #123,
civSpecificTechText #126), -G (gatherBoth #125), -R (roundRobinTrain #122, increasingTrainBlocks #127,
civNotDeleteable #128, the shared trainqueue hooks), -M (multiLaunchpoint #120, the shared launch hook, IsAttackAction
for turretArc), -A (cardAge #121, techIcon #124), claude/maston-patch-fix (a log note for an unread Startup\uhc.cfg)
and JTMaston's maston/claude/civ-deck-size (civDeckSize).

Bed
---
C:\AoE3-UHC-WoLReal5 (own profile; single player; posted input, console and triggers only, no real mouse). The whole
bed (65,255 files) and its My Games folder (488 files) were copied and listed with SHA-256 before the first change,
and put back byte for byte at the end (below).
Test data (in the bed only): tools/gatherboth_testdata.py, tools/mlp_testdata.py --tag 1,
tools/culturetext_testdata.py, the gatling-camel and culture-ui packs (--no-cfg), and jt_testdata.py here: four test
techs (UHCJtFreeUnits: FreeHomeCityUnitPerBuilding amount 2 Hussar per 3 SpanishHouse; UHCJtCardAge: CardAge -1 on
HCShipCoinCrates3; UHCJtTechIcon: TechIcon on HuntingDogs; UHCJtRR: the round robin tech) and the Spanish civ's
<roundrobinblocktrain tech="UHCJtRR"> (TownCenter, 2 Settler then a Pikeman) and <increasingblocktrain step="1"
timediscount="2"> (Barracks / Pikeman; moved to TownCenter / Settler for the block runs, since the Spanish Pikeman
needs Age II). For civNotDeleteable the Spanish civ got <NotDeleteable>Barracks</NotDeleteable> and
<NotDeleteable>AbstractHouse</NotDeleteable> by hand.
cfg: wol.cfg here = the cfg of the 2026-12-02 check (paths moved to WoLReal5) + techAgeRequirement and this round's
keys with "log", turretArc with the gatling-camel pack's line, civDeckSize 21 Spanish, civNotDeleteable log (182 keys).
The same file was engine-ext\engine-ext.cfg beside WoL's DLL, with "preloadDll WoL.dll" added for the three-DLL run.
AI: wolOtto (Germans) the only personality; human: Spanish (sp_Seville), map Acre for the skirmishes, the testbed test
map (uhcsheep) for the spot checks.

Builds
------
Final: UHC.dll / dinput8.dll 0.12.0 (the tree of the version commit; A's last merge changed no src). Earlier runs
used the same sources before civNotDeleteable and civDeckSize were merged (UHC.dll alone: the first skirmish and the
spot-check map) or before the version bump (beside WoL's uhc.dll); each row says which.

Results
-------
Check                                    Result
---------------------------------------  ---------------------------------------------------------------------------
1. Our UHC.dll alone, keys               0.12.0: "182 keys", "UHCMain: 166 applied, 0 failed" (the 6 WoL lines
                                         alpha2coverage, enablerandomtecheffect, flagoverrideeffect,
                                         loadingscreencount, map, optionhighpolycliff: "not implemented yet").
                                         cultureUI needs the culture-ui pack's cultureui.xml (FAILED without it on
                                         the first launch; applied with the pack).
   AI skirmish (Acre, Spanish idle       0.12.0: player 2 objects 14 / 15 / 19 / 21 / 23 / 24 / 30 at
   against wolOtto)                      71 / 132 / 192 / 253 / 314 / 375 / 436 s; 17 Settlers, 4 Peasants,
                                         3 Manors at the end. 176 distinct hook lines. No XS line (xsErrorLog on).
                                         The earlier build: 14 at 60 s, 24 at 342 s, 30 at 465 s.          s01 s14
2. Beside WoL's uhc.dll (c070d138)       our dinput8.dll + engine-ext\engine-ext.cfg (the same keys), WoL's own
                                         wol.cfg. 0.12.0: "UHCMain: 132 applied, 34 failed". The 34 are WoL's
                                         own sites (those of 2026-12-02 less shipmentCounts and nurseryFactor,
                                         which apply now): WoL's cfg keys, orPrereqsQty and selectFattened.
                                         Every key of this round applied.
   Player Data subtypes (the shortened   shipmentCounts (FreeHomeCityUnitByShipmentCount), freeUnitsPerBuilding,
   PlayerDataCaller site)                nurseryFactor: applied; partisans (PartisanCooldown) and
                                         techAgeRequirement (AgeRequirement, a Tech target) applied. In game:
                                         "player 1, 7 built SpanishHouse, per 3: 2 group(s) x 2.00 = 4 Hussar",
                                         4 Hussars at the Town Center.
   turretArc (IsAttackAction)            21 aims (16 with the gun turned inside its arc), 15 shots; no "no turret
                                         attack" line.
   "Create Your Home City"               every personality in AI4, LastSelectedSPHC empty: the screen opens with a
                                         civilization (Chinese) and its text, not an empty picker.          s04
   AI skirmish                           player 2 objects 14 / 15 / 17 / 23 / 24 / 26 / 30 at 72 ... 437 s; 18
                                         Settlers, 3 Manors; 142 hook lines; no XS line.                    s12
3. Beside WoL's uhc.dll and WoL.dll      WoL.dll f60343a3 (from Downloads\Wol-Update, only read), its keys added to
   (three DLLs, 0.12.0)                  wol.cfg (trickleDisplay, ageIcons 5 ..., hcRevolutionDeck, forceMinUI,
                                         hcGatherPointByCommand, banTechUI x2), "preloadDll WoL.dll" in
                                         engine-ext.cfg. "preloadDll: WoL.dll: loaded at 72960000, before the
                                         game's entry point"; "UHCMain: 132 applied, 34 failed", the same 34 as
                                         without WoL.dll. WoL.dll works: Startup\wol_hc.log "WoL.dll v1.22x GP-FIX",
                                         TECHSCAN 10553 techs, 29 revolutions, GATHERPOINT lines.
                                         Spot-check map: the same results as without it (4 Hussars, cardAge,
                                         techIcon, the round robin Pikeman, turretArc 20 aims / 14 shots, the fort's
                                         launch points 1 and 2).                                            s13
                                         AI skirmish: player 2 objects 12 / 13 / 17 / 20 / 22 / 24 / 30 at
                                         71 ... 439 s, 17 Settlers, 3 Manors, no XS line. Distinct hook lines 135
                                         at 71 s, 144 at 439 s, 161 after a selection at the end (command panel,
                                         showButtonHotkeys 0x4625D3, tech rollover...): our hooks still run after
                                         WoL.dll's deck scanner. gatherBoth logged the AI's Capybara hunts. s15
4. Spot checks (UHC.dll alone; beside    freeUnitsPerBuilding: 7 SpanishHouse, per 3, amount 2 -> 4 Hussars (both).
   WoL's DLL the same unless noted)      showButtonHotkeys: the Barracks' buttons O P L S I and the Town Center's V
                                         drawn and logged.                                              s02 s13
                                         civSpecificTechText: the Spanish (key E) Market shows "Hunting Dogs
                                         (E block)" and the E rollover (both).                              s03
                                         gatherBoth: the AI's Settlers on a Capybara "r0=0.273/s + r2=0.273/s"
                                         (both).
                                         roundRobinTrain: 5 Settlers queued -> places S S P S S, a Pikeman came out
                                         of the Town Center (both).
                                         increasingTrainBlocks: three clicks -> blocks of 1, 2, 3 Settlers, 25.0 /
                                         48.0 / 71.0 train points, next block 4; 6 Settlers out (both). The
                                         Spanish Pikeman needs Age II, so the Barracks lookups said "block of 1"
                                         and queued nothing: a limit of the test data, not of the key.
                                         civNotDeleteable (0.12.0, UHC.dll alone): the listed Barracks and House
                                         refuse the delete button and uiDeleteSelectedUnit() (no question, still
                                         there); a House foundation (0/1200, its builder deleted) asks "Are you
                                         sure you want to delete this unit?", Yes removes it and gives 100 wood
                                         back.                                                       s09 s10 s11
                                         multiLaunchpoint: the fort's 4 launch points found, shots from lp 1 and
                                         lp 2 at Pikemen (lp 1: 3, lp 2: 1 alone; lp 1: 1, lp 2: 2 beside WoL).
                                         cardAge: "HCShipCoinCrates3 ... age 1 -> 0" (both).
                                         techIcon: "HuntingDogs ... 4931 -> 8664" alone, "-> 8676" beside WoL, and
                                         the new icon on the Market button.                                 s03
                                         civDeckSize 21 Spanish (with deckCardCount 40): Build a Deck shows
                                         "Cards in Deck: 24/21" for the Spanish home city (its static deck holds
                                         24; a click on a card does not add it) and "25/25" for the British, both
                                         alone and beside WoL's DLL; log "Spanish home city (call 0x852E45): deck
                                         limit 25 -> 21", "8 of 8 calls".                         s05 s06 s07 s08
5. Engine Ext Manager                    check.py (full, source C:\AoE3-UHC-WoLReal, only read): 32 packs, 0
                                         problems. The unit tests: 151, one failure fixed (the catalog's key count,
                                         now 179). test_layout.py: 4 tests OK.
6. Games closing on their own            None. No crash.

Not tested here: multiplayer; videos and perfprobe (the agents' own; none made in this check); an AI civ with
civNotDeleteable or civDeckSize of its own.

Restore
-------
robocopy /MIR from the copies taken before the first change, then wol.dll's name given back its lower case (the
copy of WoL.dll had taken its directory entry). A SHA-256 listing (path, size, time, hash) of every file is identical
before and after: the bed's 65,255 files and the My Games folder's 488 files; diff -rq against the copies prints
nothing. Steam: the stock age3y.exe and WoL's exe and uhc.dll are the known builds (testbed safety check).

Files
-----
wol.cfg                                  the cfg of the runs (engine-ext.cfg beside WoL's DLL; + preloadDll WoL.dll)
jt_testdata.py                           the test techs and the Spanish civ tags
UHC-alone-*.log                          UHC.log of the skirmish (0.12.0), the spot-check map (earlier build) and
                                         the civNotDeleteable map (0.12.0)
engine-ext-beside-wol-*.log              beside WoL's uhc.dll: the skirmish and the spot-check map
engine-ext-three-dlls-skirmish.log       with WoL.dll too; wol_hc-three-dlls.log is WoL.dll's own log
skirmish-*.txt                           the AI, minute by minute
s01 ... s15 *.jpg                        the screenshots named above
