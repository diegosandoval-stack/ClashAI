"""¿El bot A gana al bot B? Responde con margen de error.

    python -m evaluacion.comparar fase2 prototipo --partidas 400
    python -m evaluacion.comparar fase2 prototipo --rivales todos

Sin ``--rivales`` los dos juegan el mismo mazo. Con ``--rivales``, B juega cada mazo popular y se informa por mazo.
Cambia de lado en cada partida. Los empates se cuentan aparte y no entran en el porcentaje.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from multiprocessing import Pool
from pathlib import Path

MAZOS = json.loads((Path(__file__).parents[1] / "simulador" / "mazos.json").read_text(encoding="utf-8"))
RIVALES = [m for m in MAZOS if m not in ("hog_26", "inicial")]
FORMAS = json.loads((Path(__file__).parents[1] / "simulador" / "formas.json").read_text(encoding="utf-8"))
_motor = None


def con_formas(mazo: str) -> list[str]:
    """El mazo con las evoluciones y héroes que más lleva la gente (casi todas las amistosas reales los tienen)."""
    formas = {c.removesuffix("_ev1").removesuffix("_hero"): c for c in FORMAS.get(mazo, [])}
    return [formas.get(c, c) for c in MAZOS[mazo]]


def margen(g: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson del 95 %."""
    if not n:
        return 0.0, 1.0
    p, d = g / n, 1 + z * z / n
    c, r = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d, (c + r) / d


def _preparar(*vista):
    global _motor
    import torch
    from loguru import logger

    from evaluacion import rapido
    from simulador.partida import Motor
    torch.set_num_threads(1)
    if rapido.hay():
        rapido.activar()
    logger.remove()
    _motor = Motor(*vista)


def _una(t):
    from evaluacion.bots import crear
    from simulador.partida import jugar
    a, b, mazo_a, mazo_b, semilla, lado, formas = t
    bots, mazos = [crear(a), crear(b)], [con_formas(m) if formas else MAZOS[m] for m in (mazo_a, mazo_b)]
    if lado:
        bots.reverse()
        mazos.reverse()
    r = jugar(_motor, bots, mazos, semilla)
    gana = 0 if r.ganador < 0 else 1 if r.ganador == lado else -1
    return mazo_b, gana, r.coronas[lado] - r.coronas[1 - lado], r.rechazadas[lado]


def comparar(a, b, mazo="hog_26", rivales=None, partidas=400, semilla=0, procesos=4, pierde=0.0, desvia=0.0, lee_mal=0.0, tarde=0, formas=False, toque=0) -> dict:
    """``partidas`` por pareja de mazos. Cada semilla se juega dos veces, una por lado."""
    rivales = rivales or [mazo]
    tareas = [(a, b, mazo, m, semilla + i // 2, i % 2, formas) for m in rivales for i in range(partidas)]
    cuenta = {m: [0, 0, 0, 0, 0] for m in rivales}
    with Pool(procesos, _preparar, (pierde, desvia, lee_mal, tarde, toque)) as pool:
        for m, gana, coronas, mal in pool.imap_unordered(_una, tareas, chunksize=4):
            c = cuenta[m]
            c[{1: 0, -1: 1, 0: 2}[gana]] += 1
            c[3] += coronas
            c[4] += mal
    return cuenta


def linea(nombre, c) -> str:
    g, p, e, coronas, mal = c
    lo, hi = margen(g, g + p)
    return (f"{nombre:18} {g:4}-{p:<4} empates {e:3}  gana {100 * g / max(1, g + p):5.1f} % "
            f"[{100 * lo:.0f}-{100 * hi:.0f}]  coronas {coronas / (g + p + e):+.2f}  rechazadas {mal}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--mazo", default="hog_26", choices=list(MAZOS))
    ap.add_argument("--rivales", nargs="*", help="mazos de B, o 'todos'; si no se pone, el mismo mazo que A")
    ap.add_argument("--partidas", type=int, default=400, help="por cada mazo rival")
    ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--pierde", type=float, default=0.0, help="probabilidad de no ver cada tropa en cada mirada")
    ap.add_argument("--desvia", type=float, default=0.0, help="probabilidad de ver una tropa corrida una casilla")
    ap.add_argument("--lee_mal", type=float, default=0.0, help="probabilidad de leer mal cada carta de la mano y el elixir")
    ap.add_argument("--tarde", type=int, default=0, help="retraso de la imagen, en miradas de 0,2 s")
    ap.add_argument("--toque", type=int, default=0, help="lo que tarda el toque en llegar al juego, en miradas de 0,2 s")
    ap.add_argument("--formas", action="store_true", help="con las evoluciones y héroes habituales de cada mazo")
    o = ap.parse_args()
    t = time.time()
    rivales = RIVALES if o.rivales == ["todos"] else o.rivales
    r = comparar(o.a, o.b, o.mazo, rivales, o.partidas, o.semilla, pierde=o.pierde, desvia=o.desvia,
                 lee_mal=o.lee_mal, tarde=o.tarde, formas=o.formas, toque=o.toque)
    print(f"{o.a} ({o.mazo}) contra {o.b}")
    for m, c in r.items():
        print(linea(m, c))
    if len(r) > 1:
        print(linea("TOTAL", [sum(x) for x in zip(*r.values())]))
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
