"""¿Funciona el cerebro en este PC, y va rápido? No necesita el juego ni Discord.

    python -m juego.comprobar
"""
from __future__ import annotations

import time

import numpy as np
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import Timer
from clashroyalebuildabot.game.towers import Towers
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

MAZO = ["hog_rider", "musketeer", "ice_golem", "cannon", "fireball", "the_log", "skeletons", "ice_spirit"]
LIMITE = 0.25         # segundos por decisión: decide 4 veces por segundo


def main() -> int:
    from juego.kata import PoliticaKata
    ahora = [0.0]
    p = PoliticaKata(MAZO, reloj=lambda: ahora[0])
    cartas = [getattr(Cards, n.upper()) for n in (MAZO[4], *MAZO[:4])]
    jugadas, tiempos = 0, []
    for i in range(80):
        ahora[0] = 10 + i / 4
        rival = [UnitDetection(Units.KNIGHT, Position(0.9, 4, max(9, 24 - i // 4)))]
        s = State(allies=[], enemies=rival, elixir=8, towers=Towers(), timer=Timer(time_left=180 - int(ahora[0])),
                  cards=cartas, ready=[0, 1, 2, 3], screen=ScreenName.IN_GAME)
        t = time.perf_counter()
        jugadas += p.choose(s) is not None
        tiempos.append(time.perf_counter() - t)
    lento = float(np.percentile(tiempos[5:], 95))
    bien = jugadas > 0 and lento < LIMITE
    print(f"Cerebro: {jugadas} cartas decididas; tarda {np.median(tiempos[5:]) * 1000:.0f} ms, y {lento * 1000:.0f} ms en los peores casos.")
    print("Todo bien." if bien else "OJO: va lento o no decide. Mándame estas dos líneas.")
    return 0 if bien else 1


if __name__ == "__main__":
    raise SystemExit(main())
