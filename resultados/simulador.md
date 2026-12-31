# Resultados en el simulador

Porcentaje de partidas ganadas y, entre corchetes, el margen del 95 %. **Nada de esto se ha probado con el juego real.**

## Especialista en Hog 2.6 contra el bot de hoy (31-12-2026)

Los dos con Hog 2.6 (Cañón y Esqueletos evolucionados, Mosquetera héroe), viendo como el celular (`--parpadea 1`), semilla 700000, 120 partidas:
**73-47, 61 % [52-69]**, +0,23 coronas por partida. El rival es `hoy` (Mastermind con GolemSmash de suplente de Ss-babaaini, sin CRYPtonite).

**Contra mazos variados de liga: 21-83, 20 % [14-29]** (semilla 710000, 104 de 120: se cortó). Pierde claro. Falta `hoy` con Hog 2.6 contra esos mismos rivales, para saber si la culpa es del cerebro o del mazo.

## Cerebros nuevos sobre el mismo espejo (28-12-2026)

Los dos lados con el mismo mazo. "Viendo mal": no ve el 10 % de las tropas, corre el 15 % una casilla, lee mal el 2 % y ve 0,4 s tarde.

| Prueba | Ss-babaaini | Mastermind v1 |
| --- | --- | --- |
| Contra CR-Kata pensando, Hog 2.6 | 23-1, 96 % [80-99] | 22-2, 92 % [74-98] |
| Contra CR-Kata pensando, Barril | 14-10, 58 % [39-76] | 17-7, 71 % [51-85] |
| Contra CR-Kata pensando, Hog 2.6 viendo mal | 20-4, 83 % [64-93] | 20-4, 83 % [64-93] |
| Contra CR-Kata pensando, cartas iniciales viendo mal | sin medir | 18-6, 75 % [55-88] |

Entre ellos (Ss-babaaini primero): Hog 2.6 24-16. Con semillas sin usar (570000 a 572000) y viendo mal: cartas iniciales 25-15,
Hog 2.6 25-15, **Barril 11-29**. En total empatan, pero cada uno tiene su mazo. Queda Ss-babaaini porque la cuenta lleva las cartas iniciales.

## Mazos variados (28-12-2026)

`evaluacion/variado.py`: 400 mazos reales de liga alta, distintos en cada pareja; no ve el 10 % de las tropas, corre el 15 %, imagen 0,2 s
tarde y toque 0,2 s más tarde. 120 partidas cada una:

| Prueba | Resultado |
| --- | --- |
| Consejo (los dos cerebros juntos) contra Ss-babaaini | 73-47, 61 % [52-69] |
| Consejo contra Mastermind | 60-60, 50 % [41-59] |
| Mastermind contra Ss-babaaini | 64-56, 53 % [44-62] |

El consejo de esas partidas tenía un fallo, ya corregido: Ss-babaaini recibía a todas las tropas como si estuvieran quietas.

Con el fallo corregido, y probando a decidir con la partida adelantada (`futuro`). 120 partidas cada una:

| Prueba | Resultado |
| --- | --- |
| Consejo adelantado 8 ticks contra consejo | 63-57, 52 % [44-61] |
| Consejo que mide él solo el retraso (`futuro=-1`) contra consejo | 65-55, 54 % [45-63] |
| Consejo contra Mastermind, los dos con `futuro=-1` | 66-54, 55 % [46-64] |

Ninguna diferencia es segura por separado; las tres van a favor. Queda `consejo` con `futuro=-1`.

**Medida final**, con partidas sin usar (semillas 620000) y en las mismas condiciones de celular:

| Prueba | Resultado |
| --- | --- |
| Consejo contra CR-Kata pensando, mazos variados | 61-19, 76 % [66-84] |
| Consejo contra Ss-babaaini, mazos variados | 71-49, 59 % [50-68] |
| Consejo contra CR-Kata pensando, cartas iniciales los dos | 37-3, 92 % [80-97] |

## Arreglos del espejo (noche del 28-12-2026)

El cerebro sabía jugar; el puente le contaba mal la partida. Mismas 80 partidas de Hog 2.6 contra Ariete (semillas 400000), rival fase 2:

| Versión | Ganadas | Porcentaje |
| --- | --- | --- |
| Antes | 52 de 80 | 65 % [54-75] |
| Pagar bien mis cartas, torres que no caen antes de tiempo y crías que no son cartas | 70 de 80 | **88 %** [78-93] |

Después se añadió, aún sin medir en victorias: recordar a los invisibles, distinguir cartas que sacan la misma tropa (Ejército de
esqueletos, Horda, Barril, Pandilla) y echar del mazo del rival la carta mal leída.

Con todo lo anterior y semillas sin usar (Hog 2.6, 15 partidas por mazo, sin evoluciones):

| Prueba | Gana |
| --- | --- |
| Ariete, las mismas 80 partidas de antes (52-28) | 74-6, 92,5 % [85-97] |
| 8 mazos populares, contra fase 2 | 114-6, 95 % [90-98] |
| Lo mismo viendo mal (pierde y desvía el 20 %, lee mal el 5 %, 0,2 s tarde) | 110-10, 92 % [85-95] |
| Mazos al azar en los dos lados, contra fase 2 (23 partidas) | 20-3 |

Pensar 8 jugadas contra no pensar (los dos con el mismo mazo): Hog 37-23, cartas iniciales 28-12, Hog viendo mal 35-25. Juntas,
100-60, 62,5 % [55-70]. Se repite con evoluciones antes de encenderlo.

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

### Evoluciones y héroes: ¿ayuda suponer los del rival? (28-12-2026, noche)

El mismo bot contra sí mismo sin suponerlos (`kata` contra `kata:adivina=0`, `--formas`), con la primera suposición (carta por carta):
Hog 32-28, Ariete 14-26, Globo 20-20, Mortero 23-17. **En total 89-91: no se nota.** Fallaba en Globo y Ariete: el Caballero y el Fantasma
Real del rival casi siempre se creían normales. Con el mazo entero y el Fantasma bien contado (semilla 33000): Ariete 25-25, Globo 28-22,
Hog 20-30, Mortero 31-19. **En total 104-96, 52 % [45-59]: tampoco se nota.**

### Pensar antes de tirar, encendido (28-12-2026, noche)

`kata:piensa=8` contra `kata`, Hog 2.6 con evoluciones (`--formas`, semilla 22000): **48-32**. Con las 160 partidas de antes son **148-92, 61,7 %
[55-68]**: se enciende en `ajustes.yaml`. Decidir cada 4 ticks en vez de cada 8 (`cada=4`, semilla 20000): 44-36, 55 % [44-65]; no basta
para cambiarlo.
Ojo: en el simulador pensar no cuesta tiempo. En esta nube tarda unos 0,2 s por carta y en el PC está sin medir.

### ¿Merece la pena deducir los hechizos del rival? (28-12-2026, noche)

La pantalla no dice qué hechizos tira el rival. Una versión de laboratorio que los sabía (los leía del otro bot) contra la normal, semilla
34000 y `--formas`: Hog 39-21, Gigante con Minero 30-30. Juntas 69-51, 57 % [49-66]. Es el **tope**, con información perfecta. En 3
partidas de Gigante con Minero, 11 de 20 hechizos cayeron cerca de una torre mía, que es donde el daño podría delatarlos, y se mezcla con
el de las tropas. **Aplazado**: mucho trabajo para una ventaja que ni sabiéndolo todo es segura.

### Última cola de la madrugada (28-12-2026)

Todo con Hog 2.6 y `--formas`.

- **Suponer evoluciones cuando el bot piensa** (`kata:piensa=8` contra `kata:piensa=8,adivina=0`, semilla 35000): 32-48, 40 % [30-51]. Sin
  pensar era empate; pensando apunta a que estorba. **Apagado** (`adivina=0` por defecto). `adivina=0` quita también las evoluciones mías;
  `adivina=2` deja solo las mías: 56-44, 56 % [46-65] (semilla 38000), sin diferencia segura.
  Sigue en 0.
- **Decidir con el espejo adelantado** (`futuro=8`, imagen con 0,4 s de retraso en los dos, semilla 21000, sin pensar): 57-23, 71 % [61-80].
  Junto con pensar (`piensa=8` en los dos, 100 partidas): con 0,4 s de retraso 71-29, 71 % [61-79] (semilla 36000); **sin retraso**
  44-56, 44 % [35-54] (semilla 37000): ahí puede estorbar. No conviene un número fijo: con `futuro=-1` el bot mide el retraso él solo
  (lo que pasa entre tirar una carta y ver bajar el elixir) y adelanta eso. En el simulador mide 0 y 8 ticks, los exactos. Se está midiendo.
- **La versión que piensa contra los 8 mazos populares** (contra `fase2`, semilla 520000, 15 por mazo): 116-4, 96,7 % [92-99]. Siete mazos
  15-0; Excavadora 11-4.
- **Decidir cada 4 ticks** (`cada=4`, semilla 23000, sin pensar): 45-35. Con las 80 de antes, 89-71, 55,6 % [48-63]: sigue sin bastar.

### Contra mazos reales y contra sí mismo con otros mazos (28-12-2026, mañana)

- **90 mazos reales de amistosas** (de IL_Replay, parte 1, sin evoluciones, `kata` sin pensar contra `fase2`, Hog 2.6): 89-1. Sirvió para
  encontrar qué seguía mal el espejo: la Tesla escondida (faltaba el 57 % de las miradas; ahora 4-5 %, y sobra un 18-26 %), los pedazos del
  Gólem de elixir (57 % -> 14 %), las crías del Sabueso y los espíritus del Horno. Quedan el Fénix renacido y el Arbusto Sospechoso.
- **Hog 2.6 contra `kata` con Excavadora y Mortero** (`piensa=8`, `--formas`, semilla 39000), las mismas 100 partidas: antes de los
  arreglos 1-49 y 12-38 (13 % [8-21]); **después** 18-32 y 17-33 (**35 % [26-45]**).
- **Lo mismo en el simulador de CR-Kata, viéndolo todo, sin evoluciones ni pensar:** Excavadora 7-17 y Mortero 7-17 (29 % [18-43]).
  Con los arreglos, el bot ya rinde como el cerebro viéndolo todo: lo que falta es del mazo.
- **El cerebro casi nunca tira el Cañón con Hog 2.6**: 1 vez en 4 partidas, también en su propio simulador; con el mazo de Excavadora, unas 11
  por partida. Su autor apartó del entrenamiento Hog 2.6 y los mazos parecidos. Obligarlo a soltar la
  carta estancada **empeora mucho**: contra Excavadora, Mortero y Hog pasa de 40-80 a 15-105 (semilla 5000, sin pensar). Opción quitada:
  guardarse el Cañón no era el fallo.

### ¿Qué mazo maneja mejor el cerebro? (28-12-2026, en marcha)

`kata` con cada mazo contra `kata` con los 8 populares, 8 partidas por cruce, `--formas`, sin pensar, semilla 530000 (64 partidas por mazo):

| Mazo | Ganadas | % y margen |
| --- | --- | --- |
| Barril | 56-8 | 87,5 [77-94] |
| Mortero | 44-20 | 68,8 [57-79] |
| Ariete | 34-30 | 53,1 [41-65] |
| Gigante con Chispitas | 29-35 | 45,3 [34-57] |
| Hog 2.6 | 27-37 | 42,2 [31-54] |
| Globo | 26-38 | 40,6 [29-53] |
| Excavadora | 20-44 | 31,2 [21-43] |
| Gigante con Minero | 20-44 | 31,2 [21-43] |

Falta confirmar Barril y Hog con otras semillas (540000) y pensando. Hog 2.6 pierde 0-8 contra Barril. El rival es siempre el mismo cerebro, no una persona.

### ¿Cuánto vale nombrar bien las tropas del rival? (29-12-2026)

`evaluacion/variado.py --confunde 0.18 0.42`: el mismo `consejo` contra sí mismo, mazos variados de liga, viendo mal y tarde como en el celular. A uno
le salen con otro nombre el 18 % de las tropas del rival (como ahora); al otro, el 42 % (como antes de `juego/nombres.py`). Semilla 5700, 60 partidas:
**42-18, 70 % [57-80]**. El error simulado es al azar entre todas las tropas, no los mismos cambios de nombre del celular.

## Las torres que se daban por caídas (29-12-2026)

En las tres primeras amistosas que mandó el dueño ese día, el bot dio por destruida alguna torre que seguía en pie: la Furia del Leñador tapa
el número y la barra, y el lector del framework la da por perdida a los 2 s, para siempre. En 8 de 23 partidas anteriores hay una caída igual
de sospechosa (de golpe, con mucha vida). También leía mal el número: 1538 como 538, 2893 como 40. Arreglado en `juego/torres.py`: en las fotos
de dos partidas, de 36 a 149 números bien leídos de 158, y en las fotos de cuatro partidas
solo una torre en pie se da por caída: una foto en plena explosión que la prueba deja congelada 3 s; en la siguiente se levanta.

Apuntar los hechizos con más precisión (`pulso=0.3`), 120 partidas con mazos variados, semilla 5600: **60-60**. No se activa.

`Dobles` (`juego/adornos.py`): una tropa suya vista también como del rival. Repitiendo tres amistosas: en la tercera deja de creer que el rival
gastó P.E.K.K.A. y Príncipe oscuro; en las otras dos no cambia qué cartas le supone. Falta medirlo con partidas.
Pendiente que se ve aquí: en cada amistosa le supone al rival 14 cartas distintas o más, y solo puede llevar 8.

**Cuánto costaba dar por caída una torre en pie** (consejo sano contra consejo con ese fallo, mazos variados, 60 partidas): 40-20, el sano gana
el 67 % [54-77]. En la prueba el fallo salta siempre que una torre propia baja de 2/3 de vida; en las amistosas reales no salta siempre.

## Niveles distintos (29-12-2026)

Prueba barata: `con_niveles` (`juego/babaaini.py`) les cuenta a los cerebros cuántos niveles les lleva el rival. El mismo `consejo` en los dos lados, mazos
variados, viendo como en el celular, semillas 5000-5059.

| Niveles | El que sabe los niveles | El de ahora |
| --- | --- | --- |
| 11 contra 14 | 0 | 120 |
| 14 contra 11 | 120 | 0 |
| 11 contra 12 (semillas 5200-5259) | 11 | 109 |
| 12 contra 11 | 110 | 10 |

**Con 3 niveles menos se pierde siempre**, 240 de 240, se sepa o no: ni las coronas (-2,50 y -2,55) ni lo que aguanta (142 y 140 s) cambian. Es el bot contra
sí mismo; una persona puede fallar más. Contra desconocidos, lo que hace falta es subir las cartas.
Con 1 nivel, quien sabe la diferencia gana 121 y pierde 119 sumando las dos tandas (50 % [44-57]): **saber los niveles no ayuda**, al menos contándoselo
así. Un solo nivel de menos ya deja en un 9 % de victorias. No se corrigió la partida adelantada del espejo (haría falta tocar el C++).

## El mazo del dueño (29-12-2026)

Megacaballero y Cochinos reales evolucionados, Mini P.E.K.K.A, Bruja madre, Zappies, Bola de fuego, Barril de bárbaro y Esqueletos. Viendo como en el
celular y con las cartas de diciembre (`TEMPORADA` en `simulador/partida.py`): esas 8 no cambiaron; sí 15 de los rivales. RoyaleSim no imita entero el
gancho del Megacaballero evolucionado.

**Punto de partida:** el mismo `consejo` en los dos lados, este mazo contra mazos de liga alta, semilla 5400: 52-68, **43 % [35-52]**.
Por tipo de rival (pocas partidas, solo pistas): ballesta y mortero 7-3, cochinos 5-3, montapuercos 7-5, gigantes 16-20, barril y minero 11-15,
globo y sabueso 4-6, ariete y puente 1-9, otros 1-7.

**Una cosa cada vez**, el `consejo` con el cambio contra el de ahora, este mazo en los dos lados:

| Cambio | Gana | Pierde | Margen |
| --- | --- | --- | --- |
| Con las reglas del 29-12 (dónde se puede poner, remate, prórroga) | 40 | 40 | 39-61 % |
| Aguantar la carta elegida (`con_paciencia`) | 41 | 39 | 40-62 % |
| Tercer voto de buenos jugadores, `humano=1` | 43 | 37 | 43-64 % |
| Tercer voto, `humano=0.5` | 37 | 43 | 36-57 % |
| Tercer voto, `humano=2` (mismas partidas que `humano=1`) | 45 | 35 | 45-67 % |
| Manda más Mastermind, `peso=0.75` | 42 | 38 | 42-63 % |
| Manda más Ss-babaaini, `peso=0.25` | 36 | 44 | 35-56 % |
| Más variedad al elegir, `calma=0.5` | 34 | 46 | 32-53 % |
| Defender con más prisa, `prisa=1` (parado a las 57) | 25 | 32 | 32-57 % |

Ninguno sale del margen: no se activa nada. Aguantar la carta no se ve que perjudique.
`humano=2` repetido con 160 partidas nuevas (semilla 630000): 86-74, 54 % [46-61]. No se confirma: queda apagado (`humano = 0`).

**Otro mazo, mismo bot y mismos rivales** (semilla 5400, 100 partidas cada uno):

| Mazo | Gana | Margen |
| --- | --- | --- |
| Barril (`barril` en `MIOS`: evolución de Barril de duendes y Ejército, Caballero héroe) | 84 de 100 | 76-90 % |
| El mismo Barril, sin evoluciones ni héroe | 79 de 100 | 70-86 % |
| Mortero | 51 de 100 | 41-61 % |
| El del dueño, en esas 100 | 43 de 100 | 34-53 % |

**El mazo pesa más que todo lo demás que se probó.** Ojo: el rival es el mismo bot; si defiende mal el Barril de duendes, contra una persona la ventaja será menor.

**Comparado con buenos jugadores** (`entrenamiento/comparar_jugadores.py`; 955 partidas ganadas de IL_Replay, con todo al máximo y 4 cartas o más en común;
solo promedios):

| | Bot | Buenos jugadores |
| --- | --- | --- |
| Responde a una tropa en su lado (mediana) | 2,4 s | 2,4 s |
| Tarda más de 6 s | 12 % | 11 % |
| Cartas por minuto | 8,2 | 8,5 |
| Elixir al tirar | 7,3 | 7,4 |
| Con el elixir lleno, por partida | 7,9 s | 4,9 s |
| Guarda la Bola de fuego | 23,5 s | 25,3 s |
| Guarda los Esqueletos | 16,7 s | 12,2 s |

En el simulador el ritmo ya es el de ellos. Casi ninguno de los comparados lleva este mazo entero.

**Tercer voto** (`juego/humano.py`, red de `entrenamiento/imitar.py --solo-buenos --parecido`, 1,8 h, 6,3 millones de ejemplos): acierta su carta el 60 % de
las veces, y cae a 2 casillas o menos de la suya el 58 %. La red no está en git.

## El ejército fantasma, la mano equivocada, el rastro y el tercer cerebro (30-12-2026)

Todo con `evaluacion/variado.py`, partidas en parejas con los lados cambiados. "Viendo mal" es `--parpadea 1`: nombres confundidos, tropas que no están y cartas que
tardan en leerse, como en las partidas grabadas del celular. En la nube, GolemSmash v2 hace de Ss-babaaini, que ya no se puede bajar. Los márgenes son del 95 % por serie.

**El bot que baja el PC desde hoy contra el de ayer** (los dos arreglos de la copia, el rastro y el tercer cerebro, todo junto), viendo mal:

| Mazos | Gana | Pierde | |
| --- | --- | --- | --- |
| El del dueño en los dos lados (semilla 962000) | 106 | 14 | 88 % [81-93] |
| De liga alta, distintos en cada pareja (semilla 961000) | 45 | 13 | 78 % [65-86] |

Tiran las mismas cartas por minuto (7,1 los dos): no gana por jugar más, sino por ver bien la partida.

**Cada cosa por separado:**

| Cambio | Contra | Gana | Pierde | |
| --- | --- | --- | --- | --- |
| Arreglos de la copia y rastro, sin el tercer cerebro | el bot de ayer | 46 | 15 | 75 % [63-84] |
| Rastro (`rastrea=2,firme=1`), viendo mal | sin rastro | 108 | 73 | 60 % [52-67] |
| Rastro, viendo perfecto | sin rastro | 54 | 62 | 47 % [38-56] |
| Solo el arreglo de la mano | sin él | 32 | 17 | 65 % [51-77] |
| Tercer cerebro (CRYPtonite) | los dos de siempre | 178 | 112 | 61 % [56-67] |
| Pensar 8 jugadas antes de tirar (`piensa=8`) | sin pensar | 114 | 101 | 53 % [46-60] |
| No atacar por el otro lado (`foco`) | sin la regla | 50 | 50 | 50 % [40-60] |
| `firme=2` | `firme=1` | 19 | 22 | 46 % [32-61] |
| `paciencia=8` | `paciencia=4` | 27 | 31 | 47 % [34-59] |

**Cuánto cuesta ver mal** (el bot final contra sí mismo; el primero ve bien lo que se dice, el segundo ve como el celular):

| El primero ve bien | Gana | Pierde | |
| --- | --- | --- | --- |
| Todo | 16 | 3 | 84 % [62-94] |
| Los nombres de las tropas del rival | 36 | 24 | 60 % [47-71] |
| Mis tropas, y sin tropas que no existen | 35 | 25 | 58 % [46-70] |

La carta nueva tarda 1,1 s en leerse aunque ya se conozca: es lo que tarda en llegar a la mano, no el lector. Las tropas que solo asoman (4-5 de cada 100 en las grabadas) tienen la misma
confianza que las de verdad: no se pueden filtrar así. Decirle a la red de nombres qué ha enseñado ya el rival: de 92,4 % a 92,6 % en 10 vídeos no vistos; no compensa.
Una red de nombres más grande tampoco: la de ahora acierta 92,9 % en esos 10 vídeos; tres de 384, 91,0 %; tres de 1.024, 89,8 %; juntas con la de ahora, 92,5-92,6 %. Faltan fotos distintas, no red.
Un cuarto cerebro (GolemSmash s90) no suma: 27-33.
Tampoco suma repartir los votos por igual entre los tres (`peso` 0,34 en vez de 0,5): 48-49. Ni que CRYPtonite opine con la firmeza que recomienda su autor (`tono=2.5`): 56-68
con mazos variados y 65-55 con el del dueño. Se quedan apagados.

`piensa` y `foco` siguen apagados. CRYPtonite solo empata con Mastermind (101-99, y 60-60 con el mazo del dueño): suma como tercer voto, no de sustituto.

**El bot final contra los mejores bots públicos** (mazos variados, los dos viendo bien; aquí GolemSmash v2 hace de suplente de Ss-babaaini, así que el del PC no es exactamente este):

| Rival, solo | Gana | Pierde | |
| --- | --- | --- | --- |
| GolemSmash s90 | 59 | 21 | 74 % [63-82] |
| CRYPtonite v0.6 | 46 | 34 | 57 % [47-68] |
| Mastermind v1 | 41 | 39 | 51 % [40-62] |

Y contra Mastermind solo, los dos viendo como el celular y con el mismo seguimiento de tropas: 221-207 con mazos variados (52 % [47-56]; tres series: 90-70, 79-73 y 52-64)
y 85-75 con el del dueño (53 % [45-61]). En total 306-282 (52 % [48-56]): **empate**. La primera serie sola parecía una ventaja; no lo era.

**En las 25 partidas reales grabadas** (repetidas con el bot de ahora; no dicen quién ganaría):

| | Antes | Ahora |
| --- | --- | --- |
| Tropas del rival en la copia que no existían | 44 de cada 100 | 3,5 |
| Partidas en que la copia dejaba de borrar tropas | 12 de 25 | 0 |
| Miradas en que los cerebros veían otra mano | 10 de cada 100 | 0,6 |
| Elixir que se le apunta al rival / el que puede tener | 2,06 | 0,87 |

**Falta por probar:** nada de esto se ha visto en el celular ni contra una persona. Los dos lados del simulador son bots, y lo mal que ve está copiado de 25 partidas: puede exagerar o quedarse corto.
