"""La prueba que decide el plan de Kaggle: ¿cuánto cambia la jugada de Mastermind por ver como el celular?

    python -m evaluacion.cuanto_cambia --partidas 200 --salida runs/cambia.jsonl       # se puede cortar y seguir
    python -m evaluacion.cuanto_cambia --resumen runs/cambia.jsonl

Juega el bot de hoy (viendo con los fallos de ``simulador/baile.json``) contra sí mismo, y en cada consulta a Mastermind compara lo que opina con lo
que habría opinado viendo la misma partida limpia (``entrenamiento/maestro.py``).

El criterio, escrito ANTES de ver ningún resultado (30-12-2026):

- MOMENTO IMPORTANTE: con la vista limpia o con la mala, las ganas de tirar ya son de 0,25 o más (una de cada tres o cuatro veces que mire así,
  tira). En los demás los dos esperan.
- LA JUGADA CAMBIA si pasa algo de esto: las ganas de tirar difieren en 0,25 o más; prefieren otra carta; o la misma, a más de 2 casillas.
- Si cambia en menos del 5 % de los momentos importantes, el plan se cancela.
"""
from __future__ import annotations

import argparse
import gc
import json
import random
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from evaluacion.variado import MAZOS

IMPORTA, GANAS, LEJOS, MINIMO = 0.25, 0.25, 2.0, 0.05


def prob(x) -> np.ndarray:
    e = np.exp(np.clip(x - x.max(), -60, 0))
    return e / e.sum()


def compara(p: dict) -> dict:
    """Un paso: las ganas de cada vista, si es importante y qué cambia."""
    limpio = float(prob(p["puerta"])[1]) * (1 - p["falta"])
    mal = float(prob(p["alumno_puerta"])[1])
    r = {"limpio": limpio, "mal": mal, "importa": max(limpio, mal) >= IMPORTA, "ganas": abs(limpio - mal) >= GANAS,
         "carta": False, "sitio": False, "distinta": 0.0, "encima": p["encima"]}
    vale = p["se_puede"].any(1)
    if not vale.any():
        return r
    mia = int(np.where(vale, p["alumno_cartas"], -np.inf).argmax())
    comun = p["cartas"] > -1e8
    suya = int(np.where(vale & comun, p["cartas"], -np.inf).argmax())
    r["carta"] = bool(p["falta"] >= 0.5 or not comun[vale].any() or suya != mia)
    if not r["carta"]:
        a, b = (int(np.where(p["se_puede"][mia], x[mia], -np.inf).argmax()) for x in (p["casillas"], p["alumno_casillas"]))
        r["sitio"] = bool(np.hypot(a % 18 - b % 18, a // 18 - b // 18) > LEJOS)
    # Sin umbrales: la parte de las veces que, tirando los dados juntos, saldrían cosas distintas (esperar, o una carta en una zona de 3 x 3).
    def reparte(ganas, cartas, casillas):
        d = np.zeros(1 + 4 * 11 * 6)
        d[0] = 1 - ganas
        cual = prob(np.where(vale & (cartas > -1e8), cartas / 0.25, -1e9))
        for h in np.flatnonzero(vale & (cartas > -1e8)):
            donde = prob(np.where(p["se_puede"][h], casillas[h] / 0.25, -1e9)).reshape(32, 18)
            d[1 + h * 66:1 + (h + 1) * 66] = ganas * cual[h] * np.pad(donde, ((0, 1), (0, 0))).reshape(11, 3, 6, 3).sum((1, 3)).ravel()
        d[0] += 1 - d.sum()
        return d
    r["distinta"] = float(0.5 * np.abs(reparte(limpio, p["cartas"], p["casillas"]) - reparte(mal, p["alumno_cartas"], p["alumno_casillas"])).sum())
    return r


def cuenta(pasos) -> dict:
    """Los números de una partida, para sumarlos después."""
    todos = [compara(p) for p in pasos]
    c = [x for x in todos if x["importa"]]
    ambos = [x for x in c if min(x["limpio"], x["mal"]) >= IMPORTA]
    return {"pasos": len(todos), "importan": len(c), "cambia": sum(x["ganas"] or x["carta"] or x["sitio"] for x in c),
            "ganas": sum(x["ganas"] for x in c), "carta": sum(x["carta"] for x in c), "sitio": sum(x["sitio"] for x in c),
            "ambos": len(ambos), "ambos_cambia": sum(x["carta"] or x["sitio"] for x in ambos),
            "solo_limpio": sum(x["limpio"] >= IMPORTA > x["mal"] for x in c), "solo_mal": sum(x["mal"] >= IMPORTA > x["limpio"] for x in c),
            "defensa": sum(x["encima"] for x in c), "defensa_cambia": sum(x["encima"] and (x["ganas"] or x["carta"] or x["sitio"]) for x in c),
            "distinta": sum(x["distinta"] for x in c), "distinta_todos": sum(x["distinta"] for x in todos)}


PARTES = [("cambia", "importan", "LA JUGADA CAMBIA (el criterio)"), ("ganas", "importan", "  una vista quiere tirar y la otra no tanto"),
          ("carta", "importan", "  prefiere otra carta"), ("sitio", "importan", "  la misma carta, a más de 2 casillas"),
          ("ambos_cambia", "ambos", "queriendo tirar las dos, cambia carta o sitio"), ("defensa_cambia", "defensa", "con el rival encima, cambia"),
          ("distinta", "importan", "sin umbrales, en momentos importantes"), ("distinta_todos", "pasos", "sin umbrales, en todas las miradas")]


def resumen(filas, veces=4000) -> str:
    """Cada parte con su margen del 95 %. Las miradas de una partida se parecen: se remuestrean partidas enteras, no miradas."""
    azar = np.random.default_rng(0).integers(0, len(filas), (veces, len(filas)))
    lineas = [f"{len(filas)} partidas, {sum(f['pasos'] for f in filas)} consultas, {sum(f['importan'] for f in filas)} momentos importantes; "
              f"quiere tirar solo viendo limpio {sum(f['solo_limpio'] for f in filas)} veces, solo viendo mal {sum(f['solo_mal'] for f in filas)}"]
    for arriba, abajo, que in PARTES:
        a, b = (np.array([f[k] for f in filas], float) for k in (arriba, abajo))
        lo, hi = np.quantile(a[azar].sum(1) / np.maximum(1, b[azar].sum(1)), [0.025, 0.975])
        lineas.append(f"{que:48} {100 * a.sum() / max(1, b.sum()):5.1f} %  [{100 * lo:.1f}-{100 * hi:.1f}]")
    cambia = sum(f["cambia"] for f in filas) / max(1, sum(f["importan"] for f in filas))
    lineas.append("Pasa: se sigue con el plan." if cambia >= MINIMO else "No llega al 5 %: se cancela.")
    return "\n".join(lineas)


def _una(t):
    semilla, control = t
    from entrenamiento.maestro import Doble
    from evaluacion import comparar
    from evaluacion.bots import HOY, crear
    from simulador.partida import jugar
    motor = comparar._motor
    motor.parpadea = 1, 1
    mazos = random.Random(semilla).sample(json.loads(MAZOS.read_text(encoding="utf-8")), 2)
    lado, dobles = semilla % 2, []

    def doble(mazo, reloj):
        dobles.append(Doble(crear(HOY), mazo, reloj, control=control, entradas=False))
        dobles[-1].alumno.suerte = random.Random(semilla)
        return dobles[-1]
    bots = [doble, crear("hoy")]
    jugar(motor, bots[::-1] if lado else bots, mazos, semilla)
    d = dobles[0]
    gc.collect()                                           # cada red son 80 MB en ciclos que Python tarda en soltar: sin esto se acaba la memoria
    return {"semilla": semilla, **cuenta(d.pasos), "perdidas": d.sombra.perdidas, "jugadas": d.alumno.jugadas}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partidas", type=int, default=200)
    ap.add_argument("--semilla", type=int, default=640000)
    ap.add_argument("--procesos", type=int, default=4)
    ap.add_argument("--control", action="store_true", help="la sombra ve igual de mal: tiene que salir cero")
    ap.add_argument("--salida", type=Path)
    ap.add_argument("--resumen", type=Path)
    o = ap.parse_args()
    if o.resumen:
        print(resumen([json.loads(x) for x in o.resumen.read_text().splitlines()]))
        return
    from evaluacion.comparar import _preparar
    filas = [json.loads(x) for x in o.salida.read_text().splitlines()] if o.salida.exists() else []
    hechas = {f["semilla"] for f in filas}
    tareas = [(s, o.control) for s in range(o.semilla, o.semilla + o.partidas) if s not in hechas]
    o.salida.parent.mkdir(parents=True, exist_ok=True)
    # Sin ningún otro error de vista (0, 0, 0, 0): solo los de baile.json. El toque tarda una mirada, como siempre que se mide.
    with Pool(o.procesos, _preparar, (0.0, 0.0, 0.0, 0, 1), maxtasksperchild=10) as pool, o.salida.open("a") as f:
        for fila in pool.imap_unordered(_una, tareas):
            filas.append(fila)
            print(json.dumps(fila), file=f, flush=True)
    print(resumen(filas))


if __name__ == "__main__":
    main()
