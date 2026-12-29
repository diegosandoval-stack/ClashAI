"""Quita el rojo que el juego pinta en el campo del rival mientras hay una tropa elegida: con él, el detector deja de ver tropas.

El rojo solo cae en el suelo; tropas y torres salen con su color (visto en el TCL el 29-12-2026). Se recuerda cómo era el suelo sin él y se
devuelve cada punto que coincide con ese suelo teñido. Lo que no coincide, una tropa por ejemplo, se deja como está.
"""
from __future__ import annotations

import time
from collections import deque

import cv2
import numpy as np

ZONA = slice(60, 300), slice(28, 340)       # el campo del rival en la foto de 368x652
CADA, FOTOS, MINIMO = 1.0, 9, 4             # segundos entre las fotos del suelo, cuántas se recuerdan y con cuántas basta
DURA = 1.0            # segundos que puede seguir viéndose el rojo tras tirar la carta: la imagen llega tarde
PARECIDO = 28         # diferencia máxima, de 255, para dar un punto por suelo teñido
OLVIDA = 5.0          # segundos sin partida: la siguiente puede ser en otro campo


class Suelo:
    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self.fotos: deque = deque(maxlen=FOTOS)
        self.fondo = self.tinte = self.tenido = None
        self.vista = self.ultima = self.roja = -99.0

    def recuerda(self, foto) -> None:
        """Una foto de la partida sin ninguna carta elegida."""
        ahora = self.reloj()
        if ahora - self.vista > OLVIDA:
            self.fotos.clear()
            self.tinte = None
        self.vista = ahora
        if ahora - self.ultima >= CADA and ahora - self.roja > DURA:
            self.ultima, self.fondo, self.tenido = ahora, None, None
            self.fotos.append(foto[ZONA][..., :3].copy())

    def _mide(self, zona):
        """Cuánto cambia el rojo cada color: [por, más], o ``None`` si no está. Un hechizo que cae en cualquier sitio no tiñe."""
        antes, ahora = self.fondo[::4, ::4].reshape(-1, 3).astype(np.float32), zona[::4, ::4].reshape(-1, 3).astype(np.float32)
        sale, encajan = [], np.ones(len(antes), bool)
        for c in range(3):
            vale = np.ones(len(antes), bool)
            for _ in range(8):                             # se queda con lo que encaja: las tropas y las torres no están teñidas
                if vale.sum() < len(antes) * 0.3 or np.ptp(antes[vale, c]) < 5:
                    return None
                por, mas = np.polyfit(antes[vale, c], ahora[vale, c], 1)
                vale = np.abs(antes[:, c] * por + mas - ahora[:, c]) < 12
            sale.append((por, mas))
            encajan &= vale
        tinte = np.array(sale, np.float32)
        medio = antes[encajan].mean(0) if encajan.any() else antes.mean(0)
        r, v, a = medio * tinte[:, 0] + tinte[:, 1] - medio
        return tinte if encajan.mean() > 0.4 and r - v > 25 else None

    def limpia(self, foto, elegida: bool):
        """La foto sin el rojo. No cambia la que se le da."""
        ahora = self.reloj()
        if elegida:
            self.roja = ahora
        if ahora - self.roja > DURA or len(self.fotos) < MINIMO:
            return foto
        self.vista = ahora
        if self.fondo is None:
            self.fondo = np.median(np.array(self.fotos), 0).astype(np.uint8)
        zona = foto[ZONA][..., :3]
        if self.tinte is None:
            self.tinte = self._mide(zona)
            if self.tinte is None:
                return foto
        if self.tenido is None:
            self.tenido = np.clip(self.fondo * self.tinte[:, 0] + self.tinte[:, 1], 0, 255).astype(np.uint8)
        zona = np.ascontiguousarray(zona)
        rojo, igual = (_mayor(cv2.absdiff(zona, f)) for f in (self.tenido, self.fondo))
        es = (rojo < PARECIDO) & (rojo < igual)
        if es.mean() < 0.15:
            return foto
        foto = foto.copy()
        foto[ZONA][..., :3][es] = self.fondo[es]
        return foto


def _mayor(d):
    return cv2.max(cv2.max(d[..., 0], d[..., 1]), d[..., 2])


def quitar_rojo(lector, reloj=time.monotonic) -> Suelo:
    """Conecta la limpieza al ``StateReader``: tropas, torres y mano se leen ya sin el rojo. La foto que se graba es la de verdad."""
    suelo, lee = Suelo(reloj), lector.run

    def run(foto):
        elegida = lector.card_detector.elegida is not None
        estado = lee(suelo.limpia(foto, elegida))
        if not elegida and estado is not None and estado.screen.name == "IN_GAME":
            suelo.recuerda(foto)
        return estado
    lector.run = run
    return suelo
