"""Rematar con un hechizo la torre a la que le queda menos vida de la que ese hechizo quita.

Los cerebros no lo hacen: en las partidas del 28-12-2026, dos torres con 64 y 32 de vida siguieron en pie 34 y 46 segundos con un hechizo en la mano. El
29 a las 0:21 el rey rival se quedó en 76 con la Bola de fuego en la mano, que quitaba 90. Y a la 1:08 perdió la prórroga con una torre a 12 y el Veneno
como carta siguiente: si rematar gana la partida, también se guarda el elixir y se tira la carta más barata para sacar el hechizo.
"""
from __future__ import annotations

from clashroyalebuildabot.game import game_data
from clashroyalebuildabot.game.cards import Cards as _Cards

Cards = {c.name: c for c in vars(_Cards).values() if hasattr(c, "target_anywhere")}

SITIOS = {"enemy_king": (9, 28), "left_enemy_princess": (3, 25), "right_enemy_princess": (14, 25)}
CALMA, CALMA_CARO = 1.5, 2.5           # segundos con esa vida antes de gastar un hechizo en una torre lateral: a menudo la tira la tropa que ya le pega
ESPERA = 3.5          # segundos que tarda en saberse si cayó
INTENTOS = 2          # por torre: si no cae, la vida o el nivel se leyeron mal
# Los caros esperan más: el Gigante pega cada 1,5 s, y a la 1:44 del 29-12-2026 tiró la Bola de fuego a una torre que él ya estaba acabando.
BARATO = 3            # un hechizo de este elixir o menos se gasta en una torre lateral aunque estén atacando
AL_RATO = {"poison": (160, 9.5)}      # lo que quita en total a nivel 11 (visto en el celular: 8 veces 20) y lo que tarda en saberse
QUIETA = 0.8          # segundos seguidos en la mano para creerse una carta: al entrar parece otra
FALTA = 2             # elixir que puede faltar para el hechizo que gana y que merece la pena esperar


def quita(carta: str, nivel: int) -> float:
    """Lo que ese hechizo le quita a una torre, o 0 si no se sabe."""
    if game_data.data()["cards"][carta]["type"] != "spell":
        return 0
    if carta in AL_RATO:
        return round(AL_RATO[carta][0] * 1.1 ** (nivel - 11))
    try:
        h = game_data.card_stats(carta, nivel).get("spell") or {}
    except game_data.BadLevel:
        return 0
    return (h.get("crown_tower_damage") or 0) * (h.get("waves") or 1)


class Remate:
    def __init__(self):
        self.debil, self.intentos, self.hasta = {}, {}, -99.0
        self.desde, self.ultima, self.sacada = {}, {}, -99.0
        self.guarda = False                                # el hechizo que gana está en la mano y falta poco elixir: no gastar en otra cosa

    def siguiente(self, s, t: float):
        """La carta que entrará en la mano. La foto pequeña no siempre se reconoce, pero el orden es fijo: entra la que lleva más tiempo fuera."""
        mano = {c.name for c in s.cards[1:] if c is not None}
        self.desde = {n: self.desde.get(n, t) for n in mano}
        for n, d in self.desde.items():
            if t - d >= QUIETA:
                self.ultima[n] = t
        if s.cards[0] is not None:
            return s.cards[0]
        fuera = [n for n in self.ultima if n not in mano]
        return Cards[min(fuera, key=self.ultima.get)] if len(mano) == 4 and len(self.ultima) == 8 and len(fuera) == 4 else None

    def saca(self, s):
        """La carta más barata que se puede tirar ya, en un sitio donde ayude a defender, para que entre la siguiente."""
        def tipo(c):
            return game_data.data()["cards"][c.name]["type"]
        vale = [(c.cost, i) for i in s.ready if (c := s.cards[i + 1]) is not None and c.cost <= s.elixir and tipo(c) != "spell"]
        if not vale:
            return None
        cerca = min(s.enemies, key=lambda e: e.position.tile_y, default=None)
        return min(vale)[1], 13 if cerca is not None and cerca.position.tile_x >= 9 else 4, 8

    def elegir(self, s, t: float):
        """(hueco, casilla x, casilla y) del hechizo que tira una torre, o ``None``. ``t``: segundo de la partida."""
        nivel, self.guarda = s.towers.ally_king.level, False
        entra = self.siguiente(s, t)
        if not nivel:
            return None
        # Mis cartas van algo por delante de mis torres: con torres de 3, la Bola de fuego quitó 91, que es nivel 5. En amistosas, todo a 11.
        nivel = nivel if nivel >= 11 else nivel + 1
        mano = [(quita(c.name, nivel), i) for i in s.ready if (c := s.cards[i + 1]) is not None and c.target_anywhere and c.cost <= s.elixir]
        fuerza = max(mano, default=(0, 0))[0]
        # Lo que se tendría con un poco de paciencia: solo cuenta si gana la partida.
        pronto = max((quita(c.name, nivel) for c in s.cards[1:] if c is not None and c.target_anywhere and c.cost <= s.elixir + FALTA), default=0)
        luego = quita(entra.name, nivel) if entra is not None and entra.target_anywhere else 0
        atacan = any(e.position.tile_y <= 14 for e in s.enemies)
        for torre, (x, y) in SITIOS.items():
            vida = getattr(s.towers, torre).hp
            gana = torre == "enemy_king" or s.timer.overtime          # en la prórroga, la primera torre decide
            if not 0 < vida <= fuerza:
                self.debil.pop(torre, None)
                if not gana or not 0 < vida <= max(pronto, luego) or t < self.hasta or self.intentos.get(torre, 0) >= INTENTOS:
                    continue
                if vida <= pronto:
                    self.guarda = True
                elif t >= self.sacada and (carta := self.saca(s)):
                    self.sacada = t + ESPERA
                    return carta
                continue
            desde = self.debil.setdefault(torre, t)
            hueco = min(m for m in mano if m[0] >= vida)[1]           # el más flojo que baste
            carta = s.cards[hueco + 1]
            caro = carta.cost > BARATO
            if t < self.hasta or self.intentos.get(torre, 0) >= INTENTOS or not gana and (
                    caro and atacan or t - desde < (CALMA_CARO if caro else CALMA)):
                continue
            self.guarda = False
            self.hasta = t + AL_RATO.get(carta.name, (0, ESPERA))[1]
            self.intentos[torre] = self.intentos.get(torre, 0) + 1
            return hueco, x, y
        return None
