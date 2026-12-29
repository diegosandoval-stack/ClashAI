"""Hechizos que no iban a darle a nadie: los que solo golpean el suelo si lo que hay delante vuela, y los de sitio si ahí no se ve a nadie.

El 29-12-2026 el bot tiró el Tronco a dos Dragones esqueleto, que vuelan: 2 de elixir para nada en plena defensa. Y tres de sus 18 Bolas de fuego cayeron donde no se veía a nadie
desde hacía 5 segundos o más: la copia de la partida aún creía que la tropa seguía ahí.
"""
from __future__ import annotations

from clashroyalebuildabot.game import game_data

TROPAS = game_data.data()["units"]
# Casillas que alcanzan desde donde se sueltan: a los lados, hacia atrás y hacia delante. Con margen, porque el rival se mueve mientras tanto.
ALCANCE = {"the_log": (3, 2, 12), "earthquake": (4, 4, 4)}
MEMORIA = 1.0         # segundos: el detector pierde tropas a ratos
DE_SITIO = {"fireball", "arrows", "rocket", "poison", "lightning", "zap", "giant_snowball"}
CERCA = 4, 4, 5       # casillas a los lados, hacia atrás y hacia delante: caen un momento después
MEMORIA_SITIO = 3.0   # más larga: a las 2:47 perdió de vista 2,7 s a la que luego sí estaba
TORRES = (3, 25), (14, 25), (9, 28)      # contra una torre valen siempre


class Suelo:
    def __init__(self):
        self.vistas = []                                   # (segundo, x, y) de lo que pisa el suelo
        self.todas = []                                    # y de todo, también lo que vuela

    def mira(self, enemigas, t: float) -> None:
        self.todas = [v for v in self.todas if 0 <= t - v[0] <= MEMORIA_SITIO]
        self.todas += [(t, u.position.tile_x, u.position.tile_y) for u in enemigas]
        self.vistas = [v for v in self.vistas if 0 <= t - v[0] <= MEMORIA]
        self.vistas += [(t, u.position.tile_x, u.position.tile_y) for u in enemigas if not TROPAS.get(u.unit.name, {}).get("flying")]

    def sirve(self, carta: str, x: int, y: int) -> bool:
        if carta in DE_SITIO:
            lado, atras, delante = CERCA
            return (any(abs(a - x) <= 3 and abs(b - y) <= 3 for a, b in TORRES)
                    or any(abs(a - x) <= lado and -atras <= b - y <= delante for _, a, b in self.todas))
        if carta not in ALCANCE:
            return True
        lado, atras, delante = ALCANCE[carta]
        return any(abs(a - x) <= lado and -atras <= b - y <= delante for _, a, b in self.vistas)
