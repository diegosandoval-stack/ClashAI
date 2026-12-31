---
name: empezar
description: Pone al día una conversación nueva de ClashAI en el PC del dueño y deja el vigilante de partidas en marcha. Úsala al empezar cualquier conversación, o cuando el dueño diga "sigue", "continúa", "ponte al día" o "voy a jugar".
---

# Empezar una conversación

1. `git status -s` y `git pull --ff-only`. Si hay cambios sin subir, son de la conversación anterior: dilo, no los borres.
2. Lee `docs/RELEVO.md` entero ("Ahora mismo" va primero). `CLAUDE.md` ya está cargado. No leas más hasta necesitarlo.
3. Mira si el bot instalado está al día: compara `C:\ClashAI\juego` con `juego/`, y la hora de encendido del proceso `bot.control` con la
   última subida. Si es más viejo, el dueño tiene que pararlo (tecla P), salir del menú y volver a abrir ClashAI, o mandar
   `powershell -ExecutionPolicy Bypass -File C:\ClashAI\bot.ps1 jugar` (o `jugar hog`). El `C:\Users\diego\bot.ps1` antiguo ya no sirve: pedía Discord.
4. Deja el vigilante en segundo plano:
   `$env:PYTHONUTF8=1; & C:\ClashAI\.venv\Scripts\python.exe -m evaluacion.resumen C:\ClashAI\partidas --espera`
   Recuerda en `runs/partidas_vistas.json` las que ya avisó: lo jugado sin nadie mirando sale una tras otra.
5. Dile en dos o tres líneas en qué punto está todo y si ya puede jugar.

Cuando el vigilante avise, usa `analizar-partida` y vuelve a ponerlo.
