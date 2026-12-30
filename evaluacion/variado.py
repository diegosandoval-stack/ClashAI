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


# Mazos con nombre para ``--mazo``. El del dueño y los más usados de cada tipo en liga alta.
MIOS = {
    "dueno": "mega_knight_ev1 royal_hogs_ev1 minipekka mother_witch zappies fireball barbarian_barrel skeletons",
    "barril": "dart_goblin goblin_barrel_ev1 ice_spirit inferno_tower knight_hero princess skeleton_army_ev1 the_log",
    "mortero": "barbarian_barrel cannon_cart fireball goblin_gang ice_wizard_hero mortar_ev1 rascals skeleton_barrel_ev1",
    "hog": "cannon_ev1 fireball hog_rider ice_golem ice_spirit musketeer_hero skeletons_ev1 the_log",
}
# Por orden: el primero que lleve dice de qué tipo es.
TIPOS = [("ballesta/mortero", "x_bow mortar"), ("globo/sabueso", "balloon lava_hound"), ("gigantes", "golem giant goblin_giant electro_giant royal_giant"),
         ("barril/minero/excavadora", "goblin_barrel miner goblin_drill graveyard wall_breakers"), ("montapuercos", "hog_rider"), ("cochinos", "royal_hogs"),
         ("ariete/puente", "battle_ram ram_rider bandit royal_ghost"), ("pesadas", "mega_knight pekka elite_barbarians sparky")]


def tipo(mazo) -> str:
    cartas = {c.removesuffix("_ev1").removesuffix("_hero") for c in mazo}
    return next((n for n, lista in TIPOS if cartas & set(lista.split())), "otros")


def _una(t):
    *t, confunde, torre, niveles, parpadea = t
    from evaluacion import comparar
    from evaluacion.bots import crear
    from simulador.partida import jugar
    a, b, semilla, lado, mazos = t
    bots = [crear(a), crear(b)]
    comparar._motor.confunde = confunde[::-1] if lado else confunde
    comparar._motor.tira_torre = torre[::-1] if lado else torre
    comparar._motor.parpadea = parpadea[:2][::-1] if lado else parpadea[:2]
    comparar._motor.sin = ("", parpadea[2]) if lado else (parpadea[2], "")
    def sabe(nuevo, saca):
        def crea(mazo, reloj):
            p = nuevo(mazo, reloj)
            p.saca = saca
            return p
        return crea
    if niveles[2]:                                         # solo ``a`` sabe cuántos niveles le lleva el rival
        bots[0] = sabe(bots[0], niveles[1] - niveles[0])
    pareja = niveles[1::-1] if lado else niveles[:2]
    r = jugar(comparar._motor, bots[::-1] if lado else bots, mazos, semilla, tuple(pareja), diario=(diario := []))
    return {"semilla": semilla, "lado": lado, "mazo": mazos[lado], "rival": mazos[1 - lado], "segundos": r.segundos,
            "gana": -1 if r.ganador < 0 else int(r.ganador == lado), "coronas": [r.coronas[lado], r.coronas[1 - lado]],
            "jugadas": [r.jugadas[lado], r.jugadas[1 - lado]], "rechazadas": r.rechazadas[lado], "diario": diario}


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
    ap.add_argument("--parpadea", type=int, default=0, help="1: a los dos les baila el nombre de las tropas, como en el celular")
    ap.add_argument("--parpadea-b", type=int, help="lo mismo, solo para el segundo; si no se pone, igual que el primero")
    ap.add_argument("--sin", default="", help="con --parpadea, lo que el primero sí ve bien: n, nombres del rival; p, los suyos; m, la mano; f, sin fantasmas")
    ap.add_argument("--torre", type=int, nargs=2, default=(0, 0), help="1: se le da por caída una torre suya que sigue en pie")
    ap.add_argument("--niveles", type=int, nargs=2, default=(11, 11), help="nivel de cartas y torres de a y de b")
    ap.add_argument("--sabe", action="store_true", help="a sabe cuántos niveles le lleva b")
    ap.add_argument("--mazo", help="a juega siempre con este: un nombre de MIOS u ocho cartas separadas por comas")
    ap.add_argument("--mazo-b", help="lo mismo para b")
    ap.add_argument("--lleva", help="solo rivales de a que lleven esta carta")
    ap.add_argument("--salida", type=Path, required=True)
    o = ap.parse_args()
    todos = json.loads(MAZOS.read_text(encoding="utf-8"))
    def fijo(m):
        return MIOS.get(m, m.replace(",", " ")).split()

    def pareja(s):
        """[el de a, el de b]: el rival es el mismo para cualquier ``--mazo``."""
        a, b = random.Random(s).sample([m for m in todos if not o.lleva or any(c.startswith(o.lleva) for c in m)], 2)
        return [fijo(o.mazo) if o.mazo else a, fijo(o.mazo_b) if o.mazo_b else b]
    filas = [json.loads(x) for x in o.salida.read_text().splitlines()] if o.salida.exists() else []
    hechas = {(f["semilla"], f["lado"]) for f in filas}
    tareas = [(o.a, o.b, s, lado, pareja(s)[::-1] if lado and (o.mazo or o.mazo_b) else pareja(s), o.confunde, o.torre, (*o.niveles, o.sabe),
               (o.parpadea, o.parpadea if o.parpadea_b is None else o.parpadea_b, o.sin))
              for s in range(o.semilla, o.semilla + o.partidas // 2) for lado in (0, 1) if (s, lado) not in hechas]
    o.salida.parent.mkdir(parents=True, exist_ok=True)
    with Pool(o.procesos, _preparar, VISTA) as pool, o.salida.open("a") as f:
        for fila in pool.imap_unordered(_una, tareas):
            filas.append(fila)
            print(json.dumps(fila), file=f, flush=True)
    print(f"{o.a} contra {o.b}, mazo {o.mazo or 'variado'} contra {o.mazo_b or 'variados'}: {resumen(filas)}")
    for n in dict.fromkeys(n for n, _ in [*TIPOS, ("otros", "")]):
        if suyas := [f for f in filas if tipo(f["rival"]) == n]:
            print(f"  contra {n}: {resumen(suyas)}")


if __name__ == "__main__":
    main()
