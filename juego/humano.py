"""Tercer voto del ``consejo``: qué carta y en qué casilla la tirarían los buenos jugadores de IL_Replay (``entrenamiento/imitar.py --solo-buenos``).

Ve lo mismo que el detector (tropas, torres, elixir y cartas jugadas), no el espejo. Apagado mientras no demuestre que gana partidas.
"""
from __future__ import annotations

import functools
import os

import numpy as np
import torch

from cerebro import features as F
from cerebro import tablero as T
from cerebro.vidente import cargar

from .politica import RAIZ
from .vidente import PoliticaVidente

abrir = functools.cache(lambda ruta: cargar(ruta))


class Humano:
    def __init__(self, ruta=None):
        self.red, self.torres = abrir(str(ruta or os.environ.get("HUMANO") or RAIZ / "modelo" / "humano.pt")), T.Torres()

    @torch.no_grad()
    def mira(self, politica, state) -> bool:
        """Lee la partida. ``politica``: de ella salen el mazo, el reloj y las cartas jugadas."""
        self.eventos, self.mazo = politica.eventos, list(politica.mazo)
        self.x = PoliticaVidente.entrada(self, state, politica.reloj() - politica.inicio)
        self.r, self.fc, self.plano = self.red(*self.x)
        self.puntos = self.red.que(self.fc).squeeze(-1)[0].numpy().astype(np.float64)
        return True

    def cartas(self, mias, vale) -> np.ndarray:
        """Cuánto le gusta cada uno de los cuatro huecos (logaritmo de la probabilidad entre los que se pueden tirar)."""
        z = np.array([self.puntos[self.mazo.index(c)] if c in self.mazo else np.nan for c in mias])
        if np.isnan(z).all():
            return np.zeros(4)
        z = np.where(np.isnan(z), np.nanmean(z), z)
        v = np.asarray(vale, bool)
        return z - np.logaddexp.reduce(z[v]) if v.any() else np.zeros(4)

    @torch.no_grad()
    def casillas(self, carta) -> np.ndarray:
        if carta not in self.mazo:
            return np.zeros(F.W * F.H)
        z = self.red.casillas(self.r, self.fc, self.plano, torch.tensor([self.mazo.index(carta)]))[0]
        return torch.log_softmax(z, 0).numpy().astype(np.float64)
