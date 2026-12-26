The armoured cart, Carreta blindada (request: Punchline, 2026-12-05)
====================================================================

ENGLISH
-------

What it is
- Wars of Liberty's WoLWarWagon fires as a ship does: it turns its side to its target and fires musket shots from
  the two loopholes of that side, one after another. With enemies on both sides, each side fires at its own target.
- The model is the game's war wagon, the same three looks by age. Its two framed openings on each side were only
  painted; the shots now come out of them (four muzzle points added to the model, none of its pixels changed).
- Each shot shows the musket flash of the game's buildings (the particle set building_rifle_shot) and plays the
  musket sound (RifleShot), not a ship's cannon smoke and roar.
- Damage: 15 a shot, about one shot a second a side (the stock cart: 44 every 3 s, in one direction). Range 16, as
  before. The hand attack and the attack on buildings are unchanged. The German War Wagon, which uses the same
  stock files, is left alone.

What it needs
- Our dinput8.dll (Engine Ext Manager) or UHC.dll of 2026-12-21 or later, with these keys:
    landBroadside           a land unit may use a BroadsideAttack (stock: ships only)
    broadsideBothSides      each side fires at its own target
    broadsideSoundSet       the shot's sound from the attack (RifleShot)
    broadsideMuzzleEffect   the shot's flash from the attack (building_rifle_shot)
  Without landBroadside the cart does not fire its ranged attack at all: apply the pack only with the keys.

Files it adds
- art\WoL\units\carreta_blindada\: carreta_blindada.xml (its anim file), carreta_blindada_age1.gr2 and _age2.gr2
  (the stock models with the four muzzle points), and seven clips (attackL, attackR, death, idle_110/120/130, walk):
  copies of the stock ones under new names. They are copies on purpose: the stock clips come with .precomp files
  whose tags have no muzzle points, and the game reads the muzzle points from the model only for a clip without one.
- data\tactics\carretablindada.tactics: warwagon.tactics with both ranged attacks made BroadsideAttack (accuracy 1,
  aim bonus 5, as the frigate), damage 15, ROF 1, and the three tags above.

Files it changes
- data\protoy.xml, WoLWarWagon only: its AnimFile and Tactics point at the files above; Damage 15 and ROF 1 in its
  two ranged ProtoActions; the flag RotateInPlace added (without it the cart never turns to fire, as a moving unit
  must be allowed to turn on the spot).
- The cfg: the four key lines, in engine-ext\engine-ext.cfg when that folder exists, else in Startup\wol.cfg.
  --no-cfg leaves every cfg alone (Engine Ext Manager writes the keys itself).

Install
- python apply_fix.py "<WoL folder>"           apply (backup in <WoL folder>\carreta-blindada-backup)
- python apply_fix.py "<WoL folder>" --check   say whether it is applied
- python apply_fix.py "<WoL folder>" --restore put back every file it changed, remove the ones it added
- A folder under steamapps is refused unless --force is given.

Tested (2026-12-21, single player, minimized interface)
- A copy of WoL with our UHC.dll, and a copy with WoL's own uhc.dll and our dinput8.dll: every key "applied",
  their hooks reached; 2 muzzle points a side found on the cart.
- One cart against a musketeer in front and two on each side: it turns its side, fires, and the other side fires
  at its own target (18 shots in 17 s). Filmed against the stock cart in the same fight: the stock cart died with 3
  musketeers left, the armoured cart with 2 left, wounded.
- A skirmish with three AI players: the AI scripts compile and play.
- A game saved before the fight and loaded in a new process: the cart turns and fires as before.
- Not seen in game: multiplayer.

ESPAÑOL
-------

Qué es
- La WoLWarWagon de Wars of Liberty dispara como un barco: pone su costado frente al objetivo y dispara tiros de
  mosquete por las dos troneras de ese costado, una tras otra. Con enemigos a los dos lados, cada costado dispara a
  su propio objetivo.
- El modelo es el carro de guerra del juego, con sus tres aspectos por edad. Sus dos aberturas enmarcadas de cada
  costado solo estaban pintadas; ahora los tiros salen de ellas (cuatro puntos de disparo añadidos al modelo, ningún
  píxel cambiado).
- Cada tiro muestra el fogonazo de mosquete de los edificios del juego (building_rifle_shot) y suena a mosquete
  (RifleShot), no el humo y el estruendo del cañón de un barco.
- Daño: 15 por tiro, más o menos un tiro por segundo por costado (la carreta original: 44 cada 3 s, en una sola
  dirección). Alcance 16, como antes. El ataque cuerpo a cuerpo y el ataque a edificios no cambian. La War Wagon
  alemana, que usa los mismos archivos originales, no se toca.

Qué necesita
- Nuestro dinput8.dll (Engine Ext Manager) o UHC.dll del 2026-12-21 o posterior, con las claves landBroadside,
  broadsideBothSides, broadsideSoundSet y broadsideMuzzleEffect. Sin landBroadside la carreta no dispara a
  distancia: aplica el paquete solo con las claves.

Archivos
- Añade art\WoL\units\carreta_blindada\ (el archivo de animación, los dos modelos con los puntos de disparo y siete
  clips copiados de los originales con otro nombre, sin .precomp, para que el juego lea los puntos del modelo) y
  data\tactics\carretablindada.tactics.
- Cambia data\protoy.xml (solo WoLWarWagon: su AnimFile y Tactics, daño 15 y ROF 1 en sus dos ataques a distancia,
  y la bandera RotateInPlace, sin la que no gira para disparar) y el cfg (las cuatro claves; --no-cfg no lo toca).

Instalar
- python apply_fix.py "<carpeta de WoL>" aplica; --check dice si está aplicado; --restore lo deshace todo.

Probado (2026-12-21, un jugador, interfaz minimizada)
- Con nuestro UHC.dll y junto al uhc.dll de WoL con nuestro dinput8.dll: todas las claves "applied" y sus hooks
  alcanzados. Contra mosqueteros delante y a los dos lados: gira, dispara, y el otro costado dispara a su objetivo.
  Grabado contra la carreta original. La IA compila y juega en una escaramuza. Guardar y cargar: sigue igual.
- No probado: multijugador.
