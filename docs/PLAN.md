# Plan por fases

Cada fase tiene una medida y una condición para pasar a la siguiente. Si no se cumple, no se avanza.
Los datos en que se apoya están en [REVISION.md](REVISION.md).

## Cambio de rumbo (28-12-2026, aprobado)

Se aprovecha lo que ya funciona en otros repositorios. El cerebro pasa a ser el de CR-Kata-v2, que ya viene entrenado, unido a la
pantalla con un "tablero espejo" (`espejo/`, `juego/kata.py`). En el simulador gana a la versión de la fase 2 en 88 de 96 partidas
contra 8 mazos populares, así que **la medida de la fase 3 en el simulador está cumplida** (con 96 partidas, no 400: el margen inferior
es 84 %). Falta la serie de amistosas.

Lo que queda, en orden:

1. **Fase 1**, ahora la más importante: Windows, emulador, leer bien la pantalla real y aceptar amistosas.
2. Serie de 20 amistosas. Si no llega a la meta, activar el buscador de jugadas de CR-Kata.
3. Entrenar más (fases 3 y 4, con red propia o partiendo de la de CR-Kata) solo si las amistosas dicen que hace falta.
4. Más mazos (la red ya admite cualquiera), habilidades de campeones y el resumen tras cada partida.

## Cómo se mide

1. **Amistosas contra ti** (la que manda). Series de 20 partidas, siempre con los mismos niveles de cartas.
   Se anota victoria, empate o derrota y la versión del bot en `resultados/amistosas.csv`.
   Con 20 partidas el margen es grande: 10 de 20 significa entre 30 % y 70 %. Con 40, entre 35 % y 65 %.
2. **Simulador** (para decidir rápido en la nube). Versión nueva contra la anterior y contra rivales fijos, 400
   partidas por pareja, cambiando de lado. Una versión nueva solo sustituye a la vieja si el margen inferior del
   95 % supera el 50 %.
3. **Acierto al imitar** (el 57 % actual). Solo sirve para detectar que algo se rompió.

## Fase 1. Que juegue una partida entera

Es la fase con más dudas: nadie ha probado el emulador en tu PC ni la visión con el juego real.

- Instalador que se puede cortar y reanudar, sin Android Studio ni PyTorch.
- Primero, una prueba de 30 minutos: ¿el emulador mueve Clash Royale con fluidez en la Iris Xe?
- Aceptar tu amistosa desde Discord. `/batalla` se queda, con su "SI". Leer torres de nivel 16.
- Guardar capturas de cada partida (en tu PC) para corregir la visión con imágenes reales.

**Medida:** 10 partidas de entrenamiento seguidas sin intervenir; al menos 95 % de las cartas que intenta jugar
salen; mano y elixir correctos en al menos 95 % de 100 capturas revisadas.
**Si falla el emulador:** probar otro gratuito con ADB, o un Android prestado, antes de seguir.

## Fase 2. La vara de medir y una defensa decente

No necesita tu PC, así que avanza en la nube a la vez que la fase 1.

- Meter el prototipo en RoyaleSim con Hog 2.6 y medir de verdad cuánto gana.
- Rivales fijos: los de `royalegym` y un grupo de mazos populares sacados de IL_Replay.
- Reglas de defensa propias para las 8 cartas de Hog 2.6.

**Medida:** el bot con defensa gana al prototipo con el margen inferior por encima del 50 % en 400 partidas.
**Primera serie contra ti:** 20 amistosas, cuando existan la cuenta y el emulador.

## Fase 3. Que la red vea el tablero

- Repetir partidas humanas en el simulador para saber dónde estaba cada tropa en cada decisión.
- Entrenar con todos los mazos y afinar con los ~10.600 ejemplos de Hog 2.6, con más peso a quien ganó.
- Entrenar con los fallos reales de la visión (tropas que no ve, retraso del toque) medidos en la fase 1.

**Medida:** gana a la versión de la fase 2 en 400 partidas simuladas y mejora tu serie de 20 amistosas.

## Fase 4. Autojuego: **primera meta**

- Desde la red de la fase 3, millones de partidas contra versiones anteriores y mazos populares.
- Guardar el avance a menudo: la máquina de la nube se borra al quedar inactiva.
- **La CPU de la nube no basta con la red por defecto**: a unas 28 decisiones por segundo, 10 millones de
  decisiones son unos 4 días. Antes de empezar se prueban dos salidas y se elige con números: una red mucho más
  pequeña aquí, o una GPU gratuita en el navegador (Kaggle o Colab), que entrena en sus servidores y no en tu PC.
  Sus límites actuales están por comprobar.

**Medida:** cada versión gana a la anterior en el simulador. **Meta cumplida: al menos 20 victorias en 40
amistosas seguidas contra ti**, con la misma versión.

## Fase 5. Más mazos

- Una sola red que recibe el mazo como dato. Orden: mazos con más partidas en IL_Replay.
- Evoluciones, héroes y su botón, si la cuenta de prueba los tiene.

**Pedido del dueño (28-12-2026), para más adelante:** la cuenta de prueba jugará también partidas reales (`/batalla`, con su "SI") y
con mazos aleatorios. Antes de eso falta:
- **Niveles.** El espejo da por hecho nivel 11 en los dos lados (`espejo/espejo.cpp`), que es lo de las amistosas. En partidas reales
  cada carta y torre tiene el suyo: hay que pasarle los míos y deducir los del rival por la vida de sus torres.
- **Mazos aleatorios.** Medir que juega cualquier mazo sin errores, y que el bot sepa qué 8 cartas lleva en cada partida.

**Medida:** por mazo, al menos 50 % contra el grupo de mazos populares, y Hog 2.6 no empeora.

## Fase 6. Subir el techo

- Más autojuego y rivales que ataquen los puntos débiles del bot.
- Entrenador para ti: tras cada amistosa, un resumen en Discord (elixir desperdiciado, qué carta te hizo más daño,
  qué habría jugado el bot). Una versión simple puede entrar ya en la fase 2.

**Medida:** tu porcentaje contra una versión congelada del bot. Si sube, estás mejorando tú.
El top 100 es una aspiración: ninguna referencia lo ha demostrado y no se promete.

## Riesgos

| Riesgo | Qué hacemos |
| --- | --- |
| Supercell prohíbe los bots y puede cerrar la cuenta | Cuenta de prueba que no te importe perder. `/batalla` es lo que más la arriesga. No puedo garantizar que tu cuenta principal quede al margen |
| La cuenta de prueba no tiene las cartas o los niveles | Comprobarlo antes de nada; si no, empezar con el mazo que tenga |
| El simulador no es idéntico al juego | Las amistosas deciden |
| Falta potencia gratis para el autojuego | Sacar todo lo posible de imitar a humanos (fase 3), que es mucho más barato |
| Tu internet | Descargas reanudables, modelos pequeños y nada en la nube durante la partida |
