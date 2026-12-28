"""Los bots que se pueden enfrentar. ``prototipo`` no se toca: es el punto de comparación."""
from __future__ import annotations

import functools
import random

from clashroyalebuildabot.actions import actions_for_deck
from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for
from clashroyalebuildabot.bot.policy import ScoringPolicy

from cerebro.vidente import cargar
from juego.defensa import Defensa
from juego.kata import PoliticaKata
from juego.politica import PoliticaCerebro, cargar_cerebro
from juego.vidente import PoliticaVidente

cerebro = functools.cache(cargar_cerebro)
red = functools.cache(cargar)


def prototipo(mazo, reloj):
    return PoliticaCerebro(mazo, cerebro=cerebro(), reloj=reloj, reglas=ScoringPolicy(actions_for_deck(mazo)))


def fase2(mazo, reloj, **ajustes):
    return PoliticaCerebro(mazo, cerebro=cerebro(), reloj=reloj, reglas=Defensa(**ajustes))


def vidente(mazo, reloj, red_de="modelo/vidente.pt", defensa=0, **ajustes):
    return PoliticaVidente(mazo, red=red(red_de), reloj=reloj, reglas=Defensa() if defensa else None, **ajustes)


def kata(mazo, reloj, **ajustes):
    return PoliticaKata(mazo, reloj=reloj, **{k: int(v) for k, v in ajustes.items()})


def babaaini(mazo, reloj, **ajustes):
    from juego.babaaini import PoliticaBabaaini
    return PoliticaBabaaini(mazo, reloj=reloj, **{k: v if k == "calma" else int(v) for k, v in ajustes.items()})


def mastermind(mazo, reloj, **ajustes):
    from juego.mastermind import PoliticaMastermind
    return PoliticaMastermind(mazo, reloj=reloj, **{k: int(v) for k, v in ajustes.items()})


def consejo(mazo, reloj, **ajustes):
    """Mastermind y Ss-babaaini decidiendo juntos. ``peso``: lo que cuenta Mastermind."""
    from juego.consejo import PoliticaConsejo
    return PoliticaConsejo(mazo, reloj=reloj, **{k: v if k == "peso" else int(v) for k, v in ajustes.items()})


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
    """``vidente:umbral=0.3,red_de=modelo/otra.pt`` es el bot vidente con esos ajustes."""
    base, _, resto = nombre.partition(":")
    ajustes = {k: v if k == "red_de" else float(v) for k, v in (p.split("=") for p in resto.split(",") if p)}
    return functools.partial(BOTS[base], **ajustes) if ajustes else BOTS[base]


BOTS = {"prototipo": prototipo, "fase2": fase2, "vidente": vidente, "kata": kata, "babaaini": babaaini, "mastermind": mastermind, "consejo": consejo, "azar": azar}
