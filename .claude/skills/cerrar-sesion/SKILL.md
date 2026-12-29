---
name: cerrar-sesion
description: Deja ClashAI listo para que otra conversación siga sin perder nada. Úsala al terminar un trabajo, antes de subir cambios, o cuando el dueño diga "cierra", "voy a abrir otra conversación" o "guarda todo".
---

# Cerrar la conversación

1. Pasa `pruebas\pasar.ps1`. Si algo falla, dilo; no subas un bot que no enciende (`test_encender.py`).
2. Pon al día `docs/RELEVO.md`:
   - "Ahora mismo": en qué punto está, qué falta y qué espera respuesta del dueño. Se reescribe, no se acumula. Máximo 12 líneas.
   - "Hallazgos del PC": lo nuevo, arriba, con fecha y hora. Lo corregido se resume en una línea.
   - "Encargos para la nube": por orden de importancia, cada uno con su dato y cómo se sabrá si mejoró.
3. Una regla o un dato que costó descubrir va a `CLAUDE.md`, en una línea o dos. Si algo de allí ya no es verdad, se corrige.
4. `git diff --stat`: sin fotos, sin `.env`, sin nombres de otros jugadores.
5. **Pregunta antes de subir.** Con su sí: `git pull --ff-only`, commit en español y push a `claude/clever-fermat-edytxr`. Recuérdale reiniciar el bot.
