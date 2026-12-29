"""Adornos del campo que el detector toma por tropas: en el campo de Navidad, un regalo del río era un Megaesbirro mío (29-12-2026)."""
from __future__ import annotations

from collections import deque

from clashroyalebuildabot.game.units import UnitCategory

MIRA, CASI, VUELVE = 20.0, 0.8, 5.0                        # segundos que se miran, parte en que está ahí, y sin verla para olvidarla


class Adornos:
    """Una tropa que lleva 20 s clavada en la misma casilla no es una tropa. Los edificios sí se quedan quietos."""

    def __init__(self):
        self.vistas = deque()                              # (segundo, casillas con tropa)
        self.fijas = {}                                    # (mía, x, y) -> último segundo en que se vio

    @staticmethod
    def _donde(state):
        for mia, tropas in ((True, state.allies), (False, state.enemies)):
            for u in tropas:
                if u.unit.category == UnitCategory.TROOP:
                    yield mia, u.position.tile_x, u.position.tile_y

    def quitar(self, state, ahora: float):
        """Cambia ``state``: le quita las que no son tropas."""
        aqui = set(self._donde(state))
        self.vistas.append((ahora, aqui))
        while ahora - self.vistas[0][0] > MIRA:
            self.vistas.popleft()
        if ahora - self.vistas[0][0] > MIRA - 1:
            for k in aqui - self.fijas.keys():
                if sum(k in v for _, v in self.vistas) >= CASI * len(self.vistas):
                    self.fijas[k] = ahora
        for k in aqui & self.fijas.keys():
            self.fijas[k] = ahora
        self.fijas = {k: t for k, t in self.fijas.items() if ahora - t < VUELVE}
        if self.fijas:
            for mia, lista in ((True, state.allies), (False, state.enemies)):
                lista[:] = [u for u in lista if u.unit.category != UnitCategory.TROOP
                            or (mia, u.position.tile_x, u.position.tile_y) not in self.fijas]


class Dobles:
    """El detector a veces ve una tropa mía también como del rival, en el mismo sitio: el bot creía que el rival había gastado elixir en
    ella (tercera amistosa del 28-12-2026: Bandida y Príncipe oscuro). Si al rival no se le ha visto esa carta lejos de la mía, es la mía."""

    CERCA, RATO, SUYA_DE_VERDAD = 2, 1.5, 10               # casillas, segundos y miradas
    EDIFICIO = 8.0                                         # segundos: los edificios no se mueven (29-12-2026: su Ballesta y su Tesla, vistas como del rival)

    def __init__(self):
        self.mias, self.lejos = {}, {}

    def quitar(self, state, ahora: float):
        for u in state.allies:
            if u.unit.category in (UnitCategory.TROOP, UnitCategory.BUILDING):
                self.mias.setdefault(u.unit.name, deque()).append((ahora, u.position.tile_x, u.position.tile_y))
        quedan, vuelven = [], []
        for u in state.enemies:
            n, x, y = u.unit.name, u.position.tile_x, u.position.tile_y
            rastro, edificio = self.mias.get(n, ()), u.unit.category == UnitCategory.BUILDING
            while rastro and ahora - rastro[0][0] > (self.EDIFICIO if edificio else self.RATO):
                rastro.popleft()
            if not any(max(abs(a - x), abs(b - y)) <= self.CERCA for _, a, b in rastro):
                self.lejos[n] = self.lejos.get(n, 0) + 1
                quedan.append(u)
            elif self.lejos.get(n, 0) >= self.SUYA_DE_VERDAD and not edificio:      # dos edificios no caben en el mismo sitio
                quedan.append(u)
            elif not any(m.unit.name == n and max(abs(m.position.tile_x - x), abs(m.position.tile_y - y)) <= 1 for m in state.allies):
                vuelven.append(u)
        state.enemies[:] = quedan
        state.allies.extend(vuelven)
