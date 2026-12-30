"""Una partida contada dos veces: el alumno la ve como el celular y el maestro la ve limpia, los dos con Mastermind.

El alumno es el bot que juega (por defecto, el de hoy) y sus jugadas son las que valen. A su lado va una SOMBRA: otro espejo y otro Mastermind, con
la misma partida sin errores de vista, que repite las jugadas del alumno y apunta lo que habría querido hacer. De aquí salen la prueba que decide
(``evaluacion/cuanto_cambia.py``) y los datos para entrenar (``entrenamiento/fabricar.py``).

Cada paso es una vez que el alumno consulta a Mastermind. De cada uno se guarda lo que entró en su red y lo que habría salido de la del maestro, con
las cartas del maestro puestas en los huecos del alumno (cada uno lleva su mano en su orden).
"""
from __future__ import annotations

import numpy as np

from cerebro import features as F
from juego.mastermind import PoliticaMastermind

NADA = 1e9
CASILLAS = 576
# Los ajustes del bot de hoy que afectan a lo que ve Mastermind: los mismos para la sombra.
AJUSTES = dict(futuro=-1, paciencia=7, firme=1, rastrea=0)
ENTRADA = ("role", "identity", "buff_ids", "nums", "prev", "ability_unit_slot", "ability_card", "legal_cand")


class Oreja:
    """Escucha a un Mastermind: lo que entra en la red y lo que sale, en la última consulta."""

    def __init__(self, politica):
        self.bot, self.ultimo, self.apuntada = politica.bot, None, None
        historia, encoder = self.bot.hist, self.bot.enc
        paso, codifica = historia.step, encoder.encode_step
        entradas = {}

        def encode_step(*a, **k):
            entradas["x"] = codifica(*a, **k)
            return entradas["x"]

        def step(enc, seat_idx):
            ctx = paso(enc, seat_idx=seat_idx)
            self.ultimo = entradas["x"], ctx, self.bot.vector.masks[0, 0].copy()
            return ctx

        self.anota = encoder.record_action
        encoder.encode_step, historia.step = encode_step, step

    def opina(self):
        """Puerta y cartas de la última consulta: ``(puerta[2], cartas[4], se_puede[4, 576], mano[4])``."""
        enc, ctx, mascara = self.ultimo
        se_puede = mascara[1:1 + 4 * CASILLAS].reshape(4, CASILLAS).astype(bool) & enc["legal_cand"][0, :4, None]
        cartas = ctx["cand_logits"][0, :4].float().numpy().copy()
        cartas[~se_puede.any(1)] = -NADA
        return ctx["gate_logits"][0].float().numpy().copy(), cartas, se_puede, np.array(enc["headers"]["hand"][0], np.int16).copy()

    def casillas(self, huecos) -> np.ndarray:
        """Las 576 casillas de esas cartas (es lo que más cuesta: solo se piden las que hacen falta)."""
        ctx, n = self.ultimo[1], len(huecos)
        if not n:
            return np.zeros((0, CASILLAS), np.float32)
        repite = lambda t: t[:1].expand(n, *t.shape[1:])                          # noqa: E731
        return self.bot.hist.tile_logits(
            repite(ctx["d"]), ctx["cands"][0, list(huecos)], *(repite(ctx[k]) for k in ("board", "h_short", "sp_xy", "sp_radius", "key_mask"))
        ).float().numpy()


class Sombra(PoliticaMastermind):
    """Lleva su espejo con lo que ve, pero nunca decide: solo opina cuando decide el alumno y repite lo que él tira."""

    def __init__(self, *args, **ajustes):
        super().__init__(*args, **ajustes)
        self.cada = 10 ** 9                                # ``_decidir`` pone al día el espejo y no llega a elegir
        self.oreja = Oreja(self)
        self.bot.enc.record_action = lambda *a: None       # apunta las jugadas del alumno, no las que se le ocurran
        self.perdidas = 0                                  # jugadas del alumno cuya carta no estaba en su mano
        self.escondidas = frozenset()                      # cartas que el alumno está aguantando elegidas: tampoco cuentan aquí

    def consulta(self, state) -> bool:
        if self.espejo is None or not self.espejo.vive or len(state.cards) < 5:
            return False
        cartas = [F.carta_id(c.name) if c else 0 for c in state.cards]
        o, m = self.mirar()
        m[2305:] = 0
        celdas = m[1:2305].reshape(4, CASILLAS)
        for h in range(4):
            sitio = self._donde(self.mias[h], cartas, state)
            if sitio and self.mias[h] not in self.escondidas:
                celdas[h] &= sitio[1]
            else:
                celdas[h] = 0
        self._accion(o, m)
        return True

    def repite_jugada(self, carta: int, casilla: int, state, tick: int):
        if carta in getattr(self, "mias", ()):
            self._tirar(carta, self.mias.index(carta), casilla, None, state, tick)
        else:
            self.perdidas += 1


def al_hueco_del_alumno(maestro, alumno):
    """Lo del maestro puesto en los huecos del alumno, por la carta. Devuelve (cartas, de, falta): ``de[h]`` es el hueco del maestro con la carta
    del hueco ``h`` del alumno (-1: no la tiene, y sus ``cartas`` son ``-NADA``); ``falta``, la parte de sus ganas que se iba a cartas que el
    alumno no puede tirar."""
    _, cartas, se_puede, mano = maestro
    _, _, se_puede_a, mano_a = alumno
    suyas, de = np.full(4, -NADA, np.float32), np.full(4, -1)
    vale = se_puede.any(1)
    for h in range(4):
        igual = np.flatnonzero(vale & (mano == mano_a[h]))
        if mano_a[h] > 1 and se_puede_a[h].any() and len(igual):
            de[h], suyas[h] = igual[0], cartas[igual[0]]
    if not vale.any():
        return suyas, de, 1.0
    p = np.exp(cartas - cartas[vale].max()) * vale
    return suyas, de, float(1 - p[sorted({int(k) for k in de if k >= 0})].sum() / p.sum())


def ganas(puerta) -> float:
    return float(1 / (1 + np.exp(min(50.0, puerta[0] - puerta[1]))))


class Doble:
    """El alumno con su sombra, para ``simulador.partida.jugar``. ``pasos``: lo apuntado. ``control``: la sombra ve lo mismo que el alumno
    (tiene que opinar exactamente igual)."""

    quiere_limpio, limpio = True, None

    # Con ``todas=False`` (fabricar datos) solo se calculan las casillas del maestro, con ganas de tirar y para cartas que de verdad miraría.
    GANAS_MINIMAS, CARTA_MINIMA = 0.02, 0.02

    def __init__(self, crea, mazo, reloj, control=False, entradas=True, todas=True):
        self.alumno = crea(mazo, reloj)
        self.sombra = Sombra(mazo, reloj=reloj, **AJUSTES)
        self.control, self.entradas, self.todas, self.pasos = control, entradas, todas, []
        self.oreja = Oreja(self.alumno)
        self.jugada = self.tirada = None
        anota, tirar = self.alumno.bot.enc.record_action, self.alumno._tirar

        def record_action(slot, cm, tile, frame, hand):
            self.jugada = cm, tile, np.array(hand).copy()
            anota(slot, cm, tile, frame, hand)

        def _tirar(cid, hueco, casilla, en_pantalla, state, tick):
            self.tirada = cid, casilla, tick
            return tirar(cid, hueco, casilla, en_pantalla, state, tick)

        self.alumno.bot.enc.record_action, self.alumno._tirar = record_action, _tirar
        if aguanta := getattr(self.alumno, "_aguanta", None):
            def _aguanta(m):
                habia = m[1:2305].reshape(4, CASILLAS).any(1)
                aguanta(m)
                queda = m[1:2305].reshape(4, CASILLAS).any(1)
                self.sombra.escondidas = frozenset(self.alumno.mias[h] for h in np.flatnonzero(habia & ~queda))

            self.alumno._aguanta = _aguanta

    @property
    def formas(self):
        return self.alumno.formas

    @formas.setter
    def formas(self, f):
        self.alumno.formas = self.sombra.formas = f

    def choose(self, state):
        limpio = state if self.control else self.limpio
        self.sombra.choose(limpio)
        self.oreja.ultimo = self.sombra.oreja.ultimo = None
        self.jugada = self.tirada = None
        self.sombra.escondidas = frozenset()
        jugada = self.alumno.choose(state)
        if self.oreja.ultimo is not None and self.sombra.consulta(limpio) and self.sombra.oreja.ultimo is not None:
            self._apunta(state, limpio)
        if self.jugada is not None:                        # la historia de la sombra es la del alumno
            sitio = 0
            self.sombra.oreja.anota(sitio, self.jugada[0], self.jugada[1], int(self.sombra.bot.step_count[sitio]) - 1, self.jugada[2])
        if self.tirada is not None:
            self.sombra.repite_jugada(self.tirada[0], self.tirada[1], limpio, self.tirada[2])
        return jugada

    def _apunta(self, state, limpio):
        alumno, maestro = self.oreja.opina(), self.sombra.oreja.opina()
        cartas, de, falta = al_hueco_del_alumno(maestro, alumno)
        hay = de >= 0
        if not self.todas and hay.any():
            q = np.where(hay, np.exp((cartas - cartas[hay].max()) / 0.5), 0.0)
            hay = hay & (q / q.sum() >= self.CARTA_MINIMA) & (ganas(maestro[0]) * (1 - falta) >= self.GANAS_MINIMAS)
        casillas, casillas_a = np.zeros((4, CASILLAS), np.float32), np.zeros((4, CASILLAS), np.float32)
        casillas[hay] = self.sombra.oreja.casillas(de[hay].tolist())
        if self.todas:
            suyos = np.flatnonzero(alumno[2].any(1))
            casillas_a[suyos] = self.oreja.casillas(suyos.tolist())
        entra = self.oreja.ultimo[0]
        paso = {"puerta": maestro[0], "cartas": cartas, "casillas": casillas, "hechas": hay, "falta": falta, "se_puede": alumno[2],
                "alumno_puerta": alumno[0], "alumno_cartas": alumno[1], "alumno_casillas": casillas_a, "mano": alumno[3],
                # Una tropa rival en mi mitad o en el puente, según la vista limpia: hay que defender.
                "encima": any(e.position.tile_y <= 17 for e in limpio.enemies)}
        if self.entradas:
            paso.update({k: np.array(entra[k][0]) for k in ENTRADA})
        self.pasos.append(paso)

    def proxima(self, state):
        return self.alumno.proxima(state)
