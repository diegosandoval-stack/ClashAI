"""Otro cerebro para el mismo espejo: CRYPtonite (huggingface.co/crip-torium/CRYPtonite, CC BY-NC 4.0, sin uso comercial).

Lee la partida en el mismo formato que Ss-babaaini y Mastermind. La diferencia es que lleva su propia memoria de la partida: hay
que devolvérsela en cada mirada, y decirle qué jugada se hizo de verdad. La red no está en git: ``CRYPTONITE`` es su carpeta.
"""
from __future__ import annotations

import functools
import io
import os
import re
from pathlib import Path

import numpy as np

from .babaaini import UN_HILO, PoliticaBabaaini

CARPETA = Path(os.environ.get("CRYPTONITE", Path(__file__).parents[1] / "cryptonite"))
MEMORIA = 2902
PRECISION = "f32"


def sin_entrenar(ruta) -> io.BytesIO:
    """La red tal cual, pero con el modo de entrenar apagado en sus 26 ``Dropout`` (van a 0: no hacen nada). OpenVINO no la abre si no."""
    datos, marca, desde, veces = bytearray(Path(ruta).read_bytes()), b"\x10\x09\x4a\x01\x01", 0, 0
    while (i := datos.find(marca, desde)) >= 0:
        desde = i + 1
        nombres = re.findall(rb"/[\w./]*Constant_\d+_output_0", bytes(datos[max(0, i - 140):i]))
        if nombres and not nombres[-1].startswith(b"/net/Constant_"):
            datos[i + 4] = 0
            veces += 1
    if veces != 26:
        raise RuntimeError(f"CRYPtonite no es la versión esperada: {veces} marcas")
    return io.BytesIO(bytes(datos))


class Sesion:
    """Una red ONNX abierta con OpenVINO, que es lo que ya hay en el PC."""

    def __init__(self, ruta, precision: str = "f32"):
        import openvino as ov
        nucleo = ov.Core()
        self.modelo = nucleo.compile_model(nucleo.read_model(sin_entrenar(ruta) if "CRYPtonite" in str(ruta) else str(ruta)), "CPU",
                                           {**UN_HILO, "INFERENCE_PRECISION_HINT": precision})
        self.nombres = [s.any_name for s in self.modelo.outputs]

    def run(self, nombres, entradas):
        salida = self.modelo(entradas)
        return [np.array(salida[n]) for n in nombres or self.nombres]


@functools.cache
def red(version: str):
    return Sesion(archivo(version), PRECISION)


def archivo(version: str = "0.6") -> Path:
    return CARPETA / f"CRYPtonite-v{version}.onnx"


class Voz:
    """CRYPtonite opinando junto a otros (``mas`` en ``juego/consejo.py``): lleva su memoria de la partida y lo último que se tiró de verdad."""

    def __init__(self, version: str = "0.6", tono: float = 1.0):
        """``tono``: 2,5 es la firmeza que recomienda su autor (temperatura 0,1) cuando los demás van a 0,25."""
        self.sesion, self.tono = red(version), tono
        self.nueva()

    def nueva(self):
        self.memoria, self.anterior = np.zeros((1, MEMORIA), np.int32), 0

    def tirada(self, accion: int):
        self.anterior = accion

    def __call__(self, o, m):
        primero, casillas, self.memoria = self.sesion.run(None, {
            "observations": o[None], "masks": m[None].astype(bool),
            "memory": self.memoria, "last_action": np.array([self.anterior], np.int64)})
        self.anterior = 0
        if self.tono != 1:
            primero[0, 1:5] *= self.tono
            casillas = casillas * self.tono
        return np.maximum(primero[0], -60.0), casillas[0]          # segura de esperar, puntúa las cartas con -inf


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
