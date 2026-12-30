"""Tirar la Bola de fuego cuando pilla un grupo que vale más que ella. Apagada por defecto (``bola=0``): se está midiendo.

Con las grabadas del 29 y el 30-12-2026, la Bola de fuego pasaba 52 segundos pagable por cada vez que se tiraba; las demás cartas, de 10 a 20.
"""
from __future__ import annotations

import math

RADIO = 2.5                          # casillas que abarca
ESPERA = 3.0                         # segundos antes de volver a mirar: la de antes aún va por el aire
TORRES = {"left_enemy_princess": (3, 25), "right_enemy_princess": (14, 25)}
# Elixir que vale cada tropa. Las de carta de varias, su parte; las muy duras, la mitad: la Bola apenas las araña.
VALOR = {"skeleton": 0.3, "bat": 0.4, "goblin": 0.6, "spear_goblin": 0.6, "minion": 1, "barbarian": 1, "royal_recruit": 1,
         "royal_hog": 1.25, "archer": 1.5, "zappy": 1.3, "giant": 2.5, "golem": 4, "pekka": 3.5, "mega_knight": 3.5,
         "lava_hound": 3.5, "royal_giant": 3, "electro_giant": 4, "goblin_giant": 3, "balloon": 2.5, "hog": 2}
SE_DESVIA = 1                        # casillas que habrán bajado cuando caiga


def valor(nombre: str) -> float:
    if nombre in VALOR:
        return VALOR[nombre]
    from cerebro import features as F
    carta = F.carta_id(nombre)
    return float(F.COSTO[carta]) if carta else 3.0


class Bola:
    def __init__(self, umbral: float):
        self.umbral, self.hasta = umbral, -99.0

    def elegir(self, s, t: float):
        """(hueco, x, y) si hay un grupo que vale al menos ``umbral``, o ``None``."""
        if not self.umbral or t < self.hasta:
            return None
        hueco = next((i for i in s.ready if (c := s.cards[i + 1]) is not None and c.name == "fireball" and c.cost <= s.elixir), None)
        if hueco is None:
            return None
        tropas = [(e.position.tile_x, e.position.tile_y, valor(e.unit.name)) for e in s.enemies]
        puntos = {(x, y) for x, y, _ in tropas} | {((x + a) // 2, (y + b) // 2) for x, y, _ in tropas for a, b, _ in tropas
                                                    if math.hypot(x - a, y - b) <= 2 * RADIO}
        mejor = None
        for x, y in puntos:
            dentro = [v for a, b, v in tropas if math.hypot(x - a, y - b) <= RADIO]
            torre = any(getattr(s.towers, n).hp > 0 and math.hypot(x - a, y - b) <= RADIO + 1 for n, (a, b) in TORRES.items())
            suma = sum(dentro) + (1.5 if torre else 0)     # el golpe a la torre también cuenta
            if (len(dentro) >= 2 or torre and dentro) and suma >= self.umbral and (not mejor or suma > mejor[0]):
                mejor = suma, x, y if torre else max(0, y - SE_DESVIA)
        if not mejor:
            return None
        self.hasta = t + ESPERA
        return hueco, mejor[1], mejor[2]
