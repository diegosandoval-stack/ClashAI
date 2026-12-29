"""Rematar con un hechizo la torre a la que le queda menos vida de la que ese hechizo quita.

Los cerebros no lo hacen: en 19 partidas reales (28 y 29-12-2026) hubo 13 torres con menos de 200 de vida y un hechizo en la mano, y varias siguieron en
pie de 20 a 100 segundos. A las 0:21 el rey rival se quedó en 76 con la Bola de fuego en la mano, que quitaba 90.
"""
from __future__ import annotations

from clashroyalebuildabot.game import game_data

SITIOS = {"enemy_king": (9, 28), "left_enemy_princess": (3, 25), "right_enemy_princess": (14, 25)}
CALMA = 1.5           # segundos con esa vida antes de gastar un hechizo en una torre lateral: a menudo la tira la tropa que ya le pega
ESPERA = 3.5          # segundos que tarda en saberse si cayó
INTENTOS = 2          # por torre: si no cae, la vida o el nivel se leyeron mal


def quita(carta: str, nivel: int) -> float:
    """Lo que ese hechizo le quita a una torre, o 0 si no se sabe."""
    if game_data.data()["cards"][carta]["type"] != "spell":
        return 0
    try:
        h = game_data.card_stats(carta, nivel).get("spell") or {}
    except game_data.BadLevel:
        return 0
    return (h.get("crown_tower_damage") or 0) * (h.get("waves") or 1)


class Remate:
    def __init__(self):
        self.debil, self.intentos, self.hasta = {}, {}, -99.0

    def elegir(self, s, t: float):
        """(hueco, casilla x, casilla y) del hechizo que tira una torre, o ``None``. ``t``: segundo de la partida."""
        nivel = s.towers.ally_king.level
        if not nivel:
            return None
        # Mis cartas van algo por delante de mis torres: con torres de 3, la Bola de fuego quitó 91, que es nivel 5. En amistosas, todo a 11.
        nivel = nivel if nivel >= 11 else nivel + 1
        mano = [(quita(c.name, nivel), i) for i in s.ready if (c := s.cards[i + 1]) is not None and c.target_anywhere and c.cost <= s.elixir]
        fuerza = max(mano, default=(0, 0))[0]
        atacan = any(e.position.tile_y <= 14 for e in s.enemies)
        for torre, (x, y) in SITIOS.items():
            vida = getattr(s.towers, torre).hp
            if not 0 < vida <= fuerza:
                self.debil.pop(torre, None)
                continue
            desde = self.debil.setdefault(torre, t)
            gana = torre == "enemy_king" or s.timer.overtime          # en la prórroga, la primera torre decide
            if t < self.hasta or self.intentos.get(torre, 0) >= INTENTOS or not gana and (atacan or t - desde < CALMA):
                continue
            self.hasta = t + ESPERA
            self.intentos[torre] = self.intentos.get(torre, 0) + 1
            return min(m for m in mano if m[0] >= vida)[1], x, y      # el más flojo que baste
        return None
