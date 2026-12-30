# Cómo lanzar el entrenamiento en Kaggle (para el Claude del PC)

Tres cuadernos, en orden. Solo se suben esos archivos (unos pocos KB cada uno): el código, los cerebros y los datos los baja o los pasa Kaggle.
**El 2 gasta GPU: antes de cada lanzamiento, preguntar al dueño** (decirle cuántas horas). El 1 y el 3 no gastan GPU.

Los archivos están en `C:\ClashAI\kaggle\` (llegan al ejecutar `bot.ps1`), o en GitHub, rama `claude/clever-fermat-edytxr`, carpeta `kaggle/`.

## Lo que se pulsa, igual para los tres

1. kaggle.com → **Create** → **New Notebook**. Menú **File** → **Import Notebook** → subir el `.ipynb`.
2. Panel de la derecha, **Session options**: **Accelerator** el que diga abajo, **Internet: On**.
3. Si pide una entrada: **Add Input** → **Your Work** → la salida del cuaderno que diga.
4. Arriba a la derecha, **Save Version** → **Save & Run All (Commit)** (en *Advanced settings*, el mismo acelerador) → **Save**. Corre solo: se puede cerrar el navegador.
5. Se sigue en **View Active Events** (abajo a la izquierda) o en la pestaña **Logs** de la versión. Si sale en rojo, copiar las últimas líneas del registro.

No abrir la sesión interactiva ni pulsar *Run All* a mano con la GPU puesta: gasta cuota mientras esté abierta.

| Orden | Archivo | Accelerator | Entrada | Qué cambiar en su primera casilla | Qué deja |
| --- | --- | --- | --- | --- | --- |
| 1 | `1_fabricar.ipynb` | **None** | nada (para seguir: su salida anterior) | `DECISIONES`: 600000 piloto, 2500000 completo | `datos_*.tar` |
| 2 | `2_entrenar.ipynb` | **GPU T4 x2** | salida del 1 (para seguir: también su salida anterior) | `HORAS`: **0.3** la primera vez, luego 4 (piloto) u 11 (completo) | `destilar/alumno.pt` y `punto.pt` |
| 3 | `3_examen.ipynb` | **None** | salida del 2 | `PARTIDAS`/`SEMILLA`: ver su casilla | `examen_*.jsonl` y el porcentaje al final del registro |

## Orden recomendado

1. **Cuaderno 1 con 600000.** Sin GPU. Al acabar, apuntar en `docs/RELEVO.md` cuántas decisiones por segundo dio (última línea del registro).
2. **Cuaderno 2 con HORAS = 0.3** (preguntar: 20 minutos de GPU). Comprueba el entrenador y mide la velocidad. Apuntar los pasos hechos y el total que dice.
3. Con esa velocidad, **piloto** (preguntar). Guarda cada 10 minutos; si se corta, se relanza añadiendo su salida y sigue.
4. **Cuaderno 3** con 200 partidas. Seguir solo si gana **50 % o más**.
5. Si pasa: cuaderno 1 con 2500000 en varias copias a la vez (tantas como deje Kaggle), cada una con su `SEMILLA` (2_000_000, 3_000_000...), cuaderno 2 completo (preguntar), y examen final: 1000 partidas, se acepta con **54 % o más**, y luego 20 amistosas a ciegas con el dueño. Si falla, un solo arreglo de 10 h de GPU y se para.

## Si algo falla

- *"Falta añadir como entrada…"*: revisar **Add Input**.
- *"Elegir Accelerator: GPU T4 x2"*: cambiarlo en *Advanced settings* al guardar la versión.
- Una comprobación que diga **MAL**: no seguir; copiar la línea a `docs/RELEVO.md` para la nube.
- Los cuadernos no se han ejecutado nunca en Kaggle, solo ensayado en la nube (sin GPU): contar con algún tropiezo la primera vez.
