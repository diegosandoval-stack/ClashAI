"""Otro cerebro para el mismo espejo: CRYPtonite (huggingface.co/crip-torium/CRYPtonite, CC BY-NC 4.0, sin uso comercial).

Lee la partida en el mismo formato que Ss-babaaini y Mastermind. La diferencia es que lleva su propia memoria de la partida: hay
que devolvérsela en cada mirada, y decirle qué jugada se hizo de verdad. La red no está en git: ``CRYPTONITE`` es su carpeta.
"""
from __future__ import annotations

import functools
import os
from pathlib import Path

import numpy as np

from .babaaini import PoliticaBabaaini

CARPETA = Path(os.environ.get("CRYPTONITE", Path(__file__).parents[1] / "cryptonite"))
MEMORIA = 2902


@functools.cache
def red(version: str):
    import onnxruntime as ort
    opciones = ort.SessionOptions()
    opciones.intra_op_num_threads = opciones.inter_op_num_threads = 1
    return ort.InferenceSession(str(CARPETA / f"CRYPtonite-v{version}.onnx"), opciones, providers=["CPUExecutionProvider"])


class PoliticaCryptonite(PoliticaBabaaini):
    nivel, escala = 16, 1.6          # entrenada con cartas de nivel 16, como Ss-babaaini

    def __init__(self, *args, calma: float = 0.1, version: str = "0.6", **ajustes):
        """``calma``: 0,1 es la temperatura que recomienda su autor."""
        self.version = version
        super().__init__(*args, calma=calma, **ajustes)

    def _abrir(self):
        return red(self.version)

    def _nueva_partida(self):
        super()._nueva_partida()
        self.memoria = np.zeros((1, MEMORIA), np.int32)
        self.anterior = 0                                  # la jugada que se hizo en la mirada anterior (0: ninguna)

    def _accion(self, o, m) -> int:
        primero, casillas, self.memoria = self.red.run(None, {
            "observations": o[None], "masks": m[None].astype(bool),
            "memory": self.memoria, "last_action": np.array([self.anterior], np.int64)})
        self.anterior = 0
        celdas = m[1:2305].reshape(4, 576)
        legal = celdas.any(1)
        if not legal.any() or self.dado.random() < np.exp(min(0.0, float(primero[0, 0]))):
            return 0
        h = self._escoge(primero[0, 1:5], legal)
        return 1 + h * 576 + self._escoge(casillas[0, h], celdas[h] > 0)

    def _tirar(self, carta, hueco, casilla, *resto):
        jugada = super()._tirar(carta, hueco, casilla, *resto)
        if jugada is not None:
            self.anterior = 1 + hueco * 576 + int(casilla)
        return jugada
