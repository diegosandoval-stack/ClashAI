"""Un solo bot con dos o tres cerebros: Mastermind, Ss-babaaini y, si está bajado, CRYPtonite deciden juntos cada jugada (tirar o esperar, qué
carta y dónde).

Cada uno opina con sus probabilidades y se promedian. Así no hay que elegir cerebro según el mazo.
"""
from __future__ import annotations

import concurrent.futures
import contextlib
import dataclasses
import random
import time

import numpy as np
from clashroyalebuildabot.game import game_data
from loguru import logger

from cerebro import features as F
from cerebro import tablero as T

from . import cryptonite
from .babaaini import PoliticaBabaaini, red
from .mastermind import PoliticaMastermind, codigo

DATOS = game_data.data()["cards"]
TROPAS = game_data.data()["units"]
# Con cuántos ticks se pregunta qué carta tiraría, y lo segura que debe estar. En las 90 cartas de 4 partidas (29-12-2026): 60 de cada 100 salen
# ya elegidas, 48 desde 1 s antes o más y 26 desde 2 s; en 28 estaba elegida otra. Toca la mano 1,6 veces por carta.
ADELANTE, SEGURA = 40, 0.8
# En toda partida (``paciente``), cuántos segundos deja la carta elegida antes de tirarla. Depende de la prisa (lo pidió el dueño): con el rival en mi
# lado o el elixir casi lleno, nada; con tropas peleando, poco; con el campo en calma, más. Cada vez un tiempo distinto.
CON_CALMA, EN_BATALLA = (2.5, 5.0), (0.5, 1.5)
ASEDIO, APUNTA = {"x_bow", "mortar"}, 21      # desde el otro lado del río ya pegan a mi torre: con una delante tampoco espera (29-12-2026, le costó una partida)
ATASCO = 60           # ticks (3 s) con el elixir lleno: ya no vale esperar. El 29-12-2026 se quedó 48 s mirando con las cuatro cartas listas y perdió
LLENO = 9             # elixir con el que ya no espera: se desperdiciaría
SOBRA = 2.0           # segundos de más hasta dejarle tirar cualquiera, por si cambia de idea o no se pudo elegir ninguna
DUDOSA, TERCA = 0.5, 0.2      # con calma elige aunque no esté tan seguro, y no suelta la elegida mientras le guste al menos esto


# Atacar por un lado mientras le entran por el otro (``foco``). En 27 partidas reales (29-12-2026) perdía 1.267 de torre y quitaba 702.
SERIO, LEJOS, ADELANTADA = 300, 7, 11      # vida (de nivel 1) de lo que me entra para que cuente; casillas hacia un lado; y desde qué fila es atacar


ATASCADA = 3.0                             # segundos: si no contesta, siguen los otros dos
LENTO, LENTAS = 0.3, 12                    # segundos que no debería pasar el tercer cerebro, y cuántas veces de más hasta seguir sin él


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
    paciente, ver, atascado = False, None, False           # ``paciente``: aguantar la carta elegida, en toda partida
    mas = ()                                               # más redes que opinan junto a ``otra``
    vigila, lentas = False, 0                              # en el PC: suelta a las de ``mas`` si tardan demasiado
    lleno = None                                           # desde qué tick tiene el elixir lleno
    suerte = random.Random()                               # aparte: con ``dado`` cambiarían las jugadas

    def __init__(self, *args, peso: float = 0.5, pulso: float = 1.0, prisa: float = 0.0, humano: float = 0.0, fe: float = 1.0,
                 juez: int = 0, foco: float = 0.0, fino: float = 1.0, trio: bool = True, **ajustes):
        """``peso``: cuánto cuenta Mastermind; el resto es de Ss-babaaini. ``pulso``: menos de 1 = apuntar los hechizos a lo más
        claro en vez de sortear entre las casillas buenas. ``prisa``: cuánto se le anima a tirar ya con tropas del rival en mi lado.
        ``humano``: cuánto cuentan los buenos jugadores al elegir carta y casilla (``juego/humano.py``); 0, nada.
        ``fe``: al pensar por adelantado (``piensa``), cuánto pesa lo que les gusta a los cerebros frente a cómo queda la partida.
        ``juez``: 1, cómo queda la partida lo dicen a medias la red de CR-Kata y GolemSmash; 0, solo la primera.
        ``foco``: con tropas del rival en mi lado, no ataca por el otro si después le quedaría menos de este elixir para defender; 0, sin regla.
        ``trio``: con False no abre el tercer voto aunque esté su archivo.
        ``fino``: menos de 1 = los dos juntos se ciñen más a la carta y la casilla que prefieren, en vez de sortear entre las buenas."""
        super().__init__(*args, **ajustes)
        self.foco, self.apartadas, self.fino = foco, 0, fino
        self.juez = juez and self._abre_juez()
        if self.piensa:
            self.piensa = dataclasses.replace(self.piensa, card_prior=self.piensa.card_prior * fe, tile_prior=self.piensa.tile_prior * fe)
        self.peso, self.pulso, self.prisa, self.otra = peso, pulso, prisa, self._segundo()
        self.mas = self._otras() if trio else ()
        self.hilo = concurrent.futures.ThreadPoolExecutor(len(self.mas)) if self.mas else None      # aparte, para dejar de esperarla si se atasca
        self.humano, self.tercero = humano, None
        if humano:
            from .humano import Humano
            self.tercero = Humano()
        self.ultima = None                                 # la última mirada y mis cuatro cartas, para ``proxima``
        self.idea = None                                   # para la vista: ganas de tirar (0 a 1) y cuánto le gusta cada carta

    def _segundo(self):
        """El otro voto del consejo: Ss-babaaini. Para comparar otros, ``juego/onnxred.py``."""
        return red()

    def _otras(self):
        """El tercer voto, CRYPtonite. Es opcional: sin su archivo, o si no abre, deciden los otros dos."""
        if not cryptonite.archivo().exists():
            return ()
        try:
            return (cryptonite.Voz(),)
        except Exception:
            logger.exception("CRYPtonite no abre: deciden los otros dos")
            return ()

    def _voces(self, o, m):
        """Lo que opina cada red, salvo Mastermind. De una en una: a la vez, algunas veces se quedaban las dos paradas al empezar (4 de unas 23, en la
        nube, el 31-12-2026; de una en una, ninguna de 20), y el bot con ellas. Cuesta unos 10 ms."""
        if not self.mas:
            return [self.otra(o, m)]
        t0, otras = time.perf_counter(), []
        try:
            otras = [self.hilo.submit(v, o, m).result(timeout=ATASCADA) for v in self.mas]
            self.lentas = self.lentas + 1 if time.perf_counter() - t0 > LENTO else max(0, self.lentas - 1)
            if self.vigila and self.lentas >= LENTAS:
                logger.warning("CRYPtonite va lento en este PC: siguen los otros dos")
                self.mas = ()
        except Exception as error:
            logger.exception("CRYPtonite falló: siguen los otros dos")
            self.mas, self.ultimo_error = (), f"{type(error).__name__}: {error}"
        return [self.otra(o, m), *otras]

    @staticmethod
    def _media(voces):
        """Varias redes como si fueran una: la media de sus gustos, puestos antes en la misma escala."""
        primeros, casillas = [], []
        for p, c in voces:
            p, c = np.maximum(np.asarray(p, np.float64), -60), np.maximum(np.asarray(c, np.float64), -60)
            tira = np.clip(1 - np.exp(min(0.0, p[0])), 1e-4, 1 - 1e-4)
            primeros.append([np.log(tira / (1 - tira)), *(p[1:5] - p[1:5].max())])
            casillas.append(c[:4] - c[:4].max(1, keepdims=True))
        m = np.mean(primeros, 0)
        return np.array([-np.logaddexp(0, m[0]), *m[1:]]), np.mean(casillas, 0)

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
        if self.paciente and not p.any():                  # aún no le llega el elixir: la que querrá cuando le llegue
            mias, p = self._gustos(ADELANTE * 3)
        mano = [F.carta_id(c.name) if c else 0 for c in state.cards[1:]]
        h = int(p.argmax())
        if self.sujeta and self.sujeta[0] in mano and self.sujeta[0] in mias and p[mias.index(self.sujeta[0])] >= TERCA:
            return mano.index(self.sujeta[0])
        return mano.index(mias[h]) if p[h] >= (DUDOSA if self.paciente else SEGURA) and mias[h] in mano else None

    def sujetar(self, carta: str):
        """Esa carta se acaba de dejar elegida en la pantalla."""
        self.sujeta = F.carta_id(carta), self.reloj()

    def _suelta(self):
        self.sujeta = self.desde = None                    # (carta, cuándo se eligió), y desde cuándo puede pensar la siguiente
        self.azar_espera = self.suerte.random()

    def _espera(self, s) -> float:
        """Segundos que debe llevar elegida la carta, según la prisa que haya."""
        if s.elixir >= LLENO or any(e.position.tile_y <= (APUNTA if e.unit.name in ASEDIO else 17) for e in s.enemies):
            return 0.0
        pelean = any(e.position.tile_y <= 24 for e in s.enemies) or any(a.position.tile_y >= 16 for a in s.allies)
        poco, mucho = EN_BATALLA if pelean else CON_CALMA
        return poco + (mucho - poco) * self.azar_espera

    def _aguanta(self, m):
        """Quita de lo que puede tirar las cartas que aún no llevan elegidas lo suficiente. Los cerebros deciden entre las demás o esperar."""
        ahora = self.reloj()
        if self.desde is None:
            self.desde = ahora
        espera = self._espera(self.ver)
        if not espera or ahora - self.desde >= espera + SOBRA:
            return
        lista = self.sujeta[0] if self.sujeta and ahora - self.sujeta[1] >= espera else 0
        for h, celdas in enumerate(m[1:2305].reshape(4, 576)):
            if not lista or self.mias[h] != lista:
                celdas[:] = 0

    def _enfoca(self, o, m):
        """Quita las casillas de ataque lejos de lo que me está entrando, salvo que después quede elixir para defender."""
        entran = [(e.position.tile_x, TROPAS.get(e.unit.name, {}).get("hitpoints") or 0) for e in self.ver.enemies
                  if e.position.tile_y <= 15 and not TROPAS.get(e.unit.name, {}).get("building")]
        if sum(v for _, v in entran) < SERIO:
            return
        lejos = np.min([abs(np.arange(F.W) - x) for x, _ in entran], 0) >= LEJOS
        for h, celdas in enumerate(m[1:2305].reshape(4, -1, F.W)):
            if self.mias[h] > 0 and not es_hechizo(self.mias[h]) and o[2] / 10000 - o[11 + h] < self.foco and celdas[ADELANTADA:, lejos].any():
                celdas[ADELANTADA:, lejos] = 0
                self.apartadas += 1

    def _elegir(self, state, cartas, tick):
        self.ver = state
        if state.elixir < 10:
            self.lleno = None
        elif self.lleno is None or self.lleno > tick:      # mayor: es otra partida
            self.lleno = tick
        self.atascado = self.lleno is not None and tick - self.lleno >= ATASCO
        return super()._elegir(state, cartas, tick)

    def _tirar(self, carta, hueco, casilla, *resto):
        self._suelta()
        jugada = super()._tirar(carta, hueco, casilla, *resto)
        for v in (self.otra, *self.mas):
            if jugada is not None and hasattr(v, "tirada"):
                v.tirada(1 + hueco * 576 + int(casilla))
        return jugada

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
        if self.paciente:
            self._aguanta(m)
        if self.foco:
            self._enfoca(o, m)
        accion = self._decide(o, m)
        if accion:                                         # hasta ver salir la carta, esa mirada ya no vale
            self.ultima = None
        return accion

    def _nueva_partida(self):
        super()._nueva_partida()
        self.ultima = None
        for v in (getattr(self, "otra", None), *self.mas):
            if hasattr(v, "nueva"):
                v.nueva()
        if getattr(self, "tercero", None):
            self.tercero.torres = T.Torres()
        self._suelta()

    def _decide(self, o, m):
        self.idea = None
        if not m[1:2305].any():
            return super()._accion(o, m)
        otro, _ = self._mirar_otro()
        voces = self._voces(otro, m)
        primero, casillas = voces[0] if len(voces) == 1 else self._media(voces)
        espera = float(np.clip(np.exp(min(0.0, float(primero[0]))), 1e-4, 1 - 1e-4))
        suyo, sortea, paso, elegida = codigo(), codigo()._draw_masked, 0, None
        gustos = np.full(4, -60.0), np.array(casillas[:4], np.float64)      # cartas y casillas, para pensar por adelantado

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
            mezcla = self.peso * z + (1 - self.peso) * b
            if paso == 1 and self.prisa and any(e.position.tile_y <= 16 for e in self.ver.enemies):
                mezcla[1] += self.prisa
            if paso == 1 and self.atascado:
                mezcla[0] = mezcla[1] - 60
            if self.tercero and paso == 2 and self.tercero.mira(self, self.ver):
                mezcla[:4] += self.humano * self.tercero.cartas(self.mias, vale[:4])
            elif self.tercero and paso == 3 and elegida < 4:
                mezcla = mezcla + self.humano * self.tercero.casillas(self.mias[elegida])
            r = sortea(mezcla, legal, (self.pulso if apunta else 1.0) * (self.fino if paso > 1 else 1.0), top_p, rng)
            if paso == 2:
                elegida = r
                gustos[0][:] = mezcla[:4] * self.calma
            elif paso == 3 and elegida < 4:
                gustos[1][elegida] = mezcla * self.calma
            return r
        suyo._draw_masked = juntos
        try:
            accion = super()._accion(o, m)
        finally:
            suyo._draw_masked = sortea
        return self._mejor(accion, m, *gustos) if accion and self.piensa else accion

    def _abre_juez(self) -> int:
        """1 si están la biblioteca y la red que necesita el juez doble. Si falta algo, juzga solo CR-Kata."""
        try:
            from .onnxred import valor_golem
            valor_golem()
            return int(bool(self.piensa) and hasattr(self.k.tablas.lib, "espejo_prueba"))
        except Exception as error:
            logger.warning(f"Sin segundo juez: {error}")
            return 0

    def _pensar(self, w, ef, z, casillas, legal, celdas, idea):
        if not self.juez:
            return super()._pensar(w, ef, z, casillas, legal, celdas, idea)
        from runtime.kata_search import propose

        from .onnxred import valor_golem
        t0 = time.perf_counter()
        plan = propose(w, ef, z, casillas, legal, celdas, idea, self.piensa, self.ajustes.finish, revealed=self.espejo.all_revealed)
        if plan is None:
            return idea
        futuro = self.adelanto if self.futuro < 0 else self.futuro
        palabras, o, m, estado = self.espejo.prueba(plan.actions, self.idioma.punteros, 16, 1.6, max(0, futuro))
        util = [np.arctanh(np.clip(0.97 * np.asarray(v, np.float64), -0.97, 0.97)) for v in (self.k.valor(palabras), valor_golem()(o, m))]
        hueco, casilla = plan.select(np.tanh(np.mean(util, 0)) / 0.97, estado)
        if self.limite and time.perf_counter() - t0 > self.limite:
            self.piensa = dataclasses.replace(self.piensa, evals=self.piensa.evals // 2)
        self.pensadas += 1
        self.cambiadas += (hueco, casilla) != idea
        return (hueco, casilla) if hueco else idea

    def _mejor(self, accion, m, cartas, casillas):
        """Antes de soltar la carta, prueba esa jugada y otras parecidas en copias del espejo; decide la red de CR-Kata que valora partidas."""
        try:
            e, celdas = self.espejo, m[1:2305].reshape(4, 576) > 0
            futuro = self.adelanto if self.futuro < 0 else self.futuro
            legal, z = np.zeros(6, bool), np.full(7, -60.0, np.float32)
            legal[:4] = celdas.any(1)
            z[1:5] = np.maximum(cartas, -60)
            h, casilla = divmod(accion - 1, 576)
            with contextlib.nullcontext() if self.juez else e.dentro(futuro):      # las jugadas se prueban desde cuando caiga la carta
                visto = e.dentro_de(futuro) if self.juez and futuro else e.ver()
                if visto is None:
                    return accion
                hueco, casilla = self._pensar(*visto, z, np.maximum(casillas, -60).astype(np.float32), legal, celdas, (h + 1, casilla))
            return 1 + (hueco - 1) * 576 + casilla
        except Exception as error:                         # tira la primera idea antes que quedarse sin jugar
            self.fallos["pensar"] = self.fallos.get("pensar", 0) + 1
            self.ultimo_error = f"{type(error).__name__}: {error}"
            return accion
