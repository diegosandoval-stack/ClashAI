---
name: tanda
description: El dueño va a jugar varias partidas seguidas y un agente revisa y corrige cada una al terminar. Úsala con "/tanda 10" o cuando diga "voy a jugar 10 partidas", "corrige cada partida" o "que un agente vaya mirando".
---

# Una tanda de partidas, un agente por partida

Tú solo repartes: no analices tú las partidas. Así la conversación no crece y gasta poco.

1. Haz los pasos 1 a 3 de la skill `empezar` (actualizar, `RELEVO.md`, ¿bot al día?). Si el bot es viejo, que lo reinicie **antes** de la primera.
2. Pregunta una sola vez: "¿Subo los arreglos según salgan, o los junto y te pregunto al final?". Sin un sí, no se sube nada hasta el final.
3. Pon el vigilante en segundo plano (paso 4 de `empezar`) y dile que ya puede jugar.
4. Cada vez que avise:
   a. Vuelve a poner el vigilante enseguida.
   b. `& $py -m evaluacion.revisa C:\ClashAI\partidas\FECHA --guarda`. No gasta: busca los fallos conocidos y deja la partida, sin fotos, para la nube.
   c. Lanza **un** agente en segundo plano (herramienta Agent, `model: "sonnet"`) con el encargo de abajo. De uno en uno: si el anterior no ha acabado,
      espera, que tocarían los mismos archivos. Si todo sale "bien" y el dueño no se queja de nada, no hace falta agente: dilo y ya.
   d. Al acabar el agente, cuéntale al dueño en dos líneas qué pasó y qué se arregló.
5. Un arreglo entra en el bot cuando está subido a la rama y el dueño lo para y vuelve a mandar `C:\ClashAI\bot.ps1 jugar`. No le hagas reiniciar tras cada partida: cada 3 o 4, o si el
   fallo es grave. Nunca en plena partida.
6. Al llegar al número pedido o cuando diga "ya": una tabla corta con las partidas, quién ganó (lo dice él), los fallos que se repiten y lo
   arreglado. Después, la skill `cerrar-sesion`.

## Encargo para cada agente

> Partida `C:\ClashAI\partidas\FECHA` de ClashAI. Lee `.claude/skills/analizar-partida/SKILL.md` y nada más de documentación. La revisión automática dice:
> [pega sus líneas "MIRAR"]. El dueño dice: [lo que haya contado, o "nada"].
> Busca la causa de cada una con `evaluacion.resumen` en ese momento del reloj. Si es un fallo pequeño de Python (ver la pantalla, la mano, el reloj, las
> torres, tocar), arréglalo con su prueba y pasa solo esa prueba. **No cambies cómo decide** (`juego/consejo.py`, `juego/remate.py`, los ajustes) ni `espejo/`:
> una partida no demuestra nada; apúntalo en "Encargos para la nube" de `docs/RELEVO.md` con la fecha, el momento y el dato. Si el fallo ya está apuntado,
> suma uno a la cuenta. No subas nada a git, no reinicies el bot y no uses el procesador para nada pesado si hay otra partida en marcha.
> Contesta en 6 líneas como mucho: qué pasó, por qué, qué arreglaste (archivo y prueba) y qué queda.

## Lo que no se hace

- Cambiar la forma de jugar porque perdió una partida. Solo se corrigen fallos; lo demás se mide en la nube.
- Dos agentes a la vez, o las pruebas enteras mientras juega.
