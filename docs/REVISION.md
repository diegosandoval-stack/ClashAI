# Revisión del prototipo y las referencias (27-12-2026)

Lo marcado como *medido* se ejecutó en la nube ese día. Lo demás se leyó en el código o en la documentación.

## Prototipo

Funciona: sus 11 pruebas pasan (*medido*) y los modelos de visión cargan con el mazo Hog 2.6 (*medido*).
El detector de tropas tarda unos 14 ms por imagen en la CPU de la nube, con una imagen de ruido: mide
velocidad, no acierto. Sigue sin probarse con el juego real.

| Problema | Detalle | Fase |
| --- | --- | --- |
| Casi no defiende con Hog 2.6 | Con tropas rivales en mi lado deciden las reglas del framework, y este no tiene reglas para Montapuercos, Gólem de hielo, Espíritu de hielo ni Esqueletos: solo las juega en el puente y con 10 de elixir. Con un Montapuercos encima, 9 de elixir y esas cuatro cartas en la mano, no hace nada (*medido*) | 2 |
| No sabe aceptar amistosas | El framework reconoce los botones de batalla, "jugar otra vez" y OK, no los de una invitación | 1 |
| Torres de nivel 16 | La tabla del framework llega al nivel 15 (4.424 de vida). Las de nivel 16 tienen 4.858, así que ignora la lectura hasta que bajan | 1 |
| Sin evoluciones ni héroes | No pulsa el botón de habilidad. En los datos, todos los Hog 2.6 exactos llevan formas especiales | 5 |
| `/batalla` busca desconocidos | Es lo que más arriesga la cuenta. El dueño decidió conservarlo | — |
| Instalación pesada | PyTorch ocupa 800 MB instalado (*medido* en Linux). OpenVINO, que ya viene con el framework, puede ejecutar la red | 1 |

## IL_Replay

- 252.238 partidas, 1,9 GB. En el primer archivo, 89 % son de Ranked y 90 % de las torres son de nivel 16 (*medido*).
- Hog 2.6 exacto: 210 de los 10.000 mazos del primer archivo (*medido*). Si el resto es igual, son unos 10.600
  ejemplos de partida completa. Suficiente para especializarse.
- Trae quién ganó, así que se puede dar más peso a los ganadores.
- No trae dónde están las tropas en cada momento, solo qué se jugó. Eso lo tiene que reconstruir el simulador.
- No indica licencia: uso personal, no se sube a este repositorio.

## RoyaleSim (0.1.75, licencia MIT y Apache-2.0)

- Tiene las 8 cartas de Hog 2.6, con niveles, evoluciones y héroes (*medido*).
- Velocidad: unas 10 partidas por segundo y núcleo jugando al azar (*medido*).
- Entrenar por autojuego aquí es lento (*medido*, red por defecto de `royalelearn`, 4 núcleos): juega unas 650
  decisiones por segundo, pero aprender de 8.208 cuesta casi 5 minutos. En total, unas 28 por segundo.
- **Fidelidad** (*medido*, 420 partidas humanas repetidas a ciegas; 297 se pudieron repetir sin rechazos y con
  ganador): coincide el ganador en 189 de 297 (64 %). Cuando el humano ganó por 2 coronas o más, en 34 de 37 (92 %).
  La prueba no pulsa habilidades de héroe, y un error pequeño al principio cambia el final. Sirve para entrenar y
  comparar versiones; **no sustituye a las amistosas**.
- El elixir inicial debe ser 6. Con 5, como en su ejemplo, se rechazaban jugadas humanas en 99 partidas en vez de 23.
- Paquetes hermanos, todos MIT: `royalegym` (entorno y comparador con margen de error), `royaleimitate` (convierte
  IL_Replay en ejemplos **con el tablero**) y `royalelearn` (autojuego). Nos ahorran escribir esas piezas.

## ¿Alguien ya lo hizo? (búsqueda del 28-12-2026)

**El producto completo, no:** nadie publica algo que se instale y juegue amistosas contra ti desde Discord. **El cerebro,
seguramente sí:** hay redes ya entrenadas, con licencia libre, hechas con mucha más potencia que la nuestra. Todo lo de esta
tabla es lo que dicen sus autores. De CR-Kata ya comprobamos aquí que gana con claridad a nuestra versión de la fase 2, viendo solo
lo que daría la pantalla (`resultados/simulador.md`); el resto no se ha comprobado.

| Proyecto | Licencia | Qué publica | Hasta dónde dice llegar |
| --- | --- | --- | --- |
| [CR-Kata-v2](https://github.com/chen-006/CR-Kata-v2) (20-12-2026) | MIT; simulador Apache-2.0 | Red (76 MB), simulador y buscador de jugadas; cualquier mazo; funciona sin tarjeta gráfica | 437 de 512 contra 8 bots: 60-4 a FirstLight, 57-7 a RoyaleFish. Nada contra personas |
| [FirstLight CR](https://github.com/Jaasssoooonnnnn/FirstLight_CR) | Apache-2.0 | 5 redes, 2 de ellas de Hog 2.6 | Su autor dice haber llegado al Salón de la Fama con la de Hog 2.6. Supercell lo define como estar entre los 1.000 mejores |
| [RoyaleFish](https://github.com/fabiospalla9-tech/RoyaleFish) | Apache-2.0 | Redes de Hog 2.6 y de otros mazos | Solo contra bots. **Su autor pide que no se use en el juego real en ninguna cuenta** |
| [Hasty-CR](https://github.com/hastylmao/Hasty-CR) | MIT | Código de Hog 2.6, sin red | 87 % contra un bot; 93 % con buscador |
| [CrownZero](https://github.com/anishhchitnis/crownzero) | no indica | Lee la pantalla con el mismo framework que nosotros y juega Hog 2.6 | Unas pocas partidas reales sueltas, ganadas y perdidas |
| [KataCR](https://github.com/wty-yy/KataCR) (2024) | MIT | Visión y red | 12 seguidas a la máquina del juego |

Lo que falta en todos es justo lo que nosotros ya empezamos: el **puente** desde la pantalla. Estas redes esperan datos exactos
(vida de cada tropa, hacia dónde va, proyectiles) y la visión solo da qué tropa es y dónde está. Se resolvió
llevando en paralelo una partida en el simulador, metiendo las jugadas que se van viendo (`espejo/`): la red mira ese tablero.

Al usar una de estas redes, conservar su licencia y su NOTICE. FirstLight y RoyaleFish leen el tablero de un cliente de servidor
privado (Null's Royale): esa parte no se usa. Tampoco leer la memoria del juego real.

IL_Replay es, según RoyaleFish, de "high-ladder" (jugadores de arriba); el conjunto original no lo dice. RoyaleFish cita otro más
nuevo, de noviembre de 2026: `A1A2CV3/IL_Replay_1115` (156.160 partidas; sin revisar).

## vegetableleaf/clashai

- Sin licencia: solo se leyó. No se copia código.
- Sus resultados publicados (no comprobados) son la mejor pista de hasta dónde se llega: 14.060 trofeos, con 2.317
  victorias y 2.182 derrotas, y entre 33 % y 48 % de victorias en Ranked. Es otro mazo (Ballesta) y usó también
  simuladores que no publica.
- Lectura: superar los 11.000 trofeos con este método parece posible. El top 100 no lo ha demostrado.

## Descargas en tu PC

| Pieza | Tamaño |
| --- | --- |
| Emulador de Google, sin Android Studio | 457 MB |
| Android 14 con Play Store | 1.511 MB |
| ADB | 8 MB |
| Modelos de visión | 17 MB |
| Python y librerías, sin PyTorch | por medir |
| Clash Royale | por medir |

Android Studio son unos 1,5 GB más y no hace falta.
