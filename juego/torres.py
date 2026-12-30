"""Que una torre tapada no se dé por caída.

El lector del framework, si pasan 2 s sin ver ni el número ni la barra de una torre, la da por destruida para el resto de la partida. La Furia
que suelta el Leñador al morir lo tapa todo de rosa 6 s: en una amistosa real (28-12-2026) el bot dio por perdidas dos torres que seguían en
pie con 1982 y 1064 de vida, y dejó de defenderlas. Aquí la torre se compara con su propia foto del principio de la partida: en pie se
parece casi siempre 0,8 o más, aunque esté teñida; los escombros, 0,40 o menos.

El número tampoco se leía bien: 1538 salía 538 siempre, y a una torre con 2893 le creía 40. Se amplía un poco, se lee desde 28 posiciones
y gana la lectura con más cifras que se repita. En las fotos de dos amistosas, números bien leídos: de 36 a 149 de 158.

La vida del rey rival sale a distinta altura según el aspecto de su castillo, y con poca vida el framework no acepta el número porque apenas
queda barra de color: el 28-12-2026 se quedó en 3096 con el rey a 219. Aquí se busca a qué altura está y se lee ahí.

Y al revés: los escombros de algunas torres (las moradas del dueño) tienen el color de la barra, y el framework las creía en pie: el 29-12-2026 una
torre caída se quedó en 57 de vida los últimos 98 segundos. Sin número y sin parecerse a su foto durante ``CAIDA`` segundos, ha caído.
"""
from __future__ import annotations

import dataclasses
from collections import Counter

import cv2
import numpy as np
from clashroyalebuildabot.detectors import tower_hp_reader as H
from clashroyalebuildabot.game.towers import UNKNOWN_HP
from clashroyalebuildabot.utils.image import crop

EN_PIE = 0.5          # parecido con su foto del principio: en 4 amistosas, escombros 0,40 como mucho; entre rayos, 0,55
CAIDA = 3.0           # segundos sin número y sin parecerse a su foto para darla por caída aunque quede color de barra
REVIVE = 1.0          # segundos en pie para levantar una torre que se dio por caída
ENTERA = 1000         # menos que esto no tiene ninguna torre princesa entera
FALTA_CIFRA = 1.2     # segundos hasta creerse una bajada grande que además pierde una cifra: 1538 leído como 538
SIN_LA_ULTIMA = 4.0   # y si parece el mismo número sin su última cifra, más: el 29-12-2026 una torre con 3381 se leyó 338 unos segundos
POSICIONES = [(x, y) for x in (-2, 0, 2, 4) for y in (-6, -4, -2, 0, 2, 4, 6)]
AMPLIA = 1.1, 1.2     # con 1,1 salen casi todas; las que falten, con 1,2
VOTOS = 2
VALE = 0.7            # segundos que vale un repaso
CUERPO = {"left_enemy_princess": (70, 146, 112, 173), "right_enemy_princess": (256, 146, 299, 173),
          "left_ally_princess": (73, 384, 113, 409), "right_ally_princess": (259, 384, 299, 409)}
ALTO_RIVAL = range(-28, 16, 2)                        # cuánto puede moverse el número de sus torres según el castillo; en 21 partidas, de -17 a 3
FALLA = 6             # repasos seguidos sin leer nada para volver a buscarlo
REY = "enemy_king"
ALTURAS = range(0, 44, 2)                             # dónde puede empezar su recuadro; en 18 partidas, entre 2 y 41
TAMANOS = (1, 1), (1.1, 1.1), (1.2, 1)                # ampliaciones (ancho, alto) que se turnan: 1134 y 1231 solo salen con alguna
CAJA = (0, -11)       # las de arriba se midieron en el celular del dueño, donde el recuadro del número sube 11 píxeles


class Filtro(H.HPFilter):
    raro = None

    def update(self, hp, reading, now, cap):
        if hp == UNKNOWN_HP and reading < ENTERA:
            self.raro = self.raro or now
            if now - self.raro < 3:                        # al empezar están enteras: 305 es 3052 mal leído
                return hp
        corta = int(hp) // 10 if hp != UNKNOWN_HP else 0
        if corta >= 100 and int(reading) == corta:         # 3501 leído 350, en 3 de 27 partidas: es la misma vida, no un golpe
            return hp
        p = self._pending
        espera = SIN_LA_ULTIMA if corta >= 100 and 0.9 * corta <= reading < corta else FALTA_CIFRA
        if hp != UNKNOWN_HP and p is not None and reading <= p and hp - p > 300 and len(str(int(p))) < len(str(int(hp))) \
                and now - self._pending_since < espera:
            return hp
        return super().update(hp, reading, now, cap)


def votar(lecturas):
    """La lectura con más cifras de las que se repiten: a un número tapado o cortado le faltan cifras, casi nunca le sobran."""
    c = Counter(int(v) for v in lecturas if v is not None)
    c = {v: n for v, n in c.items() if n >= VOTOS and v > 9}
    if not c:
        return None
    largo = max(len(str(v)) for v in c)
    return float(max((n, v) for v, n in c.items() if len(str(v)) == largo)[1])


def vivos(foto):
    """Colores más vivos: separa el número, azulado o rosado, de los adornos blancos de algunas torres (3052 se leía 305)."""
    h = cv2.cvtColor(np.ascontiguousarray(foto[..., :3]), cv2.COLOR_RGB2HSV)
    h[..., 1] = np.minimum(h[..., 1].astype(np.uint16) * 2, 255)
    return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)


class Votante:
    """Ocupa el sitio del lector de cifras: recibe los mismos recortes y repasa con votos los que no dicen lo de antes.
    Repasa una torre por mirada, la que lleve más tiempo sin repasar; mientras, las otras dicen lo del último repaso."""

    def __init__(self, modelo):
        self.modelo, self.imagen, self.torres, self.ahora, self.repaso = modelo, None, [], 0.0, {}
        self.leida = {}                                    # torre -> cuándo se leyó su número por última vez
        self.olvidar_rey()

    def olvidar_rey(self):
        self.altura, self.rey_visto, self.turno = None, -1.0, 0
        self.sube, self.nada = None, 0                     # dónde está el número de las torres del rival, igual en las dos

    def read(self, recortes):
        lecturas = list(self.modelo.read(recortes))
        dudas = [i for i, (n, antes) in enumerate(self.torres) if n in CUERPO and (lecturas[i] is None or lecturas[i] != antes)]
        if dudas:
            i = min(dudas, key=lambda i: self.repaso.get(self.torres[i][0], (-1.0, None))[0])
            self.repaso[self.torres[i][0]] = self.ahora, self._votada(H.TOWER_BOXES[self.torres[i][0]], "enemy" in self.torres[i][0])
        for i, (n, _) in enumerate(self.torres):
            if n == REY:
                lecturas[i] = None                         # el rey rival lo lee ``rey``
        for i in dudas:
            cuando, que = self.repaso.get(self.torres[i][0], (-1.0, None))
            lecturas[i] = que if self.ahora - cuando < VALE else None
        self.leida.update((n, self.ahora) for (n, _), v in zip(self.torres, lecturas) if v is not None)
        return lecturas

    def rey(self):
        """La vida del rey rival, o ``None`` si no se ve o aún no toca mirarla. Hasta el primer golpe no hay número."""
        if self.ahora - self.rey_visto < (VALE if self.altura is None else VALE / 2):
            return None
        self.rey_visto, self.turno = self.ahora, self.turno + 1
        x0, _, x1, _ = H.TOWER_BOXES[REY]
        ancho, alto = TAMANOS[self.turno % len(TAMANOS)]
        alturas = ALTURAS if self.altura is None else range(self.altura - 8, self.altura + 9)
        lee = self.modelo.read([self._ampliado((x0, y, x1, y + 32), 0, 0, ancho, alto) for y in alturas])
        v = votar(lee)
        if self.altura is None and v is not None:
            if v < 100:                                    # sin barra solo está el nivel, de dos cifras
                return None
            self.altura = round(np.median([y for y, que in zip(alturas, lee) if que == v]))
        return v

    def _votada(self, caja, rival=False):
        if rival and self.sube is None:
            sitios = [(x, y) for x in (-2, 2) for y in ALTO_RIVAL]
            lee = self.modelo.read([self._ampliado(caja, x, y, AMPLIA[0]) for x, y in sitios])
            v = votar(lee)
            if v is None or v < 100:                       # el nivel tiene dos cifras
                return None
            self.sube, self.nada = round(np.median([y for (_, y), que in zip(sitios, lee) if que == v])), 0
            return v
        for escala in AMPLIA:
            v = votar(self.modelo.read([self._ampliado(caja, x, y + (self.sube if rival else 0), escala) for x, y in POSICIONES]))
            if v is not None:
                self.nada = 0 if rival else self.nada
                return v
        if rival:
            self.nada += 1
            if self.nada >= FALLA:
                self.sube = None
        return None

    def _ampliado(self, caja, x, y, escala, alto=None):
        a, b, c, d = caja
        an, al = c - a, d - b
        z = crop(self.imagen, (a + x, b + y, a + x + round(an / escala), b + y + round(al / (alto or escala))))
        return vivos(cv2.resize(z, (an, al), interpolation=cv2.INTER_CUBIC))


def parecido(a, b) -> float:
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-6))


class TorresFirmes(H.TowerHPReader):
    def reset(self) -> None:
        super().reset()
        self._filters = {n: Filtro() for n in H.TOWER_BOXES}
        self.fotos, self.vidas, self.otra, self.arriba, self.sin_verla = {}, {}, {}, {}, {}
        self.filtro_rey = Filtro()
        if isinstance(self._model, Votante):
            self._model.repaso, self._model.leida = {}, {}
            self._model.olvidar_rey()

    @staticmethod
    def _cuerpo(imagen, torre):
        x0, y0, x1, y1 = CUERPO[torre]
        if "enemy" in torre:                               # se mueve con el recuadro del número (juego/pantalla.py)
            sube = H.TOWER_BOXES[torre][1] - H.PRINCESS_TOWER_BOXES[torre][1] - CAJA[1]
            y0, y1 = y0 + sube, y1 + sube
        return imagen[y0 - 1:y1 + 1, x0 - 1:x1 + 1, :3].mean(2, dtype=np.float32)

    def en_pie(self, torre, cuerpo) -> bool:
        foto = self.fotos.get(torre)
        if foto is None:
            return False
        a, (h, w) = foto[1:-1, 1:-1], cuerpo.shape
        return max(parecido(a, cuerpo[1 + dy:h - 1 + dy, 1 + dx:w - 1 + dx]) for dx in (0, -1, 1) for dy in (0, -1, 1)) >= EN_PIE

    def run(self, image):
        ahora = self._clock()
        cuerpos = {n: self._cuerpo(image, n) for n in CUERPO}
        pie = {n: self.en_pie(n, c) for n, c in cuerpos.items()}
        for n, si in pie.items():
            if si:
                self._unseen_since[n] = None
        if not isinstance(self._model, Votante):
            self._model = Votante(self._model)
        self._model.imagen, self._model.ahora = image, ahora
        self._model.torres = [(n, getattr(self._towers, n).hp) for n in H.TOWER_BOXES if n not in CUERPO or getattr(self._towers, n).hp != 0]
        torres, cambios = super().run(image), {}
        for n, si in pie.items():
            t = getattr(torres, n)
            if t.hp == 0:
                if not si:
                    self.arriba.pop(n, None)
                elif ahora - self.arriba.setdefault(n, ahora) >= REVIVE and n in self.vidas:
                    cambios[n] = dataclasses.replace(t, hp=self.vidas[n])
                    self._unseen_since[n] = None
                continue
            self.arriba.pop(n, None)
            if t.hp == UNKNOWN_HP:
                continue
            self.vidas[n] = t.hp
            con_numero = ahora - self._model.leida.get(n, ahora) < VALE
            if si or con_numero or n not in self.fotos or "ally" in n:      # las mías ya se ven caer bien, y tapadas engañarían
                self.sin_verla.pop(n, None)
            elif ahora - self.sin_verla.setdefault(n, ahora) >= CAIDA:
                cambios[n] = dataclasses.replace(t, hp=0)
                continue
            # La primera foto pudo salir con una tropa delante: si se lee el número y no se parece durante 3 s, se cambia.
            if si or not con_numero or self._unseen_since[n] is not None:      # sin número pueden ser los escombros
                self.otra.pop(n, None)
            elif n not in self.fotos or ahora - self.otra.setdefault(n, ahora) >= 3:
                self.fotos[n] = cuerpos[n]
                self.otra.pop(n, None)
        rey, vida = getattr(torres, REY), self._model.rey()
        if vida is not None:
            cambios[REY] = dataclasses.replace(rey, hp=self.filtro_rey.update(rey.hp, vida, ahora, H.full_hp(REY, rey.level)))
        if cambios:
            self._towers = torres = dataclasses.replace(torres, **cambios)
        return torres


def torres_firmes(lector) -> None:
    """Lo conecta al ``StateReader`` del framework."""
    lector.tower_hp_reader.__class__ = TorresFirmes
    lector.tower_hp_reader.reset()
