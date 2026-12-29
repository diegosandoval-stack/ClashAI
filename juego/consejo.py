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
# Con cuántos ticks se pregunta qué carta tiraría, y lo segura que debe estar. En las 90 cartas de 4 partidas (29-12-2026): 60 de cada 100 salen
# ya elegidas, 48 desde 1 s antes o más y 26 desde 2 s; en 28 estaba elegida otra. Toca la mano 1,6 veces por carta.
ADELANTE, SEGURA = 40, 0.8


def es_hechizo(carta: int) -> bool:
    return carta > 0 and DATOS[F.NOMBRES[carta - 1]]["type"] == "spell"


def al_nivel_de_babaaini(o):
    """La mirada que se le da a Mastermind (nivel 11), con los niveles y la vida que espera Ss-babaaini. Igual que pedirla con los suyos."""
    o, nivel, escala = o.copy(), PoliticaBabaaini.nivel, PoliticaBabaaini.escala
    filas = o[224:224 + 34 * o[48]].reshape(-1, 34)
    for vida in (o[36:48], filas[:, 6:9]):
        vida[vida > 0] = np.maximum(1, np.floor(vida[vida > 0] * escala + 0.5))
    o[192:200] = nivel
    filas[filas[:, 11] >= 0, 11] = nivel
    return o


class PoliticaConsejo(PoliticaMastermind):
    def __init__(self, *args, peso: float = 0.5, pulso: float = 1.0, **ajustes):
        """``peso``: cuánto cuenta Mastermind; el resto es de Ss-babaaini. ``pulso``: menos de 1 = apuntar los hechizos a lo más
        claro en vez de sortear entre las casillas buenas."""
        super().__init__(*args, **ajustes)
        self.peso, self.pulso, self.otra = peso, pulso, red()
        self.ultima = None                                 # la última mirada y mis cuatro cartas, para ``proxima``
        self.idea = None                                   # para la vista: ganas de tirar (0 a 1) y cuánto le gusta cada carta

    def _mirar_otro(self):
        yo = self.nivel, self.escala
        self.nivel, self.escala = PoliticaBabaaini.nivel, PoliticaBabaaini.escala
        try:
            return self.mirar()
        finally:
            self.nivel, self.escala = yo

    def proxima(self, state):
        """El hueco de la carta que tiraría dentro de unos segundos si nadie hace nada antes, o ``None`` si duda."""
        if self.ultima is None or len(state.cards) < 5:
            return None
        mias, p = self._gustos(ADELANTE)
        mano = [F.carta_id(c.name) if c else 0 for c in state.cards[1:]]
        h = int(p.argmax())
        return mano.index(mias[h]) if p[h] >= SEGURA and mias[h] in mano else None

    def _gustos(self, ticks):
        """Cuánto le gusta cada carta de la mano con el elixir que habrá entonces. Usa la última mirada, sin pedir otra: el espejo recuerda dónde
        estaba cada tropa la última vez que se le preguntó, y preguntarle por el futuro cambiaba las jugadas (visto en una prueba). Tampoco se
        pregunta a Mastermind, que recuerda cada mirada."""
        (o, mias), m = self.ultima, np.zeros(2307, np.uint8)
        o = al_nivel_de_babaaini(o)
        o[2] = min(100000, o[2] + 100000 * ticks * 50 // max(1, o[59]))
        m[0] = 1
        vale = [mias[h] > 0 and not o[15 + h] and o[2] - o[3] >= o[11 + h] * 10000 for h in range(4)]
        for h in range(4):
            m[1 + h * 576 + F.W:1 + h * 576 + 15 * F.W] = vale[h]      # basta con que se pueda en algún sitio: aquí no se elige dónde
        if not any(vale):
            return mias, np.zeros(4)
        z = np.where(vale, self.otra(o, m)[0][1:5], -np.inf)
        p = np.exp(z - z.max())
        return mias, p / p.sum()

    def _idea(self, tirar, gusta):
        def reparte(v):
            v = np.exp(np.clip(np.asarray(v, np.float64) - np.max(v), -60, 0))
            return v / v.sum()
        p = reparte(gusta)
        cartas = sorted(((int(self.mias[h]), float(p[h])) for h in range(4) if self.mias[h] > 0 and p[h] >= 0.02), key=lambda c: -c[1])
        return float(reparte(tirar)[1]), cartas

    def _accion(self, o, m):
        self.ultima = o.copy(), list(self.mias)
        accion = self._decide(o, m)
        if accion:                                         # hasta ver salir la carta, esa mirada ya no vale
            self.ultima = None
        return accion

    def _nueva_partida(self):
        super()._nueva_partida()
        self.ultima = None

    def _decide(self, o, m):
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
