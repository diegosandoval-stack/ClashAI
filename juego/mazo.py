"""Reconoce las 8 cartas de la cuenta mirando la mano durante una partida.

El lector del framework solo busca entre las 8 cartas que se le dicen: si una está mal escrita, la confunde con otra sin avisar.
Aquí se compara cada hueco de la mano con todas las cartas del juego. Lo aprendido se guarda en ``mazo_visto.json`` (en el PC, fuera
de git) y manda sobre ``ajustes.yaml``.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

from cerebro import features as F
from simulador.nombres import separa

ARCHIVO = Path(__file__).resolve().parents[1] / "mazo_visto.json"
PARECIDO = 0.3        # distancia máxima: con fotos reales de cartas la buena da menos de 0,1 y la siguiente más de 0,4
VECES = 5             # miradas hasta creerse una carta


class OjoMazo:
    def __init__(self, mazo, huellas=None, leer=None):
        """``mazo``: el que se está usando, con sus ``_ev1`` y ``_hero``. ``leer``: foto -> vectores de los huecos de la mano."""
        if huellas is None:
            from clashroyalebuildabot.detectors.card_detector import art_embeddings
            huellas = art_embeddings()
        utiles = [n for n in huellas if n == "blank" or F.carta_id(n.removesuffix("_ev1"))]
        self.nombres, self.vectores = utiles, np.stack([huellas[n] for n in utiles])
        self.leer = leer or lector()
        self.mazo = list(mazo)
        self.empezar()

    def empezar(self):
        """Partida nueva: puede ser con otro mazo."""
        self.vistas: Counter = Counter()

    def mira(self, foto):
        d = 1 - self.leer(foto) @ self.vectores.T
        for fila in d:
            if fila[i := int(fila.argmin())] <= PARECIDO and self.nombres[i] != "blank":
                self.vistas[self.nombres[i]] += 1

    def visto(self) -> list[str] | None:
        """El mazo de la cuenta, si ya se han visto claras 8 cartas y ni una más."""
        base, _ = separa(self.mazo)
        antes = dict(zip(base, self.mazo))
        cuenta: Counter = Counter()
        for n, v in self.vistas.items():
            cuenta[n.removesuffix("_ev1")] += v
        claras = sorted(c for c, v in cuenta.items() if v >= VECES)
        if len(claras) != 8:
            return None
        # Que una carta evolucione solo se ve cuando le toca; hasta entonces vale lo que ya se sabía.
        return [c + "_ev1" if self.vistas[c + "_ev1"] >= VECES else antes.get(c, c) for c in claras]

    def otro(self) -> list[str] | None:
        """El mazo de la cuenta si no es el que se está usando."""
        v = self.visto()
        return v if v and set(v) != set(self.mazo) else None

    def ajenas(self) -> list[str]:
        """Cartas claras de la mano que no están en el mazo que se está usando."""
        base, _ = separa(self.mazo)
        return sorted({n.removesuffix("_ev1") for n, v in self.vistas.items() if v >= VECES} - set(base))


def lector():
    from clashroyalebuildabot.constants.screenshot import CARD_BOXES
    from clashroyalebuildabot.detectors import openvino_model
    from clashroyalebuildabot.detectors.card_detector import MODEL_PATH
    from clashroyalebuildabot.utils.image import crop, resize
    modelo = openvino_model.load(MODEL_PATH)
    alto, ancho = modelo.input_size
    return lambda foto: modelo(np.stack([resize(crop(foto, c), (ancho, alto)) for c in CARD_BOXES]))


def guardado(ajustes, archivo: Path = ARCHIVO) -> list[str]:
    """El mazo aprendido, o el de los ajustes si aún no se ha aprendido ninguno."""
    try:
        mazo = json.loads(Path(archivo).read_text(encoding="utf-8"))
        if len(mazo) == 8 and all(F.carta_id(c) for c in separa(mazo)[0]):
            return mazo
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return list(ajustes)


def guardar(mazo, archivo: Path = ARCHIVO):
    Path(archivo).write_text(json.dumps(mazo), encoding="utf-8")
