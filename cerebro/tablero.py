"""Lo que ve la red de la fase 3: además de lo de ``features``, las tropas del tablero y la vida de las torres.

El mismo código se usa al entrenar (con el estado del simulador) y al jugar (con el de la pantalla).
"""
from __future__ import annotations

import math

import numpy as np
from clashroyalebuildabot.game import game_data

from . import features as F

N_TROPAS = 32                                  # más es muy raro; se quedan las más cercanas a mi rey
TIPOS = {n: i + 1 for i, n in enumerate(sorted(game_data.data()["units"]))}      # 0 = hueco
N_TIPOS = len(TIPOS) + 1
N_ESC = F.N_ESC + 6                            # + vida de las 6 torres, de 0 a 1

_DATOS = np.zeros((N_TIPOS, 8), np.float32)    # lo que la red no debería tener que aprender sola
for _n, _i in TIPOS.items():
    _u = game_data.data()["units"][_n]
    _DATOS[_i] = (bool(_u["flying"]), bool(_u["building"]), bool(_u["attacks_air"]), bool(_u["targets_only_buildings"]),
                  math.log1p(_u["hitpoints"] or 0) / 8, (_u["damage"] or 0) / 200, (_u["range"] or 0) / 10,
                  (_u["speed"] or 0) / 120)
DATOS_TROPA = _DATOS


def tropas(state) -> np.ndarray:
    """[N_TROPAS, 4]: tipo, es mía, x, y."""
    filas = [(TIPOS.get(d.unit.name, 0), mia, d.position.tile_x, d.position.tile_y)
             for mia, lista in ((1, state.allies), (0, state.enemies)) for d in lista]
    filas = sorted((f for f in filas if f[0]), key=lambda f: (f[3], f[2], f[0]))[:N_TROPAS]
    salida = np.zeros((N_TROPAS, 4), np.uint8)
    if filas:
        salida[:len(filas)] = filas
    return salida


class Torres:
    """Vida de las torres de 0 a 1. La máxima es la primera que se lee; antes de leerla cuenta como entera, y si un rato no se lee, como la última vez."""

    ORDEN = ("left_enemy_princess", "right_enemy_princess", "left_ally_princess", "right_ally_princess", "enemy_king",
             "ally_king")

    def __init__(self):
        self.maxima: dict[str, float] = {}
        self.ultima: dict[str, float] = {}

    def leer(self, towers) -> list[float]:
        salida = []
        for n in self.ORDEN:
            hp = getattr(towers, n).hp
            if not math.isfinite(hp):
                salida.append(self.ultima.get(n, 1.0))
                continue
            self.maxima[n] = max(self.maxima.get(n, 1.0), hp)
            self.ultima[n] = hp / self.maxima[n]
            salida.append(self.ultima[n])
        return salida
