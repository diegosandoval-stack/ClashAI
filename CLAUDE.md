# ClashAI

Bot de Clash Royale que juega amistosas contra su dueño, desde una cuenta de prueba, controlado por un Discord
privado. El objetivo es que el dueño mejore. Responder siempre en español y sin jerga: no es programador.

## Estado

Fase actual: **antes de la fase 1** (plan propuesto, pendiente de aprobación). Actualizar esta línea al cambiar de fase.
El código es el prototipo copiado sin cambios; sus fallos conocidos están en `docs/REVISION.md`.
Plan y medidas: `docs/PLAN.md`. Leer ambos antes de programar.

## Reglas que no se rompen

- **Solo amistosas** contra el dueño o partidas de entrenamiento. Nada que busque desconocidos.
- **Nunca pedir contraseñas.** El token de Discord va solo en `.env`, en el PC del dueño, fuera de git. No pedir que lo
  pegue en el chat.
- **Todo gratis.** Sin APIs de pago.
- **No copiar código de vegetableleaf/clashai**: no tiene licencia. ClashRoyaleBuildABot y RoyaleSim sí se pueden usar.
- **No subir IL_Replay** ni trozos suyos: no indica licencia.
- **Una mejora se demuestra con partidas**, no con el acierto al imitar. Dar siempre el margen de error y decir
  qué no se ha probado con el juego real.

## Dónde corre cada cosa

- **Nube (aquí):** programar, simular y entrenar. 4 núcleos, 15 GB de RAM, sin GPU. Se borra al quedar inactiva: guardar
  avances de entrenamiento a menudo y subir a git lo que valga la pena.
- **PC del dueño:** solo instalar y ejecutar. HP EliteBook x360 1040 G8, Windows 11, i7-1185G7, 16 GB, Iris Xe, sin
  NVIDIA. Android en emulador. No entrena.
- **Internet de casa muy malo:** descargas pequeñas, reanudables y una sola vez. Nada depende de la nube en plena partida.

## Carpetas

| Carpeta | Qué hay |
| --- | --- |
| `bot/` | Comandos de Discord |
| `juego/` | Ver y tocar la pantalla; puente entre la visión y la red |
| `cerebro/` | La red y lo que recibe. El mismo código al entrenar y al jugar |
| `modelo/` | Red entrenada que se instala en el PC, con sus cifras en el `.json` |
| `entrenamiento/` | Preparar datos y entrenar (nube) |
| `simulador/` | Jugar con RoyaleSim (nube). Vacía hasta la fase 2 |
| `evaluacion/` | Comparar versiones con margen de error (nube). Vacía hasta la fase 2 |
| `resultados/` | Historial de amistosas y comparaciones. Sí va en git |
| `pruebas/` | Pruebas sin juego ni Discord |
| `docs/` | Plan, revisión y manual del prototipo |

`datos/`, `runs/` y `capturas/` quedan fuera de git.

## Comandos

Python 3.12 exacto (lo exige el framework).

```
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -p .venv/bin/python -r requirements.txt pytest
.venv/bin/clashroyalebuildabot install      # modelos de visión y ADB
.venv/bin/python -m pytest -q pruebas
```

Simulador, en otro entorno para no mezclar versiones con el framework: primero el mismo PyTorch de CPU y luego
`uv pip install "royalegym[all]"` (sin ese orden baja varios GB de NVIDIA que aquí no sirven).

## Datos que cuesta redescubrir

- Tablero de 18 x 32 casillas, con mi lado abajo (y = 0 es mi fondo). IL_Replay usa 1.000 unidades por casilla y
  RoyaleSim 18.000.
- Elixir inicial: 6 (`elixir_milli=[6000, 6000]`). El ejemplo de RoyaleSim pone 5 y está mal para partidas reales.
- Nombres en RoyaleSim: Gólem de hielo = `IceGolemite`, Espíritu de hielo = `IceSpirits`, Tronco = `Log`.
- `royalelearn` con su red por defecto da unas 28 decisiones por segundo en esta CPU: el cuello de botella es aprender,
  no simular.
- Torre princesa de nivel 16: 4.858 de vida. La tabla del framework llega al nivel 15.
- El framework solo tiene reglas propias para 14 cartas; las tropas sin regla solo se juegan con 10 de elixir.
- En el juego real el toque tarda en hacer efecto. RoyaleSim documenta 21-22 ticks (algo más de 1 s) y por defecto usa 0:
  activarlo al entrenar.

## Estilo

Nombres, comentarios y textos en español, como el prototipo. Código simple y pocas dependencias. Cada arreglo lleva su
prueba en `pruebas/`.
