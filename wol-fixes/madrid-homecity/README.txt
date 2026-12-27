MADRID, THE SPANISH HOME CITY, FOR WARS OF LIBERTY: TEST VERSION (2026-12-26)
=============================================================================

What it does
------------
The Spanish home city goes from Seville to Madrid (request #156). No DLL key is needed.

  Colonial Office       Palacio Real
  Torre del Oro         Cuartel de la Montana
  Cathedral             two twin hermitages of San Antonio de la Florida, by the river
  Manufacturing Plant   Estacion del Norte
  Harbor                Puerta de San Vicente, in the place of the fountain, facing the water

The Estate has no tab in the game, so it stays as WoL has it. The galleon and the harbour are gone: a steam aviso
lies at a new pier and floats. Units of a shipment muster at the Cuartel and march past the gate to the aviso.
Each of the five buildings has its own camera, 4:3 and widescreen, with the whole building in the part of the screen
that the cards and the Customize panel leave free.

What the player can unlock: a red and yellow bunting for each building, and two looks of the hermitages:
  - Ermita de la Virgen del Puerto: the left one, exposed brick and a dark slate roof;
  - Ermita de San Isidro: the right one, white walls and Spanish shingle roofs.
Each works with or without the other. Seville's colours, planters, statues and signs are out of the list: they stood
where its buildings were. The people, the speech bubble and the morning light stay.

Installing
----------
  python apply_fix.py "<WoL folder>"             applies it, with a backup in <WoL folder>\madrid-homecity-backup
  python apply_fix.py "<WoL folder>" --check     says what is applied
  python apply_fix.py "<WoL folder>" --restore   puts every file back as it was

A Spanish home city that already exists shows Madrid too, and keeps the name its player gave it.

Files it adds or changes:
  art\homecity\WoL\Spanish\     90 new files: the models, their textures and icons, the scene files and the cameras. No model
                                or texture of WoL is changed: the city uses some of them, read from where they are
  data\homecityspanish.xml      the city's scene, its walkable mesh, the five buildings with their cameras, and the
                                list of what can be unlocked
  data\homecityprops.xml        seven new props after the others, named Madrid_*. The Spanish_* props stay for the
                                other civilizations that use them
  data\stringtabley.xml and the translations' own: string 36890, the city's name, says Madrid; six new strings,
                                690970 to 690975 (English)

Only the Spanish civilization changes. Colombia, Central America, Mexico, Peru and the others that share Seville's
cathedral, props or cameras keep them.

Drawing cost
------------
60,440 triangles, against 60,133 of Seville. Each model has at most 10,700 vertices, and the sizes are spread, because
the game keeps the vertices of a model in one of a few drawers of its size (8 of 512 KB, 16 of 256 KB, 40 of 128 KB):
a larger model is not drawn, and more models of one size than drawers make the game copy them again every frame.

To decide with the WoL team
---------------------------
The tabs of Customize keep their names (Colonial Office, Torre del Oro, Cathedral, Manufacturing Plant, Harbor), and
Seville's own colours and props are out of the list.
