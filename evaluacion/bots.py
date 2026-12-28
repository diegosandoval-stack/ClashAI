"""Los bots que se pueden enfrentar. ``prototipo`` no se toca: es el punto de comparación."""
from __future__ import annotations

import functools
import random

from clashroyalebuildabot.actions import actions_for_deck
from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for
from clashroyalebuildabot.bot.policy import ScoringPolicy

from juego.defensa import Defensa
from juego.politica import PoliticaCerebro, cargar_cerebro

cerebro = functools.cache(cargar_cerebro)


def prototipo(mazo, reloj):
    return PoliticaCerebro(mazo, cerebro=cerebro(), reloj=reloj, reglas=ScoringPolicy(actions_for_deck(mazo)))


def fase2(mazo, reloj, **ajustes):
    return PoliticaCerebro(mazo, cerebro=cerebro(), reloj=reloj, reglas=Defensa(**ajustes))


class _Azar:
    """Cartas al azar en sitios al azar. Cualquier bot decente tiene que ganarle casi siempre."""

    def __init__(self, reloj):
        self.reloj, self.r, self.sigue = reloj, random.Random(0), 0.0

    def choose(self, state):
        if self.reloj() < self.sigue or not (mano := affordable_hand(state)):
            return None
        self.sigue = self.reloj() + self.r.uniform(1, 5)
        i, carta = self.r.choice(mano)
        return Play(i, *self.r.choice(tiles_for(carta, state)))


def azar(mazo, reloj):
    return _Azar(reloj)


def crear(nombre: str):
    """``fase2:reserva=3,hechizos=1`` es el bot fase2 con esos ajustes."""
    base, _, resto = nombre.partition(":")
    ajustes = {k: float(v) for k, v in (p.split("=") for p in resto.split(",") if p)}
    return functools.partial(BOTS[base], **ajustes) if ajustes else BOTS[base]


BOTS = {"prototipo": prototipo, "fase2": fase2, "azar": azar}
