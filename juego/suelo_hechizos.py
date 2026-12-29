"""Hechizos que solo golpean el suelo: no se tiran si lo único que hay delante vuela.

El 29-12-2026 el bot tiró el Tronco a dos Dragones esqueleto, que vuelan: 2 de elixir para nada en plena defensa.
"""
from __future__ import annotations

from clashroyalebuildabot.game import game_data

TROPAS = game_data.data()["units"]
# Casillas que alcanzan desde donde se sueltan: a los lados, hacia atrás y hacia delante. Con margen, porque el rival se mueve mientras tanto.
ALCANCE = {"the_log": (3, 2, 12), "earthquake": (4, 4, 4)}
MEMORIA = 1.0         # segundos: el detector pierde tropas a ratos


class Suelo:
    def __init__(self):
        self.vistas = []                                   # (segundo, x, y) de lo que pisa el suelo

    def mira(self, enemigas, t: float) -> None:
        self.vistas = [v for v in self.vistas if 0 <= t - v[0] <= MEMORIA]
        self.vistas += [(t, u.position.tile_x, u.position.tile_y) for u in enemigas if not TROPAS.get(u.unit.name, {}).get("flying")]

    def sirve(self, carta: str, x: int, y: int) -> bool:
        if carta not in ALCANCE:
            return True
        lado, atras, delante = ALCANCE[carta]
        return any(abs(a - x) <= lado and -atras <= b - y <= delante for _, a, b in self.vistas)
