"""Quién juega mejor con CUALQUIER mazo: mazos reales, distintos en cada pareja de partidas, y viendo como en el celular.

    python -m evaluacion.variado consejo babaaini --partidas 120 --salida runs/x.jsonl

Cada pareja de mazos se juega dos veces y en la segunda los bots se cambian el sitio: lo que decide es quién juega, no el mazo.
Los mazos salen de ``datos/mazos_liga.json`` (fuera de git). Va guardando: si se corta, al repetirlo sigue.
"""
from __future__ import annotations

import argparse
import json
import random
from multiprocessing import Pool
from pathlib import Path

from evaluacion.comparar import _preparar, margen

VISTA = 0.1, 0.15, 0.02, 1, 1        # pierde, desvia, lee_mal, tarde y toque: lo que se espera del celular
MAZOS = Path(__file__).parents[1] / "datos" / "mazos_liga.json"


def _una(t):
    *t, confunde, torre, niveles = t
    from evaluacion import comparar
    from evaluacion.bots import crear
    from simulador.partida import jugar
    a, b, semilla, lado, mazos = t
    bots = [crear(a), crear(b)]
    comparar._motor.confunde = confunde[::-1] if lado else confunde
    comparar._motor.tira_torre = torre[::-1] if lado else torre
    def sabe(nuevo, saca):
        def crea(mazo, reloj):
            p = nuevo(mazo, reloj)
            p.saca = saca
            return p
        return crea
    if niveles[2]:                                         # solo ``a`` sabe cuántos niveles le lleva el rival
        bots[0] = sabe(bots[0], niveles[1] - niveles[0])
    pareja = niveles[1::-1] if lado else niveles[:2]
    r = jugar(comparar._motor, bots[::-1] if lado else bots, mazos, semilla, tuple(pareja))
    return {"semilla": semilla, "lado": lado, "mazo": mazos[lado], "rival": mazos[1 - lado], "segundos": r.segundos,
            "gana": -1 if r.ganador < 0 else int(r.ganador == lado), "coronas": [r.coronas[lado], r.coronas[1 - lado]],
            "jugadas": [r.jugadas[lado], r.jugadas[1 - lado]], "rechazadas": r.rechazadas[lado]}


def resumen(filas) -> str:
    g, p = (sum(f["gana"] == k for f in filas) for k in (1, 0))
    lo, hi = margen(g, g + p)
    return (f"{g}-{p} empates {len(filas) - g - p}  gana {100 * g / max(1, g + p):.1f} % [{100 * lo:.0f}-{100 * hi:.0f}]  coronas "
            f"{sum(f['coronas'][0] - f['coronas'][1] for f in filas) / max(1, len(filas)):+.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--partidas", type=int, default=120)
    ap.add_argument("--semilla", type=int, default=5000)
    ap.add_argument("--procesos", type=int, default=4)
    ap.add_argument("--confunde", type=float, nargs=2, default=(0.0, 0.0), help="tropas del rival con otro nombre, para a y para b")
    ap.add_argument("--torre", type=int, nargs=2, default=(0, 0), help="1: se le da por caída una torre suya que sigue en pie")
    ap.add_argument("--niveles", type=int, nargs=2, default=(11, 11), help="nivel de cartas y torres de a y de b")
    ap.add_argument("--sabe", action="store_true", help="a sabe cuántos niveles le lleva b")
    ap.add_argument("--salida", type=Path, required=True)
    o = ap.parse_args()
    todos = json.loads(MAZOS.read_text(encoding="utf-8"))
    filas = [json.loads(x) for x in o.salida.read_text().splitlines()] if o.salida.exists() else []
    hechas = {(f["semilla"], f["lado"]) for f in filas}
    tareas = [(o.a, o.b, s, lado, random.Random(s).sample(todos, 2), o.confunde, o.torre, (*o.niveles, o.sabe))
              for s in range(o.semilla, o.semilla + o.partidas // 2) for lado in (0, 1) if (s, lado) not in hechas]
    o.salida.parent.mkdir(parents=True, exist_ok=True)
    with Pool(o.procesos, _preparar, VISTA) as pool, o.salida.open("a") as f:
        for fila in pool.imap_unordered(_una, tareas):
            filas.append(fila)
            print(json.dumps(fila), file=f, flush=True)
    print(f"{o.a} contra {o.b}, mazos variados: {resumen(filas)}")


if __name__ == "__main__":
    main()
