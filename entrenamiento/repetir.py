"""Repite partidas humanas de IL_Replay en RoyaleSim para saber qué había en el tablero en cada decisión."""
from __future__ import annotations

import re
from itertools import combinations, permutations

from cerebro import features as F
from simulador.partida import CASILLA, ELIXIR_INICIAL

LADOS = ("team", "opponent")
TORRES = {"tower-princess": None, "cannoneer": "Cannoneer", "dagger-duchess": "DaggerDuchess", "royal-chef": "ChefTower"}
FORMA = {"ev1": 1, "hero": 2}


def reparto(mazo, jugadas):
    """Un orden del mazo (4 en mano y 4 en cola) con el que todas las jugadas eran posibles, o ``None``."""
    for mano in combinations(mazo, 4):
        resto = [c for c in mazo if c not in mano]
        if jugadas and jugadas[0] not in mano:
            continue
        for cola in permutations(resto):
            tengo, espera = set(mano), list(cola)
            for c in jugadas:
                if c not in tengo:
                    break
                tengo.remove(c)
                espera.append(c)
                tengo.add(espera.pop(0))
            else:
                return [*mano, *cola]
    return None


class Repeticion:
    """Una partida lista para repetirse. ``error`` dice por qué no se puede."""

    def __init__(self, motor, payload: dict):
        self.m, self.error = motor, None
        self.nombre_de = getattr(motor, "_por_id", None)
        if self.nombre_de is None:
            self.nombre_de = motor._por_id = {F.carta_id(n): n for n in motor.id_de if F.carta_id(n)}
        b = payload["battle"]
        self.mazos, formas, niveles, torres, reyes = [], [], [], [], []
        self.jugadas = [[], []]                            # (tick, carta, x, y) en unidades del motor
        for e in sorted(payload["events"], key=lambda e: (e["replay_tick_20hz"], e["source_index"])):
            if e["kind"] == "play_card" and e.get("coordinates"):
                p = e["coordinates"]["native_world_units"]
                self.jugadas[LADOS.index(e["side"])].append(
                    (e["replay_tick_20hz"], F.carta_id(re.sub("-(ev1|hero)", "", e["card_key"])),
                     p["x"] * CASILLA // 1000, p["y"] * CASILLA // 1000))
        for i, lado in enumerate(LADOS):
            if len(b[lado]["players"]) != 1:
                self.error = "no es 1 contra 1"
                return
            j = b[lado]["players"][0]
            info = {}
            for c in j["deck"]:
                forma = re.search("-(ev1|hero)", c["card_key"])
                info[F.carta_id(re.sub("-(ev1|hero)", "", c["card_key"]))] = (
                    FORMA[forma[1]] if forma else 0, c["level"])
            if len(info) != 8 or any(c not in self.nombre_de for c in info):
                self.error = "carta desconocida"
                return
            orden = reparto(list(info), [p[1] for p in self.jugadas[i]])
            if orden is None:
                self.error = "sin reparto posible"
                return
            torre = j.get("tower_card") or {}
            if torre.get("card_key") not in TORRES:
                self.error = "torre desconocida"
                return
            self.mazos.append(orden)
            formas.append([info[c][0] for c in orden])
            niveles.append([info[c][1] for c in orden])
            torres.append(TORRES[torre["card_key"]])
            reyes.append(torre["level"])
        motor.b.set_command_delay_ticks(0, 0)
        try:
            motor.b.reset(seed=1, decks=[[motor.id_de[self.nombre_de[c]] for c in m] for m in self.mazos], shuffle=0,
                          start_tick=0, elixir_milli=[ELIXIR_INICIAL] * 2, tower_hp=None, spawns=[], levels=niveles,
                          tower_levels=reyes, forms=formas, tower_troops=torres)
        except ValueError as e:
            self.error = "el motor no la acepta: " + re.sub(r"[\d'\"]+", "", str(e))[:60]

    def poner(self, lado: int, carta: int, x: int, y: int, mano) -> bool:
        id_ = self.m.id_de[self.nombre_de[carta]]
        return id_ in mano and self.m.b.step([(lado, mano.index(id_), x, y)], 0)[0][1] == 0
