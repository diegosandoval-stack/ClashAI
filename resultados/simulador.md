# Resultados en el simulador

Porcentaje de partidas ganadas y, entre corchetes, el margen del 95 %. **Nada de esto se ha probado con el juego real.**

## Arreglos del espejo (noche del 28-12-2026)

El cerebro sabía jugar; el puente le contaba mal la partida. Mismas 80 partidas de Hog 2.6 contra Ariete (semillas 400000), rival fase 2:

| Versión | Ganadas | Porcentaje |
| --- | --- | --- |
| Antes | 52 de 80 | 65 % [54-75] |
| Pagar bien mis cartas, torres que no caen antes de tiempo y crías que no son cartas | 70 de 80 | **88 %** [78-93] |

Después se añadió, aún sin medir en victorias: recordar a los invisibles, distinguir cartas que sacan la misma tropa (Ejército de
esqueletos, Horda, Barril, Pandilla) y echar del mazo del rival la carta mal leída.

## Cerebro de CR-Kata con nuestro puente (28-12-2026)

Rival: **la versión de la fase 2**. CR-Kata ve solo lo que daría la pantalla y lleva su tablero espejo (`juego/kata.py`). Tampoco usa
su buscador de jugadas ni las habilidades de campeones.

| Prueba | Partidas | Ganadas | Porcentaje |
| --- | --- | --- | --- |
| Hog 2.6 contra Hog 2.6 (semillas 5000) | 60 | 60 | **100 %** [94-100] |
| Hog 2.6 contra 8 mazos populares (semillas 100000) | 96 | 88 | **92 %** [84-96] |
| Lo mismo, sin ver 3 de cada 10 tropas y 3 de cada 10 corridas una casilla (semillas 200000) | 64 | 56 | **88 %** [77-94] |
| Mala vista otra vez, con el reloj en segundos enteros como en el juego (semillas 300000) | 64 | 61 | **95 %** [87-98] |
| Cartas iniciales contra cartas iniciales (semillas 100000) | 16 | 16 | **100 %** [81-100] |

- Lo que peor lleva: Ariete, 8-4 con buena vista y 4-4 con mala. Son pocas partidas por mazo.
- En la mala vista los dos bots ven mal. No se simulan aún fallos al leer la mano, el elixir o la vida de las torres.
- El rival sigue siendo un bot nuestro: esto **no** dice cuánto le ganaría a una persona de 11.000 trofeos.
- Tarda unos 0,04 s por decisión con un núcleo de la nube, y decide 4 veces por segundo. En el PC del dueño, sin medir.

## Fase 2: defensa propia (28-12-2026)

El rival es siempre el prototipo; en "mazos populares" juega 8 mazos distintos.

Medido con semillas nuevas (100000 en adelante), que no se usaron para ajustar.

| Prueba | Partidas | Prototipo | Fase 2 |
| --- | --- | --- | --- |
| Hog 2.6 contra Hog 2.6 | 400 | 50 (por definición) | **90 %** [86-92] |
| Hog 2.6 contra 8 mazos populares | 400 | 26 % [22-31] | **56 %** [51-60] |
| Cartas iniciales contra cartas iniciales | 200 | 50 (por definición) | **76 %** [70-82] |
| Hog 2.6 sin ver 1 de cada 5 tropas (los dos) | 200 | 50 (por definición) | **84 %** [79-89] |

Mazos donde aún pierde: Mortero 22 %, Gigante con Chispitas 30 %, Ariete 32 %.

Qué se probó y se descartó (semillas 5000, 240 partidas cada una):

- Guardar elixir al atacar: empeora (55 % → 49 % con 3 de reserva). Guardarlo solo si viene una tropa cara: no ayuda (53 %).
- Poner más defensa: empeora (48 %). Menos: igual (55 %).
- Valorar más a los duendes para tirarles el Tronco: empeora (50 %).
