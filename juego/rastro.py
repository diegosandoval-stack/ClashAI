"""Sigue a cada tropa de una mirada a otra y vota su nombre durante toda su vida.

En las 25 partidas reales grabadas hasta el 29-12-2026 el detector le daba a la misma tropa 2,5 nombres de media, y la figura que va encima de las torres del rival salía
como Espíritu de fuego. Cada nombre nuevo contaba como otra carta: en una partida de 3 minutos, 101 cartas del rival de 23 tipos.
"""
from __future__ import annotations

import copy
import dataclasses

from clashroyalebuildabot.game.units import Position, UnitCategory, UnitDetection

CERCA, PASO = 1.6, 2.2           # casillas que puede bailar una detección, y las que anda por segundo la más rápida
OLVIDA = 3.0                     # segundos sin verla para darla por muerta
LARGO = 1.5                      # más tiempo perdida que esto: solo es la misma si se llama igual o vuelve muy cerca
FIRME = 2                        # miradas para creérsela
CAMBIA = 1.1                     # cuánto tiene que ganar otro nombre para quitarle el suyo
SUELO = 0.3                      # el detector no da nada por debajo de 0,4: lo que pase de aquí es lo que cuenta el voto
TEJADOS = ((3, 27), (14, 27))    # donde se dibuja la figura de encima de cada torre del rival
QUIETA = 4.0                     # segundos ahí clavada para saber que es la figura y no una tropa puesta detrás
MEMORIA = 0.44                   # lo que conserva cada voto de un segundo al siguiente: donde muere un Caballero puede pasar un esqueleto
JOVEN = 0.6                      # segundos en los que una tropa recién vista aún puede cambiar de nombre sin más
RELEVO = 0.5                     # segundos que tiene que durar un nombre nuevo en el sitio de una conocida para ser otra tropa, y no un fallo
COLA = 0.0                       # segundos que se sigue dando por vista una que se acaba de perder
DUDA = 0.15                      # lo que vale el voto de un nombre que el rival no ha enseñado antes, frente a 1 de los ya vistos
AJENA = 0.15                     # lo mismo en mi lado, para lo que no sale de mi mazo


@dataclasses.dataclass(eq=False)
class Tropa:
    x: int
    y: int
    t: float
    nace: float
    x0: int
    y0: int
    votos: dict
    nombre: object = None
    dicho: object = None         # el último nombre con el que salió, y desde cuándo
    desde: float = 0.0
    veces: int = 0
    movida: bool = False
    duda: object = None          # (nombre, desde cuándo, miradas): lo que se ve en su sitio y no se llama como ella

    def conoce(self, unidad, t):
        return unidad in self.votos or t - self.nace < JOVEN

    def vota(self, unidad, conf, vale, hace):
        queda = MEMORIA ** hace
        self.votos = {u: v * queda for u, v in self.votos.items() if v > 0.02}
        self.votos[unidad] = self.votos.get(unidad, 0.0) + max(0.05, conf - SUELO)
        puntos = {u: v * vale(u, self) for u, v in self.votos.items()}
        mejor = max(puntos, key=puntos.get)
        if self.nombre is None or puntos[mejor] > CAMBIA * puntos.get(self.nombre, 0.0):
            self.nombre = mejor

    def aporta(self):
        """Cuánto prueba esta tropa que el rival lleva cada nombre: 1 si se la vio un buen rato y siempre igual."""
        total = sum(self.votos.values())
        return {u: min(1.0, total / 2) * (v / total) ** 2 for u, v in self.votos.items()}


class Rastro:
    def __init__(self, firme=FIRME):
        self.firme = firme
        self.vivas = {True: [], False: []}
        self.tejados = set()                               # torres del rival con figura encima
        self.fama = {}                                     # nombre -> cuánto se ha visto ya en tropas del rival que murieron
        self.cambios = []                                  # en la última mirada, del rival: (nombre viejo, nuevo o None, x, y, cuándo nació, segundos con el viejo)
        self.dudosas = {True: [], False: []}               # bastan para no dar por muerta a la de siempre, pero no para meter una nueva
        self.propias = None                                # nombres que pueden salir de mi mazo; None: no se sabe

    def _vale(self, unidad, v):
        """La misma tropa con otro nombre: gana el que ya se le conoce al rival. En mi lado, el que sale de mi mazo."""
        otras = sum(o.aporta().get(unidad, 0.0) for o in self.vivas[False] if o is not v and unidad in o.votos)
        return DUDA + (1 - DUDA) * min(1.0, self.fama.get(unidad, 0.0) + otras)

    def _mio(self, unidad, v):
        return 1.0 if self.propias is None or unidad.name in self.propias else AJENA

    def ordena(self, state, t: float):
        """La misma mirada con cada tropa bajo su nombre de siempre, sin las que solo asoman una vez ni las figuras de las torres."""
        nuevo, self.cambios, self.dudosas = copy.copy(state), [], {True: [], False: []}
        nuevo.allies, nuevo.enemies = self._lado(True, state.allies, t), self._lado(False, state.enemies, t)
        return nuevo

    def _muere(self, v):
        if v in self.vivas[False] and v.veces >= self.firme and not self._figura(v, v.t):
            for u, n in v.aporta().items():
                self.fama[u] = self.fama.get(u, 0.0) + n

    def _lado(self, mia, vistas, t):
        vivas = []
        for v in self.vivas[mia]:
            if -2 <= t - v.t <= OLVIDA:                      # el reloj leído a veces retrocede un poco
                vivas.append(v)
            elif not mia and v.t <= t:
                self._muere(v)
        self.vivas[mia] = vivas
        pares = []
        for i, d in enumerate(vistas):
            for j, v in enumerate(vivas):
                hace, lejos = max(0.0, t - v.t), max(abs(d.position.tile_x - v.x), abs(d.position.tile_y - v.y))
                igual = d.unit in v.votos
                if lejos <= CERCA + PASO * min(hace, LARGO) and (hace <= LARGO or igual or lejos <= 1) \
                        and (d.unit.category == v.nombre.category or lejos <= 1):
                    pares.append((lejos + (0 if d.unit == v.nombre else 0.4 if igual else 0.8 if v.conoce(d.unit, t) else 3) + 0.5 * hace, i, j))
        de, usadas = {}, set()
        for _, i, j in sorted(pares):
            if i not in de and j not in usadas:
                de[i] = vivas[j]
                usadas.add(j)
        salen = []
        for i, d in enumerate(vistas):
            x, y, v = d.position.tile_x, d.position.tile_y, de.get(i)
            if v is not None and not v.conoce(d.unit, t):
                nombre, desde, n = v.duda or (None, t, 0)
                v.duda = (d.unit, desde, n + 1) if nombre == d.unit else (d.unit, t, 1)
                if t - v.duda[1] < RELEVO:                 # ¿se leyó mal, o murió y esta es otra? Aún no se sabe
                    if v.dicho or mia:
                        self.dudosas[mia].append(type(d)(v.nombre, d.position))
                    continue
                vivas.remove(v)
                self._muere(v)
                v = Tropa(x, y, t, v.duda[1], x, y, {}, veces=v.duda[2])
                vivas.append(v)
            if v is None:
                v = Tropa(x, y, t, t, x, y, {})
                vivas.append(v)
            v.vota(d.unit, float(d.position.conf), self._mio if mia else self._vale, max(0.0, t - v.t))
            v.x, v.y, v.t, v.veces, v.duda = x, y, t, v.veces + 1, None
            v.movida = v.movida or max(abs(x - v.x0), abs(y - v.y0)) >= 2
            sale = v.veces >= self.firme and (mia or not self._figura(v, t))
            if not mia and v.dicho not in (None, v.nombre if sale else None):
                self.cambios.append((v.dicho, v.nombre if sale else None, x, y, v.nace, t - v.desde))
            if v.dicho != (v.nombre if sale else None):
                v.dicho, v.desde = v.nombre if sale else None, t
            if sale:
                salen.append(d if d.unit == v.nombre else type(d)(v.nombre, d.position))
        if COLA:
            salen += [UnitDetection(v.nombre, Position(SUELO, v.x, v.y)) for v in vivas
                      if 0 < t - v.t <= COLA and v.veces >= self.firme and (mia or not self._figura(v, t))]
        return salen

    def _figura(self, v, t) -> bool:
        if v.movida or v.nombre.category != UnitCategory.TROOP:
            return False
        sitio = next((s for s in TEJADOS if max(abs(s[0] - v.x), abs(s[1] - v.y)) <= 1), None)
        if sitio and t - v.nace >= QUIETA:
            self.tejados.add(sitio)
        return sitio in self.tejados if sitio else False
