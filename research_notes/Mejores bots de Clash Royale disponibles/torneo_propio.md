# Torneo propio en el simulador (30-12-2026)

Partidas entre bots en RoyaleSim, con el mismo código que usa el PC del dueño, en parejas con los lados cambiados. Mazos de liga alta salvo donde se dice.
Margen: Wilson 95 %. Ninguna es contra personas ni en el juego real.

| Serie | Ganadas-perdidas | % del primero | Margen |
| --- | --- | --- | --- |
| CRYPtonite v0.6 contra Mastermind v1, mazos variados | 101-99 | 50,5 | 44-57 |
| CRYPtonite v0.6 contra CR-Kata, mazos variados | 83-17 | 83 | 74-89 |
| CRYPtonite v0.6 contra Mastermind v1, los dos con el mazo del dueño (Megacaballero) | 60-60 | 50 | 41-59 |
| GolemSmash v3 (s90) contra Mastermind v1 | 10-9 (se paró pronto) | 53 | muy ancho |
| Pareja Mastermind + CRYPtonite contra Mastermind solo | 10-5 (se paró pronto) | 67 | muy ancho |

No se pudo medir contra la pareja que usaba el bot (Mastermind + Ss-babaaini): el autor de Ss-babaaini retiró su red. Su sustituto es GolemSmash v2 (MIT), la red de la que salió.

Por dentro (inspección de los pesos, sin ejecutar código de sus autores):

- CRYPtonite v0.6: 17-20 millones de parámetros, ficha fija de 51 datos por carta, memoria de 2.902 números con cada jugada de los dos. Muy sensible al elixir del
  rival: se anima a tirar el 46 % de las miradas si el rival está a 0, el 22 % a 4 y el 7 % a 8. Con un error de 1 en ese elixir cambia el 3 % de las decisiones; de 2, el 6 %.
  Borrar su memoria cambia menos del 1 % de la decisión del momento. Unos 55 ms por decisión en la nube, Mastermind unos 33.
- GolemSmash v3 (s90): dentro lleva dos redes y cambia de una a otra según 17 mazos rivales guardados; comprobado mirando el grafo.
- GolemSmash v2: 8,9 millones de parámetros, licencia MIT, y además dice cómo ve la partida (salidas `value` y `win_logit`).
