# Resultados en el simulador

Porcentaje de partidas ganadas y, entre corchetes, el margen del 95 %. **Nada de esto se ha probado con el juego real.**
El rival es siempre el prototipo; en "mazos populares" juega 8 mazos distintos.

## Fase 2: defensa propia (28-12-2026)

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
