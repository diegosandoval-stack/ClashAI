"""Otras redes ONNX con el formato de crforge (GolemSmash, CRYPtonite) para compararlas, solas o de pareja con Mastermind.

Las redes no están en git: ``REDES`` es la carpeta donde están bajadas. Nada de aquí ejecuta código de sus autores.
"""
from __future__ import annotations

import functools
import os
from pathlib import Path

import numpy as np

from .babaaini import PoliticaBabaaini
from .consejo import PoliticaConsejo
from .cryptonite import MEMORIA, PRECISION, Sesion
from .cryptonite import red as cryptonite

CARPETA = Path(os.environ.get("REDES", Path(__file__).parents[1] / "redes"))
GOLEM = {3: "golemsmash_s90.onnx", 2: "golemsmash_v2.onnx"}


@functools.cache
def golem(version: int):
    sesion = Sesion(CARPETA / GOLEM[version], PRECISION)

    def mirar(o, m):
        primero, casillas = sesion.run(["first_logp", "tile_logp"], {"observations": o[None], "masks": m[None].astype(bool)})
        return primero[0], casillas[0]
    return mirar


@functools.cache
def valor_golem():
    """Cómo ve GolemSmash v2 varias partidas a la vez, de -1 (pierdo) a 1 (gano)."""
    sesion = Sesion(CARPETA / GOLEM[2], PRECISION)
    return lambda o, m: sesion.run(["value"], {"observations": o, "masks": m.astype(bool)})[0].reshape(-1)


class PoliticaGolem(PoliticaBabaaini):
    nivel, escala = 16, 1.6

    def __init__(self, *args, version: int = 3, **ajustes):
        self.version = version
        super().__init__(*args, **ajustes)

    def _abrir(self):
        return golem(self.version)


class PoliticaPareja(PoliticaConsejo):
    """El ``consejo`` de siempre con otro segundo voto: ``con`` es ``cryptonite`` o ``golem2`` / ``golem3``; ``trio``, los dos primeros a la vez."""

    def __init__(self, *args, con: str = "cryptonite", **ajustes):
        self.con = con
        self.memoria, self.anterior = np.zeros((1, MEMORIA), np.int32), 0
        super().__init__(*args, **ajustes)

    def _segundo(self):
        if self.con == "trio":
            self.mas = (self._cryptonite(),)
            return golem(2)
        if self.con.startswith("golem"):
            return golem(int(self.con[-1]))
        return self._cryptonite()

    def _cryptonite(self):
        sesion = cryptonite("0.6")

        def mirar(o, m):
            primero, casillas, self.memoria = sesion.run(None, {
                "observations": o[None], "masks": m[None].astype(bool),
                "memory": self.memoria, "last_action": np.array([self.anterior], np.int64)})
            self.anterior = 0
            return np.maximum(primero[0], -60.0), casillas[0]      # segura de esperar, puntúa las cartas con -inf
        return mirar

    def _nueva_partida(self):
        super()._nueva_partida()
        self.memoria, self.anterior = np.zeros((1, MEMORIA), np.int32), 0

    def _tirar(self, carta, hueco, casilla, *resto):
        jugada = super()._tirar(carta, hueco, casilla, *resto)
        if jugada is not None:
            self.anterior = 1 + hueco * 576 + int(casilla)
        return jugada
