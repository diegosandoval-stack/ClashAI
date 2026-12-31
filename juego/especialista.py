"""El especialista en Hog 2.6 (riccont/crai, AGPL-3.0): Mastermind v1 entrenado más, solo para ese mazo.

Es una red con la misma forma que Mastermind, así que la corre el código de Mastermind (abre el archivo con ``weights_only=True``: no
ejecuta nada de lo que traiga). Juega sola, sin el consejo, y sabe desde el principio su mazo, con las evoluciones y la Mosquetera héroe
(``adivina=2``: la copia de la partida las cuenta como mías). La habilidad de la héroe no se pulsa: el puente aún no sabe.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from cerebro import features as F

from .consejo import ATASCO, DUDOSA
from .mastermind import PoliticaMastermind, codigo

CARPETA = Path(os.environ.get("ESPECIALISTA", Path(__file__).parents[1] / "especialista"))
ARCHIVO = "hog26-specialist-v0.2.pt"      # ronda 700, del commit e8713a3 de riccont/crai; lo baja bot.ps1
SUMA = "69f9756b678d44cf72a3837066a34dc6b5bad11fbbf70920a05646a6f8adc7fb"
# Con el que se entrenó (su ``hog26/data/hog26.json``), en ese orden y con sus evoluciones y su héroe.
MAZO = ["cannon_ev1", "skeletons_ev1", "musketeer_hero", "fireball", "hog_rider", "ice_golem", "ice_spirit", "the_log"]


def archivo() -> Path:
    return CARPETA / ARCHIVO


class PoliticaEspecialista(PoliticaMastermind):
    """Su autor avisa de que espera a que juegue primero el otro. Aquí, como el consejo, con el elixir lleno 3 s ya no puede esperar:
    la carta y el sitio los sigue eligiendo él."""

    paciente, lleno, atascado = False, None, False

    def __init__(self, mazo, atasco: int = 1, **ajustes):
        ajustes.setdefault("adivina", 2)
        self.atasco, self.ultima, self.idea = atasco, None, None
        super().__init__(mazo, **ajustes)
        paso = self.bot.hist.step

        def mira(enc, **k):                                # lo que le gusta cada carta, aunque decida esperar
            ctx = paso(enc, **k)
            self.ultima = (ctx["gate_logits"][0].detach().float().numpy().copy(), ctx["cand_logits"][0, :4].detach().float().numpy().copy(),
                           np.asarray(enc["legal_cand"][0, :4], bool).copy(), list(self.mias))
            return ctx
        self.bot.hist.step = mira

    def _abrir(self):
        return codigo().MastermindBot(str(archivo()), sha256=SUMA, device="cpu", threads=1)

    def _nueva_partida(self):
        super()._nueva_partida()
        self.ultima = self.lleno = self.idea = None

    def _elegir(self, state, cartas, tick):
        if state.elixir < 10:
            self.lleno = None
        elif self.lleno is None or self.lleno > tick:      # mayor: es otra partida
            self.lleno = tick
        self.atascado = bool(self.atasco) and self.lleno is not None and tick - self.lleno >= ATASCO
        return super()._elegir(state, cartas, tick)

    def _accion(self, o, m) -> int:
        suyo, sortea, paso = codigo(), codigo()._draw_masked, 0

        def tira_ya(logits, legal, temp, top_p, rng):      # el primer sorteo de cada decisión es esperar (0) o tirar (1)
            nonlocal paso
            paso += 1
            return 1 if paso == 1 and self.atascado else sortea(logits, legal, temp, top_p, rng)
        suyo._draw_masked = tira_ya
        self.ultima = None
        try:
            accion = super()._accion(o, m)
        finally:
            suyo._draw_masked = sortea
        self.idea = self._idea()
        return accion

    def _gustos(self):
        """[(carta mía, cuánto le gusta de 0 a 1)] en la última mirada, la preferida primero."""
        if self.ultima is None:
            return []
        _, cartas, vale, mias = self.ultima
        if not vale.any():
            return []
        z = np.where(vale, cartas / 0.25, -np.inf)        # 0.25: la temperatura con la que sortea la carta
        p = np.exp(z - z.max())
        p /= p.sum()
        return sorted(((int(mias[h]), float(p[h])) for h in range(4) if mias[h] > 0 and p[h] >= 0.02), key=lambda c: -c[1])

    def _idea(self):
        """Para la vista: ganas de tirar y cuánto le gusta cada carta."""
        if self.ultima is None:
            return None
        g = np.asarray(self.ultima[0], np.float64)
        g = np.exp(g - g.max())
        return float(g[1] / g.sum()), self._gustos()

    def proxima(self, state):
        """El hueco de la carta que más le gusta ahora, para dejarla elegida en la pantalla, o ``None`` si duda. No cambia lo que decide."""
        gustos = self._gustos()
        if not gustos or gustos[0][1] < DUDOSA or len(state.cards) < 5:
            return None
        mano = [F.carta_id(c.name) if c else 0 for c in state.cards[1:]]
        return mano.index(gustos[0][0]) if gustos[0][0] in mano else None

    def sujetar(self, carta: str):
        """El motor avisa de que la dejó elegida; aquí no hace falta recordarlo."""
