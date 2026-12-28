"""La defensa: qué carta poner, y dónde, cuando el rival ataca mi lado.

Cumple la interfaz ``Policy`` del framework. No depende del mazo: usa los datos de cada tropa (vida, si vuela, si
solo ataca edificios), así que sirve para Hog 2.6 y para las cartas iniciales.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for
from clashroyalebuildabot.game import game_data
from clashroyalebuildabot.game.cards import Cards

DATOS = game_data.data()
TROPAS = DATOS["units"]
TARDA = 2.1               # segundos entre decidir y que la tropa actúe (toque + despliegue)
ORILLA = 14               # última fila de mi lado
TORRE_Y = 8               # a esta altura ya pega a mi torre
MIRA, MIRA_RAPIDAS = 17, 21   # desde qué fila se vigila; las que van a edificios, antes

NUNCA = {"hog_rider", "giant", "golem", "royal_giant", "balloon", "goblin_barrel", "battle_ram", "ram_rider",
         "wall_breakers", "miner", "lava_hound", "electro_giant", "elixir_golem", "goblin_drill"}
RODANTES = {"the_log", "barbarian_barrel"}


def _valores() -> dict[str, float]:
    """Elixir que vale cada tropa: el costo de su carta entre las que salen."""
    v: dict[str, float] = {}
    for c in DATOS["cards"].values():
        n = sum(s["count"] for s in c.get("summons", ()))
        for s in c.get("summons", ()):
            v[s["unit"]] = min(v.get(s["unit"], 99.0), c["cost"] / n)
    return v


VALOR = _valores()


@dataclass
class Amenaza:
    nombre: str
    x: float
    y: float
    valor: float
    vida: int
    vuela: bool
    a_edificios: bool
    velocidad: float      # casillas por segundo

    def en(self, segundos: float) -> tuple[float, float]:
        """Dónde estará si sigue hacia mi torre."""
        y = max(TORRE_Y, self.y - self.velocidad * segundos) if self.y > TORRE_Y else self.y
        torre = 3 if self.x < 9 else 14
        x = self.x + (torre - self.x) * min(1.0, (self.y - y) / max(1.0, self.y - TORRE_Y))
        return x, y


def amenazas(state, todo: bool = False) -> list[Amenaza]:
    salida = []
    for d in state.enemies:
        u = TROPAS.get(d.unit.name)
        if u is None or u["building"] or u["projectile"]:
            continue
        if not todo and d.position.tile_y > (MIRA_RAPIDAS if u["targets_only_buildings"] else MIRA):
            continue
        salida.append(Amenaza(d.unit.name, d.position.tile_x, d.position.tile_y, VALOR.get(d.unit.name, 1.0),
                              u["hitpoints"] or 1, bool(u["flying"]), bool(u["targets_only_buildings"]),
                              (u["speed"] or 60) / 60))
    return salida


class Defensa:
    """``choose(state)`` devuelve la mejor defensa, o ``None`` si no hace falta o no hay con qué."""

    def __init__(self, cubrir: float = 1.0, minimo: float = 1.5):
        self.cubrir = cubrir      # cuántos defensores hacen falta por cada elixir que ataca
        self.minimo = minimo      # por debajo de este elixir atacando, se encarga la torre
        self.deja_atacar = False  # si no defiendo, ¿puede la red usar el elixir?

    def choose(self, state) -> Play | None:
        a = amenazas(state)
        total = sum(e.valor for e in a)
        self.deja_atacar = True
        if jugada := self._hechizo_rentable(state):
            return jugada
        if total < self.minimo:
            return None
        mios = 0.0
        for d in state.allies:
            u = TROPAS.get(d.unit.name)
            if u and d.position.tile_y <= ORILLA and not (u["targets_only_buildings"] and d.unit.name != "ice_golem"):
                mios += VALOR.get(d.unit.name, 1.0)
        falta = total * self.cubrir - mios
        if falta <= 0:
            return None
        mejor, jugada = 0.0, None
        for i, carta in affordable_hand(state):
            r = self._con(carta, a, state)
            if r and r[0] > mejor:
                mejor, jugada = r[0], Play(i, *_legal(carta, r[1], r[2], state))
        if jugada is None:
            self.deja_atacar = False      # hay peligro y nada que poner: guardar elixir
        return jugada

    def puede_atacar(self, carta, state) -> bool:
        """La red no ve el tablero y tira los hechizos sin blanco: solo la dejo si el elixir está lleno."""
        return state.elixir >= 10 or DATOS["cards"][carta.name]["type"] != "spell"

    def _hechizo_rentable(self, state) -> Play | None:
        """Un hechizo que elimina más de lo que cuesta, en cualquier parte, o que remata una torre."""
        todas = amenazas(state, todo=True)
        torres = [((3, 25), state.towers.left_enemy_princess.hp), ((14, 25), state.towers.right_enemy_princess.hp)]
        mejor, jugada = 0.0, None
        for i, carta in affordable_hand(state):
            if DATOS["cards"][carta.name]["type"] != "spell":
                continue
            h = game_data.card_stats(carta.name).get("spell") or {}
            for (x, y), vida in torres:
                if carta.target_anywhere and 0 < vida <= (h.get("crown_tower_damage") or 0) * (h.get("waves") or 1):
                    return Play(i, x, y)
            r = self._hechizo(carta, DATOS["cards"][carta.name], todas, 1.0)
            if r and r[0] > mejor:
                mejor, jugada = r[0], Play(i, *_legal(carta, r[1], r[2], state))
        return jugada

    def _con(self, carta, a: list[Amenaza], state):
        """(puntos, x, y) de defender con esta carta, o None."""
        info = DATOS["cards"][carta.name]
        if carta.name in NUNCA or carta == Cards.MIRROR:
            return None
        if info["type"] == "spell":
            return self._hechizo(carta, info, a)
        aire = sum(e.valor for e in a if e.vuela)
        suelo = sum(e.valor for e in a if not e.vuela)
        edificios = sum(e.valor for e in a if e.a_edificios and not e.vuela)
        peor = max(a, key=lambda e: e.valor * (1 + 0.5 * (e.y < 12)))
        x, y = peor.en(TARDA)
        centro = 8 if peor.x < 9 else 9
        grupo = len(a) >= 3 and max(e.vida for e in a) < 250
        if info["type"] == "building":
            u = TROPAS.get(carta.units[0].name) if carta.units else None
            if not u or not u["damage"]:
                return None
            sirve = suelo + (aire if u["attacks_air"] else 0)
            if y < 7:                      # ya pasó: el edificio no lo distrae
                sirve *= 0.4
            return (sirve + 1.5 * edificios) * 1.2 - 0.3 * carta.cost, centro, 10
        u = TROPAS.get(carta.units[0].name) if carta.units else None
        if u is None:
            return None
        cuantas = sum(s["count"] for s in info.get("summons", ())) or 1
        if carta.name == "ice_golem":     # distrae a quien ataca tropas; a un Montapuercos no lo para
            distrae = sum(e.valor for e in a if not e.a_edificios and not e.vuela)
            return (0.9 * distrae - 0.3 * carta.cost, centro, 10) if distrae else (0.1, round(x), max(2, round(y)))
        sirve = suelo + (aire if u["attacks_air"] else 0)
        if not sirve:
            return None
        if "spirit" in carta.name:
            return (0.55 if not grupo else 0.9) * sirve - 0.3 * carta.cost, round(x), max(3, round(y) - 2)
        if u["range"] and u["range"] >= 4:                       # tirador: lejos y hacia el centro
            lado = 6 if peor.x < 9 else 11
            return 0.95 * sirve - 0.2 * carta.cost, lado, min(max(2, round(y) - 5), 9)
        if cuantas >= 3 and (u["hitpoints"] or 0) < 150:         # enjambre: rodear a uno grande
            daño_area = any(TROPAS[e.nombre]["area_damage_radius"] for e in a)
            f = 0.35 if daño_area or grupo else 1.0
            return f * sirve - 0.3 * carta.cost, round(x), min(ORILLA, max(3, round(y)))
        return 0.95 * sirve - 0.25 * carta.cost, round((x + centro) / 2), min(ORILLA, max(3, round(y) - 1))

    def _hechizo(self, carta, info, a: list[Amenaza], exige: float = 0.8):
        h = info.get("spell")
        if not h or not h.get("damage") or not h.get("radius"):
            return None
        daño = game_data.card_stats(carta.name)["spell"]["damage"] * (h["waves"] or 1)
        multiplica = game_data.data()["multipliers"][game_data.DEFAULT_LEVEL - 1] / 100
        mejor = None
        for centro in a:
            if carta.name in RODANTES:
                cx, cy = centro.en(1.2)
                if cy > ORILLA + 8:
                    continue                             # rueda unas 10 casillas desde mi lado
                dentro = [e for e in a if not e.vuela and abs(e.en(1.2)[0] - cx) <= h["radius"]
                          and -1 <= e.en(1.2)[1] - cy <= 7]
                y = round(cy) - 2
            else:
                cx, cy = centro.en(1.6)
                dentro = [e for e in a if math.dist(e.en(1.6), (cx, cy)) <= h["radius"]]
                y = round(cy)
            gana = sum(e.valor * min(1.0, daño / (e.vida * multiplica)) ** 1.5 for e in dentro)
            if gana >= exige * carta.cost and (mejor is None or gana > mejor[0]):
                mejor = (gana, round(cx), y)
        return (mejor[0] * 1.3 - 0.3 * carta.cost, mejor[1], mejor[2]) if mejor else None


def _legal(carta, x: int, y: int, state) -> tuple[int, int]:
    """La casilla permitida más cercana."""
    return tuple(min(tiles_for(carta, state), key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2))
