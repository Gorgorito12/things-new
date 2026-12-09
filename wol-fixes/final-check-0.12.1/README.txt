Final check of release 0.12.1 (joint test, integrator I2, 2026-12-01)
=====================================================================

Branch claude/release-0.12.1 = origin/main 78062da4 (0.12.0) + claude/random-civ b8a6cf36 (randomCivLobby,
civlessPlayerGuard) + claude/scn-remap b4a9f4d9 (tools/scnremap.py) + the version bump to 0.12.1. Both merges were
clean. UHC.dll and dinput8.dll 0.12.1 from the tree of the version commit (614c8e85; the record commits change no src).

Bed
---
C:\AoE3-UHC-WoLReal5 (own profile; single player; posted input, console and the lanAutoStart key only, no real
mouse; multipleInstances background; sound and music turned off in the bed's profile for the test). The whole bed
(65,255 files) and its My Games folder (488 files) were copied with robocopy and listed with SHA-256 before the
first change, and put back at the end (below).
Test data (in the bed only): the culture-ui and gatling-camel packs (--no-cfg); for run (b) data\uhc\cultureui.xml,
customabstracttypes.xml and customprotounitcommands.xml copied to engine-ext\ (the first launch of (b) without the
custom abstract types file gave customAbstractTypes FAILED, "cannot read ...engine-ext\customabstracttypes.xml": a
setup gap, not a regression; the 0.12.0 run had the file there).
cfg: wol.cfg here = the cfg of the 0.12.0 check (wol-fixes/final-check-20261206/wol.cfg, 182 keys) +
"randomCivLobby log" and "civlessPlayerGuard" (184 keys). engine-ext.cfg = the same + "preloadDll WoL.dll";
"lanAutoStart host" was added for run (c) only. wol-beside.cfg = WoL's own wol.cfg (C:\WoL-Test) + WoL.dll's keys
(trickleDisplay, ageIcons, hcRevolutionDeck, forceMinUI, hcGatherPointByCommand, banTechUI x2), Startup\wol.cfg for
WoL's uhc.dll in (b).
AI: wolOtto (Germans) the only personality (tools/ai_personality.py, restored after); human: British
(sp_London); the skirmish map as the profile had it.

Results
-------
Check                                    Result
---------------------------------------  ---------------------------------------------------------------------------
(a) Our UHC.dll 0.12.1 alone             "UHC.dll 0.12.1", "184 keys", "UHCMain: 168 applied, 0 failed" (0.12.0: 166 /
                                         0; the two new keys applied; the 6 WoL lines alpha2coverage,
                                         enablerandomtecheffect, flagoverrideeffect, loadingscreencount, map,
                                         optionhighpolycliff: "not implemented yet", as in 0.12.0).
   AI skirmish (British idle against     player 2 objects 15 / 16 / 19 / 24 / 26 / 27 at 74 / 134 / 195 / 256 / 317 /
   wolOtto)                              378 s; 19 Settlers at the end (0.12.0: 24 objects at 375 s). 182 hook
                                         lines. civlessPlayerGuard: "player 1 starts as British", "player 2 starts
                                         as Germans" (no change, as expected). No XS line in UHC.log (xsErrorLog
                                         on). A second start under tools/re/trace_xs.py: 15 compiles, each "0
                                         error(s) before it", no parser error, no Error 0003; 14 objects at 62 s,
                                         168 applied, 0 failed.                                             s01
(b) WoL's uhc.dll (c070d138) +           our dinput8.dll 0.12.1, engine-ext\engine-ext.cfg (185 keys with
    WoL.dll (f60343a3, preloadDll)       preloadDll), "preloadDll: WoL.dll: loaded at 71D00000, before the game's
                                         entry point", "UHCMain: 134 applied, 34 failed" (0.12.0: 132 / 34). The 34
                                         FAILED keys are the same set as in 0.12.0's three-DLL log (WoL's own
                                         sites); randomCivLobby and civlessPlayerGuard applied. WoL.dll works:
                                         Startup\wol_hc.log "WoL.dll v1.22x GP-FIX", TECHSCAN 10546 techs, 29
                                         revolutions, 8 GATHERPOINT lines.
   AI skirmish                           player 2 objects 14 / 16 / 19 / 25 / 30 / 31 at 70 / 131 / 192 / 253 / 314 /
                                         375 s, 21 Settlers (0.12.0: 24 at 378 s); 149 hook lines; no XS line;
                                         trace_xs.py attached for the whole run: 15 compiles with 0 errors, no
                                         parser error, no Error 0003.                                       s02
(c) randomCivLobby, the Home Cities      setup (b) + "lanAutoStart host": a LAN game hosted alone (c1). A posted
    dialog                               click on the slot's flag opened Home Cities; posted clicks on its scroll bar
                                         brought the top into view: the first row is "Random" with "?" as its level,
                                         then Addis Ababa, Amsterdam... (c3). Log: "135 applied, 34 failed" (with
                                         lanAutoStart), hook lines "randomCivLobby picker rows (vtable 0xBF5C30)",
                                         "picker selection (vtable 0xBF5C34)", "picker query answered (0x71314A)",
                                         "bool setting (0xA26341)", "home city picked (0x8B9752)". Random was not
                                         chosen and no game was started from the lobby.               c1 c3
Games closing on their own               None. No crash.

Not tested here: a game between two players (randomCivLobby, civlessPlayerGuard); choosing Random and Ready in
this check (the feature agent's own tests did that, docs/modding-guide.md, randomCivLobby); videos and perfprobe.

Restore
-------
robocopy /MIR from the copies taken before the first change (the bed, then the My Games folder). A SHA-256 listing
(path, size, modification time, hash) of every file is identical before and after: the bed's 65,255 files and the
My Games folder's 488 files. wol.dll keeps its lower-case name (4,096 bytes). testbed safety check: the Steam
age3y.exe is the stock build (b1a1dab7) and Steam WoL's uhc.dll the known build (c070d138).

Files
-----
wol.cfg, engine-ext.cfg, wol-beside.cfg  the cfgs of the runs (above)
UHC-alone-skirmish.log                   UHC.log of run (a)
engine-ext-three-dlls-skirmish.log       engine-ext.log of run (b); wol_hc-three-dlls.log is WoL.dll's own log
engine-ext-lobby-randomrow.log           engine-ext.log of run (c)
skirmish-*.txt                           the AI, minute by minute
trace_xs-*.txt                           tools/re/trace_xs.py, runs (a) (second start) and (b)
s01, s02, c1, c3 *.jpg                   the screenshots named above
