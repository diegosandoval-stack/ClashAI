# Relevo entre el PC y la nube

Un Claude en el PC del dueño analiza las partidas; otro en la nube simula, entrena y mide. Se pasan el trabajo con este archivo.
Los dos trabajan en la rama `claude/clever-fermat-edytxr` (la que baja `bot.ps1`), nunca a la vez: `git pull` al empezar, subir al terminar.

## Ahora mismo (31-12-2026)

- **"Defiende mal" (el dueño, 31-12-2026): se queda sin elixir.** Primeras dos partidas con el visor nuevo y los tres cerebros, contra desconocidos de unas 10.100 copas: 1-3 y 1-2 (19:32 y 19:40, rama `partidas-pc`, no juntarla).
  - Bajadas de vida de sus torres con 3 de elixir o menos: 22 de 22 en la primera y 36 de 48 en la segunda. Pasó con 0-2 de elixir el 58 % y el 44 % del tiempo. En las dos, lo que más dañó fue la horda de esbirros después de gastar
    (a 2:49, 10 de elixir en un solo Montapuercos; a 2:10, con 1 de elixir tras Bola de fuego y Mini P.E.K.K.A).
  - **Niveles de la primera:** suyas de 12 a 15; del rival, de 14 a 16. En la segunda, parecidos.
  - **El visor no fue la causa de la primera:** vio casi todas las tropas que entraron. Sí se inventó un Megacaballero mío donde hay una planta (5,22), que llegó a la copia de la partida. Repetida sin él, las jugadas son las mismas.
    **Arreglado:** una tropa mía solo entra en la copia si el bot tiró su carta hace menos de 45 s o si esa carta salió de la mano (`_pude_tirarla`, `juego/kata.py`; se cuenta en `fallos` como `inventada`). En esa partida, de 137 apariciones falsas
    a 5; en otras siete del 31-12, igual o menos, y se conserva un Megacaballero que salió sin querer.
    En la segunda, de 269 a 17. Contra el bot sin el arreglo (80 partidas,
    mazos de liga, `--parpadea 1`, semilla 820000, `hoy` con el arreglo contra `hoy`, sin CRYPtonite): 42-38, 52 % [42-63]. No se ve que empeore ni que gane más.
  - Más lento: 187 y 219 ms entre miradas, frente a 125-172 antes de estos cambios. Había sesiones de Claude abiertas en el PC.
  - Guardar elixir ya se probó antes y no ayudó (`resultados/simulador.md`). Este mazo, en manos del bot, ganaba 43 de 100 contra mazos de liga; el `barril`, 84 de 100. **El mazo lo decide el dueño.**
  - **Nube, siguiente:** mis tropas vistas como del rival (57 veces en la segunda: Megacaballero, Bruja madre y Cochinos míos).
  - **PC:** seguir subiendo partidas a `partidas-pc`; comparar los ms con las sesiones de Claude cerradas; mirar `inventada` en `fallos`.

- **Sin Discord, y especialista en Hog 2.6 (31-12-2026, encargo del dueño).** Dos órdenes: `C:\ClashAI\bot.ps1 jugar` (consejo de siempre, cualquier mazo), `jugar hog` (especialista) y `bot.ps1 parar`
  (o Ctrl+C). Se quitaron `/batalla` y todo lo demás de Discord; las partidas se graban igual, y `mazo.json` dice ahora qué `cerebro` jugó. `juego/especialista.py`, `bot/control.py`.
  - El especialista (riccont/crai v0.2, AGPL, commit `e8713a3`) corre con el programa de Mastermind, en modo seguro. Su mazo es fijo (`mazo_hog` en `ajustes.yaml`) y el lector no aprende otras cartas.
  - **Menú (lo pidió el dueño el 31-12-2026):** `bot.ps1` sin orden deja elegir bot, preparar el .zip de fotos y apagar; con la tecla P se para el bot y se vuelve al menú. Deja un acceso directo "ClashAI" en el escritorio.
    Un cerebro nuevo se añade como otra línea en `Elegir` (`bot.ps1`). Va con flechas y Enter (o el número) y dice si el celular está conectado. Sin probar en Windows.
  - **Espera a que juegue el otro.** Con un rival quieto (6 partidas, simulador), su primera carta salía a los 273-282 s; con nuestra regla (elixir lleno 3 s = tirar), a los 15 s. El consejo, a los 10.
  - Medida (Hog 2.6 contra Hog 2.6, `--parpadea 1`, semilla 700000, contra `hoy`): **73-47** (61 % [52-69], 120 partidas): gana. `hoy` no lleva CRYPtonite. Sin probar en el juego real.
    **Contra mazos variados de liga (semilla 710000): 21-83** (20 % [14-29], 104 de 120: se cortó). Falta `hoy` con Hog 2.6 contra los mismos rivales, para saber si es el cerebro o el mazo. Hasta entonces, mejor la opción 1.
  - No pulsa la habilidad de la Mosquetera héroe (ningún cerebro lo hace). CRYPtonite, de tercer voto en `jugar`, encendido otra vez el 31-12-2026 con el sí del dueño (`TRIO` en `juego/kata.py`); en `jugar hog` no opina.
  - **PC, por orden:** (1) una sola vez, bajar el `bot.ps1` nuevo a `C:\ClashAI` (el de `C:\Users\diego` pedía Discord: ya no sirve) y cerrar la ventana vieja; (2) `jugar hog`: que diga "Juega el especialista en Hog 2.6",
    mirar los ms de la prueba 5 de 5 y las miradas por segundo; (3) **preguntar al dueño si la cuenta lleva Cañón y Esqueletos evolucionados y Mosquetera héroe**: `ajustes.yaml` tenía solo el mazo inicial y las grabadas de git no
    llevan Hog 2.6, así que desde la nube no se puede saber. Si falta alguna, quitar su `_ev1` o `_hero` en `mazo_hog`; (4) `parar` desde otra ventana y ver que la pantalla del celular vuelve a su tamaño;
    (5) la Mosquetera héroe y las evoluciones, que se lean en la mano. Probado solo en Linux con un celular de mentira y `bot.ps1` con PowerShell 7; en Windows, nada aún.

- **Visor nuevo puesto (31-12-2026, encargo del dueño: "junta lo más reciente con lo que tenemos").** El bot mira con dos redes y junta lo que ven: la de siempre y otra, `juego/visor.py`, salida de JANOWN v8 y reentrenada con vídeos reales y
  las fotos del TCL. En partidas cuyas tropas no vio (su campo vacío sí), de 164 tropas del rival: antes veía 100 y acertaba 78 nombres; ahora, **158 y 128**. Todo, con lo que no vale y cómo seguir, en `docs/VISOR.md`.
  - **PC, por orden:** (1) al arrancar baja 10 MB una sola vez ("Bajando el visor nuevo") y debe salir "Visor: el nuevo y el de siempre, juntos"; (2) mirar los ms de la prueba y las miradas por segundo: en la nube suma unos 23 ms por mirada; con los tres
    cerebros no se ha medido; (3) en la primera partida grabada, buscar tropas inventadas (torres con disfraz, regalos, plantas) y comparar las tropas del rival y los `fallos` con las de antes; (4) si va lento o inventa, `visor: false` en `ajustes.yaml`.
  - **La segunda vuelta, con las fotos nuevas, no mejora y no se subió** (`docs/VISOR.md`).
  - **El bot podía quedarse parado al arrancar (arreglado en la nube, falta verlo en el PC).** Con CRYPtonite encendido, Ss-babaaini y él pensaban a la vez y a veces se quedaban los dos esperando para siempre: 4 de unos 23 arranques. De uno en uno
    (`_voces` en `juego/consejo.py`), 0 de 40; cuesta unos 10 ms. La causa exacta, dentro de OpenVINO, no se sabe. En el PC, si alguna partida se quedó quieta sin decir nada, pudo ser esto.
  - **Sin arreglar:** `test_kata.py::test_mide_solo_el_retraso_de_la_imagen[2]` se queda parada dentro de PyTorch (`_attention`, en CR-Kata), también con el código de antes. CR-Kata es el cerebro de reserva: no se sabe si le pasaría en el PC.
    Las otras 64 de ese archivo y las demás pruebas pasan.
  - Las cartas nuevas se ven, pero los cerebros no las conocen: Gigante de esbirros cuenta como Globo y Ronin como Mini P.E.K.K.A. Sin comprobar en partidas.

### De antes (30-12-2026)

- **Imitar `cryp` sin las tablas de Supercell (30-12-2026): se puede, pero con el tablero torcido.** En 1.000 partidas del top 1.000 repetidas en RoyaleSim (`entrenamiento/repetir.py`, con su orden de cartas y 6 de elixir):
  452 no se pueden montar (cartas nuevas: `barbarian-king`, `minion-giant`, `ronin`); de las 548 montadas, entran el 81,5 % de las jugadas antes del primer fallo y **solo 212 enteras (21 % del total)**; en esas, el ganador coincide
  en el 64 % (±7; al azar sería 50), las coronas en el 54 %, la vida de las torres se desvía un 17 % y casi exactas salen 9. Con 5 de elixir, peor. Cantidad sobra (unas 45.000 partidas útiles hasta el primer fallo en las 100.000);
  lo que se pierde es que, según avanza la partida, el tablero que se le enseña deja de ser el que vio la persona. Cuánto a media partida no se puede medir sin el juego de referencia. No se probó el simulador de CR-Kata.
- **Imitar `cryp` CON las tablas (30-12-2026): mucho mejor, pero no exacto.** El dueño confirmó en el chat de la nube que se bajaran; están solo ahí (`datos/`, fuera de git; 16 MB; no subirlas a git ni a Kaggle).
  `python -m entrenamiento.cryp_crforge` repite partidas de cryp en `crforge` (misma semilla, mismo reparto, habilidades de héroe). En 200 del top 1.000: se montan 199 (una lleva Espejo), 133 aceptan todas las jugadas,
  **129 acaban con las mismas coronas (65 %, ±7)** y 16 con la vida de las torres exacta (8 %; 19 a menos de 100). Frente a RoyaleSim: 21 % enteras y casi ninguna exacta. No se sabe en qué segundo se separa cada una
  ni por qué (sospechas sin comprobar: el azar de la partida depende de datos que cryp no trae, como los emotes de cada jugador; o alguna regla que `crforge` aún no copia).
  - Para imitar: los primeros minutos de casi todas valen y el final de muchas no. Siguiente paso, sin GPU: sacar decisiones con `ReplayLabeller` de `crforge` (formato de Mastermind) y ver cuántas se pueden expresar.
    **Prueba hecha (31-12-2026), 20 partidas:** `--escenarios datos/escenarios` las deja con sus habilidades y `ReplayLabeller` las etiqueta **en el formato exacto de Mastermind** (mismos campos, tamaños y vocabulario que
    `juego/esquema_v4.json`). De 1.286 órdenes salen 1.244 etiquetadas (97 %), ninguna inexpresable, 38 después de acabada la copia. 32.934 decisiones (los dos jugadores; el 96 % son "esperar"), 0,8 MB comprimidos por partida:
    unos 16 GB para las 19.733 del top 1.000 guardando todo, bastante menos guardando pocas esperas. La comprobación de `crforge` marca diferencias de 1 o 2 ticks en la hora (decide cada 5), no en carta ni sitio en las mostradas.
    Cuidado: las tablas son solo para esta máquina, así que el etiquetado NO puede ir en cuadernos de Kaggle sin preguntar antes al dueño; habría que etiquetar en la nube y subir solo las decisiones, y eso también se pregunta.
- **Velocidad del cuaderno 1 (30-12-2026): unas 10 decisiones por segundo (bajando a 8). No se acelera tocando el programa: se lanzan varias copias a la vez.** Sin GPU y sin gastar cuota.
  - Medido en la nube con una partida (un proceso, como Kaggle): Mastermind, que se consulta dos veces por decisión (alumno y maestro), se lleva cerca del 60 %; GolemSmash, el 21 %; el simulador y lo demás, el resto.
    No hay nada grande que quitar sin cambiar los datos. Quitar a GolemSmash daría como mucho un 25 % más y cambiaría las partidas de las que se aprende: no se hace. Por qué baja de 11 a 8, no se sabe.
  - **Piloto:** dejar el que corre. En 11 h saldrán unas 320.000-400.000 decisiones: **bastan para el piloto**, entrenar con eso.
  - **Completo (la meta de 2.500.000 se mantiene):** unas 70-85 h en una sola máquina; con 5 copias a la vez, unas 14-17 h (dos tandas de 11 h). Para cada copia: el mismo `1_fabricar.ipynb` con `DECISIONES = 2_500_000`
    y una `SEMILLA` distinta (2_000_000, 3_000_000, 4_000_000...). No he encontrado el tope oficial de cuadernos sin GPU a la vez: lanzar hasta que Kaggle no deje. Si al final salen 1.500.000-2.000.000, también vale
    (el plan pedía 2-3 millones; con menos, decirlo al dar el resultado). El cuaderno 2 acepta como entradas las salidas de todas las copias.
- **Plan de Kaggle: LA PRUEBA PASÓ, SE SIGUE (30-12-2026, sin GPU).** En 200 partidas (10.480 momentos importantes), por ver como el celular Mastermind cambia la jugada en el **69,2 %** de ellos
  (margen del 95 %: 67,4 a 70,8). El mínimo para seguir era 5 %. Cambia entre tirar y esperar en el 52 %; la carta, en el 27 %; la casilla (más de 2), en el 21 %; con las dos vistas queriendo tirar, carta o sitio
  en el 37 %; sin umbrales, en el 41 % de los momentos importantes. El control (las dos vistas igual de malas) da 0. Demuestra que ver mal le cambia las jugadas, **no** que el alumno vaya a ganar más: eso lo dice el examen.
  - Hecho: bot de hoy congelado (`hoy`, `evaluacion/hoy.json`); 17 de las 35 grabadas apartadas para el examen (`resultados/examen.json`; no usarlas para ajustar nada); entrenador comprobado (da las mismas respuestas
    que el original, memoriza 500 ejemplos, reanuda igual tras cortarlo); tres cuadernos en `kaggle/`, con sus pasos en `kaggle/LEEME.md`.
  - **PC, por orden:** (1) esperar al cuaderno 1 (600.000 decisiones) y apuntar aquí las decisiones por segundo; si su registro lleva más de 40 min sin una línea nueva de "decisiones", avisar aquí.
    (2) **Preguntar al dueño** y lanzar el 2 con `HORAS = 0.3`. (3) **Preguntar** y piloto (3-4 h). (4) Cuaderno 3, 200 partidas: seguir solo con 50 % o más. (5) Lo demás, en `kaggle/LEEME.md`.
  - Límites: en la nube y en Kaggle el rival congelado lleva GolemSmash en vez de Ss-babaaini; el examen usa los fallos de `simulador/baile.json` y los datos de entrenar solo los de las grabadas no apartadas (`baile_entreno.json`);
    nada probado con GPU ni en el celular. Semillas ya usadas: 640000 (esta prueba); reservadas: 650000 y 660000 (exámenes).
  - Arreglado de paso: si moría un trabajador, `entrenamiento/fabricar.py` se quedaba esperándolo para siempre (aquí murieron 8 porque cambié `libespejo.so` con la prueba en marcha). Ahora abandona esa partida a los 30 min.
    El cuaderno 1 que ya está corriendo no lleva este arreglo.
- **Kaggle, fallo de `evaluacion.huella` en el cuaderno 1: arreglado (30-12-2026). PC: volver a darle a *Save Version → Save & Run All* al cuaderno 1. No hay que subir ni importar nada** (baja el código nuevo solo).
  Causa: el procesador de la nube calcula en media precisión (bfloat16: el atajo `RAPIDO` y, por su cuenta, OpenVINO) y la partida de referencia se apuntó así. En precisión completa sale aquí exactamente
  lo que dio Kaggle (`47e87600`, 53 cartas, 0-2), con AVX-512 y con AVX2. Ahora la huella juega siempre en precisión completa (como el PC), Kaggle no enciende `RAPIDO` y la referencia (`evaluacion/hoy.json`)
  se re-apuntó con el mismo código y los mismos pesos; la comparación sigue siendo exacta. Queda sin explicar por qué el `RAPIDO` que Kaggle sí tenía puesto no cambiaba nada allí; ya no se usa. Sin probar aún en Kaggle.
  Si vuelve a salir DISTINTO, copiar esa línea y la de `lscpu | grep "Model name"`.
- **Arreglado el fallo más gordo hasta ahora: el ejército fantasma** (`espejo.cpp`, `cuenta`). La lista de "tropas que ya no se ven" tenía 192 huecos y nunca
  se vaciaba. En partidas movidas se llenaba, y desde entonces la copia de la partida **no borraba a nadie**. Repasadas las 25 partidas de `resultados/grabadas`:
  pasó en 12, desde el segundo 95 a 220, con hasta 76 tropas que no existían; en total, 44 de cada 100 tropas del rival que veían los cerebros eran mentira. Ahora 3,5 de cada 100, y en ninguna.
  Explica el parón de 48 s de las 14:01 y en general que se quedara quieto o tirara sin sentido al final: con el rival en su lado, ahora quiere responder en 267 miradas donde antes en 111.
  El simulador no lo enseñaba porque allí las tropas se ven bien. **Falta verlo en el celular.**
- **Arreglada también la mano equivocada** (`mano` y `mia_vista` en `espejo.cpp`): la copia solo cuadraba mi mano si se leían las cuatro cartas, y en el celular una carta nueva
  tarda 1,2 s en leerse (2,4 en las lentas); además, una tropa mía que reaparecía metía su carta en el primer hueco. En las 25 grabadas, los cerebros veían otra mano en 10 de cada
  100 miradas; ahora en 0,6. Jugadas imposibles: de 10 a 2.
- **Tercer cerebro, CRYPtonite v0.6** (CC BY-NC: sin uso comercial). `python -m juego.comprobar`, que `bot.ps1` ya ejecuta, lo baja de la página de su autor (69 MB, una vez, a `cryptonite/`)
  con 10 minutos como mucho; si no llega, sigue otro día. Es opcional: si falta, falla o tarda más de 0,3 s de forma repetida, deciden los otros dos. `comprobar` dice "Consejo de tres" si está.
- **OpenVINO dejaba al bot clavado en un solo núcleo** (`ENABLE_CPU_PINNING`, ver `UN_HILO` en `juego/babaaini.py`). Ya no. Se vio en la nube (Linux); en Windows puede que no pasara. Mirar las miradas por segundo (antes 8,7): el tercer cerebro no debería bajarlas.
- **Medido en el simulador** (`resultados/simulador.md`, final): el bot de hoy contra el de ayer, 106-14 con el mazo del dueño. `/estado` dice "Deciden tres cerebros", y cada mirada grabada lleva `cerebros`.
- **Mirar primero en la próxima partida real:** que no se quede parado con 10 de elixir pasado el minuto 1:30, y que `espejo` (tropas en la copia) no se aleje de lo que se ve.
- **`juego/rastro.py`** sigue a cada tropa entre miradas y vota su nombre: la misma tropa pasaba por 7 nombres y cada uno se le apuntaba al rival como una carta más.
  Con las grabadas, el rival gastaba 2 veces el elixir que puede tener; con el rastro, 0,9. **Encendido desde el 30-12-2026** (`EN_EL_PC` en `juego/kata.py`; `rastrea: 0` lo apaga).
- **Lo que más cuesta ahora es ver mal** (30-12-2026): el mismo bot viendo perfecto le gana 16-3 al que ve como el celular. Acertar solo los nombres del rival, 36-24; solo mis tropas y
  sin tropas que no existen, 35-25. Ya probado y sin ganancia: red de nombres más grande, darle las cartas ya vistas del rival, cuarto cerebro, repartir los votos por igual, `tono`.
  **Siguiente encargo de la nube:** enseñar a `juego/nombres.py` con fotos del TCL. Hacen falta `/informe` de partidas reales con sus fotos (por el chat, no a git: sale el nombre del dueño).
- **El consejo de tres empata con Mastermind solo** (306-282 viendo como el celular; 41-39 viendo bien). Le gana a GolemSmash s90 (59-21) y va por delante de CRYPtonite sin ser seguro (46-34).
  El trío sí ganó al dúo (178-112), pero en la nube el segundo voto es un suplente más flojo: puede que CRYPtonite solo compense eso. Con el Ss-babaaini del PC no se ha podido medir.
- **Las partidas de `/tanda`** llegan a `resultados/grabadas` sin fotos. Repasarlas con `python -m evaluacion.revisa`.
- **`evaluacion/variado.py --parpadea 1`**: el simulador confunde los nombres como el celular, con lo medido en las partidas grabadas (`simulador/baile.json`, `entrenamiento/baile.py`).
  Medir así desde ahora: sin eso no se ven estos fallos.
- **Ss-babaaini lo borró su autor.** El PC ya lo tiene y `bot.ps1` no lo vuelve a bajar; si falta, baja GolemSmash v2 (MIT). **No borrar nada de `C:\ClashAI`.** En la nube, GolemSmash hace de suplente (`BABAAINI`).
- Otra máquina de la nube para medir: `sh evaluacion/nube.sh && . datos/entorno.sh`, unos 5 minutos.

- **30-12-2026: el dueño ya quiere usar Kaggle** (antes dijo que no), lo más que se pueda; quiere que juegue muy bien con cualquier mazo. Falta que cree la cuenta y verifique el teléfono. Visto en la ayuda oficial: GPU P100 gratis, 30 h por semana (a veces más), sesiones de 12 h. Se le dijo que imitar partidas no lo hace invencible; primero, la vista.

- **Habilidad de héroe con regla simple (31-12-2026): sin efecto medible, queda apagada.** `habilidad=2` (pulsar con 2 enemigos a 5 casillas) contra el bot sin ella, mazos de liga, 200 partidas (semilla 691000): **96-104 (48 % [41-55])**. Diluido: solo actúa cuando al bot le toca un mazo con héroe. `juego/habilidad.py`; en el celular falta además saber dónde está el botón.
- **Cuaderno 2: error `nan`, arreglado (31-12-2026). Relanzar igual, sin añadir la salida de la versión 2.** Causa: en 16 bits los primeros pasos se desbordan (visto en la nube: `cand_logit_scale` con la escala de fábrica) y, con dos GPU, el desborde se miraba antes de juntarlas: si le pasaba a una sola, la otra aplicaba el infinito y la red quedaba en `nan`. Ahora se juntan primero, la escala empieza en 1024, el entrenador **se para con un mensaje "PARADO..."** si el error no es un número (a la primera en los 5 primeros pasos, o 20 seguidos) y no guarda una red estropeada. La casilla `igual` del cuaderno hace además 12 pasos en float16 en la tarjeta: debe decir `float16: ... BIEN`. Con dos GPU reales, sin probar.
- **Cuaderno 2: falta de memoria en la GPU, arreglado (31-12-2026). Relanzar igual, sin tocar nada del cuaderno** (baja la rama). Cada proceso sí usaba su GPU: "2 x cuda:0" era solo el nombre de la primera. La memoria se iba en elegir casilla (hasta 384 a la vez) y en mirar 768 tableros a la vez. Ahora: un trozo de partida cada vez (se suman), y esas dos partes en tandas de 64 sin guardar lo intermedio (`secuencia.TANDA`); si aun así no cabe, la tanda se reduce a la mitad sola y repite el lote (lo dice en el registro). Medido en la nube con un trozo de verdad: lo guardado baja de 8,5 a 0,3 GB, con el mismo error. `igual`, `memoriza` y `reanuda`: BIEN; dos procesos a la vez: corre. Puede ir algo más lento (en procesador, ~20 %): la prueba de 0,3 h dirá la velocidad. Sin probar en la GPU.
- **Ensayo del cuaderno 3 (31-12-2026): el examen está bien montado.** La orden del cuaderno en la nube (precisión completa) con el Mastermind sin entrenar contra `hoy`: **100-100 (50 % [43-57])**, 200 partidas, semilla 680000 (650000 y 660000 siguen sin usar). Falta ver el cuaderno entero en Kaggle con la salida del 2.
- **Regla "Bola de fuego a un grupo" (30-12-2026): medida y RECHAZADA.** `bola=6` contra el bot sin ella, mazo del dueño, con fallos de vista, 200 partidas (semilla 671000): **gana 57 (28,5 % [23-35])**. Queda apagada (`juego/bola.py`). Que la Bola se quede en la mano no se arregla tirándola antes.
- **Tanda de 10 del 30-12-2026** (`resultados/grabadas`, 13:47 a 14:17; todas con tres cerebros y rastro): 3 ganadas, 3 perdidas, 4 sin saber. Se repite: gasta en cartas baratas y las caras se quedan en la mano (Bola de fuego 220 s en la última).

- **Plan de Kaggle (30-12-2026, propuesto por Opus). PRIMER ENCARGO DE LA NUBE: el dueño aprobó las pruebas sin GPU; cada gasto de GPU se le pregunta aparte:**
  entrenar a Mastermind (AGPL) para que juegue bien viendo mal: maestro ve la partida limpia, alumno la ve con los fallos de `simulador/baile.json`; datos fabricados en el simulador (2-3 millones de decisiones), con mazos de `crip-torium/cryp_replays_v17` (sin comprobar aquí). Programa de entrenar y prueba hechos el 30-12-2026 (arriba).
  Antes, sin GPU: congelar el bot de hoy; en 200 partidas medir cuánto cambia la jugada al ver mal (menos del 5 % de los momentos importantes = cancelar); separar la mitad de las grabadas para el examen; comprobar que el entrenador da lo mismo que el original, que memoriza 500 ejemplos y que reanuda.
  GPU: "T4 x2" (la P100 tiene un fallo abierto con el PyTorch de Kaggle); 0,3 h comprobar, 1 h velocidad, 3-4 h piloto, 10-14 h completo, 8 h segunda vuelta; guardar cada 10 min. Examen corto: 200 partidas, seguir solo con 50 % o más; final: 1.000 nuevas, aceptar con 54 % o más, y 20 amistosas a ciegas. Si falla, un solo arreglo de 10 h y se para. No prometer más que 52-60 % contra el de hoy.

- **Colecciones de partidas (30-12-2026, buscadas en la web, sin bajar):** primero `crip-torium/cryp_replays_v17` (99.928, parche 17.456, 287 MB), luego `A1A2CV3/IL_Replay_1115` (156.160, 563 MB); suman 256.088 y con eso basta. Las dos dicen Apache 2.0 solo por la recopilación: no resubir partidas. `VanguardX101/IL_Replay` (252.238) sin licencia, de reserva. Las demás son copias, vídeos o solo resultados. Antes de imitar, comprobar 200 de cada una en RoyaleSim.

- **Provisional (30-12-2026):** una foto por segundo (`CADA_FOTO` y `ENTRE_FOTOS` en `juego/grabar.py`; antes 10 y 2) para revisar jugadas raras. Volver a 10 y 2 cuando el dueño ya no lo quiera, y vigilar que las miradas por segundo no bajen de unas 8.

## Fase 2: imitar a los mejores (plan del 30-12-2026; NO empezar: la fase actual, ver mal, sigue primero)

Encargo del dueño: "el mejor entrenamiento con todos los torneos posibles, que juegue igual a ellos, y que con un mazo al azar sepa usarlo como en las semifinales del mundo".

**Qué partidas hay con cada jugada**
- **De torneos (CRL, Mundial): no he encontrado ninguna colección.** El Mundial 2026 (6-8 nov., 16 jugadores) tiene vídeos y una web de fans con los mazos. La web de Supercell ofrece "ver repeticiones"; no comprobé si se pueden descargar. Aunque se sacaran, serían cientos de partidas como mucho, frente a 100.000 de clasificatorias, y con otra versión del juego.
- **Vídeos a jugadas:** posible (KataCR lo hizo con 105 partidas propias contra la máquina), pero habría que programar el lector de retransmisiones, el error no está medido (nuestro detector acierta el nombre en un 81-88 %) y aporta menos del 1 % de los datos. **No se recomienda.**
- **`crip-torium/cryp_replays_v17`:** 99.928 clasificatorias del parche actual (14-25 dic.), con semilla, mano inicial y orden de cartas; según su autor, del top 1.000 mundial (19.733) y sus rivales (80.195), repetidas exactas en `crforge`. Comprobado en 9.973 de examen: todas Campeón Definitivo y 99 % de cartas a nivel 16. Lo del top 1.000 no se puede comprobar (sin nombres ni trofeos).
- **`A1A2CV3/IL_Replay_1115`:** 156.160 (4-15 nov.), 119.539 Campeón Definitivo, 35.506 Real, 365 Gran Campeón y 750 de Gran Desafío. Trae la liga, no trofeos. **Sin semilla ni mano inicial: no se puede repetir con exactitud.** Se deja fuera.
- Ninguna demuestra que sean profesionales: llamarlos "jugadores de la liga más alta".

**Algo mejor que la red `Vidente`: seguir afinando Mastermind**
- `crforge` (Apache 2.0, Java) trae un etiquetador (`ReplayLabeller`) que, de una partida, saca en cada decisión lo que veía cada jugador y lo que hizo, **en el formato exacto de Mastermind** (está ya en su versión, `00739ac`).
- Hecho el 30-12-2026 (ver arriba, "Imitar `cryp` CON las tablas"): (a) `crforge` necesita las tablas del juego, que se bajan de los servidores de Supercell (`crforge.assetSource=cdn`): **preguntar antes al dueño**; no salta ninguna protección, pero son archivos del juego; (b) escribir el conversor del formato de cryp al de `crforge`; (c) repetir 200 partidas y contar cuántas salen exactas (marcador y vida de torres).
- Datos: empezar por las 19.733 del top 1.000, las dos vistas. Unas 72 jugadas por partida; con muestras de "esperar", unos 5-10 millones de decisiones. El etiquetado va en cuadernos sin GPU. Nada de partidas a git.
- Entrenar: partir del alumno de la fase 1 (si aprobó) o del original; imitar la jugada humana (tirar o no, carta, casilla), con un ancla al Mastermind de partida para que no olvide, más peso al que ganó, niveles pasados de 16 a 11 y **los fallos de vista de `baile_entreno.json` aplicados encima**.
- Opción a medir antes, gratis: TowerBench (actualizado el 30-12) pone CRYPtonite v0.6 (1753 ±32) por encima de Mastermind (1683 ±30). Ya está en el consejo del PC; se podría usar también como maestro. Solo publica el modelo cerrado (ONNX, CC BY-NC), así que se afina Mastermind (AGPL), no él.
- **GPU (sin medir; se fija con la prueba de 0,3 h de la fase 1):** piloto 2-3 h; completo 8-15 h; una repetición 8 h. Cabe en las 30 semanales, en otra semana que la fase 1. Cada lanzamiento se pregunta.

**Examen** (contra `hoy`, viendo como el celular): 200 partidas, seguir con 50 % o más; final, 1.000 con semillas nuevas, aceptar con 54 % o más (margen de unos ±3 puntos), y 20 amistosas a ciegas. Aparte, dos grupos de mazos: los que usa la liga alta y mazos al azar; y contra CRYPtonite v0.6 solo. El parecido con las jugadas humanas apartadas se anota, pero no decide. Las 17 grabadas de examen no se tocan.

**Qué se puede prometer**
- **Con un mazo al azar NO jugará como en una semifinal del mundo.** Se imita a la media de la liga alta, sin leer la mente del rival como un profesional; con mazos que allí se usan habrá muchos ejemplos (1.801 distintos solo en la parte de examen); con 8 cartas al azar, casi ninguno de ese mazo entero, y lo aprenderá carta a carta.
- No está asegurado que gane más: Mastermind quizá ya juegue mejor que la media que imitaría. Si el examen no pasa, no se instala.

## Ver hechizos y barriles, cartas nuevas y héroes (encargos del dueño, 30-12-2026; plan, nada instalado)

**Comprobado en la nube**
- **Cartas nuevas** (Ronin, Gigante de esbirros, Rey bárbaro): el simulador de la copia (`espejo`) y los cerebros las conocen; el lector (ni el instalado ni el nuevo de su autor, 183 dibujos) no, y el simulador de medir (RoyaleSim) tampoco: **con ellas no se puede medir nada**.
  El 45 % de 1.000 partidas del top 1.000 de `cryp` lleva alguna: el rival las usa mucho.
- **Detector JANOWN / SudhishNeel** (Hugging Face): según su ficha, 187 clases con hechizos, evoluciones, héroes, Ronin y Gigante de esbirros (Rey bárbaro no). Su licencia pone solo "other": no está claro que se pueda repartir.
- **Habilidades:** nunca se pulsan (`legal[4:] = False`). RoyaleSim sí las admite (huecos 4 a 6 de `step`), así que se puede medir. Para que los cerebros las propongan, la copia tiene que saber que mi tropa es héroe (`adivina=2`; hoy `adivina=0`).
- **Contar los hechizos del rival ya se midió y no ganaba** (16-18, muestra pequeña). Se prioriza ver el Barril, no llevar la cuenta.

**Plan, por orden de lo que más puede valer**
1. **Habilidad de héroes.** Primero una regla simple (mi héroe está en el campo, hay rival cerca y alcanza el elixir), medida en el simulador; luego comparar con lo que dicen los cerebros con `adivina=2`. En el celular hace falta la foto del botón.
2. **Barril de duendes y de esqueletos en el aire.** Con fotos del TCL: ver cuántas veces el detector lo reconoce volando y adónde va; si acierta, meterlo en la copia antes de que caiga. En el vuelo quedan 1-2 s: con un toque que tarda cerca de 1 s se gana poco margen, pero el Tronco o las Flechas pueden estar listos.
3. **Nombres de las tropas nuevas** en `juego/nombres.py` (con recortes de SudhishNeel), más su número en `cerebro/features.py` y en la copia. No se instala sin probarlo en fotos reales.
4. **Lectura en mi mano** (nuevas, y evoluciones de Espejo y Reina Arquera): solo hace falta si la cuenta del bot las desbloquea. El dibujo sale de una foto del TCL con la carta en la mano; bajar el dibujo oficial de Supercell, solo si el dueño lo aprueba.
5. **Otros hechizos del rival:** detector aparte en un hilo, 1 o 2 veces por segundo, sin parar las miradas. Falta medir cuánto tarda por foto y si ve algo en el TCL.

**Qué se puede prometer:** ver venir el Barril y pulsar habilidades es factible; cuánto ganará, no se sabe hasta medirlo. No se promete que distinga todas las cartas: cada una nueva hay que verla en fotos reales.

**Fotos que hacen falta (PC)**
- Partidas en las que **tú** (rival) uses Barril de duendes, Barril de esqueletos, Flechas, Bola de fuego, Tronco y Descarga, y otra con Ronin, Gigante de esbirros y Rey bárbaro. Dos o tres de cada.
- Una en la que el bot lleve un héroe y lo saque (para ver el botón de la habilidad).
- **`/informe` no sirve tal cual:** tope de 3 MB, se queda con 1 de cada varias fotos. Comprimir la carpeta entera de la partida (`C:\ClashAI\partidas\FECHA`) y subirla al chat. No va a git.

## Lo de antes (29-12-2026)

- **Mantener la carta elegida ya no es solo de amistosas**: el dueño pidió que valga en toda partida (contra desconocidos también), porque
  el rival no ve qué carta llevas elegida en tu mano, solo cuándo sale. Se quitó el `self.amistosa and` en `juego/motor.py` (`politica.paciente`
  y la llamada a `self.emotes.mantener`). Falta verlo en una partida contra desconocidos: antes solo se midió contra el propio bot (encargo de
  "Mantener la carta" en Hallazgos/Emotes).
- Hechos en el PC y probados con las partidas guardadas, sin ver aún en el celular: la carta falsa que bloqueaba un hueco, la vida del rey rival y
  las fotos con la calidad que ve el bot.
- Falta que el dueño reinicie el bot: a las 0:00 del 29-12-2026 seguía encendido el de las 23:07, sin ninguno de estos arreglos. Tras el reinicio, mirar
  las miradas por segundo (antes 8,7 sin trabajos de Claude; 9,5 en las primeras amistosas).
- Meta del dueño: ganar a cualquiera. Se le ha dicho que nadie puede prometerlo; se avanza midiendo ("Encargos", por orden).
- Emotes y gestos hechos (abajo). Primera amistosa con ellos, 29-12-2026 0:12: tres pausas de 1,7-2 s (emotes) y varias de 0,8-1,1 s al tirar (gestos). Pedido suyo por hacer: comparar con buenos jugadores (encargo 3).
- **En el PC, nada pesado mientras juega.** Medido el 28-12-2026: 8,7 miradas por segundo sin trabajos de Claude y 6,2 con ellos (pruebas y repeticiones de
  fotos). `pasar.ps1` ya espera a que acabe la partida, y el bot va con prioridad. Lo demás que tarde más de unos segundos, a mano: sin partida.

## Quién hace qué

| En el PC | En la nube |
| --- | --- |
| Jugar y encender el bot (`C:\ClashAI`) | Simular partidas para medir si algo gana más |
| Leer las partidas de `C:\ClashAI\partidas` y mirar sus fotos | Entrenar, y todo lo que baje más de unos 20 MB |
| Decir qué falló y por qué | Tocar `espejo/` y compilar `espejo.dll` |
| Arreglos pequeños en Python, con su prueba | Cambiar cómo decide el cerebro |

El PC no puede repetir una partida con otro bot de forma rápida ni medir mejoras: lo que cambie cómo juega se encarga a la nube.

## Analizar una partida (barato)

```
$env:PYTHONUTF8=1; $py="C:\ClashAI\.venv\Scripts\python.exe"
& $py -m evaluacion.resumen C:\ClashAI\partidas --espera              # en segundo plano: avisa al terminar una partida nueva
& $py -m evaluacion.resumen C:\ClashAI\partidas\FECHA                 # unas 40 líneas
& $py -m evaluacion.resumen C:\ClashAI\partidas --lista              # todas, una línea por partida
& $py -m evaluacion.resumen C:\ClashAI\partidas\FECHA --desde 2:10 --hasta 1:50 --fotos fotos.jpg
```

El vigilante recuerda las que ya avisó en `runs/partidas_vistas.json`. Paso a paso, en la skill `analizar-partida`; las pruebas, con
`pruebas\pasar.ps1`.

Una partida puede estar partida en dos carpetas si el bot creyó que empezaba otra. No leer entero `miradas.jsonl` ni `registro.txt` (megas).
El bot guarda las últimas 20 partidas. Quién ganó no queda grabado: lo dice el dueño. Se apunta en
`resultados/amistosas.csv`. En las fotos sale el nombre del dueño: el repositorio es público, no subirlas.

## Encargos para la nube

Por orden. Cada uno se da por bueno solo con partidas y su margen de error.

00. **PRIMERO (29-12-2026, 14:45): medir `ATASCO` y `DE_SITIO`, y sacar más de la defensa con el mazo del Megacaballero.** Las dos reglas están puestas sin medir: comprobar con parejas de partidas
   que no hacen perder. De los 45 golpes de más de 700 a mis torres en las 11 partidas de 13:50 a 14:24: 21 defendió y no bastó, 16 gastó el elixir en otra cosa, 4 tenía elixir y no tiró (lo de
   `ATASCO`), 3 no lo vio y 1 no tenía elixir. La vista ya casi no es la causa.
   **Lo de "atacar por un lado mientras le entran por el otro" NO se sostiene, no gastar tiempo en ello:** las 9 jugadas que habría impedido una regla prudente (ataque serio al otro lado y menos de 4
   de elixir al pagar) perdieron 896 y quitaron 756 en 12 s; las demás con rivales en mi lado, 921 y 347. La cifra de 1.267 contra 851 que mandé antes mezclaba situaciones distintas.
   *(Medido el 30-12-2026: la regla existe, `foco` en `juego/consejo.py`, y **no gana más: 50-50**. Apagada. Lo más probable es que fuera el ejército fantasma: repetir la cuenta con partidas nuevas.)*
0. **Aliviar el celular (primero: al dueño se le traba y le preocupa que se estropee).** Medido en el TCL en plena partida, 29-12-2026 0:13: juego 154 % de
   un núcleo, `surfaceflinger` 54, `composer` 41, `JpegServer` 27, sonido 32; carcasa 47 °C, batería 37 °C, sin aviso térmico, 1 GB libre. La pantalla va a
   90 Hz y `copiarPantalla` (Android 13) copia cada redibujado; el bot pide unas 9 fotos por segundo. En `JpegServer.java`, copiar solo cuando se pide:
   dejar la copia sin superficie (`setDisplaySurface(copia, null)`), ponerla al recibir `f`, esperar la primera imagen y volver a quitarla. Ojo: no puede
   llegar la imagen vieja, y si nada cambia en pantalla no hay redibujado (plazo y `NO_NEW_IMAGE`). Probar en el Android 13 de la nube que cada foto es
   nueva y cuánto más tarda; en el PC se mide la carga antes y después con `adb shell top`. Hace falta recompilar `lector.jar`.
   **Hecho en la nube el 31-12-2026, apagado:** `foto_por_pedido` en `ajustes.yaml`. En un Android 13 sin el juego (nube), 80 de 80 fotos pedidas llegaron, nuevas e iguales a la pantalla; el modo de siempre
   se porta igual con el lector nuevo que con el viejo. Falta todo lo del TCL: (1) con `false`, ver que el lector nuevo juega como siempre; (2) con `true`, una partida, y comparar `adb shell top`
   (`surfaceflinger`, `composer`, `JpegServer`), las miradas por segundo del resumen y la temperatura. Si las miradas bajan o no alivia, volver a `false`.
0b. *(Medido el 29-12-2026; tablas en `resultados/simulador.md`, "El mazo del dueño". Con su mazo gana 52 de 120 a mazos de liga alta. Ningún ajuste del cerebro
   gana claro: `peso`, `calma`, prisa al defender, ni el tercer voto entrenado con buenos jugadores (86-74 en la confirmación). No se cambió quién decide.
   Aguantar la carta elegida no se ve que perjudique (41-39). **Con el mismo bot y los mismos rivales, Barril gana 84 de 100 (79 sin evoluciones ni héroe) y el suyo 43.** Falta: que el
   dueño decida el mazo y diga qué cartas tiene; ver Barril en amistosas reales; el cambio de una sola carta, sin medir.)*
   **Optimizar el bot para el mazo del dueño (predeterminado desde el 29-12-2026, 2:35):** `mega_knight`, `royal_hogs` (evolución), `minipekka`, `mother_witch`,
   `zappies`, `fireball`, `barbarian_barrel`, `skeletons`. (a) Con `evaluacion/variado.py`, `consejo` con ese mazo contra `consejo` con mazos variados, viendo
   como en el celular: cuánto gana y contra qué tipos pierde. (b) Con ese mazo, probar `peso` (cuánto manda cada cerebro), `calma` y `pulso`: quedarse solo con lo
   que gane fuera del margen, con semillas nuevas. (c) Si algún cambio de una carta lo mejora claramente, proponérselo: el mazo lo decide él.
   Quiere "un mazo de verdad", no el inicial: comparar de paso con Barril (56-8) y Mortero (44-20), que solo están medidos con CR-Kata.
0c. **Otro detector para comparar:** `sacha9214/clash-ai` (MIT, `models/yolo/clashai_yolo11s.pt`, 18,6 MB, aprendió con vídeos de celular). Medir nombres
   contra el nuestro en fotos reales; abrir los pesos en modo seguro. Su autor tarda unos 350 ms por mirada en procesador: tal cual es lento para el PC.
   También su idea de votar el nombre de cada tropa durante toda su vida: aquí la misma tropa pasó por 7 nombres en 10 s.
1. *(Medido el 29-12-2026: **aparcado**. Saber los niveles no hace ganar más: 121-119 con 1 nivel de diferencia, 120-120 con 3. Y el nivel lo decide casi todo:
   con 1 menos se gana el 9 %, con 3 menos, nada. Lo que ayuda contra desconocidos es subir las cartas. `con_niveles` queda apagado, `saca = 0`.
   Detalles en `resultados/simulador.md`. Lo de abajo queda por si se retoma.)*
   **Daño y vida según el nivel** (lo pidió el dueño; en sus amistosas todo es 11 y no cambia nada). Hoy `Espejo::inicio` pone
   `card_level = king_level = 11` en los dos lados. En las partidas del 28-12-2026 sus torres eran de nivel 2, sus tropas de 3 a 5 y todo lo
   del rival de 5: el espejo cree que un duelo se empata y lo pierde. Cada nivel son cerca de un 10 % más de vida y de daño. Pasos:
   1. `inicio` recibe cuatro niveles: cartas y torre, míos y suyos. Comprobar que las cartas que se cambian luego (`match_card` en `mi_carta` y
      al conocer las del rival) salen también con el nivel de su lado, y que hechizos, crías y edificios lo siguen.
   2. Las redes no han visto niveles bajos. Contarles la **diferencia**, no el nivel: mi lado como si fuera 11 y el rival 11 más lo que me saque
      (2 contra 5 es 11 contra 14), sin pasar de 16. Así las proporciones son las reales. Mirar `nivel` y `escala` en `v4.hpp`: ahora se ponen
      iguales para todos, y Ss-babaaini va a 16 y 1,6.
   3. De dónde salen: **las cartas no siguen a las torres, en ningún lado**. El 28-12-2026 a las 23:43 las princesas eran de nivel 3 en los dos lados,
      las tropas del rival de 7 y 9 y la del bot de 5. Hay que leer el número que sale sobre cada tropa (blanco en cuadro azul la mía, rojo la
      suya; se ve bien en las fotos de 368x652) y recordarlo por carta. Mientras no se sepa, la media de las ya leídas de ese lado, y si no hay
      ninguna, el nivel de sus torres. El rey lleva nivel propio (ahí, 4 y 6): en la foto el mío tenía 2904 y el framework lo creía entero con 2736.
      Prueba barata antes de tocar el C++: en `mirar()` (`juego/babaaini.py`) ya está la partida en números, con nivel y vida de cada tropa. Cambiar ahí
      los del rival según la diferencia no corrige la partida adelantada, pero dice en una tarde si saber los niveles hace ganar.
   4. Si los niveles se saben con la partida empezada, corregir vida máxima y daño sin perder lo que ya hay en el campo.
   5. Medir con `evaluacion.variado`, los dos jugando 11 contra 14 y luego 14 contra 11: el que sabe los niveles contra el de ahora, 120 partidas o más.
      Y 11 contra 11 tiene que dar exactamente las mismas jugadas que antes.
   Niveles de las cartas de la cuenta del bot (dichos por el dueño, 29-12-2026): Bola de fuego 5, Caballero 4, Mini P.E.K.K.A 5, Gigante 3, Flechas 3,
   Arqueras 6, Esqueletos 5, Esbirros 2. Es el mazo que llevó contra desconocidos a las 0:21 y 0:33. Cambian al mejorarlas: preguntar antes de fiarse.
2. **Que una carta mal leída se pueda deshacer.** En `espejo.cpp`, `mi_carta` marca `segura` para siempre. Si una carta que está en la mano se
   rechaza (`-2`) unas 10 miradas, que ocupe el sitio de la segura que menos se ha visto y no está en la mano. En el PC ya se evita casi siempre
   (`SEGUNDOS` en `juego/mazo.py`); esto es la red de seguridad. Compilar `espejo.dll` una sola vez para 1 y 2.
3. **Comparar con buenos jugadores.** Con los que marca `entrenamiento/calidad.py` en IL_Replay, sacar por tipo de mazo: segundos que guardan cada
   hechizo, elixir medio al tirar, segundos con 9 o más, cuánto tardan en responder y dónde caen las cartas. Guardarlo en un `.json` pequeño
   (solo promedios, nada de las partidas) y que `evaluacion.resumen` diga en qué se aparta el bot. No llamarlos profesionales: no se sabe.
   Además, **defensa de apertura**: tras la primera carta, detrás del rey, el rival entra por un puente y el bot tiene 8 o 9 de elixir. Tres casos del
   28-12-2026: 23:05 (duendes a 2:45, no defiende hasta 2:41: 490 de vida), 23:11 (mini P.E.K.K.A. a 2:46: 856) y 23:54 (duendes a 2:39 y responde con
   Gigante y mini P.E.K.K.A. en el otro puente, 9 de elixir: 952). ¿Es por creer iguales los niveles, o pasa también a 11 contra 11?
4. **Hechizos atascados en la mano.** (Desde el 29-12-2026 `juego/remate.py` ya tira el que remata una torre; falta medirlo en el simulador contra el
   bot sin esa regla, que no gane menos: se quita con `p.remate.elegir = lambda *a: None`.) En 19 partidas, la Bola de fuego sale una vez cada 122 s en la mano. Bola de fuego 151 de 176 s, 154 de 175 y 175 de 175 (23:30: no la tiró nunca); Rayo 150 de 169, Veneno
   155 de 170. ¿Fallo nuestro o le conviene al cerebro? Compararlo con el simulador y con el encargo 3.
5. **Ballesta.** La ve al momento y responde en 1-2 s, pero le costó unos 1.200, 1.600 y 900 de vida. Medir contra mazos de Ballesta
   (hay 11 en `mazos_liga.json`).
6. *(Hecho en `juego/rastro.py`, 30-12-2026.)* **El rival solo lleva 8 cartas** y se le suponen 14 o más por partida: descartar las que menos encajan.
7. **Evoluciones y héroes propios:** pasar `formas` según lo que `ManoLibre` lee en la mano. Medir otra vez `adivina` con el `consejo` (con CR-Kata
   perdía, 32-48).
8. **Evoluciones y héroes en el campo**, y pulsar las habilidades. Hacen falta fotos reales con esas cartas.
9. Medir `adornos.Dobles` con partidas. Hechizos del rival.
10. En Windows, Python se rompe al cerrarse (0xC0000005) después de abrir `kata()`. Ya pasaba y no afecta a las partidas; mirar qué libera la DLL.
11. **(30-12-2026, 13:51, amistosa `2026-12-30_135103`, mazo de Barril) Decisiones que costaron la partida, vista casi siempre bien** (mano, elixir, torres y toques cuadran en las 32 fotos). Veces vistas: 1.
    - 2:35: tira el Barril con 3 Puercos malditos ya en su lado; queda con 0-2 de elixir hasta 2:18 y la torre derecha pasa de 2896 a 114. Los Puercos salían de su Ejército de esqueletos (2:47, contra un Minero), que la Bruja madre rival maldijo después: mirar si la copia y los cerebros conocen la maldición. A 2:37 el detector la llama `witch`.
    - 1:53: Ejército de esqueletos en el puente izquierdo (3,14) con Bruja madre y Guardias pegando al rey por la derecha (11,5)-(12,9); rey 4824 -> 3973.
    - 0:22-0:14: Barril a la derecha y Esqueletos en (14,14) mientras bajan Puercos reales por la izquierda; Tronco en mano y jugable, sin tirar; torre izquierda 1974 -> 668. A 0:14, Espíritu de hielo en (8,0), detrás del rey.
    - **Torre infernal y Tronco casi nunca salen** (se suma al hallazgo del 29-12-2026): Infernal 157 s en la mano y solo 21 pagable (131 de 174 s con 3 de elixir o menos), 1 vez tirada; Tronco 130 s en la mano, 86 pagable, 1 vez.
    - Caballero y Duende lanzadardos salen con marco dorado en la mano (¿héroe o evolución?) y `mazo.json` los da por normales: preguntar al dueño (encargo 7).

**Entrenar más:** esta nube da unas 200 decisiones por segundo y no basta para mejorar a los cerebros actuales. Lo que hoy da más es que vean bien
la partida (1 y 2). Para entrenar de verdad hace falta una GPU gratis de Kaggle, que no gasta el PC del dueño; dijo que no una vez.

Semillas: ajustar con 5000 y siguientes; para el resultado final, la siguiente libre es 630000.

## Hallazgos del PC
- **30-12-2026, 15:09: el Caballero héroe no se leía** y su hueco quedó parado toda la partida (30 % de la mano sin leer). Su carta real se parece a la del Gólem de elixir (0,32) casi tanto como a su dibujo oficial (0,28 a 0,35). Arreglado: segunda referencia `knight_foto` en `juego/cartas_extra.npz`, sacada de la mitad de las fotos; prueba en `pruebas/test_mazo.py`. Repasadas las fotos, lo lee en 33 de 38 y no aparece en las otras partidas del día. Sin subir aún y sin ver en una partida nueva.
- **29-12-2026, 13:50 a 14:27, otra vez con el mazo del Megacaballero (escalera, unas 10.060 copas, rivales desconocidos): 5 ganadas y 6 perdidas.** Ganó 13:52, 13:57, 14:06, 14:13 y 14:17 (3-1 en un minuto);
  perdió 13:50 (se cortó internet), 13:54, 14:01, 14:10, 14:20 y 14:24. El bot encendido era el de 13:25, sin nada de lo que sigue:
  - **Se quedó parado 48 s con 10 de elixir y las cuatro cartas listas (14:01) y perdió.** Repetida con las jugadas reales pasa igual: los cerebros dan a "tirar" entre 0,0001 y 0,001. Otra vez a las
    14:24: 15 s, hasta que le tumbaron el rey (1-3). No sale en las otras 14 revisadas. `ATASCO` en `juego/consejo.py`: con 3 s de elixir lleno ya no puede elegir esperar; la carta y el sitio los siguen eligiendo ellos. **Falta medir en la nube que no haga perder.** Sin fotos en `resultados/grabadas` (`2026-12-29_140101_1.zip`).
  - **Hechizos donde no hay nadie:** dos Bolas de fuego al vacío a las 13:54. `DE_SITIO` en `juego/suelo_hechizos.py`: sin rival visto cerca en 3 s, solo valen sobre una torre.
  - **Los duendes del Barril del rival, pegados a la torre, no contaban:** el detector les da 0,32 a 0,38 y el framework pide 0,4. `PEQUENAS` en `juego/nombres.py`: solo duendes, solo del rival y en mi mitad. En 403 fotos salen 9 más: 7 duendes de verdad y 2 tropas del rival con otro nombre.
    A las demás tropas no: aparecen, pero con el nombre cambiado.
  - **Corte de internet:** el reloj congelado se tomaba por otra partida y lo olvidaba todo. `CONGELADO` en `juego/politica.py`.
  - **Número sin su última cifra:** 3.501 leído 350 y 1.681 leído 168, en 3 de 27 partidas y hasta 5 s. `SIN_LA_ULTIMA` en `juego/torres.py`.
  - **Con el portátil desenchufado** el procesador va al 42 % y el cerebro tarda 147 ms por decisión (en la partida de 14:01, 62). `test_la_comprobacion_del_pc_pasa` puede fallar por eso: repetirla sola.
  - **Niveles, leídos en las fotos:** torres 14 en los dos lados y casi todo lo del rival 14 (algo de 13 y 15). Lo suyo: Megacaballero 16, Puercos reales 15, Bola de fuego, Mini P.E.K.K.A y
    Electrocutadores 13, Bruja madre 12. Barril de bárbaro y Esqueletos, sin leer. Con lo medido aquí (un nivel menos en todo: gana el 9 %), subir esas cuatro puede valer más que cualquier regla. Se le dijo al dueño.
- **Primeras partidas con el mazo de Barril (29-12-2026, 13:32 a 13:49; todo a nivel 11, contra desconocidos; grabadas en `resultados/grabadas`).** 13:32 ganó 3-0,
  13:35 perdió 1-2, 13:38 perdió 0-1, 13:42 perdió 0-3 (se cortó internet), 13:46 perdió 0-1. Es decir, 1 de 4 sin contar la del corte, frente a 79 de 100 en el simulador.
  - **La Torre infernal se le queda en la mano:** 124, 129, 165 y 155 s de unos 175, y la tiró 2 veces en 4 partidas. Juega casi con siete cartas. No es
    por elixir: con ella en la mano tuvo 5 o más durante 183 s, 43 de ellos con el rival atacando, y en esos ataques tiró otra carta 23 veces. A las 13:46, entre un Caballero dorado y los duendes de un Barril (que el bot no vio) le quitaron 1.683 a una torre en unos 6 s, con 8 de elixir y la Torre infernal en la mano. **Repetidas tres partidas: en la copia la carta estaba en la mano y se podía tirar; son los cerebros los que no la quieren** (Ss-babaaini le da de 1 a 6 % de media). No es un fallo de vista ni de permisos. Mirar si en el simulador
    también se la guarda y cuánto pierde por eso.
  - **Barril: bien.** 18 de 19 a la torre; uno, en (9, 28), junto al rey. Muchos quitan de 100 a 750; varios, nada.
  - **Cartas: bien.** Las ocho reconocidas en los primeros 40 s, ninguna ajena, ningún hueco bloqueado. El Tronco, casi siempre con tropas de suelo delante; una vez solo a un Cañón.
  - Responde a un ataque con mediana de 1,4 s (simulador, 2,4). El toque hace efecto en unos 0,4-0,5 s. 7-8 miradas por segundo. Sin errores.
- **Un corte de internet hacía que el bot lo olvidara todo.** 13:42: icono rojo de wifi, juego parado 26 s y 46 s, y al volver corre a 2,5 veces la velocidad. El bot seguía contando
  solo, veía el reloj "retroceder" y creía que era otra partida (dos veces). Corregido: `CONGELADO` en `juego/politica.py`. Con las 18 grabaciones: solo cambia esa.
- **Serie de 10 partidas con el mazo del Megacaballero (desde las 2:44 del 29-12-2026; se revisan de dos en dos).** Rivales de unas 10.000 copas; sus tropas y torres, de nivel 14;
  las del bot, de 12 a 15: aquí el nivel no explica las derrotas. (1) 2:44, perdió. (2) 2:47, perdió. (3) 2:51, ganó: Bola de fuego al rey a 97 (regla de
  `remate.py`). (4) 2:56, perdió. El resultado se ve en las fotos de `partidas/sin_reconocer` (final y copas de la pantalla de VS). **Las cuatro se decidieron en la prórroga, y ahí estaba
  medio ciego:** el reloj rojo no se leía con seguridad, el framework daba la partida por acabada y dormía 1 s. A ciegas 20, 28, 29, 11 y 41 % de las cinco prórrogas de más de 20 s
  (36 s de 88 en la 4). Corregido en `juego/pantalla.py` (`SIGUE`): si hace un momento había partida y la barra de elixir está, sigue. De 80 fotos dudosas, 50 eran
  partida y ahora las reconoce; las otras 30 son menús y finales, y las rechaza.
  **En la 1, la 2 y la 4 acabó con 7-10 de elixir y el Megacaballero en la mano sin poder tirarlo:** con la evolución lista le pasa un brillo blanco y se leía a ratos como nada o como
  Príncipe oscuro. Corregido en `juego/mazo.py` (`RECUERDA`, `BRILLO`, `CLARA`). **Ballesta:** 24 s de la partida 1 con una apuntando, 4 o más de elixir y sin tirar. Una parte
  era la pausa con la carta elegida, que solo se saltaba con tropas en mi lado; ahora también con Ballesta o Mortero al otro lado (`ASEDIO` en `juego/consejo.py`).
  El resto es del cerebro: encargo 5, ahora con el mazo del dueño. Tarda de media 2-5 s en tirar algo cuando una tropa entra en su lado (medido en 20 partidas).
- **Partidas de las 2:07 a las 2:27 del 29-12-2026: por qué empezó a perder.** (1) Con Hog 2.6 fue por detrás en 4 de 4; con el inicial iba por delante en casi
  todas. (2) **Mis mediciones lo frenaron**: de unas 8 miradas por segundo a 2-4 desde las 2:14; al pararlas volvió a 0,11 s entre miradas. Prioridad baja no basta:
  con partida, nada. (3) **Prórroga a ciegas** (2:16): la torre cayó en el último segundo sin leerse, el espejo dio la partida por perdida y las reglas simples
  jugaron la prórroga entera (`ciego` 104). Arreglado: `empatadas` y `_reabre` en `juego/kata.py`. (4) **Jefa Bandida** (2:21): el detector la veía y
  `nombres.py` le cambiaba el nombre (Caballero, Gólem, Puerco...); quitó dos torres. Arreglado: a ella y al Goblinstein se les cree desde 0,4 (`CREE_ANTES`). (5) **Tronco a Dragones
  esqueleto**: `juego/suelo_hechizos.py` ya no deja tirar Tronco ni Terremoto donde nada pisa el suelo. (6) **Vida de las torres**: 3052 se leía 305 con las torres
  moradas, y la del rival no se leía con algunos castillos. Arreglado en `juego/torres.py` (`vivos`, `ALTO_RIVAL`). (7) **Mazo olvidado** (2:29, mazo de Barril de duendes, perdió 0-1):
  a 1:06 leyó un momento unos Rompemuros que no llevaba y borró las ocho cartas sabidas. Arreglado: `FIRME` en `juego/mazo.py`. Nada de esto se ha visto aún jugando.

(Aquí apunta el Claude del PC lo que ve en cada partida: fecha, momento, qué pasó y qué sospecha. Lo más nuevo, arriba.)

- 2026-12-30, tanda con tres cerebros: el dueño se queja de que "tira todas las cartas al puente y no espera para contraatacar". 13:51 (amistosa perdida 0-1): decidió mal, gasta en cuanto llega a 3; Torre infernal 157 s en la mano. 13:54 y 13:56 (nivel 14, mazos Hog 2.6 y Megacaballero): perdidas; en la de 13:56 la Bola de fuego 137 s en la mano. El dueño señaló como rara la del 13:56 a 1:11 (Barril de bárbaro en el puente izquierdo, a esqueletos y murciélagos, con 6 de elixir). Ese mismo día pidió apagar CRYPtonite (`TRIO`) y el rastro (`rastrea: 0`) en `juego/kata.py` para comparar: no volver a encenderlos sin preguntarle. Confirmó que a 1:11 solo había murciélagos y el bot anotó también esqueletos: nombre mal leído. A 2:01 de las 13:59, el bot no veía la tropa que le pegaba al rey y tiró los Puercos reales al puente. Las partidas de 13:59 a 14:07 (aún con lo de antes encendido) dijo que las jugó bien.

- 2026-12-30 13:47, ganada 3-0 (rey caído a 1:47; final visto en `sin_reconocer`). Amistosa contra el dueño (lo confirmó, aunque la pantalla final diera cofres y oro). Aparte, a 2:38, justo tras tirar el Espíritu de hielo, estuvo 2,7 s sin mirar (lo normal tras tirar, 0,5): sin rastro en `registro.txt`, causa sin saber. Una vez.
- 2026-12-29 1:44 y 1:47, dos partidas contra desconocidos ganadas (2-1 y 2-0). El error «missing initial tower levels», que salía en el último segundo de casi todas,
  era Mastermind creyendo que empezaba otra partida: al mirar adelante, pasado el final el reloj retrocede. **Corregido** en `juego/mastermind.py` y reproducido con
  las grabaciones (4 y 5 errores antes, 0 ahora). No cambiaba el resultado. A la 1:44 la Bola de fuego remató una torre que el Gigante ya acababa: ahora los
  hechizos de 4 o más esperan 2,5 s. Siguen sobrando segundos con Bola de fuego y Flechas en la mano (107-149 por partida): encargo 4.
- 2026-12-29 2:03, primera partida con héroes y evoluciones (iba 1-0 a falta de 1 s; el final no se vio). Leyó las ocho cartas, pero el Megacaballero con la
  evolución lista estuvo 40 s sin leerse: el juego lo dibuja más grande y con otro dibujo. **Corregido** en `juego/mazo.py` (recorte grande, y con las ocho sabidas la
  dudosa solo puede ser una de las que faltan). En las fotos de 14 partidas: 635 lecturas iguales, 29 cartas que antes no se leían y ninguna cambiada; 27 de esas 29
  miradas a ojo y bien. Cuesta 7 ms por mirada. Si el juego se corta y vuelve a entrar (1:31 a 1:12 de esa partida), el bot olvida el mazo y lo aprende de nuevo.
  El bot no usa la habilidad de los héroes (sale un botón a la derecha, encima de la mano): pendiente.
- 2026-12-29 1:08, amistosa perdida en la prórroga con la torre izquierda del dueño a 12: el Veneno era la carta siguiente y tenía hasta 9 de elixir. **Corregido**
  en `juego/remate.py`: cuenta el Veneno (8 veces 20 a nivel 11, visto en el celular) y, si rematar gana la partida (rey, o cualquier torre en la prórroga), tira la
  tropa más barata para sacar el hechizo y guarda el elixir para él. La carta siguiente se deduce del orden cuando la foto no se reconoce (172 bien, 35 mal,
  51 sin saber, en 20 partidas). También: la otra torre estuvo 44 s a 32 y gastó la Descarga en defender; ahora un hechizo de 3 o menos remata aunque ataquen.
  Repetido sobre la grabación, esa torre caía a 2:05 y sacaba el Veneno con 6 s de margen. En esa partida la regla de antes remató una torre a 1:27: primera
  vez vista en el celular. Falta medirlo (encargo 4).
- 2026-12-29 0:30, 27 s sin tirar nada con 8 de elixir y perdió torre y casi el rey: el reloj del juego y las cartas no se movían (0 % de píxeles) y el agua sí.
  **Se le fue internet al celular**; al volver, el ataque ya estaba encima. A las 23:08 del 28 pasó otra vez, 10,7 s. Desde el celular, el router
  responde en 4 ms e internet entre 32 y 707, con 6 % perdido. El bot no puede hacer nada ahí.
- 2026-12-29 0:21, rey rival a 76 y Bola de fuego en la mano (quita 90 a nivel 5; el 28 a las 23:43 quitó 91). **Corregido**: `juego/remate.py`. Repetido
  sobre las grabaciones habría tirado dos torres 31 y 45 s antes y cerrado esa partida. No está probado en el celular.
- 2026-12-29 0:12, torre morada del dueño caída y el bot la creyó en pie con 57 los últimos 98 s: los escombros tienen el color de la barra. **Corregido** en
  `juego/torres.py` (`CAIDA`, solo torres rivales); con las fotos de esa partida ahora da 0.
- 2026-12-29, 26 golpes de más de 600 de vida en 8 s en 19 partidas: en casi todos tenía 0-2 de elixir al entrar el rival. No prueba que esa sea la causa (casi
  siempre va con poco elixir); comparar con buenos jugadores (encargo 3).
- 2026-12-28 23:19, "tiró flechas re lejos" (a (0,30), sin nadie, a 0:11). A 2:46 leyó un Gólem de hielo durante la animación de una carta, lo
  contó entre las ocho y desde 2:35 rechazó las Arqueras (`mazo`: 1207): jugó con un hueco bloqueado. Repetida sin esa lectura propone 32 cartas
  y no 16, y ningún hechizo sin rival delante (una sola repetición: indicio, no prueba). **Corregido** en `juego/mazo.py`: una carta nueva tiene
  que verse 1 s. A las 22:14 pasó igual con un Mortero.
- 2026-12-28 23:08, la vida del rey rival se quedó en 3096 y tenía 219: el número sale a distinta altura según el castillo. **Corregido** en
  `juego/torres.py`. En 161 fotos de las partidas guardadas, 25 lecturas distintas miradas una a una: ninguna mal. Otras 5 veces
  se calla y sigue con la anterior.
- Las fotos se guardaban a calidad 70, peores de lo que veía el bot (lo notó el dueño). **Corregido** en `juego/grabar.py`: PNG idéntico, unos 15 MB
  por partida en el PC; `/informe` las sigue mandando ligeras. Lo medido hasta el 28-12-2026 con fotos es, si acaso, pesimista.
- El dueño dice que las cartas "se traban" por tirarse tan rápido y pide dejarlas elegidas unos 5 s antes. Medido en 17 partidas: 387 cartas, ninguna sin salir
  ni repetida; se ven salir a los 0,5 s (3 tardaron más de 1,5 s). Lo que se traba es el celular (encargo 0), y los toques no lo cargan. Antes de dejar una carta elegida,
  mirar si `ManoLibre` la sigue reconociendo levantada.
- El elixir se lee 1 por error unas 7 veces por partida durante 0,1-0,2 s (4, 5 o 6 leídos como 1). En 387 cartas no causó ninguna repetida: menor.
- Miradas por segundo: 9,5 a las 22:43 y 8,5 desde las 22:59, antes de que hubiera un Claude en el PC. Esa parte no tiene explicación aún.
- Las torres perdidas no se explican por quedarse sin elixir: contra desconocidos, 54 ataques, y con 5-10 de elixir pierde tanta vida (251 de media) como
  con 3-4 (296) o 0-2 (192). En amistosas son 14 ataques: muy pocos para decir nada.
- 2026-12-28 23:43, perdida o casi (rey a 165 a 1:35, al acabar la grabación). A 2:10 se quedó con 1 de elixir tras cuatro cartas en 13 s, y un mini
  P.E.K.K.A. de nivel 7 cruzó con dos Mosqueteras detrás: el Cañón no lo paró y torre y rey cayeron de 2:01 a 1:46. A 1:52 tenía 3 de elixir y nada
  jugable por 3. Más nivel del rival y elixir gastado pronto; cuánto pesa cada cosa no se sabe.
- 2026-12-28 23:26, el celular desapareció del USB 22 s (`device not found`) y volvió con dos torres perdidas. Es el cable o el puerto.
- 2026-12-28, la de 22:55 y todas las de 23:05 a 23:30 fueron contra desconocidos: torres rivales de nivel 5 y las suyas de nivel 2. No van en `amistosas.csv`.
- `ValueError: missing initial tower levels` en el último segundo de varias partidas: el bot encendido a las 23:07 es anterior a la corrección de
  la prórroga. Ver si desaparece al reiniciarlo.
- 2026-12-28 22:59, Ballesta del dueño contra cartas iniciales: el bot no tiró nada en la prórroga. **Corregido** esa noche; falta verlo en el celular.
- 2026-12-28, tres amistosas: daba por caídas torres en pie. **Corregido**, y en la partida de las 22:59 leyó bien todas las vidas.

## Emotes y gestos (pedido del dueño; hecho en el PC el 28-12-2026, sin ver aún en una amistosa)

- `juego/emotes.py`, y `emotes: true` en `ajustes.yaml`. Buena suerte al empezar, uno suelto cada 40-80 s si hay calma, "Good game!" al final si gana.
  **Desde el 29-12-2026, burla (`RISA`) cada vez que le toca un emote mientras va ganando** (lo pidió el dueño; antes, como mucho una por partida).
  Gesto: toca otra carta 0,1-0,35 s antes de tirar la suya.
- A desconocidos, solo buena suerte al empezar y "Good game!" al acabar (lo pidió el 29-12-2026: son saludos). Los demás emotes y los gestos, **solo en amistosas contra él**:
  con `/jugar` y las seis torres a nivel 11. Pidió también los gestos para todas y se le dijo que no. No se hace que el bot parezca una persona ante desconocidos: sería
  engañarlos y esconder un bot prohibido. Si la cuenta llegara a nivel 11, esa señal ya no bastaría: buscar otra antes.
- **Mantener la carta** (`Emotes.mantener`, lo pidió el 29-12-2026; solo contra él; sin ver aún en el celular): deja elegida la carta que piensa tirar
  (`PoliticaConsejo.proxima`: cuál tiraría con el elixir de dentro de 2 s) y cambia si cambia de idea. **Desde el 29-12-2026 la aguanta según la prisa**
  (lo pidió él; `PoliticaConsejo._espera`): nada con el rival en su lado o 9 de elixir, 0,5-1,5 s con tropas peleando y 2,5-5 s en calma, cada vez distinto.
  Eso sí retrasa jugadas; los remates con hechizo no esperan. Contra el mismo bot sin espera, 13-11 en el simulador (54 %, entre 35 y 72; solo Ss-babaaini decidiendo, semillas
  5000-5500): no se ve que pierda fuerza, pero son pocas. De las cartas en calma, 70 de cada 100 llevan 3 s o más elegidas; de todas, 21, porque casi siempre hay prisa.
  Antes de aguantarla, en las 90 cartas de 4 partidas grabadas, 60 de cada 100 salen ya elegidas, 48 desde 1 s antes y 26 desde 2 s: las demás son respuestas rápidas. Una prueba comprueba que
  preguntarlo no mueve ni una jugada.
  Visto en el TCL: tocar otra vez la elegida no la suelta; la carta sube 10 píxeles (`ManoLibre._bajada`), y con una tropa se tiñe de rojo **solo el suelo**
  del rival, no las tropas. `juego/suelo.py` lo quita antes de leer la foto: de 32 tropas ve 21 con el rojo y 29 limpiándolo (rojo imitado sobre
  fotos con los colores medidos). Tarda 4 ms por mirada, y 33 ms la primera.
- Calma: nadie del rival en mi lado ni en el puente, mis torres no peor que las suyas y 3 de elixir o menos.
- **El panel tapa la mano**: una carta tirada con él abierto mandaría una frase. `mandar` no vuelve hasta verlo cerrado, y si se duda se mira antes de
  tirar. `panel_abierto` acierta en las dos capturas del TCL y no se confunde en 454 fotos de partidas.
- Repitiendo las amistosas guardadas: 1 o 2 emotes y de 2 a 7 gestos en cada una. Falta ver cuánto tarda de verdad
  (saldrá como una pausa de 1-2 s en el resumen) y si el emote sale.

## Montar la nube desde cero

Lo de `CLAUDE.md` ("Comandos"), y además:

- Los dos cerebros del `consejo`: los archivos y direcciones exactas están en `bot.ps1`. Se señalan con `MASTERMIND=` y `BABAAINI=`.
- `datos/mazos_liga.json` (lo usa `evaluacion.variado`): bajar 16 partes de `replays/` de huggingface.co/datasets/A1A2CV3/IL_Replay_1115 a
  `datos/liga/replays/` (unos 435 MB) y ejecutar `python -m entrenamiento.mazos_liga`. No subirlo a git.
- Medir: `python -m evaluacion.variado consejo:futuro=-1 kata --partidas 60 --semilla 5000 --salida runs/x.jsonl`. Se puede cortar y seguir.
- Las sesiones nuevas de la nube traen su propia rama: hay que decirle que trabaje en `claude/clever-fermat-edytxr`.
