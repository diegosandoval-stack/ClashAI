"""Un solo bot con dos cerebros: Mastermind y Ss-babaaini deciden juntos cada jugada (tirar o esperar, qué carta y dónde).

Cada uno opina con sus probabilidades y se promedian. Así no hay que elegir cerebro según el mazo.
"""
from __future__ import annotations

import numpy as np
from clashroyalebuildabot.game import game_data

from cerebro import features as F

from .babaaini import PoliticaBabaaini, red
from .mastermind import PoliticaMastermind, codigo

DATOS = game_data.data()["cards"]


def es_hechizo(carta: int) -> bool:
    return carta > 0 and DATOS[F.NOMBRES[carta - 1]]["type"] == "spell"


class PoliticaConsejo(PoliticaMastermind):
    def __init__(self, *args, peso: float = 0.5, pulso: float = 1.0, **ajustes):
        """``peso``: cuánto cuenta Mastermind; el resto es de Ss-babaaini. ``pulso``: menos de 1 = apuntar los hechizos a lo más
        claro en vez de sortear entre las casillas buenas."""
        super().__init__(*args, **ajustes)
        self.peso, self.pulso, self.otra = peso, pulso, red()
        self.idea = None                                   # para la vista: ganas de tirar (0 a 1) y cuánto le gusta cada carta

    def _mirar_otro(self):
        yo = self.nivel, self.escala
        self.nivel, self.escala = PoliticaBabaaini.nivel, PoliticaBabaaini.escala
        try:
            return self.mirar()
        finally:
            self.nivel, self.escala = yo

    def _idea(self, tirar, gusta):
        def reparte(v):
            v = np.exp(np.clip(np.asarray(v, np.float64) - np.max(v), -60, 0))
            return v / v.sum()
        p = reparte(gusta)
        cartas = sorted(((int(self.mias[h]), float(p[h])) for h in range(4) if self.mias[h] > 0 and p[h] >= 0.02), key=lambda c: -c[1])
        return float(reparte(tirar)[1]), cartas

    def _accion(self, o, m):
        self.idea = None
        if not m[1:2305].any():
            return super()._accion(o, m)
        otro, _ = self._mirar_otro()
        primero, casillas = self.otra(otro, m)
        espera = float(np.clip(np.exp(min(0.0, float(primero[0]))), 1e-4, 1 - 1e-4))
        suyo, sortea, paso, elegida = codigo(), codigo()._draw_masked, 0, None

        def juntos(logits, legal, temp, top_p, rng):
            """El código de Mastermind sortea tres veces por decisión: esperar o tirar, la carta y la casilla."""
            nonlocal paso, elegida
            paso += 1
            z = np.asarray(logits, np.float64) / max(temp, 1e-6)
            if paso == 1:
                b = np.array([0.0, np.log((1 - espera) / espera)])
            elif paso == 2:
                b = np.concatenate([np.asarray(primero[1:5], np.float64) / self.calma, np.full(len(z) - 4, -1e6)])
            else:
                b = np.asarray(casillas[elegida], np.float64) / self.calma
            if paso == 1:
                self.idea = self._idea(self.peso * z + (1 - self.peso) * b, primero[1:5])
            vale = np.ones(len(z), bool) if legal is None else np.asarray(legal, bool)
            z, b = (np.maximum(v - v[vale].max(), -60) if vale.any() else v for v in (z, b))
            apunta = paso == 3 and self.pulso != 1 and elegida < 4 and es_hechizo(self.mias[elegida])
            r = sortea(self.peso * z + (1 - self.peso) * b, legal, self.pulso if apunta else 1.0, top_p, rng)
            if paso == 2:
                elegida = r
            return r
        suyo._draw_masked = juntos
        try:
            return super()._accion(o, m)
        finally:
            suyo._draw_masked = sortea
