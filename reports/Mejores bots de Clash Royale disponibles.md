# Dos redes gratuitas empatan en cabeza

Los dos mejores bots de Clash Royale que se pueden descargar hoy, 30 de diciembre de 2026, son **CRYPtonite v0.6** y **Mastermind v1**. En nuestro simulador empatan: **101 a 99 en 200 partidas** ([torneo propio](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/torneo_propio.md)). Para un bot que juega amistosas leyendo la pantalla conviene **Mastermind v1 como motor principal**. No es porque gane más, sino porque encaja mejor: aprendió con cartas de nivel 11, el de las amistosas, y, según su autor, no pide nada que un jugador no pueda ver. CRYPtonite v0.6 es el mejor candidato a segunda opinión, pero falta medir bien esa pareja. **Ninguna de estas comparaciones se ha hecho contra personas ni en el juego real**: son bots contra bots en un simulador. Los bots de pago publican precios y promesas, pero ninguno enseña un porcentaje de victorias comprobado por otros. Y todos los bots, también los gratuitos, van contra las reglas de Supercell y pueden costar la cuenta.

## CRYPtonite y Mastermind van primeros, y los demás quedan lejos

Un bot moderno lleva dentro una **red neuronal**: un programa que aprendió a jugar viendo o jugando muchas partidas. "Red publicada" quiere decir que su autor deja descargarla. Para comparar redes se usa un **simulador**, que es una copia del juego sin gráficos donde caben miles de partidas.

La mejor comparación pública es TowerBench. Enfrenta a los bots entre sí con 20 mazos y les pone una puntuación. Esa puntuación solo sirve dentro de su tabla: la propia página dice que no tiene significado en el juego real y que no enfrenta a los bots con personas ([preguntas de TowerBench](https://ofthevalley.cc/towerbench/faq.html)). El código de la página también trae un cartel apagado que dice "PREVIEW. Not real results" ("vista previa, resultados que no son reales"). El navegador no lo muestra y parece una pieza de plantilla, pero no hemos podido repetir sus partidas para comprobar las cifras. Por eso pesan más las nuestras.

| Bot | Puntos | Partidas ganadas | ¿Se puede bajar hoy? | Permiso de uso |
| --- | --- | --- | --- | --- |
| CRYPtonite v0.6 | sin medir (salió hoy) | sin medir | Sí | Gratis, sin uso comercial |
| CRYPtonite v0.5 | **1812** | 80,7 % | Sí | Gratis, sin uso comercial |
| Mastermind v1 | **1760** | 77,7 % | Sí | Libre; si se reparte o se ofrece por internet, hay que compartir el código |
| Ss-babaaini | 1697 | 71,9 % | No, retirado | Gratis, sin uso comercial |
| Kylmaro | 1346 | 60,4 % | No, su página ya no está | Libre |
| RoyaleFish v275 | 1104 | 47,0 % | Sí | Libre |
| FirstLight (Everlight) | 1047 | 46,0 % | Sí | Libre |

Tabla resumida: la completa tiene 16 bots. Puntos, porcentajes y permisos: [tabla de TowerBench](https://ofthevalley.cc/towerbench/), 29 de diciembre. Fecha de la v0.6: [ficha de CRYPtonite](https://huggingface.co/crip-torium/CRYPtonite). Qué se puede bajar: [notas de repositorios](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/repositorios.md).

El salto grande está después del tercero: **más de 350 puntos**. Entre los dos primeros la distancia es pequeña. En duelo directo, CRYPtonite v0.5 le gana a Mastermind el 57 % de las veces ([datos de TowerBench](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)). Además depende del mazo: CRYPtonite v0.5 va primero en 13 de los 20, Mastermind en 6 y Ss-babaaini en 1 ([tabla de TowerBench](https://ofthevalley.cc/towerbench/)).

Nuestras partidas son la prueba más fuerte que tenemos, porque usan el mismo código que juega de verdad. Se juegan por parejas con los lados cambiados. El simulador también imita los fallos de la pantalla: esconde una de cada diez tropas y enseña la partida con retraso ([programa de medida](../evaluacion/variado.py)). El **margen** dice entre qué valores está casi seguro el resultado verdadero. Si incluye el 50 %, no se puede decir quién es mejor.

| Enfrentamiento | Resultado | % del primero | Margen |
| --- | --- | --- | --- |
| CRYPtonite v0.6 contra Mastermind v1, mazos variados | 101-99 | 50,5 % | 44-57 % |
| Los mismos, los dos con un mazo de Megacaballero | 60-60 | 50 % | 41-59 % |
| CRYPtonite v0.6 contra CR-Kata, mazos variados | **83-17** | 83 % | 74-89 % |
| GolemSmash v3 contra Mastermind v1 (parado pronto) | 10-9 | 53 % | 32-73 % |
| Mastermind + CRYPtonite contra Mastermind solo (parado pronto) | 10-5 | 67 % | 42-85 % |

Resultados: [torneo propio](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/torneo_propio.md). Los márgenes de las dos últimas filas están calculados aquí con la misma fórmula.

La tabla deja dos cosas claras. CRYPtonite y Mastermind están igualados: sumando sus dos series, **161 a 159**. Y CRYPtonite supera con claridad a CR-Kata, una red anterior que guardamos de reserva. Las dos últimas filas no demuestran nada, porque son muy pocas partidas. Nuestro empate no contradice a TowerBench: su 57 % cabe justo en el borde de nuestro margen, y allí jugaba la v0.5, con otros mazos.

La búsqueda cubrió GitHub, Hugging Face, ModelScope, Kaggle y páginas en chino, japonés, coreano, ruso y otros idiomas. En ModelScope y Kaggle no había ninguna red que juegue ([notas de redes](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/redes_y_papers.md)). Lo más activo está en chino. No se pudo mirar dentro de los grupos cerrados de Discord, ni a fondo en webs chinas como Gitee o Zhihu ([notas de otros idiomas](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/otros_idiomas_y_foros.md)). Puede existir algo mejor que no sea público.

## Por dentro, tres redes son de fiar y una cuarta trae respuestas guardadas

"De fiar" son dos preguntas distintas. La primera: ¿puede dañar el ordenador? La segunda: ¿juega tan bien como parece?

| Bot | Qué se encontró al revisarlo | Conclusión |
| --- | --- | --- |
| Mastermind v1 | La red se abre en modo seguro. No se vio que su código se conecte a internet ni lance otros programas | De fiar |
| CRYPtonite v0.6 | Es un archivo de datos, sin programa propio. Su autor no explica cómo la entrenó | De fiar para usarla; no se sabe cómo se hizo |
| GolemSmash v2 | Archivo de datos, licencia muy libre. Además dice si cree que va ganando | De fiar, pero es especialista en Gólem |
| GolemSmash v3 | Son dos redes en una, con 17 mazos rivales guardados | Segura, pero su nivel real es dudoso |
| SF-Net | Sale de un bot de pago filtrado | Descartada |
| Light AI y ZClash | Leen los datos internos del juego (su memoria), no la pantalla | Descartados |

Fuentes: [torneo propio](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/torneo_propio.md), [notas de repositorios](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/repositorios.md) y [código de Mastermind](https://github.com/Mr-Badass2/mastermind-v1). La revisión de Mastermind fue rápida: se buscaron órdenes peligrosas en sus archivos, no se leyó línea por línea. En las redes se miró su estructura, sin ejecutar código de sus autores.

**GolemSmash v3 necesita una explicación.** Lleva una lista de 17 mazos. Cuando reconoce el del rival, cambia de una red a otra. La ficha del autor no lo cuenta. Tres de esos mazos son iguales, carta por carta, a los del examen de TowerBench ([notas de redes](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/redes_y_papers.md)). Es como un alumno que ya conoce algunas preguntas. No es un virus, pero sus buenas notas pueden no repetirse contra otros mazos.

**CRYPtonite se fija mucho en el elixir del rival.** Si cree que el rival está a 0, tira carta en el 46 % de las miradas. Con el rival a 4, en el 22 %. Con el rival a 8, solo en el 7 %. Aun así aguanta bien los errores: equivocarse en 1 de elixir cambia el 3 % de sus decisiones, y equivocarse en 2, el 6 % ([torneo propio](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/torneo_propio.md)). Nuestra cuenta del elixir rival falla justo por 1 o 2 ([notas del proyecto](../CLAUDE.md)). Hay un riesgo que vigilar. El bot no ve los hechizos del rival, así que cree que conserva ese elixir. Con CRYPtonite, eso debería volverlo más tímido. Es una deducción nuestra, no algo medido.

Queda una lección práctica: **las redes desaparecen**. Ss-babaaini, que era la mitad de nuestra pareja de cerebros, se podía bajar el 29 de diciembre y el 30 ya no ([notas de repositorios](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/repositorios.md)). Conviene guardar una copia de lo que se elija, con su licencia.

## Mastermind encaja mejor con un bot que mira la pantalla

Con la fuerza empatada, deciden los detalles. Cuatro favorecen a Mastermind.

El primero es el **nivel de las cartas**. Mastermind aprendió con todo a nivel 11 ([ficha de Mastermind](https://github.com/Mr-Badass2/mastermind-v1)), que es el de las amistosas ([notas del proyecto](../CLAUDE.md)). CRYPtonite aprendió con cartas y torres a nivel 16 ([ficha de CRYPtonite](https://huggingface.co/crip-torium/CRYPtonite)). Hay que convertirle los números antes de preguntarle.

El segundo son **los datos que pide**. Mastermind declara que solo usa información que el jugador puede ver ([ficha de Mastermind](https://github.com/Mr-Badass2/mastermind-v1)). El autor de CRYPtonite avisa de que la suya lee también la cola de tus próximas cartas y los tiempos exactos de ataque de cada tropa, cosas que una persona no ve directamente en la pantalla ([ficha de CRYPtonite](https://huggingface.co/crip-torium/CRYPtonite)). Un bot de pantalla tiene que calcularlas o suponerlas.

El tercero es la **velocidad**: unas 33 milésimas de segundo por decisión, frente a 55 ([torneo propio](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/torneo_propio.md)). Pesa poco, porque una carta tarda alrededor de un segundo en caer ([cr-rl](https://github.com/Superbaaaaber/cr-rl-public)). El cuarto es el **permiso**: el de Mastermind no prohíbe ningún uso, solo obliga a compartir el código si se reparte o se ofrece por internet. El de CRYPtonite prohíbe ganar dinero con él. Para un proyecto privado y gratuito valen los dos.

También hay argumentos en contra. CRYPtonite v0.5 va por delante en TowerBench, y su archivo no trae ningún programa que ejecutar. Además, sus desventajas no se notaron en nuestro simulador: empató incluso con la visión estropeada a propósito. Por eso esto es un desempate, no una victoria.

**¿Y usar las dos a la vez?** La idea es que cada una puntúe las jugadas y se haga la media. El 10-5 es una buena señal, pero no basta. La pareja anterior, Mastermind con Ss-babaaini, tampoco demostró ser mejor que Mastermind solo: quedó 60-60 en una serie, con un fallo ya corregido, y 66-54 en otra, con margen de 46 a 64 % ([resultados del simulador](../resultados/simulador.md)). La recomendación queda así. Mastermind v1 manda. CRYPtonite v0.6 ocupa el sitio libre a prueba. Hay que medir la pareja en unas **400 partidas**: con esa cantidad, el margen baja a unos 5 puntos por lado. Si el margen entero no queda por encima del 50 %, se juega con Mastermind solo. GolemSmash v2, la red de la que salió Ss-babaaini, queda de reserva: es la de licencia más libre, pero no la hemos medido.

Hay algo más importante que elegir entre estas dos: **leer mejor la pantalla da más que cambiar de cerebro**. Con el mismo cerebro en los dos lados, el que confundía menos nombres de tropas ganó **42 a 18**: un 70 %, con margen de 57 a 80. El que no daba por caída una torre que seguía en pie ganó 40 a 20: un 67 %, con margen de 54 a 77. El mazo también pesa mucho. Contra los mismos rivales, un mazo de Barril de duendes ganó 84 de 100 (margen de 76 a 90) y el de Megacaballero, 43 de 100 (margen de 34 a 53) ([resultados del simulador](../resultados/simulador.md)). Son pruebas con la pareja anterior, también en el simulador, y esos dos fallos ya se corrigieron en parte. Sirven para ver cuánto cuesta cada error que quede. Hay además un lector de tropas nuevo y libre, sin cifras de acierto publicadas ([PBatch23888](https://huggingface.co/PBatch23888/clashroyale)). Merece una prueba con fotos propias.

## Contra personas solo hay afirmaciones, no pruebas

No encontramos ningún estudio publicado que mida cuánto gana un bot de Clash Royale contra personas. El trabajo más conocido que juega mirando la pantalla venció a los rivales automáticos del propio juego, no a jugadores ([Wu y otros](https://arxiv.org/abs/2504.04783)). Un trabajo de clase cuenta cinco victorias contra personas, pero en la primera arena ([ReyRiordan](https://github.com/ReyRiordan/Clash-Royale-Agent)).

**FirstLight** es la afirmación más comprobable. Su autor cuenta que su bot de Montapuercos llevó una cuenta al Salón de la Fama ([vídeo en Bilibili](https://www.bilibili.com/video/BV17Zb46JE9h/)). El código es público, pero él mismo dice que ese resultado no salió de una prueba controlada ([historial de FirstLight](https://github.com/Jaasssoooonnnnn/FirstLight_CR/blob/main/docs/training_history.md)). No conviene usar su forma de jugar en vivo: necesita la aplicación modificada de un servidor privado ([FirstLight](https://github.com/Jaasssoooonnnnn/FirstLight_CR)).

**El proyecto chino de yinglilikz** enseña las cifras más altas: un desafío de 12 a 0 y el puesto 51 del servidor chino. Son capturas con los nombres borrosos, y el código completo no es público ([yinglilikz](https://github.com/yinglilikz/clash-royale-ai-showcase)). Su idea sí interesa: antes de tirar, imagina entre 12 y 18 segundos de partida para varias jugadas y elige la mejor. Dice que así gana el 87,5 % contra su propia versión sin esa ayuda. Es un dato suyo, sin comprobar.

**"Clasher"** es la cuenta que, según muchos jugadores, llegó al número 1 mundial manejada por una IA. Supercell anunció el 21 de noviembre que el creador de una herramienta de trampas había sido atrapado y trabajaría con ellos ([Supercell en X](https://x.com/ClashRoyale/status/2124217731385881050)). No confirmó que tuviera relación con esa cuenta ([The Daily Game News](https://thedailygame.news/story/2026-11-22-clash-royale-hires-the-creator-of-its-most-advanced-ai-cheating-tool-to--8123d19d)). Eso sugiere que hay bots privados muy fuertes, pero no se sabe cómo funcionan.

Las reglas son claras. Supercell incluye los bots entre los programas prohibidos y la sanción es el **cierre permanente de la cuenta** ([reglas de Supercell](https://supercell.com/en/safe-and-fair-play/)). La norma no hace una excepción para las amistosas. También vale para un bot propio y gratuito.

## Los bots de pago cuentan cómo miran, no cuánto ganan

| Producto | Precio | Cómo dice que ve | Cómo dice que decide |
| --- | --- | --- | --- |
| [Clash AI (clashbot.cc)](https://clashbot.cc/) | 29,99 dólares por semana | No lo aclara | "IA" en sus servidores |
| [Clash AI (clashais.com)](https://clashais-web.pages.dev/) | Versión gratis y otra de pago | No lo aclara | La gratis, en tu ordenador; la buena, en su servidor |
| [ClashAIBot](https://clashaibot.com/how-it-works/) | 14,99 dólares por semana | Solo la pantalla | Una "IA" puntúa cada jugada y también esperar |
| [crbot](https://clashbotu.com/en/clash-royale-bot/) | 24,99 dólares al mes | Solo la pantalla | Reglas escritas a mano |
| [ATLAS](https://clashcheats.com/clash-royale-bot) | Desde 9,99 euros; sale el 15 de enero de 2027 | Solo la pantalla | Cuenta el elixir y las cartas del rival |

Lo que más se repite es lo que falta: **ninguno publica un porcentaje de victorias comprobado**. Clash AI enseña logros enviados por compradores y avisa de que no son resultados típicos ([clashbot.cc](https://clashbot.cc/)). ClashAIBot dice que no garantiza victorias ([ClashAIBot](https://clashaibot.com/how-it-works/)). ATLAS reconoce que no publica su porcentaje ([ATLAS](https://clashcheats.com/clash-royale-bot)). Las dos webs llamadas "Clash AI" no se reconocen: una asegura que la otra no es suya ([clashbot.cc](https://clashbot.cc/about/)).

La única mirada por dentro viene de una filtración de Clash AI, la de clashais.com. Según quien la analizó, su modelo gratuito aprendió imitando partidas y **lee la memoria del juego**, no la pantalla ([notas sobre bots de pago](../research_notes/Mejores%20bots%20de%20Clash%20Royale%20disponibles/de_pago.md)). No se enlaza ese material a propósito, y no debe usarse. Ese modelo es SF-Net, y en TowerBench sacó 1052 puntos ([TowerBench](https://ofthevalley.cc/towerbench/)). **Las redes gratuitas de cabeza le sacan más de 700 puntos.** De la versión de pago, que corre en su servidor, no se sabe nada.

Lo más útil que ha publicado un vendedor es un artículo del equipo de Clash AI sobre cómo jugar mirando la pantalla ([artículo de Clash AI](https://clashais.github.io/blog/how-an-ai-plays-clash-royale/)). Da cinco consejos sensatos: usar siempre el mismo tamaño de imagen; recordar cada tropa un momento aunque deje de verse; llevar la cuenta del elixir rival como un rango y no como un número exacto; tratar "esperar" como una jugada más; y poner unas pocas reglas que veten disparates.

No hay que copiarlo a ciegas. Dice que la partida empieza con 5 de elixir, y según nuestras notas las partidas reales empiezan con 6 ([notas del proyecto](../CLAUDE.md)). También dice que una carta vuelve a la mano tras jugar otras tres. Con ocho cartas y cuatro en la mano, salen cuatro.

Ninguno de estos productos es recomendable. Son programas cerrados, varios se pagan solo en criptomonedas y a algunos hay que darles permisos muy amplios. No aportan nada demostrado que no tengan ya las redes gratuitas.

## Conclusión

Lo mejor que se puede descargar ya no cuesta dinero, y elegir cerebro ha dejado de ser el problema principal. Las dos redes de cabeza empatan. Los fallos al leer la pantalla y la elección del mazo mueven los resultados mucho más. El próximo esfuerzo rinde más ahí que buscando otra red.

La pregunta grande sigue abierta: nadie, tampoco nosotros, sabe cuánto valen estas redes contra una persona. Solo se responde anotando muchas amistosas, con el mismo mazo y sin cambiar el bot a mitad de la cuenta. Las pocas anotadas hasta ahora se jugaron con la pareja anterior y no sirven para comparar redes.
