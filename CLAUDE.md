# ClashAI

Bot de Clash Royale que juega amistosas contra su dueño, desde una cuenta de prueba. Se maneja desde PowerShell con dos órdenes, jugar y
parar (sin Discord desde el 31-12-2026). El objetivo es que el dueño mejore. Responder siempre en español y sin jerga: no es programador.

## Empezar una conversación

En el PC del dueño, usar la skill `empezar` (o `tanda`, si va a jugar varias seguidas: un agente Sonnet revisa cada una); al avisar el vigilante, `analizar-partida`; al terminar, `cerrar-sesion` (`.claude/skills/`). En la nube,
leer `docs/RELEVO.md` ("Ahora mismo" y "Encargos") y seguir por el primero. Nada importante se queda solo en el chat: va a `RELEVO.md`.

## Estado

Fase actual: **fase 1** (fases 2 y 3 superadas en el simulador el 28-12-2026; faltan las amistosas). Actualizar al cambiar de fase.
El emulador ya está instalado en el PC del dueño y arranca con su Iris Xe (28-12-2026). El 28-12-2026 el bot quedó
instalado en el PC ("Todo bien"), con el TCL por USB. Ya juega amistosas reales con el dueño: la noche del 28-12-2026, con mazos clásicos, el dueño ganó dos y el bot las dos siguientes.
**Bloqueo:** Clash Royale (17.456.261206) se cierra al abrirlo en el emulador de Google. Informe del PC del 28-12-2026: a los 0,2 s, antes
de dibujar nada, el código de protección del juego (`gfsqezd`, en `CoreComponentFactory`) mira datos del sistema y lanza el error `02`. No es
memoria ni gráficos. Lo más probable es que rechace el emulador (igual que en wesmar/wsa-next, 266), aunque `02` no está documentado.
**No saltarse esa protección** (ni root, ni ocultar el emulador, ni modificar el juego). Salidas: celular con Android 14 o más por USB, u otro
emulador donde el juego abra sin trucos. Candidatos sin probar: LDPlayer 14 (Android 14) y MuMu 6 (Android 15 en Windows). GeeLark dice que
el juego abrió en los dos, pero no con qué versiones. Lo prueba el Claude del PC del dueño, que trae el informe por el portapapeles.
**Rumbo nuevo, aprobado por el dueño (28-12-2026): aprovechar todo lo que funcione de otros repositorios.** Nuestro trabajo es
el puente desde la pantalla (`espejo/`, `juego/kata.py`) y la instalación. **Quién decide (`cerebro:` en `ajustes.yaml`):** desde
el 28-12-2026, `consejo` (`juego/consejo.py`): Mastermind v1 (AGPL) y Ss-babaaini (CC BY-NC: sin uso comercial) promedian cada jugada,
mirando adelante lo que la imagen llega tarde (`futuro=-1`). Desde el 30-12-2026 opina también CRYPtonite v0.6 (CC BY-NC), opcional: lo baja `juego/comprobar.py`. CR-Kata (MIT) queda de reserva: si el elegido no abre, juega él. `bot.ps1` solo baja el elegido, de la página de su autor.
**Con `jugar hog` decide el especialista en Hog 2.6** (`juego/especialista.py`, riccont/crai v0.2, AGPL): solo ese mazo (`mazo_hog` en `ajustes.yaml`), sabido desde el principio. Lo pidió el dueño el 31-12-2026.
Nuestra red `Vidente` queda como plan B.
Resultados: `resultados/simulador.md`. Fallos conocidos del prototipo: `docs/REVISION.md`.
Plan y medidas: `docs/PLAN.md`. Leer ambos antes de programar.

**Desde el 29-12-2026 se reparte el trabajo** entre un Claude en el PC del dueño (analiza partidas) y otro en la nube (simula, mide, entrena), para
gastar menos. Leer `docs/RELEVO.md` antes de empezar: dice quién hace qué, los encargos pendientes y cómo analizar una partida en pocas líneas.

## Reglas que no se rompen

- **Solo dos órdenes: jugar y parar** (31-12-2026, el dueño: "no necesitamos más"). `/batalla` se quitó por decisión suya: el bot nunca busca rivales. `bot.ps1` sin orden abre un menú para elegir el bot (lo pidió después).
- **Preguntar antes de decidir algo por el dueño.** Lo técnico se decide con partidas, no hace falta preguntarlo.
- **Mazo:** la cuenta empieza con las cartas iniciales y pasa a Hog 2.6 cuando las desbloquee. El bot debe servir para ambos.
- **Entrenamiento largo autorizado**: el que haga falta, aunque sean días.
- **Nunca pedir contraseñas** ni claves: el bot no usa ninguna.
- **Todo gratis.** Sin APIs de pago.
- **No copiar código de vegetableleaf/clashai**: no tiene licencia. ClashRoyaleBuildABot y RoyaleSim sí se pueden usar.
- **No subir IL_Replay** ni trozos suyos: no indica licencia.
- **No disfrazar al bot de persona ante desconocidos** (gestos, emotes): eso, solo en amistosas con el dueño. Con los demás, solo saludos: "buena suerte" al empezar y "Good game!" al acabar.
  **Aparte:** dejar la carta elegida unos segundos antes de tirarla (`paciente` en `juego/consejo.py`, `Emotes.mantener`) no es un gesto: el rival no ve qué
  carta tienes elegida en tu propia mano, solo cuándo sale. Por eso, desde el 29-12-2026 el dueño pidió activarlo **en toda partida**, no solo en amistosas
  (se quitó el `self.amistosa and` en `juego/motor.py`).
- **Una mejora se demuestra con partidas**, no con el acierto al imitar. Dar siempre el margen de error y decir
  qué no se ha probado con el juego real.

## Dónde corre cada cosa

- **Nube (aquí):** programar, simular y entrenar. 4 núcleos, 15 GB de RAM, sin GPU. Se borra al quedar inactiva: guardar
  avances de entrenamiento a menudo y subir a git lo que valga la pena.
- **PC del dueño:** jugar, ejecutar y analizar las partidas grabadas (`docs/RELEVO.md`). HP EliteBook x360 1040 G8, Windows 11, i7-1185G7, 16 GB, Iris Xe, sin
  NVIDIA. Android en emulador. No entrena.
- **Internet de casa muy malo:** descargas pequeñas, reanudables y una sola vez. Nada depende de la nube en plena partida.

## Carpetas

| Carpeta | Qué hay |
| --- | --- |
| `bot/` | `control.py`: las órdenes jugar y parar |
| `juego/` | Ver y tocar la pantalla; puente entre la visión y la red |
| `espejo/` | C++: partida paralela en el simulador de CR-Kata, corregida con lo que se ve. Su red mira ese tablero |
| `cerebro/` | La red propia (plan B) y lo que recibe. El mismo código al entrenar y al jugar |
| `kata/` | Lo que el PC necesita de CR-Kata, con sus licencias. La red la baja `bot.ps1` |
| `modelo/` | Red entrenada que se instala en el PC, con sus cifras en el `.json` |
| `entrenamiento/` | Preparar datos y entrenar (nube) |
| `simulador/` | Jugar en RoyaleSim con el mismo código del PC (nube). `mazos.json`: mazos propios y rivales |
| `evaluacion/` | Comparar versiones con margen de error (nube) |
| `resultados/` | Historial de amistosas y comparaciones. Sí va en git |
| `pruebas/` | Pruebas sin juego |
| `docs/` | Plan, revisión y manual del prototipo |

`datos/`, `runs/` y `capturas/` quedan fuera de git.

## Comandos

Python 3.12 exacto (lo exige el framework).

```
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -p .venv/bin/python -r requirements.txt pytest royalesim==0.1.75 polars
.venv/bin/clashroyalebuildabot install      # modelos de visión y ADB
.venv/bin/python -m pytest -q pruebas
.venv/bin/python -m evaluacion.comparar fase2 prototipo --rivales todos --partidas 50   # ~85 s
```

Cerebro de CR-Kata (fuera de git, en `KATA`, por defecto `/home/user/chen-006/cr-kata-v2`):

```
git clone https://github.com/chen-006/CR-Kata-v2 $KATA        # y sus redes de "Releases" en $KATA/weights
sh espejo/construir.sh $KATA                                  # 40 s, con clang++-18: g++ 13 y 14 se rompen
.venv/bin/python -m evaluacion.comparar kata fase2 --partidas 60 --semilla 5000          # unos 7 s por partida
```

Plan B, la red propia, en orden (todo se puede cortar y seguir). Los datos van en `datos/`, fuera de git: si la nube se borra, se
bajan y se preparan de nuevo.

```
# 52 partes, 788 MB: huggingface.co/datasets/VanguardX101/IL_Replay/resolve/main/replays/part-000000.parquet ... 000051
.venv/bin/python -m entrenamiento.extraer --partes 0-51                                  # 2-3 h con los 4 núcleos
.venv/bin/python -m entrenamiento.calidad                                                # 2 min; imitar lo necesita
.venv/bin/python -m entrenamiento.imitar --salida modelo/vidente.pt --horas 6
.venv/bin/python -m entrenamiento.imitar --desde modelo/vidente.pt --mazo hog_26 --salida modelo/vidente_hog.pt
.venv/bin/python -m evaluacion.comparar vidente:umbral=0.3 fase2 --rivales todos --partidas 50
.venv/bin/python -m entrenamiento.autojuego --desde modelo/vidente.pt --salida modelo/autojuego.pt --humanos 000,001
```

Cada partida real se graba en el PC (`juego/grabar.py`, carpeta `partidas/`). El Claude del PC las deja en `resultados/grabadas` (`evaluacion.revisa --guarda`) o,
con fotos, hace un .zip con `python -m juego.grabar` que el dueño sube al chat; aquí se mira con `python -m evaluacion.repasar partida.zip`, que la repite con el bot de ahora. Es la primera cosa que hay
que pedirle cuando algo falle en el juego real.

El bot juega con cualquier mazo sin que se lo digan (`juego/mazo.py`, `ManoLibre`): compara cada hueco de la mano con las 121 cartas, no solo con
las 8 que cree tener. Al empezar ve cinco; las otras tres las sabe cuando asoman, y desde entonces las recuerda. Antes, con los mazos al azar de
los "mazos clásicos", confundía todas y tiraba hechizos creyendo que eran tropas: por eso "jugaba al azar" (28-12-2026). `mazo_visto.json` y
`ajustes.yaml` solo sirven de relleno y para saber qué cartas son evolución o héroe (`cannon_ev1`, `musketeer_hero`).
El framework no trae el dibujo de ningún héroe (292 de 400 mazos de liga llevan alguno): `juego/cartas_extra.npz` guarda sus vectores, sacados
del dibujo oficial (`iconUrls.heroMedium` de la API de Supercell). Si sale una carta nueva, se añade ahí. Falta verlo en una mano real.
Quién ganó cada amistosa lo dice el dueño en el chat y se apunta en `resultados/amistosas.csv` (en el PC, también `python -m juego.marcador bot|dueño|empate`).
Al parar, la ventana dice las cartas vistas, los fallos y lo que tarda el toque (antes, `/estado`); queda en `partidas/registro.txt`.

Ajustar con semillas 5000 y medir el resultado final con semillas que no se hayan usado (100000 en adelante).

Bot en el PC del dueño: `bot.ps1` (raíz), en `C:\ClashAI`. Cada vez que se ejecuta baja el código de esta rama, así que para cambiarle
algo (el mazo de `ajustes.yaml`, por ejemplo) basta con subirlo aquí. Las redes no se tocan. `kata/` trae lo mínimo de CR-Kata;
`espejo/espejo.dll` se compila aquí con `espejo/construir_windows.sh`, y hay que rehacerla si cambia `espejo.cpp`. Probada con Wine: da
exactamente lo mismo que la de Linux. Wine solo arranca con el entorno vacío (`env -i`), y PyTorch no funciona en él.

Android en el PC del dueño: `emulador.ps1` (raíz) baja 2 GB, crea el teléfono y lo abre; repetirlo continúa o solo abre. Se probó en la
nube con PowerShell y cortes de internet, no en Windows. El lector del framework exige Android 14.

Celular del dueño: TCL 40 XL (T608M), Android 13, 720x1600, Helio G37, 4 GB. `juego/pantalla.py` cambia el lector del framework por
`juego/lector/lector.jar`, que en Android 13 copia la pantalla con `SurfaceControl` (probado en un Android 13 sin
el juego, en la nube: imagen igual a la captura directa y los toques caen donde deben; falta el TCL). Emulador en la nube sin KVM:
`ANDROID_I_WANT_MY_TCG=yes` y `-accel off`, unos 10 minutos en arrancar.

## Datos que cuesta redescubrir

- **La copia de la partida se comprueba contra lo que se ve, con las grabadas** (`resultados/grabadas`), no solo con el simulador: así salieron el 30-12-2026 los dos fallos más gordos. El
  *ejército fantasma*: en 12 de 25 partidas dejaba de borrar tropas y 44 de cada 100 del rival eran mentira. La *mano equivocada*: en 10 de cada 100 miradas los cerebros veían otra mano.
- **Medir con `--parpadea 1`** (`evaluacion/variado.py`): el simulador ve tan mal como el celular (nombres, tropas que no están, cartas que tardan en leerse; `simulador/baile.json`). Sin eso no se
  ven esos fallos. Contra una versión anterior del espejo: bot `antes` con `ANTES=ruta/libespejo.so`.
- `juego/rastro.py` sigue a cada tropa y vota su nombre. Lo que lleva el PC encendido está en `EN_EL_PC` (`juego/kata.py`).
- OpenVINO clava el programa en un núcleo si no se le dice `ENABLE_CPU_PINNING: False` (`UN_HILO` en `juego/babaaini.py`): cuatro partidas a la vez se peleaban por uno.
- Ss-babaaini lo borró su autor: no se puede volver a bajar. El PC lo tiene; si falta, y en la nube, hace de suplente GolemSmash v2 (MIT).
- Otra máquina de la nube para medir: `sh evaluacion/nube.sh && . datos/entorno.sh`.
- Tablero de 18 x 32 casillas, con mi lado abajo (y = 0 es mi fondo). IL_Replay usa 1.000 unidades por casilla y
  RoyaleSim 18.000.
- Elixir inicial: 6 (`elixir_milli=[6000, 6000]`). El ejemplo de RoyaleSim pone 5 y está mal para partidas reales.
- Nombres en RoyaleSim: Gólem de hielo = `IceGolemite`, Espíritu de hielo = `IceSpirits`, Tronco = `Log`.
- **El detector del framework encuentra las tropas pero confunde el nombre** (a la Mosquetera del rival la llama `bat`; en dos amistosas reales, el
  42 % de las del rival tenía un nombre imposible). `juego/nombres.py` lo vuelve a decidir con lo que la red calcula por dentro; se entrena con
  `entrenamiento/nombres.py`: 75 vídeos de SudhishNeel (Hugging Face) y las fotos del dueño. Bien nombradas en la partida que no vio al aprender: de 28 a 48
  de 59; en vídeos que no vio, de 78 % a 88 %. Solo con imágenes sintéticas empeoraba: examinar siempre con fotos reales. Nombres puestos a mano a
  partir de partidas con fotos = mejor forma de seguir. Héroes y evoluciones salen con el nombre de la carta normal.
- **Desde el 31-12-2026 el bot ve con dos redes juntas** (`juego/visor.py`; cifras y cómo se entrena, en `docs/VISOR.md`). La nueva baja 10 MB una vez; se apaga con `visor: false`. Ninguna red de fuera sirve tal cual en el TCL.
- El detector JANOWN (18 hechizos, evoluciones) ve el Tronco en las fotos reales, pero se deja muchas tropas y como segunda opinión apenas ayuda
  (26 a 29 de 44). No está en el bot.
- TowerBench (ofthevalley.cc/towerbench, 28-12-2026): en mazos variados, Mastermind v1 y Ss-babaaini son el 1 y el 2. Son los del `consejo`.
- **Encender el bot entero antes de subir** (`pruebas/test_encender.py`): el 28-12-2026 subí `motor.py` sin una línea y jugar fallaba siempre.
- Si se corta la imagen del celular, `BotSinRepetir._reconectar` reabre solo el lector (cambiar `wm size` recargaría el juego) hasta 2 minutos.
  El motivo sale al parar y en `registro.txt`. El framework se apagaba al primer corte ("Emulator closed").
- **Prórroga:** el reloj rojo no siempre se lee con seguridad y el framework creía acabada la partida (hasta el 41 % del tiempo a ciegas, 29-12-2026). `SIGUE` en `juego/pantalla.py`.
- `juego/torres.py`: el lector del framework daba por caída la torre que la Furia tapa 2 s (3 de 3 amistosas del 28-12-2026) y leía 1538 como 538.
  Ahora se compara con su foto del principio y el número se lee ampliado, con votos. En el espejo una torre caída no revive.
- La prórroga empieza leyéndose "2:00" sin el "+": hasta el 28-12-2026 el bot creía que era otra partida, lo olvidaba todo y Mastermind fallaba en
  cada mirada (necesita ver las seis torres al empezar), así que no tiraba nada. Lo arreglan `segundo_de_partida` y `_torres_del_principio`.
- `adornos.Dobles` quita la tropa mía que se ve también como del rival. Pendiente: le supone al rival 14 cartas o más por partida, y son 8.
- Una carta que entra en la mano parece otra mientras se mueve (hasta 0,7 s). Basta creérsela una vez para bloquear un hueco toda la partida:
  `SEGUNDOS` en `juego/mazo.py`. Señal: `mazo` alto en `fallos`.
- `juego/remate.py`: tira el hechizo que acaba con una torre; los cerebros se lo guardaban (rey rival a 76 con la Bola de fuego en la mano).
- `juego/emotes.py`: buena suerte al empezar cualquier partida y "Good game!" al acabar; los demás emotes y los gestos, solo con las seis torres a nivel 11. El panel de emotes tapa la mano: nunca tirar una carta con él abierto.
- **Niveles:** fuera de las amistosas cada lado tiene el suyo (28-12-2026: torres 2 contra 5) y el espejo supone 11 y 11. Es el primer encargo de `RELEVO.md`.
- La vida del rey rival sale a distinta altura según el castillo: `Votante.rey` la busca. Con poca vida, el framework no acepta el número.
- `juego/vista.py`: la partida en 2D en PowerShell (`vista: true`). Va en un hilo aparte: una ventana con texto seleccionado se congela.
- `juego/adornos.py` quita lo que lleva 20 s clavado en una casilla: en el campo de Navidad un regalo del río era un Megaesbirro mío el 62 % del
  tiempo. De 125 fondos de SudhishNeel, 11 engañan así al detector.
- El dueño quiere que aprenda de profesionales. IL_Replay quitó nombres y trofeos: NO se puede comprobar quién lo es, así
  que no llamarlos profesionales. `entrenamiento/calidad.py` marca a los que ganaron clasificatorias con todo al máximo
  y sin desperdiciar elixir, y `imitar.py` les da 3 veces más peso (`--solo-buenos`: solo ellos).
- IL_Replay anota cuándo SALE la carta; el jugador decidió unos 21 ticks antes (comprobado con 40.699 jugadas).
- La red `Vidente` aprende a unos 2.100 ejemplos por segundo en esta CPU. Las instrucciones AMX (bfloat16) la frenan.
- `royalelearn` con su red por defecto da unas 28 decisiones por segundo en esta CPU: el cuello de botella es aprender,
  no simular.
- Torre princesa de nivel 16: 4.858 de vida. La tabla del framework llega al nivel 15.
- El framework solo tiene reglas propias para 14 cartas; las tropas sin regla solo se juegan con 10 de elixir.
- **Amistosas: todo a nivel 11 en los dos lados** (Supercell lo dice y se cumple en 14.784 cartas de IL_Replay). La cuenta de prueba no
  necesita subir cartas, solo desbloquearlas. El espejo usa nivel 11: en otras partidas (camino de trofeos) no cuadraría.
- **El 96 % de los mazos de amistosas (1.148 de 1.200) llevan evoluciones o héroes.** Con `adivina=1` (apagado desde el 28-12-2026: al
  pensar ganaba menos, 32-48) el espejo supone las del rival con
  `juego/formas.npz` (`entrenamiento/formas.py`): mira qué cartas se acompañan. En mazos de amistosas no usados al aprender acierta el 87 %
  de las que dice y encuentra el 89 %; el mazo entero, 69 de cada 100. Cuenta los usos para saber cuándo sale evolucionada.
  El Fantasma Real que reaparece en mi lado no cuenta como otro uso.
  Las mías se escriben en `ajustes.yaml` (`cannon_ev1`, `musketeer_hero`). Medir con `--formas`. No se sabe si la visión reconoce a las
  tropas evolucionadas o de héroe en el juego real, ni se tienen en cuenta las habilidades de los héroes.
- La Excavadora y el Minero solo se ven al asomar: el espejo los lleva entonces a su sitio, sin repetir el viaje. Las crías (duendes de la
  Excavadora, esqueletos del Barril) siguen siendo crías aunque muera la madre. El Mortero evolucionado dispara duendes de uno en uno.
- El cerebro se entrenó para decidir cada 5 ticks (0,25 s). En el simulador se mira cada 4, así que `cada=5` decide cada 8.
- El cerebro casi nunca tira el Cañón con Hog 2.6 y así juega mejor: obligarlo baja de 40-80 a 15-105. Su autor no entrenó con ese mazo.
  Barril (56-8) y Mortero (44-20) le van mejor (`resultados/simulador.md`), pero **el mazo lo decide el dueño**.
- Ss-babaaini y Mastermind leen el formato público de crforge (`espejo/v4.hpp`, `juego/esquema_v4.json`). Carpetas: `BABAAINI` y `MASTERMIND`
  (por defecto, en la raíz). Babaaini aprendió con cartas de nivel 16 (`nivel, escala = 16, 1.6`); Mastermind, con nivel 11.
- El dueño quiere **un solo bot que domine con cualquier mazo**, no uno por mazo. Medir con `evaluacion/variado.py`: mazos reales de liga
  alta (`datos/mazos_liga.json`, fuera de git), distintos en cada pareja de partidas. `cerebro: consejo` junta a Mastermind y Ss-babaaini.
- Los cerebros nuevos también pueden decidir con la partida adelantada (`futuro`, en `espejo_v4`). A CR-Kata le daba 71 % con la imagen tarde.
- Ss-babaaini tira 20 de cada 48 Barriles de duendes al rincón, tras la torre: 250 de daño frente a 875 a la torre, sin defensa.
- El autor de Mastermind calcula velocidades solo si pasan 5 ticks justos: `_velocidades` se las da a nuestro ritmo.
- Saber los hechizos que tira el rival no hace ganar más (16-18): no deducirlos.
- CR-Kata se entrenó jugando contra sí mismo en una máquina de Google (unas 20 h, 13.000 decisiones/s). Aquí, unas 200/s: no se puede
  seguir en esta nube. Se le ofreció Kaggle al dueño y prefirió seguir sin eso.
- `input tap` abre un programa por toque: 2,5 s cada uno en el Android 13 lento de la nube. `juego/toques.py` deja uno abierto
  (`juego/lector/Toques.java`) y manda la jugada entera en 0,1-0,6 s. Al parar dice lo que tarda. Falta verlo en el TCL.
- `espejo_v4` recuerda dónde estaba cada tropa la última vez que se le preguntó: pedirle otra mirada, o una del futuro, cambia las jugadas siguientes.
- El detector no ve los hechizos del rival: la copia de la partida cree que conserva ese elixir y esa carta.
- El bot no vuelve a tocar una carta hasta 2,5 s después si no la ve salir (`ESPERA_TOQUE`): con 1 s, si el celular iba lento, el segundo toque
  tiraba la carta que ya había ocupado ese hueco (19 de cada 100 en el simulador; ahora 0).
- Lo que deduce del rival (`Espejo.del_rival`, viendo mal un 10 %): acierta su mano entre 81 y 89 de cada 100 veces, y falla su elixir por 1-2.
- En el juego real el toque tarda en hacer efecto. RoyaleSim documenta 21-22 ticks (algo más de 1 s) y por defecto usa 0:
  activarlo al entrenar.

- En el TCL el juego no deja franja arriba: el reloj está 13 píxeles más alto (foto de 368x652) y el campo es un 2 % mayor.
  `juego/pantalla.py` (`adaptar_medidas`) prueba las dos medidas y se queda con la que lee el reloj. No reajustar la foto para leer números: se borran.
- La primera carta la tira a los 10 s, justo antes de llenarse el elixir (72 de 72 aperturas en el simulador); si el rival sale antes, responde.
- El reloj del juego se lee en segundos enteros: los decimales los pone el reloj del PC (`segundo_de_partida`).
- El cerebro va con un solo hilo: con más, se atasca cuando el procesador está ocupado, y el emulador lo ocupa.

## Estilo

Nombres, comentarios y textos en español, como el prototipo. Código simple y pocas dependencias. Cada arreglo lleva su
prueba en `pruebas/`.
