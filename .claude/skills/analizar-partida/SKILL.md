---
name: analizar-partida
description: Analiza una partida grabada del bot de Clash Royale en pocas líneas y encuentra la causa de un fallo. Úsala cuando el vigilante avise de una partida nueva o cuando el dueño cuente algo raro ("tiró flechas lejos", "se quedó quieto", "perdió la torre").
---

# Analizar una partida

`$py = "C:\ClashAI\.venv\Scripts\python.exe"; $env:PYTHONUTF8=1`. Nunca leas enteros `miradas.jsonl` ni `registro.txt`.

0. `& $py -m evaluacion.revisa C:\ClashAI\partidas\FECHA`: busca sola los fallos conocidos (10 líneas, "bien" o "MIRAR" con el momento). Con `--guarda` la deja
   en `resultados/grabadas`, sin fotos, para la nube.
   `cerebro` en `mazo.json` dice quién jugó: `consejo` o `especialista` (Hog 2.6). Para mandarla a la nube con fotos: `& $py -m juego.grabar`, en
   `C:\ClashAI`, deja un .zip de menos de 3 MB que el dueño sube al chat (nunca a git: sale su nombre).
1. `& $py -m evaluacion.resumen C:\ClashAI\partidas\FECHA`: unas 40 líneas.
2. **Primero, si el fallo es de ver y no de decidir.** Casi todo lo grave ha sido eso:
   - `fallos` con `mazo` alto: una carta mal leída bloquea un hueco de la mano.
   - Pausas de más de 2 s en plena partida: se cortó la imagen. En `registro.txt`, busca esa hora y `not found` (cable USB).
   - Una carta más de 100 s en la mano, o `None` mucho rato.
   - Vidas de torres que no cuadran con la foto. `torres al final {}`: no se leyó ninguna.
   - `error` distinto de `None`.
3. Para un momento: `--desde 2:10 --hasta 1:50`, y con `--fotos` una imagen en la carpeta temporal. Compara lo leído con lo que se ve.
4. Para saber si algo leído mal causó una jugada, repítela con y sin ese dato: `evaluacion.repasar.repasa(mazo, miradas)`, con
   `KATA`, `MASTERMIND` y `BABAAINI` apuntando a `C:\ClashAI`. Tarda 1 minuto y le
   quita procesador al bot: **solo cuando no esté jugando**. No es la misma partida, solo un indicio: dilo así.
5. **¿Amistosa?** Torres de nivel 11 en los dos lados y el nombre del dueño arriba. Solo esas van en `resultados/amistosas.csv`, y quién ganó lo
   dice el dueño. Las demás son contra desconocidos.
6. Al dueño: qué hizo bien, qué falló y en qué momento, en pocas líneas. Lo nuevo, a "Hallazgos del PC" de `docs/RELEVO.md`. Nombres de otros
   jugadores y fotos, nunca al repositorio.

Un fallo pequeño de Python se arregla aquí con su prueba (`pruebas\pasar.ps1`). Lo que cambie cómo decide, `espejo/` o medir, a la nube.
