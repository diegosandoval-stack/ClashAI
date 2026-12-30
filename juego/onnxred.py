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
from .cryptonite import MEMORIA, red as cryptonite

CARPETA = Path(os.environ.get("REDES", Path(__file__).parents[1] / "redes"))
GOLEM = {3: "golemsmash_s90.onnx", 2: "golemsmash_v2.onnx"}


@functools.cache
def golem(version: int):
    import onnxruntime as ort
    opciones = ort.SessionOptions()
    opciones.intra_op_num_threads = opciones.inter_op_num_threads = 1
    sesion = ort.InferenceSession(str(CARPETA / GOLEM[version]), opciones, providers=["CPUExecutionProvider"])

    def mirar(o, m):
        primero, casillas = sesion.run(["first_logp", "tile_logp"], {"observations": o[None], "masks": m[None].astype(bool)})
        return primero[0], casillas[0]
    return mirar


class PoliticaGolem(PoliticaBabaaini):
    nivel, escala = 16, 1.6

    def __init__(self, *args, version: int = 3, **ajustes):
        self.version = version
        super().__init__(*args, **ajustes)

    def _abrir(self):
        return golem(self.version)


class PoliticaPareja(PoliticaConsejo):
    """El ``consejo`` de siempre con otro segundo voto: ``con`` es ``cryptonite`` o ``golem2`` / ``golem3``."""

    def __init__(self, *args, con: str = "cryptonite", **ajustes):
        self.con = con
        self.memoria, self.anterior = np.zeros((1, MEMORIA), np.int32), 0
        super().__init__(*args, **ajustes)

    def _segundo(self):
        if self.con.startswith("golem"):
            return golem(int(self.con[-1]))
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
