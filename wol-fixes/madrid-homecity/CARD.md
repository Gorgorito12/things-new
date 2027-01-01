# Madrid, the Spanish home city

Read [`README.txt`](README.txt) for the full list of what it has. This is what must not be lost when something else is changed.

## What it does

| What | It depends on | See it |
|---|---|---|
| Each tab opens its own building, with its name in Spanish and a camera that shows it whole above the panel, 4:3 and wide | `BUILDINGS` in `apply_fix.py`; `madrid_<building>.cam` and `_wide.cam` | the tabs in Customize |
| The station is the Manufacturing Plant (economic) and the gate the Harbor (naval) | `BUILDINGS`; the props of both in `OBJECTS`, `LOOKS`, `VEHICLES` and `GROUPS` go with them | the same |
| The electric tram, the lacquered brougham and the hansom are unlocked at the **Manufacturing Plant**, whichever building that is | `VEHICLES` | `madridHomeCity-wol` |
| A saved city keeps what it unlocked | the **names** of the props: a renamed prop is lost | a city saved before, with everything on |
| Seville's saved props and looks do not show | `bone_madrid`, and the looks 1 to 7 in the scene files; ours start at 8 | a city saved with Seville's props |
| A horse tram on rails, a black brougham; they leave the map at the west and come back, never meet, and never touch a pavement | timetable of 300 s in `madrid_city.xs`; clips `madrid_*_go*.gr2` | `madridHomeCity-wol` |
| A vehicle stops without sliding or sinking | the last key that holds the place at the end of each clip | the stops, from straight above |
| A vehicle unlocked halfway appears where the timetable has it, without a jump | `hcUnitTeleportToWPID` and the two `PLACES` | unlock while things move |
| The horses bend in a turn | clips of the horses in `western/` | `madridHomeCity-wol` |
| Coachmen with reins and a whip that cracks now and then. The whip stays as it is (the user) | `western/` | close to a brougham |
| People step aside only when a vehicle comes, each in their own way, and wait on the pavement | `madrid_city.xs` | `madridPeople-wol` |
| The electric line shows only with the electric tram; no pole in the gate's garden | unit `madrid_tram_wires`, `gWires` in the script | the tram unlocked |
| The lamps are single where they stand in a row; none within half a metre of a vehicle | `madrid_farolas_*` | the Ermitas' tab |
| Flags hang a little under the tip of their poles, neither at half-mast nor at the tip (the user) | the flag's bone in `madrid_*.gr2` | the station, the Cuartel, the palace |
| Houses whole on both quays, closed behind; the boardwalk 3 m wide at the corner by the pier | the models of the quays | the Ermitas' and the gate's tabs |
| A shipment's units march from the Cuartel past the gate to the aviso | the bones of `madrid_homecity.xml`, the walkable mesh | a shipment in a match |
| The new townspeople are in every European city; the guard only in London; Australia and Denmark keep their musketeers | `DRESSED`, `NEW_PEOPLE`, `IN_LONDON` | London |
| It is not black in multiplayer | paths that begin with `HomeCity\` in the models | a LAN match, its end pictures |
| It goes over an older version, or one inside a mod's own files, and comes out whole | `without_older()`, `OLD_FILES`, `OLD_STRINGS`, `--restore` | `tools/modder-tool/check.py` |

## How it was made

The models, textures and vehicles come from tools of aoe3-blender-tools. The timetable, the wires and the people's way come from
programs that are still only on the author's PC, and `madrid_city.xs` is written by them: if it is written again, the steps that take out
triangles and that put an unlocked vehicle in its place go after it. In the scene, `bone_plant` is the gate's place and `bone_dock` the
station's, whatever their tabs are.

To look at it: townspeople and vehicles from straight above, every stop included; every unlock pressed in Customize while things move (a
match has no Customize); and a LAN match with the city open for 60 s or more, each player with other things unlocked.

## Changes

- 2027-01-01: the station and the gate change tabs (JTMaston): station = Manufacturing Plant, gate = Harbor. Only `apply_fix.py`: no model,
  texture, clip or script. Checked again: names, cameras and props of both tabs, a city saved before with everything of both on, the three
  vehicles unlocked one by one, the pack over WoL's own files, over the version before and over JTMaston's update, and a LAN match. Nothing went.
