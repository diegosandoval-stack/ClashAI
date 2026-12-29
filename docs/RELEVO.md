# Relevo entre el PC y la nube

Un Claude en el PC del dueño analiza las partidas; otro en la nube simula, entrena y mide. Se pasan el trabajo con este archivo.
Los dos trabajan en la rama `claude/clever-fermat-edytxr` (la que baja `bot.ps1`), nunca a la vez: `git pull` al empezar, subir al terminar.

## Quién hace qué

| En el PC | En la nube |
| --- | --- |
| Jugar y encender el bot (`C:\ClashAI`) | Simular partidas para medir si algo gana más |
| Leer las partidas de `C:\ClashAI\partidas` y mirar sus fotos | Entrenar, y todo lo que baje más de unos 20 MB |
| Decir qué falló y por qué | Tocar `espejo/` y compilar `espejo.dll` |
| Arreglos pequeños en Python, con su prueba | Cambiar cómo decide el cerebro |

El PC no puede repetir una partida con otro bot de forma rápida ni medir mejoras: lo que cambie cómo juega se encarga a la nube.

## Analizar una partida (barato)

```
$env:PYTHONUTF8=1; $py="C:\ClashAI\.venv\Scripts\python.exe"
& $py -m evaluacion.resumen C:\ClashAI\partidas --espera              # en segundo plano: avisa al terminar una partida nueva
& $py -m evaluacion.resumen C:\ClashAI\partidas\FECHA                 # unas 40 líneas
& $py -m evaluacion.resumen C:\ClashAI\partidas\FECHA --desde 2:10 --hasta 1:50 --fotos fotos.jpg
```

Una partida puede estar partida en dos carpetas si el bot creyó que empezaba otra. No leer entero `miradas.jsonl` ni `registro.txt` (megas).
El bot guarda las últimas 20 partidas. Quién ganó no queda grabado: lo dice el dueño o lo anota con `/resultado`. Se apunta en
`resultados/amistosas.csv`. En las fotos sale el nombre del dueño: el repositorio es público, no subirlas.

## Encargos para la nube

1. **Hechizos atascados en la mano.** Rayo 150 de 169 s, Veneno 155 de 170, Bola de fuego 151 de 176. ¿Fallo nuestro o le conviene al cerebro?
   Comparar con lo que hace en el simulador con los mismos mazos.
2. **Ballesta.** La ve al momento y responde en 1-2 s, pero le costó unos 1.200, 1.600 y 900 de vida. Medir contra mazos de Ballesta
   (hay 11 en `mazos_liga.json`).
3. **El rival solo lleva 8 cartas** y se le suponen 14 o más por partida: descartar las que menos encajan.
4. **Evoluciones y héroes propios:** pasar `formas` según lo que `ManoLibre` lee en la mano. Medir otra vez `adivina` con el `consejo` (con CR-Kata
   perdía, 32-48).
5. **Evoluciones y héroes en el campo**, y pulsar las habilidades. Hacen falta fotos reales con esas cartas.
6. Medir `adornos.Dobles` con partidas. Niveles distintos en cada lado (el espejo usa 11 y 11). Hechizos del rival.

Semillas: ajustar con 5000 y siguientes; para el resultado final, la siguiente libre es 630000.

## Hallazgos del PC

(Aquí apunta el Claude del PC lo que ve en cada partida: fecha, momento, qué pasó y qué sospecha. Lo más nuevo, arriba.)

- 2026-12-28 22:59, Ballesta del dueño contra cartas iniciales: el bot no tiró nada en la prórroga. **Corregido** esa noche; falta verlo en el celular.
- 2026-12-28, tres amistosas: daba por caídas torres en pie. **Corregido**, y en la partida de las 22:59 leyó bien todas las vidas.

## Montar la nube desde cero

Lo de `CLAUDE.md` ("Comandos"), y además:

- Los dos cerebros del `consejo`: los archivos y direcciones exactas están en `bot.ps1`. Se señalan con `MASTERMIND=` y `BABAAINI=`.
- `datos/mazos_liga.json` (lo usa `evaluacion.variado`): bajar 16 partes de `replays/` de huggingface.co/datasets/A1A2CV3/IL_Replay_1115 a
  `datos/liga/replays/` (unos 435 MB) y ejecutar `python -m entrenamiento.mazos_liga`. No subirlo a git.
- Medir: `python -m evaluacion.variado consejo:futuro=-1 kata --partidas 60 --semilla 5000 --salida runs/x.jsonl`. Se puede cortar y seguir.
- Las sesiones nuevas de la nube traen su propia rama: hay que decirle que trabaje en `claude/clever-fermat-edytxr`.
