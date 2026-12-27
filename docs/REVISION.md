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
| `/batalla` busca desconocidos | No hace falta para amistosas y es lo que más arriesga la cuenta | 1 |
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
