"""Otras redes ONNX con el formato de crforge (GolemSmash, CRYPtonite) para compararlas, solas o de pareja con Mastermind.

Las redes no están en git: ``REDES`` es la carpeta donde están bajadas. Nada de aquí ejecuta código de sus autores.
"""
from __future__ import annotations

import functools
import os
from pathlib import Path

from .babaaini import PoliticaBabaaini
from .consejo import PoliticaConsejo
from .cryptonite import PRECISION, Sesion, Voz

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
    """El ``consejo`` de siempre con otro segundo voto: ``con`` es ``cryptonite`` o ``golem2`` / ``golem3``; ``trio``, los dos primeros a la vez;
    ``cuarteto``, los tres. ``tono``: con qué firmeza opina CRYPtonite en el trío."""

    def __init__(self, *args, con: str = "cryptonite", tono: float = 1.0, **ajustes):
        self.con, self.tono = con, tono
        super().__init__(*args, **ajustes)

    def _segundo(self):
        if self.con in ("trio", "cuarteto"):
            return golem(2)
        return golem(int(self.con[-1])) if self.con.startswith("golem") else Voz()

    def _otras(self):
        return {"trio": lambda: (Voz(tono=self.tono),), "cuarteto": lambda: (Voz(), golem(3))}.get(self.con, tuple)()
