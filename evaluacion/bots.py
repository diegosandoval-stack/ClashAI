"""Los bots que se pueden enfrentar. ``prototipo`` no se toca: es el punto de comparación."""
from __future__ import annotations

import functools
import random

from clashroyalebuildabot.actions import actions_for_deck
from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for
from clashroyalebuildabot.bot.policy import ScoringPolicy

from cerebro import features as F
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


def _numeros(ajustes):
    return {k: v if k in ("peso", "prisa", "pulso", "calma", "humano", "fe", "foco", "fino", "tono", "ganas", "limite", "bola") else int(v)
            for k, v in ajustes.items()}


def consejo(mazo, reloj, **ajustes):
    """Mastermind y Ss-babaaini decidiendo juntos. ``peso``: lo que cuenta Mastermind."""
    from juego.consejo import PoliticaConsejo
    return PoliticaConsejo(mazo, reloj=reloj, **_numeros(ajustes))


def especialista(mazo, reloj, **ajustes):
    """El especialista en Hog 2.6, como en el PC. ``atasco=0``: sin obligarle a jugar con el elixir lleno. ``nivel=16``: contarle la
    partida con cartas de nivel 16, con las que se entrenó, en vez de 11."""
    from juego.especialista import PoliticaEspecialista
    from juego.kata import EN_EL_PC
    nivel = int(ajustes.pop("nivel", 11))
    p = PoliticaEspecialista(mazo, reloj=reloj, **{**EN_EL_PC, "futuro": -1, **{k: v if k == "calma" else int(v) for k, v in ajustes.items()}})
    if nivel == 16:
        p.nivel, p.escala = 16, 1.6
    return p


def cryptonite(mazo, reloj, v=6, **ajustes):
    """``v``: 5 o 6 (versiones 0.5 y 0.6)."""
    from juego.cryptonite import PoliticaCryptonite
    return PoliticaCryptonite(mazo, reloj=reloj, version=f"0.{int(v)}", **{k: x if k == "calma" else int(x) for k, x in ajustes.items()})


def golem(mazo, reloj, v=3, **ajustes):
    from juego.onnxred import PoliticaGolem
    return PoliticaGolem(mazo, reloj=reloj, version=int(v), **_numeros(ajustes))


def pareja(mazo, reloj, v=0, **ajustes):
    """Mastermind con CRYPtonite (``v=0``), con GolemSmash (``v=2`` o ``v=3``) con los dos (``v=9``) o con los dos GolemSmash y CRYPtonite (``v=8``)."""
    from juego.onnxred import PoliticaPareja
    return PoliticaPareja(mazo, reloj=reloj, con={0: "cryptonite", 8: "cuarteto", 9: "trio"}.get(int(v), f"golem{int(v)}"), **_numeros(ajustes))


_antes = None


def antes(mazo, reloj, **ajustes):
    """``pareja`` con otra biblioteca del espejo, la del archivo ``ANTES``: para medir lo que cambia en ``espejo.cpp``. Para sacar una vieja:
    ``git worktree add /tmp/antes COMMIT && sh /tmp/antes/espejo/construir.sh $KATA``, y ``ANTES=/tmp/antes/espejo/libespejo.so``."""
    global _antes
    import os
    from pathlib import Path

    from juego import kata as K
    if _antes is None:
        suya, K.BIBLIOTECA = K.BIBLIOTECA, Path(os.environ["ANTES"])
        try:
            _antes = K.Kata()
        finally:
            K.BIBLIOTECA = suya
    ahora, K.kata = K.kata, lambda: _antes
    try:
        return pareja(mazo, reloj, **ajustes)
    finally:
        K.kata = ahora


# El bot del 30-12-2026, congelado como rival del plan de Kaggle (evaluacion/hoy.json): con todos sus ajustes escritos, para que un cambio de los
# de fábrica no lo mueva. ``pruebas/test_hoy.py`` comprueba que sigue jugando igual.
HOY = ("consejo:peso=0.5,pulso=1,prisa=0,humano=0,fe=1,juez=0,foco=0,fino=1,trio=0,calma=0.25,fija=0,paciencia=7,cada=5,ganas=0,piensa=0,adelanta=35,"
       "salva=1,limite=0,futuro=-1,adivina=0,rastrea=0,firme=1,con_paciencia")


def hoy(mazo, reloj):
    p = crear(HOY)(mazo, reloj)
    p.suerte = random.Random(0)                            # cuánto aguanta la carta elegida: en el PC es al azar; aquí, repetible
    p._suelta()
    p.solo_tiradas = False                                 # el arreglo es del 1-1-2027
    return p


def alumno(mazo, reloj):
    """``hoy`` con la red de Mastermind que diga la variable ``ALUMNO``: para el examen de la recién entrenada."""
    import os

    import juego.consejo as C
    from juego.mastermind import codigo
    original = C.PoliticaConsejo

    class Alumno(original):
        def _abrir(self):
            return codigo().MastermindBot(os.environ["ALUMNO"], device="cpu", threads=1)

    C.PoliticaConsejo = Alumno
    try:
        return hoy(mazo, reloj)
    finally:
        C.PoliticaConsejo = original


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


def _sin_reglas(resto):
    partes = [p for p in resto.split(",") if p]
    return ",".join(p for p in partes if not p.startswith(("sin_", "con_"))), [p for p in partes if p.startswith(("sin_", "con_"))]


def _apaga(p, reglas):
    """El mismo bot sin alguna de nuestras reglas, para medir si ayudan: ``sin_suelo``, ``sin_remate``, ``sin_prorroga``. Y
    ``con_paciencia``, lo que solo hace en el PC."""
    nueva, elige = p._nueva_partida, p.choose

    def _nueva_partida():
        nueva()
        if "sin_suelo" in reglas:
            p.suelo.sirve = lambda *a: True
        if "sin_remate" in reglas:
            p.remate.elegir = lambda *a: None
    if "sin_prorroga" in reglas:
        p.prorroga = False
    p._nueva_partida = _nueva_partida
    p._nueva_partida()
    if "con_paciencia" in reglas:                          # como en el PC (juego/motor.py): deja elegida la próxima carta antes de tirarla
        p.paciente = True

        def choose(state):
            jugada = elige(state)
            if jugada is None and (h := p.proxima(state)) is not None and state.cards[h + 1] is not None:
                if p.sujeta is None or p.sujeta[0] != F.carta_id(state.cards[h + 1].name):
                    p.sujetar(state.cards[h + 1].name)
            return jugada
        p.choose = choose
    return p


def crear(nombre: str):
    """``vidente:umbral=0.3,red_de=modelo/otra.pt`` es el bot vidente con esos ajustes."""
    base, _, resto = nombre.partition(":")
    resto, quitadas = _sin_reglas(resto)
    ajustes = {k: v if k == "red_de" else float(v) for k, v in (p.split("=") for p in resto.split(",") if p)}
    nuevo = functools.partial(BOTS[base], **ajustes) if ajustes else BOTS[base]
    return (lambda mazo, reloj: _apaga(nuevo(mazo, reloj), quitadas)) if quitadas else nuevo


BOTS = {"especialista": especialista, "prototipo": prototipo, "fase2": fase2, "vidente": vidente, "kata": kata, "babaaini": babaaini, "mastermind": mastermind, "consejo": consejo, "cryptonite": cryptonite, "golem": golem, "pareja": pareja, "antes": antes, "azar": azar, "hoy": hoy, "alumno": alumno}
