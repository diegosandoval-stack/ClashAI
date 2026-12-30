# Bots de pago y servicios de autojuego de Clash Royale (consulta del 30-12-2026)

## 1. Qué productos de pago hay, qué cuestan y qué prometen

### Takeaway
Hay al menos tres vendedores activos con web propia (Clash AI, ClashAIBot, crbot/clashbotu) y uno anunciado para 2027 (ATLAS). Ninguno publica un porcentaje de victorias medido de forma independiente.

### Cited Findings

Clash AI, versión de clashbot.cc:
- Precios: 29,99 USD por semana, 49,99 por mes, 99,99 por año, en cripto. Además vende una "licencia del proyecto" por 500 USD (código, archivos del modelo y derecho de reventa) y por 700 USD con ayuda. Dice que la IA corre en sus servidores mientras juega, usa MuMu Player 12 (900×2000, 300 DPI, root) y tiene app para Android e iPhone. El modo Duelo no funciona. — [clashbot.cc](https://clashbot.cc/)
- Logros enviados por usuarios, que la propia web marca como "no típicos": Campeón Definitivo 3062 en Ranked, puesto 1 en un torneo de 135 jugadores, 20 victorias en un evento. — [clashbot.cc](https://clashbot.cc/)
- Dice que no tiene versión gratis ni prueba, y que "clashais.com is not ours". — [clashbot.cc/about](https://clashbot.cc/about/)

Clash AI, versión de clashais.com (redirige a clashais-web.pages.dev):
- Versión gratis que corre en el ordenador del usuario, "claramente más débil", con un modelo de unos 270 MB. Con clave, corre en el servidor de la empresa en niveles "Advanced" y "Top" (incluye especialistas y modelos experimentales). Hay plan de por vida, un paquete de "cuenta con insignia" más 3 meses de Top por 700 USD, y pago solo en cripto. Avisa de que puede haber baneo y de que contra cuentas protegidas o asociadas puede usar otro modelo. — [clashais-web.pages.dev](https://clashais-web.pages.dev/)

ClashAIBot (clashaibot.com):
- Precios: 14,99 USD por semana, 39,98 por mes, 99,99 por 3 meses, 299,99 por año, en cripto. App de Windows con emulador (BlueStacks 5, MuMu, LDPlayer) o teléfono Android por USB. No publica copas, liga ni porcentaje de victorias. Para por defecto a las 20 partidas o 2 horas. El contador de "comprado en la última hora" está marcado como "Test data · preview only". — [clashaibot.com](https://clashaibot.com/)
- Mazos de ejemplo: Hog Rider Cycle, Giant Beatdown, P.E.K.K.A Miner Control. Juega el mazo del usuario con estilo equilibrado, agresivo o defensivo. — [clashaibot.com](https://clashaibot.com/)

crbot (clashbotu.com):
- App Android que corre en el propio teléfono, sin PC ni root, usando el servicio de Accesibilidad y la captura de pantalla. También LDPlayer en Windows y un "iOS Cloud Plan" en un Android alquilado. Solo 1 contra 1. Prueba gratis de 1 día, 24,99 USD al mes o 109,99 al año. El plan en la nube cuesta 29,99 al mes o 209 al año. No promete copas. — [clashbotu.com](https://clashbotu.com/en/clash-royale-bot/)
- Conflicto: un resumen de búsqueda daba 14,99 al mes y 99,99 al año para clashbotu. La página leída directamente dice 24,99 y 109,99. — [clashbotu.com](https://clashbotu.com/en/clash-royale-bot/)

ATLAS (clashcheats.com), todavía no disponible:
- Lanzamiento anunciado para el 15-01-2027 en Windows con MuMu, desde 9,99 EUR. Mazos incluidos: Hog, Golem, Log bait, además del mazo puesto en el juego o el "mejor" según las cartas. Modos Trophy Road, Ranked y 2v2. Permite fijar rango de copas y parar tras una racha de derrotas. No publica porcentaje de victorias. — [clashcheats.com](https://clashcheats.com/clash-royale-bot)
- Conflicto: una guía de la competencia dice que sale en febrero de 2027. — [clashbot.cc, comparativa](https://clashbot.cc/guides/best-clash-royale-bot/)

Otros:
- En elitepvpers hay un anuncio "Clash Aryn - AI Bot - Any Deck". La página devolvió error 403. Solo vi el fragmento de búsqueda, que dice que no lee memoria, no modifica el APK y no pide root. — [elitepvpers](https://www.elitepvpers.com/forum/clash-royale-trading/5390163-clash-aryn-ai-bot-any-deck-high-level-play.html)
- Un usuario de X afirma que existe un Discord que vende subida de copas con IA. No publicó el enlace y no está verificado. — [X / PekkachuCr](https://x.com/PekkachuCr/status/2121248480563777735)

### Inferences
- Los precios altos (hasta 300 USD al año) no van acompañados de ninguna prueba pública de nivel.
- Hay dos webs que se presentan como "Clash AI" y una desmiente a la otra. No se puede saber desde fuera cuál es la original. Señal de cautela: clashbot.cc enlaza el canal de Telegram @clashais y un blog en clashais.github.io, pero niega el dominio clashais.com.

### Gaps
- No obtuve los precios de clashais.com (están en una página de compra que no abrí).
- No encontré pruebas independientes (vídeos auditados, reseñas) de las copas que promete ningún vendedor.
- No encontré servicios de pago basados en servidor privado.

## 2. Cómo dicen que deciden (reglas, red neuronal, imitación, autojuego)

### Takeaway
Solo un producto tiene detalles técnicos verificables en público (Clash AI, por la filtración): red transformer entrenada por imitación. Los demás dicen "IA" sin explicar, salvo crbot, que admite reglas programadas.

### Cited Findings
- crbot: elige cartas con reglas programadas de elixir, carriles y contras. — [clashbotu.com](https://clashbotu.com/en/clash-royale-bot/)
- ClashAIBot: un "modelo de IA" puntúa las jugadas posibles (qué carta, dónde, o esperar) y el estilo de juego ajusta las puntuaciones. No dice qué modelo es. — [clashaibot.com/how-it-works](https://clashaibot.com/how-it-works/)
- ATLAS: cada toque se decide según la pantalla actual, no es una macro. Sigue las cartas del rival, estima su elixir y espera si el contra está a pocas cartas. No dice si usa red neuronal. — [clashcheats.com](https://clashcheats.com/clash-royale-bot)
- Clash AI (modelo gratis, según el análisis de la filtración): transformer de ancho 384 con 8 cabezas. Seis capas leen el instante actual y seis los últimos 96 instantes. Un decodificador puntúa las 18×32 casillas. Las acciones son esperar, jugar carta o usar habilidad, más carta y casilla, y estima cómo va la partida. Unos 26 millones de parámetros. Los metadatos dicen aprendizaje por imitación (`sf-net-v1-il.1`, paso 286.555). — [README de clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked)
- Los bots internos de Supercell (no son de pago) se describieron en 2021 como una red neuronal entrenada con 70 millones de fotogramas de repeticiones para copiar a jugadores. Es una cita de segunda mano. — [ayoships.com](https://ayoships.com/breakdowns/clash-royale)

### Inferences
- El patrón con más respaldo público es imitar partidas humanas (o de buenos jugadores) con una red que ve historia reciente y elige carta más casilla, con "esperar" como acción.
- Ningún vendedor demuestra usar autojuego (self-play). Sobre los modelos de servidor de Clash AI no hay información.

### Gaps
- No se conoce con qué datos se entrenó SF-Net (quién jugó esas partidas, cuántas, de qué nivel).
- No se conocen los modelos "Advanced" y "Top".

## 3. Cómo ven el juego y qué latencia tienen

### Takeaway
La mayoría dice leer solo la pantalla. El Clash AI filtrado lee la memoria del juego dentro del emulador, que es una clase distinta de ventaja. Ningún vendedor publica latencias.

### Cited Findings
- ClashAIBot: "el bot solo ve la pantalla". Reconoce arena, 4 cartas en mano, barra de elixir, torres y tropas de ambos lados. Toca o arrastra y repite el ciclo muchas veces por segundo. Sin cifras. — [clashaibot.com/how-it-works](https://clashaibot.com/how-it-works/)
- ATLAS: solo la pantalla del emulador, sin archivos ni memoria. Hay que reiniciar si se cambia el tamaño de la ventana. — [clashcheats.com](https://clashcheats.com/clash-royale-bot)
- crbot: reconocimiento de imagen. — [clashbotu.com](https://clashbotu.com/en/clash-royale-bot/)
- Clash AI filtrado: programas con root dentro de MuMu leen la memoria del juego (estado de batalla, mazo, interfaz, ID) y otro crea una pantalla táctil virtual. — [README de clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked)
- Las únicas cifras de latencia que encontré son de un proyecto gratuito que usa la política SFNet, no de un vendedor. Primera decisión 224 ms → 2 ms al precalentar el proceso, inferencia 37 → 32 ms en CPU con 4 hilos, turnos perdidos 34 → 15, error de colocación 0,0 casillas. En 15 partidas hizo 10-4-1 y el autor avisa de que eso no prueba nada. — [btwN1/ClashRoyale-AI](https://raw.githubusercontent.com/btwN1/ClashRoyale-AI/main/README.md)

### Inferences
- Un bot que lee memoria recibe el estado exacto. Un proyecto que lee la pantalla no puede esperar el mismo nivel solo copiando la arquitectura: sus datos de entrada tendrán errores y huecos.
- Con esas cifras, la red no es el cuello de botella (decenas de ms en CPU). En un bot de pantalla pesarán más la captura, la detección y el arranque en frío.

### Gaps
- No encontré cuánto tarda ningún producto de pago desde que aparece una tropa hasta que responde.
- El README de la filtración no dice cada cuánto decide el bot ni cómo maneja el retraso.
- clashbot.cc no dice si lee pantalla o memoria.

## 4. Reputación: estafas, malware, baneos

### Takeaway
Todos los vendedores reconocen que automatizar va contra las reglas y puede acabar en baneo. En noviembre de 2026 Supercell anunció que había localizado al creador de una herramienta de trampas con IA y lo incorporó a su equipo anticheat.

### Cited Findings
- Publicación oficial (21-11-2026): el creador de la herramienta de IA "ha sido atrapado" y aceptó unirse al equipo de Clash Royale. — [X oficial de Clash Royale](https://x.com/ClashRoyale/status/2124217731385881050)
- El 20-11 llamaron a las trampas con IA un "delito real". No hay cifras de baneos, ni nombre del creador, ni del programa. Los métodos declarados son controles automáticos más moderación humana, revisión de tablas de líderes y de clasificados a torneos, y avisos de la comunidad. — [timesaver.gg](https://timesaver.gg/blog/clash-royale-ai-cheating)
- Jugadores dijeron que una cuenta de IA llamada "Clasher" llegó al número 1 mundial. Supercell no confirmó que esté relacionada con el creador. — [TDGN](https://thedailygame.news/story/2026-11-22-clash-royale-hires-the-creator-of-its-most-advanced-ai-cheating-tool-to--8123d19d)
- Campaña "Snitch to Get Rich": premia los avisos que terminan en baneo. La página leída no da número de baneados. Un resumen de búsqueda decía 465, cifra que no pude confirmar. — [royale-snitches.supercell.com](https://royale-snitches.supercell.com/)
- ScamAdviser da a clashbot.cc puntuación 0 ("probablemente insegura"): dominio registrado el 22-11-2026, poco tráfico, cripto, sin reseñas. Mide la reputación del dominio, no analiza malware. — [ScamAdviser](https://www.scamadviser.com/check-website/clashbot.cc)
- Sobre el cliente de clashais.com, el autor del análisis dice no haber hallado malware, pero solo con análisis estático (nunca ejecutó el EXE). El EXE no está firmado, el servidor puede entregar un núcleo distinto en cada arranque y hay un actualizador inactivo que un núcleo futuro podría activar. — [README de clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked)
- Clash AI advierte contra webs falsas de "IA gratis", APK y generadores de gemas. Es un vendedor hablando de su competencia. — [clashbot.cc, comparativa](https://clashbot.cc/guides/best-clash-royale-bot/)

### Inferences
- El riesgo de baneo es real y subió desde noviembre de 2026. Que un vendedor diga leer solo la pantalla no lo hace seguro.
- Cualquier programa de pago de este tipo es código cerrado que corre con root o permisos de accesibilidad. No es recomendable instalarlo.

### Gaps
- No encontré informes independientes de malware ni reseñas fiables de usuarios de ningún producto.
- No encontré datos de cuántas cuentas que usan estos productos fueron baneadas.

## 5. La afirmación de que SF-Net "imita un bot comercial filtrado"

### Takeaway
Según lo publicado, SF-Net no es una imitación aparte: es el nombre del modelo que venía dentro del propio Clash AI (clashais.com) en su modo gratis. "Imitación" se refiere a cómo se entrenó (`il`), no a que copie otro bot.

### Cited Findings
- El README identifica el producto como "Clash AI" (lanzador `Clash AI.exe`, API en api.clashais.com, núcleo 2026.11.29.0402). El modelo del modo gratis aparece como `sf-net-v1`, clase `SFNet`. — [README de clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked)
- Funcionamiento descrito: un lanzador prepara Python; un cargador valida la clave, descarga el núcleo en cada arranque, verifica la firma Ed25519, lo descifra y lo ejecuta en memoria; el núcleo maneja MuMu y adb. El modo gratis juega en local y el de pago puede jugar en la nube (`/play`). El código del modo de pago y del servidor no era legible. El repositorio redistribuye binarios del vendedor, el modelo y código obtenido por ingeniería inversa. — [README de clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked)
- Otro proyecto lista "SF-Net (Clash AI)": incluye su código "con el acuerdo de su autor" (no cubierto por la licencia MIT) y no publica el modelo a petición de ese autor. — [Light-Probe](https://github.com/ofthevalley/Light-Probe-Clash-Royale-AI)
- btwN1/ClashRoyale-AI usa una "política SFNet" local y dice que no incluye el producto de pago de Clash AI, sus pesos ni código filtrado, y que la política gratis es más débil por diseño del vendedor. — [btwN1/ClashRoyale-AI](https://github.com/btwN1/ClashRoyale-AI), [NOTICE.md](https://raw.githubusercontent.com/btwN1/ClashRoyale-AI/main/NOTICE.md)

### Inferences
- SF-Net está diseñada para recibir el estado leído de memoria (11 grupos de datos). Usarla en un bot de pantalla exigiría reconstruir esos datos y rendiría peor.
- Su situación de derechos es dudosa (filtración). No conviene meter esos pesos ni ese código en un proyecto propio. Sí es razonable aprender de la forma general descrita.

### Gaps
- No encontré ningún texto que diga que SF-Net fue entrenada imitando a otro bot comercial. Si alguien lo afirma, falta la fuente.
- El README da el número de datos por grupo, pero no sus nombres.
- No descargué ni abrí archivos del repositorio.

## 6. Lecciones técnicas para un proyecto abierto que lee la pantalla

### Takeaway
La fuente más útil es una nota técnica pública del equipo de Clash AI (8-12-2026) sobre jugar desde la pantalla: resolución fija, detector más plantillas, memoria corta, cuenta de elixir y ciclo del rival, y un híbrido de modelo y reglas. Es teoría publicada por un vendedor, no una prueba de que su producto lo haga.

### Cited Findings

Percepción ([nota técnica](https://clashais.github.io/blog/how-an-ai-plays-clash-royale/)):
- Resolución fija: un detector entrenado a un tamaño falla en otro. Clash AI usa 900×2000 a 300 DPI y BuildABot prueba 720×1280 a 240 DPI.
- Tropas y edificios con detector de objetos (YOLOv8). Vida y reloj con OCR o plantillas de dígitos. Mano y elixir en posiciones fijas con comparación de plantillas.
- Referencias abiertas: KataCR (dos YOLOv8, unas 150 clases, PaddleOCR y un clasificador ResNet, con datos públicos) y Wu et al. (arXiv 2504.04783), que generan imágenes etiquetadas por programa.
- Por unidad guarda tipo, bando, posición y vida, con memoria corta para que un fallo de detección no la borre.
- Las cartas nuevas, evoluciones y efectos de cada temporada rompen los detectores.

Elixir y ciclo del rival ([nota técnica](https://clashais.github.io/blog/how-an-ai-plays-clash-royale/)):
- Elixir rival = min(10, 5 + generado − gastado en cartas vistas). Ritmos: 1 cada 2,8 s, 1 cada 1,4 s pasados dos minutos y 1 cada ~0,9 s en el último minuto de la prórroga. Lo generado con la barra llena se pierde. Conviene guardar un rango y no un número, porque las cartas no detectadas inflan la cuenta.
- Ciclo: una carta jugada tarda en volver y eso descarta cartas de la mano rival. Tras ver 8, el mazo es conocido. Mejor versión con probabilidades que con sí/no.

Decisión, colocación, defensa y tiempos:
- "Esperar" es una acción. Híbrido: el modelo propone y reglas duras vetan jugadas imposibles o gastar el último elixir antes de un empuje. Se entrena con repeticiones y simulador porque las partidas reales son lentas. — [nota técnica](https://clashais.github.io/blog/how-an-ai-plays-clash-royale/)
- Muchas jugadas dependen de una o dos casillas (atraer una tropa al centro, colocar un edificio para desviar un tanque). Un fotograma de hace unos cientos de ms ya describe una batalla que cambió. — [nota técnica](https://clashais.github.io/blog/how-an-ai-plays-clash-royale/)
- La política SFNet puntúa solo pares legales de carta y casilla. Precalentar el proceso y medir turnos perdidos y casilla pedida contra casilla real dio mejoras medibles. — [btwN1](https://raw.githubusercontent.com/btwN1/ClashRoyale-AI/main/README.md)
- Estilos de defensa descritos: equilibrado (defiende y contraataca con ventaja de elixir), defensivo (guarda elixir, defiende junto a la torre del rey, castiga el exceso del rival). — [clashaibot.com/how-it-works](https://clashaibot.com/how-it-works/)

### Inferences
- Posible error en la nota técnica: dice que una carta no vuelve hasta jugar otras tres. Con 4 en mano y 4 en cola, según las reglas normales del juego, vuelve a la mano tras otras cuatro (tras tres es la "siguiente"). Verificar antes de programarlo. Campeones, evoluciones y Espejo necesitan reglas aparte.
- El elixir rival debe actualizarse paso a paso (tope de 10 en cada paso). Aplicar el min() solo al final de la fórmula daría valores inflados.
- Los momentos de x2 y x3 conviene tomarlos del reloj y del modo de la partida y comprobarlos en el juego, no fijarlos a partir de esa frase.
- Prioridad sugerida: (1) medir el tiempo de pantalla a toque y los turnos perdidos; (2) detector fiable con memoria de unidades; (3) elixir y ciclo del rival como entradas del modelo; (4) modelo con historia corta, "esperar" y máscara de jugadas legales; (5) pocas reglas de veto.
- Si se entrena con estados perfectos (simulador) y se juega con estados de pantalla, hay que meter en el entrenamiento los mismos errores que comete el detector.
- Para comparar versiones hacen falta muchas más de 15 partidas.

### Gaps
- Ningún vendedor publica precisión de su detector, error de su cuenta de elixir ni métodos de colocación o defensa con detalle.
- No verifiqué en una fuente oficial los ritmos de elixir.
- No abrí KataCR ni el artículo de Wu et al. (les corresponde a quienes investigan el código abierto).
