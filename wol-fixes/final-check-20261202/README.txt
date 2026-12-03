Final check of the 2026-12-02 round (joint smoke test, integrator)
=================================================================

Branch claude/round-20261202 at 947c7dc6 (version 0.9.0) = origin/main + claude/r1202-D (damagePropagation, the
shared TakeDamage wrapper takedamage.* with damageOverTime moved onto it, WoL #115), -R (handReachCharge and
handChargeRetarget, #116) and -P (attackOrderApproach, artillery only, #117). No code change in this check.

Build: the Release Win32 build already in the worktree (not rebuilt here), made from this commit: the DLL holds the
version string 0.9.0 and the four new key names.
Tested UHC.dll    sha256 eec76ed6cca741a4dd0390262ea974984f1d321cacfec1413a048639cbbee7a2 (1,717,248 B)
Tested dinput8.dll sha256 29553700987247e5d3d71b8960666e1389903fb71679f97dd3309e9b26321efc (1,722,880 B)

Bed
---
C:\AoE3-UHC-WoLReal2 (own profile; no other age3y.exe ran; multipleInstances background, posted input only, no real
mouse). Packs, in this order: wol-fixes/culture-ui (no --styles: the key and cultureui.xml only), then
wol-fixes/guerrilla (the Spanish get Rodelero from TownCenter 4, Barracks 2, Stable 2).
cfg (wol.cfg here): the cfg of the 2026-11-29 check byte for byte (the bed's own lines, the packs' lines, every key
line of that check), plus this round's four keys: damagePropagation, handReachCharge 2.5 1.75, handChargeRetarget,
attackOrderApproach; 169 keys. Left out as on 2026-11-29: turretArc and techGadgets (they need the oil-panel /
camel packs), faithResource, lanAutoStart, menuOptions, preloadDll, firstTC (the alias of civFirstTC).
AI: wolOtto (Germans) the only personality left. Human: Spanish (sp_Seville).

Result table
------------
Check                                   Result
--------------------------------------  ----------------------------------------------------------------------------
1. Keys (skirmish launch)               "UHCMain: 153 applied, 0 failed" (169 keys read; 149 on 2026-11-29 + the 4
                                        new keys). The 6 WoL keys "not implemented yet; ignored" as before.
                                        "damagePropagation: applied", "handReachCharge: applied",
                                        "handChargeRetarget: applied", "attackOrderApproach: applied",
                                        "damageOverTime: applied" (now on the shared TakeDamage wrapper),
                                        "partisans: applied", "cultureUI: applied" (9 styles), "perCivEffects:
                                        applied".
2. Hooks reached                        176 distinct "hook reached" lines (168 on 2026-11-29). This round's:
                                        TakeDamage (0x49B3D9, the shared wrapper: damageOverTime and
                                        damagePropagation), damagePropagation wall levelling test (0x49BC00),
                                        handReachCharge approach (0x4B2B89), handReachCharge / handChargeRetarget
                                        state 0 (0x48D8A6), attackOrderApproach order plan update (0x943ACD); and
                                        partisans (0x4B532F).
                                        Not seen in this game: a damagePropagation chain (no building of a
                                        connected row was hit), a handChargeRetarget switch or a cannon order (the
                                        keys ran without "log"; D's, R's and P's tests cover them, with GIFs).
3. AI alive (skirmish)                  PASS. Spanish (idle) against wolOtto (Germans), 465 s of game time. Player
                                        2 units 15 at 100 s, then 18, 24, 24, 27, 27, 27 at 465 s; Settlers 9 ->
                                        19; 3 Manors. No XS line in UHC.log (xsErrorLog on), no "Error 0003".
                                        No crash.                                                    s01, s02
4. Beside WoL's own uhc.dll             The release zip's layout: our dinput8.dll + engine-ext\engine-ext.cfg (the
   (dinput8.dll, engine-ext)            same 169 keys as wol.cfg here) + engine-ext\ with the bed's data\uhc files
                                        (cultureui.xml, customabstracttypes.xml, customprotounitcommands.xml); the
                                        bed's uhc.dll swapped for WoL's (c070d138, copied from
                                        C:\AoE3-UHC-WoLReal\uhc.dll.wol-orig) and Startup\wol.cfg = WoL's own
                                        (wol.cfg.wol-orig). Packs as above.
                                        "UHCMain: 117 applied, 36 failed". The four new keys, damageOverTime,
                                        partisans, cultureUI and perCivEffects: applied. Hooks reached (124
                                        distinct): TakeDamage 0x49B3D9, damagePropagation 0x49BC00,
                                        handReachCharge 0x4B2B89 and 0x48D8A6, attackOrderApproach 0x943ACD,
                                        partisans 0x4B532F, cultureUI HUD build 0x76166A.
                                        The shared TakeDamage wrapper replaces only the entry (sub esp,8Ch, 6
                                        bytes, 14 verified) and goes on at 0x49B3DF, so WoL's patch at 0x49B3F3
                                        (the reason noDamageOnUnbuiltFoundations fails here) still runs.
                                        Short skirmish, Spanish against wolOtto, 184 s: player 2 units 15, 16, 18;
                                        Settlers 7 -> 12; no XS line in engine-ext.log (xsErrorLog applied).    s03
5. Games closing on their own           None.

FAILED beside WoL's uhc.dll (36): each "site ... does not hold the stock bytes" (WoL's DLL patched it), by design
------------------------------------------------------------------------------------------------------------------
WoL's own cfg keys, which WoL's DLL does itself: removeConversionRestriction, ignoreRegistryPath,
noAILimit/noAILimitV2, customRevolutionBanners, removeFameRestriction, techRenameEffect, asianCivs, twoScoutCivs,
marketUnits, explorerUnits, nativeCivs, bigButtonCivs/noBigButtonBlds, enableFarmAnim/enableRectFarmAnim,
farmingRadius (needs enableFarmAnim), wonderCivUnitType, trainSingleAbstractType, kbUnitSyscalls,
customProtoUnitCommands, multiarmor, betterfreedynamicunit, nowalkfarm, repairWallGlobal, compatMode, gatherFix,
rofFix, stunMovingTargetFix, noDamageOnUnbuiltFoundations, fallenHeroTacticsFix, selectionLimit, enableAllTeams,
attackTypeIcons, customSyscalls/customCheats.
Our keys on sites WoL's DLL patched: shipmentCounts (FreeHomeCityUnitCase 0x8D8C62), orPrereqsQty
(OrQtyFlagHandler 0x620BF1), selectFattened (SyscallAi 0x7294F4, already in docs/wol-uhc-map.md), nurseryFactor
("tech subtypes: site PlayerDataCaller at 0x007F874A does not hold the stock bytes": the player Data subtypes;
not listed in docs/wol-uhc-map.md yet). None of this round's keys is among them.
Compared with 2026-11-20 (27 failed): the WoL cfg keys above were not in that engine-ext.cfg; customAbstractTypes
applies now.

Restore
-------
engine-ext\ and dinput8.dll removed; packs restored in the reverse order (guerrilla, then culture-ui; both deleted
their backup folders), AI personalities back (51), Startup\, uhc.dll (ec1e94d6) and UHC.log put back from a copy
taken before, the My Games folder's files the game rewrote put back from a copy taken before (Age3Log.txt,
RM4\Age3RMacre.dmp.txt, Savegame\LastHomeCityY.xml and sp_Seville_homecity.xml, Trigger3\trigtemp.xs,
Users3\NewProfile3.xml). A SHA-256 listing of every file of the bed and its My Games folder, taken before the first
change, is identical after: the bed's 64,340 files and the My Games folder's 481 files. Video settings: 1920 x 1080,
windowed, AA 2, shadows 3. Steam: the stock age3y.exe and WoL's exe and uhc.dll are the known builds (testbed safety).

Files
-----
wol.cfg                   the cfg of the skirmish (also engine-ext.cfg for check 4)
UHC-skirmish.log          the skirmish's UHC.log
skirmish.txt              the skirmish, minute by minute
engine-ext-beside-wol.log check 4's engine-ext.log
beside-wol.txt            check 4's skirmish, minute by minute
s01, s02 *.jpg            the start and the end of the skirmish
s03 *.jpg                 the skirmish beside WoL's uhc.dll at 184 s
