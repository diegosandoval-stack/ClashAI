# El visor: qué hay, cuánto ve y cómo seguir

Encargo del dueño (31-12-2026): "junta lo más reciente con lo que tenemos". Hecho: **el bot mira con dos redes y junta lo que ven.**

- **El de siempre** (detector del framework y `juego/nombres.py`) dice de quién es cada tropa y dónde pisa.
- **El nuevo** (`juego/visor.py`): una YOLOv8n de 205 clases, con evoluciones, héroes, hechizos y cartas nuevas. Sale de JANOWN v8, entrenada otra vez con 36.700 fotogramas de vídeos reales pasados al campo del dueño.
- **Juntos:** si coinciden en una casilla, cuentan aunque cada uno dudara; el nombre lo pone el nuevo si está seguro (0,3), y el lado, el de siempre. Lo que ve solo uno vale menos.

Se apaga con `visor: false` en `ajustes.yaml`. Si falta o falla, el bot ve como antes.

## Cuánto ve

Tropas del rival en fotos del celular del dueño, con el código del bot de principio a fin. **Examen:** cada partida la mira una versión que no vio sus tropas. Su campo vacío sí lo había visto, como fondo (corregido el 1-1-2027: aquí decía que no), y eso puede
favorecer algo al nuevo. Las 164 marcas las puso a mano la conversación del PC
(`marcas_mas.json`, rama `fotos-tcl-2026-12-31`, que no se junta), partidas 144011, 144504 y 145036.

| | Las ve | Y acierta el nombre | Y el lado |
| --- | --- | --- | --- |
| El de antes | 100 de 164 (61 %) | 78 (48 %) | 98 |
| Juntos, sin haber visto ninguna tropa del dueño | 156 (95 %) | 113 (69 %) | 155 |
| **Juntos, con las de sus otras partidas** | **158 (96 %)** | **128 (78 %)** | 155 |

- La Mosquetera héroe, de 0 a 11 de 11 en la mitad de una partida que no vio (con la otra mitad delante: misma partida y mismo aspecto). El Caballero héroe, de 7 a 40 de 50.
- La versión que se reparte aprendió con todas las marcas de la primera tanda; en esas acierta 141 de 166 (antes 56), pero **esa nota no vale**: ya las había visto. La buena es la de la tabla.
- En 187 fotos de 10 vídeos que no vio, con los mismos avisos por foto (4): 251 nombres bien de 476 el de antes, 323 juntos. JANOWN sí había visto esos vídeos: algo le favorece.
- **Se inventa más.** Avisos por foto en 447 fotos sin marcar: 2,9 antes, unos 5,7 ahora. La mayoría son tropas de verdad que antes no veía, pero con poca seguridad toma por tropas torres con disfraz, regalos del río y plantas. `CUENTA` y `SUELTA`
  se eligieron con esas mismas 164 marcas (0,28 y 0,9: con 0,22 veía 162 y daba 0,6 avisos más por foto). Lo que lleva 20 s clavado en un sitio lo quita `juego/adornos.py`.
- Tarda 37 ms por foto en la nube; el de antes, 14.
- **No se ha probado:** en Windows, en directo, ni si con esto gana más partidas. Las marcas son de pocas cartas (murciélagos, esqueletos, Caballero héroe, Megacaballero): de las demás se sabe por los vídeos.

## Lo que se aprendió por el camino

1. **Ninguno de fuera sirve tal cual en el celular del dueño.** De 112 tropas, JANOWN veía 12-17 y sacha9214 55; el nuestro, 81. Cambiarles la nitidez, la luz o el tamaño no lo arregla.
2. **El cartel del nivel.** Entrenado con recortes limpios de tropas (`synthetic_arena`), acertaba el 87 % en imágenes montadas y 12 de 112 en las reales. En el juego cada tropa lleva cartel, barra y sombra.
   Con tropas sacadas de vídeos reales, restando el campo vacío, pasó a 32 con una sola vuelta.
3. **La Mosquetera héroe del rival no sale en ningún dato público.** Los vídeos son de gente que la lleva: azul y de espaldas. La del rival va de frente, crema y roja. Solo se aprende con fotos del dueño.
4. **Enseñar solo la capa de los nombres del visor de siempre no basta:** lo que calcula por dentro no distingue esas tropas.

## Seguir

- **Primero, las 766 fotos nuevas del dueño** (llegaron el 31-12-2026 a las 23:36 UTC, con esta versión ya entrenada): 17 partidas, otro campo (jungla) y 189 marcas más en `marcas_mas.json`. Meter sus campos vacíos enseñaría que
  las plantas, los regalos y las torres disfrazadas no son tropas, que es lo que más se inventa. Hay partidas repetidas entre las dos tandas: apartar partidas enteras para examinar.
- **Más fotos del dueño** (opción 3 del menú): marcarlas en `entrenamiento/marcas_tcl.json` y repetir `entrenamiento/visor.py` (los pasos, en su cabecera; en la nube, unas 2 horas). Es lo que más ayuda con las cartas que
  nunca se le han visto de frente. Falta sobre todo: arqueras, duendes con lanza, reclutas, guardias, magos.
- **Kaggle:** con su tarjeta gráfica se podría entrenar una red mayor (YOLO11s, la de sacha9214, con licencia MIT) y muchas más vueltas. Gasta horas de las 30 semanales: preguntar antes al dueño.
- **La foto del bot es pequeña** (368x652). El celular da 720x1600: mirar con el doble de detalle ayudaría con murciélagos y esqueletos. Sin probar.
- **Cartas nuevas:** los cerebros no las conocen. Gigante de esbirros se cuenta como Globo y Ronin como Mini P.E.K.K.A. (`PARECIDA`); sin comprobar en partidas.

## De dónde sale y qué se reparte

- Datos: SudhishNeel/clash-royale-detection. Red de partida: JANOWN/clash-royale-detector, `v8/best_185.pt`. Los dos ponen "license: other" sin decir qué permiten: por eso la red de JANOWN **no se sube**. El PC la baja de su
  página (7 MB) y le suma nuestra diferencia (`visor.npz`, 3 MB). Se lee como un zip de números, sin ejecutar nada.
- `visor.npz` no está en el código de cada día para no bajarlo en cada arranque: `VISOR_NUESTRO`, en `juego/comprobar.py`, señala la versión exacta de git donde se subió. Al entrenar otra: subirla, apuntar esa versión y borrarla.

## Segunda vuelta con las fotos nuevas (1-1-2027): no se sube

Entrenada con 15 campos del dueño, campos vacíos y todas las marcas, dejando fuera enteras dos partidas (`2026-12-30_152816` y `2026-12-30_154110`). Examen en 24 fotos de esas dos: los avisos de las tres versiones juntos y sin nombre,
marcados a ojo por Claude antes de ver quién dijo qué. 109 tropas seguras, 69 con nombre claro. Solo cuenta lo que vio alguna de las tres; las que no vio ninguna no salen.

| | Ve | Nombre bien | Inventa o repite |
| --- | --- | --- | --- |
| El de siempre, solo | 73 | 51 | 4 |
| **El que está puesto** | **105** | **62** | 16 |
| La segunda vuelta | 104 | 57 | 16 |

El puesto sigue siendo mejor que el de siempre también aquí, pero inventa cuatro veces más. Las dos partidas apartadas no las vio la segunda vuelta; el campo vacío de ambas sí lo había visto la versión puesta.
