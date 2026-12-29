# Relevo entre el PC y la nube

Un Claude en el PC del dueño analiza las partidas; otro en la nube simula, entrena y mide. Se pasan el trabajo con este archivo.
Los dos trabajan en la rama `claude/clever-fermat-edytxr` (la que baja `bot.ps1`), nunca a la vez: `git pull` al empezar, subir al terminar.

## Ahora mismo (29-12-2026)

- Hechos en el PC y probados con las partidas guardadas, sin ver aún en el celular: la carta falsa que bloqueaba un hueco, la vida del rey rival y
  las fotos con la calidad que ve el bot.
- Falta que el dueño reinicie el bot: a las 0:00 del 29-12-2026 seguía encendido el de las 23:07, sin ninguno de estos arreglos. Tras el reinicio, mirar
  las miradas por segundo (antes 8,7 sin trabajos de Claude; 9,5 en las primeras amistosas).
- Meta del dueño: ganar a cualquiera. Se le ha dicho que nadie puede prometerlo; se avanza midiendo ("Encargos", por orden).
- Emotes y gestos hechos (abajo): mirar que salgan bien en la próxima amistosa. Pedido suyo por hacer: comparar con buenos jugadores (encargo 3).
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
El bot guarda las últimas 20 partidas. Quién ganó no queda grabado: lo dice el dueño o lo anota con `/resultado`. Se apunta en
`resultados/amistosas.csv`. En las fotos sale el nombre del dueño: el repositorio es público, no subirlas.

## Encargos para la nube

Por orden. Cada uno se da por bueno solo con partidas y su margen de error.

1. **Daño y vida según el nivel** (lo pidió el dueño; en sus amistosas todo es 11 y no cambia nada). Hoy `Espejo::inicio` pone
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
2. **Que una carta mal leída se pueda deshacer.** En `espejo.cpp`, `mi_carta` marca `segura` para siempre. Si una carta que está en la mano se
   rechaza (`-2`) unas 10 miradas, que ocupe el sitio de la segura que menos se ha visto y no está en la mano. En el PC ya se evita casi siempre
   (`SEGUNDOS` en `juego/mazo.py`); esto es la red de seguridad. Compilar `espejo.dll` una sola vez para 1 y 2.
3. **Comparar con buenos jugadores.** Con los que marca `entrenamiento/calidad.py` en IL_Replay, sacar por tipo de mazo: segundos que guardan cada
   hechizo, elixir medio al tirar, segundos con 9 o más, cuánto tardan en responder y dónde caen las cartas. Guardarlo en un `.json` pequeño
   (solo promedios, nada de las partidas) y que `evaluacion.resumen` diga en qué se aparta el bot. No llamarlos profesionales: no se sabe.
   Además, **defensa de apertura**: tras la primera carta, detrás del rey, el rival entra por un puente y el bot tiene 8 o 9 de elixir. Tres casos del
   28-12-2026: 23:05 (duendes a 2:45, no defiende hasta 2:41: 490 de vida), 23:11 (mini P.E.K.K.A. a 2:46: 856) y 23:54 (duendes a 2:39 y responde con
   Gigante y mini P.E.K.K.A. en el otro puente, 9 de elixir: 952). ¿Es por creer iguales los niveles, o pasa también a 11 contra 11?
4. **Hechizos atascados en la mano.** Bola de fuego 151 de 176 s, 154 de 175 y 175 de 175 (23:30: no la tiró nunca); Rayo 150 de 169, Veneno
   155 de 170. ¿Fallo nuestro o le conviene al cerebro? Compararlo con el simulador y con el encargo 3.
5. **Ballesta.** La ve al momento y responde en 1-2 s, pero le costó unos 1.200, 1.600 y 900 de vida. Medir contra mazos de Ballesta
   (hay 11 en `mazos_liga.json`).
6. **El rival solo lleva 8 cartas** y se le suponen 14 o más por partida: descartar las que menos encajan.
7. **Evoluciones y héroes propios:** pasar `formas` según lo que `ManoLibre` lee en la mano. Medir otra vez `adivina` con el `consejo` (con CR-Kata
   perdía, 32-48).
8. **Evoluciones y héroes en el campo**, y pulsar las habilidades. Hacen falta fotos reales con esas cartas.
9. Medir `adornos.Dobles` con partidas. Hechizos del rival.
10. En Windows, Python se rompe al cerrarse (0xC0000005) después de abrir `kata()`. Ya pasaba y no afecta a las partidas; mirar qué libera la DLL.

**Entrenar más:** esta nube da unas 200 decisiones por segundo y no basta para mejorar a los cerebros actuales. Lo que hoy da más es que vean bien
la partida (1 y 2). Para entrenar de verdad hace falta una GPU gratis de Kaggle, que no gasta el PC del dueño; dijo que no una vez.

Semillas: ajustar con 5000 y siguientes; para el resultado final, la siguiente libre es 630000.

## Hallazgos del PC

(Aquí apunta el Claude del PC lo que ve en cada partida: fecha, momento, qué pasó y qué sospecha. Lo más nuevo, arriba.)

- 2026-12-28 23:19, "tiró flechas re lejos" (a (0,30), sin nadie, a 0:11). A 2:46 leyó un Gólem de hielo durante la animación de una carta, lo
  contó entre las ocho y desde 2:35 rechazó las Arqueras (`mazo`: 1207): jugó con un hueco bloqueado. Repetida sin esa lectura propone 32 cartas
  y no 16, y ningún hechizo sin rival delante (una sola repetición: indicio, no prueba). **Corregido** en `juego/mazo.py`: una carta nueva tiene
  que verse 1 s. A las 22:14 pasó igual con un Mortero.
- 2026-12-28 23:08, la vida del rey rival se quedó en 3096 y tenía 219: el número sale a distinta altura según el castillo. **Corregido** en
  `juego/torres.py`. En 161 fotos de las partidas guardadas, 25 lecturas distintas miradas una a una: ninguna mal. Otras 5 veces
  se calla y sigue con la anterior.
- Las fotos se guardaban a calidad 70, peores de lo que veía el bot (lo notó el dueño). **Corregido** en `juego/grabar.py`: PNG idéntico, unos 15 MB
  por partida en el PC; `/informe` las sigue mandando ligeras. Lo medido hasta el 28-12-2026 con fotos es, si acaso, pesimista.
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

- `juego/emotes.py`, y `emotes: true` en `ajustes.yaml`. Buena suerte al empezar, uno suelto cada 40-80 s si hay calma, "Good game!" al final si gana,
  y como mucho una burla por partida. Gesto: toca otra carta 0,1-0,35 s antes de tirar la suya.
- **Solo en amistosas contra él**: con `/jugar` y las seis torres a nivel 11. No se hace que el bot parezca una persona ante desconocidos: sería
  engañarlos y esconder un bot prohibido. Si la cuenta llegara a nivel 11, esa señal ya no bastaría: buscar otra antes.
- Calma: nadie del rival en mi lado ni en el puente, mis torres no peor que las suyas y 3 de elixir o menos.
- **El panel tapa la mano**: una carta tirada con él abierto mandaría una frase. `mandar` no vuelve hasta verlo cerrado, y si se duda se mira antes de
  tirar. `panel_abierto` acierta en las dos capturas del TCL y no se confunde en 454 fotos de partidas.
- Repitiendo las amistosas guardadas: 1 o 2 emotes y de 2 a 7 gestos en cada una; en las de desconocidos, ninguno. Falta ver cuánto tarda de verdad
  (saldrá como una pausa de 1-2 s en el resumen) y si el emote sale.

## Montar la nube desde cero

Lo de `CLAUDE.md` ("Comandos"), y además:

- Los dos cerebros del `consejo`: los archivos y direcciones exactas están en `bot.ps1`. Se señalan con `MASTERMIND=` y `BABAAINI=`.
- `datos/mazos_liga.json` (lo usa `evaluacion.variado`): bajar 16 partes de `replays/` de huggingface.co/datasets/A1A2CV3/IL_Replay_1115 a
  `datos/liga/replays/` (unos 435 MB) y ejecutar `python -m entrenamiento.mazos_liga`. No subirlo a git.
- Medir: `python -m evaluacion.variado consejo:futuro=-1 kata --partidas 60 --semilla 5000 --salida runs/x.jsonl`. Se puede cortar y seguir.
- Las sesiones nuevas de la nube traen su propia rama: hay que decirle que trabaje en `claude/clever-fermat-edytxr`.
