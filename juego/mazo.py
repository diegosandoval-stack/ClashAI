"""Lee las cartas de la mano sin saber de antemano qué mazo se lleva: hay modos que lo dan al azar.

El lector del framework solo busca entre las 8 cartas que se le dicen y, si el mazo es otro, las confunde todas sin avisar: el bot cree
tirar un Caballero y tira la Bola de fuego. Aquí cada hueco se compara con todas las cartas del juego. Al empezar se ven cinco; las otras
tres se saben cuando asoman.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from clashroyalebuildabot.constants.screenshot import CARD_BOXES
from clashroyalebuildabot.detectors.card_detector import CardDetector, art_embeddings
from clashroyalebuildabot.game.cards import Cards
from loguru import logger

from cerebro import features as F
from simulador.nombres import separa

ARCHIVO = Path(__file__).resolve().parents[1] / "mazo_visto.json"
PARECIDO = 0.3        # distancia máxima: la buena da menos de 0,1 y dos cartas distintas nunca bajan de 0,44
SIGUIENTE, VENTAJA = 0.42, 0.05      # la carta pequeña de "siguiente" se ve peor: vale si además gana con claridad a la segunda
# Los héroes tienen otro dibujo y el framework no lo trae: su carta no se leía y atascaba el mazo. Sus vectores salen del dibujo oficial con
# este recorte (5-95 % de ancho, 10-90 % de alto). Hecho lo mismo con las 43 evoluciones, sin usar su vector bueno: 41 bien y ninguna mal.
# Las evoluciones van también, de segunda referencia.
EXTRA = Path(__file__).with_name("cartas_extra.npz")
PARECIDO_EXTRA, VENTAJA_EXTRA = 0.42, 0.03
VECES = 2             # miradas seguidas en el mismo hueco hasta creerse una carta nueva
# Y empezada la partida, segundos. Al entrar en la mano, una carta se mueve y parece otra hasta 0,7 s: el 28-12-2026 leyó un Gólem de hielo
# que no llevaba, llenó con él las ocho cartas y no volvió a tirar las Arqueras, con un hueco bloqueado toda la partida.
SEGUNDOS = 1.0
# La carta de héroe, y la evolución cuando ya toca, se dibujan más grandes y más altas: con el recorte normal no se reconocían (29-12-2026, el
# Megacaballero estuvo 40 s sin leerse). Se mira también este otro recorte: cuánto se agranda y cuántos píxeles sube.
GRANDE, ARRIBA = 1.16, 4
# Sabidas las ocho, lo que no se parece del todo a ninguna solo puede ser una de las mías que no esté en otro hueco.
DUDOSA, VENTAJA_DUDOSA = 0.58, 0.06
# Sabidas las ocho, segundos que tiene que seguir ahí una carta ajena para creer que el mazo es otro: el 29-12-2026 leyó durante segundo y medio unos
# Rompemuros que no llevaba, olvidó las ocho y jugó el último minuto con huecos sin leer.
FIRME = 4.0
# Con la evolución lista, un brillo blanco recorre la carta y durante medio segundo no se parece a nada, o se parece a otra: el 29-12-2026 el Megacaballero
# parpadeaba, se leyó como Príncipe oscuro y el bot acabó dos partidas con elixir y sin poder tirarlo. Si en ese hueco estaba esa carta hace menos de
# RECUERDA segundos, sigue siendo la que más se parece de las que faltan y el hueco no está vacío, es ella.
RECUERDA, BRILLO, LLENO = 15.0, 0.72, 0.8
CLARA = 0.2           # y una carta ajena leída peor que esto (el Príncipe oscuro salía a 0,28-0,35) cede ante una mía dudosa: la buena da menos de 0,1
SUBE = 10             # píxeles que se levanta en la foto la carta elegida: sin contarlo, no la reconocía (TCL, 29-12-2026)


class ManoLibre(CardDetector):
    def __init__(self, al_saber=lambda cartas: None, reloj=time.monotonic, fijo=()):
        """``al_saber(cartas)``: se llama cada vez que se conoce una carta más de la partida, y con [] al empezar otra.
        ``fijo``: las 8 cartas (nombres sin ``_ev1`` ni ``_hero``), si se sabe el mazo de antemano: nunca se aprende otra."""
        nombres = {n.removesuffix("_ev1") for n in art_embeddings()}
        super().__init__([getattr(Cards, n.upper()) for n in sorted(nombres) if F.carta_id(n) and hasattr(Cards, n.upper())])
        with np.load(EXTRA) as d:
            sitio = {c.name: i for i, c in enumerate(self.cards) if c}
            valen = [i for i, n in enumerate(d["names"].tolist()) if n.rsplit("_", 1)[0] in sitio]
            self.extra = d["vectors"][valen]
            self.duenos = [sitio[d["names"][i].rsplit("_", 1)[0]] for i in valen]
        self.al_saber, self.reloj = al_saber, reloj
        self.fijo = [getattr(Cards, n.upper()) for n in fijo]
        self.ajenas: set[str] = set()                      # con ``fijo``: cartas que se han visto y no son de ese mazo
        self.conocidas: list = list(self.fijo)
        self.foto = None
        self.elegida = None                                # el hueco que se dejó elegido sin tirar la carta
        self.seguidas = [(None, 0, 0.0)] * self.HAND_SIZE
        self.estaba = {}                                   # hueco: (mi carta leída ahí con claridad, cuándo)

    def reset(self) -> None:
        super().reset()
        self.elegida, self.estaba = None, {}
        self.seguidas = [(None, 0, 0.0)] * self.HAND_SIZE
        self._saber(list(self.fijo))

    def _saber(self, cartas):
        if cartas != self.conocidas:
            self.conocidas = cartas
            self.al_saber(list(cartas))

    def _match_costs(self, crops):
        """Lo que no se parece a ninguna carta (una animación, el dedo) se lee como hueco vacío, no como la menos distinta."""
        fotos = self.embed(crops)
        grandes = self._grandes()
        dibujos = 1 - fotos @ self.art_vectors.T           # el último es el hueco vacío
        costes = np.full((len(crops), len(self.cards)), np.inf)
        np.minimum.at(costes.T, self.art_owners, dibujos[:, :-1].T)
        costes[:, self._deck_size:] = dibujos[:, -1:]
        cartas, vacio = costes[:, :self._deck_size], costes[:, self._deck_size:]
        heroes = 1 - fotos @ self.extra.T
        if grandes is not None:
            de_grande = 1 - grandes @ self.art_vectors[:-1].T
            np.minimum.at(cartas[1:].T, self.art_owners, de_grande.T)
            heroes[1:] = np.minimum(heroes[1:], 1 - grandes @ self.extra.T)
        if len(self.conocidas) == 8:                       # la siguiente se ve pequeña: solo puede ser una de mis ocho
            mias = np.array([c in self.conocidas for c in self.cards[:self._deck_size]])
            cartas[0, ~mias] = 9.0
            heroes[0, ~mias[self.duenos]] = 9.0
        mejor, segunda = np.partition(cartas[0], 1)[:2]
        vale = cartas <= PARECIDO
        if mejor <= SIGUIENTE and segunda - mejor >= VENTAJA and vacio[0, 0] > segunda:
            vale[0] = cartas[0] == mejor
        for hueco, d in enumerate(heroes):
            k = int(d.argmin())
            otras = np.array(self.duenos) != self.duenos[k]
            rivales = min(d[otras].min(), np.delete(cartas[hueco], self.duenos[k]).min(), vacio[hueco, 0])
            if d[k] <= PARECIDO_EXTRA and rivales - d[k] >= VENTAJA_EXTRA:
                vale[hueco] = False
                vale[hueco, self.duenos[k]] = True
                cartas[hueco, self.duenos[k]] = min(d[k], PARECIDO)
        self._dudosas(cartas, heroes, vacio, vale)
        cartas[~vale] = 9.0
        vacio[:] = np.minimum(vacio, SIGUIENTE + self.MEMORY_BONUS)
        return costes

    def _grandes(self):
        if self.foto is None:
            return None
        trozos = []
        for x0, y0, x1, y1 in CARD_BOXES[1:]:
            dx, dy = (x1 - x0) * (GRANDE - 1) / 2, (y1 - y0) * (GRANDE - 1) / 2
            trozos.append(self.foto[round(y0 - ARRIBA - dy):round(y1 - ARRIBA + dy), round(x0 - dx):round(x1 + dx)])
        return self.embed(trozos)

    def _dudosas(self, cartas, heroes, vacio, vale):
        if len(self.conocidas) != 8:
            return
        mias = [i for i, c in enumerate(self.cards[:self._deck_size]) if c in self.conocidas]
        d = cartas[:, mias].copy()
        for j, i in enumerate(mias):
            suyos = np.array(self.duenos) == i
            if suyos.any():
                d[:, j] = np.minimum(d[:, j], heroes[:, suyos].min(1))
        ahora = self.reloj()
        for hueco in range(1, self.HAND_SIZE):
            if vale[hueco, mias].any():
                self.estaba[hueco] = mias[int(np.where(vale[hueco, mias], cartas[hueco, mias], 9.0).argmin())], ahora
                continue
            if vacio[hueco, 0] < LLENO:                    # se tiró: lo que entre ahora es otra
                self.estaba.pop(hueco, None)
            era, visto = self.estaba.get(hueco, (None, 0.0))
            libres = [j for j, i in enumerate(mias) if not vale[:, i].any()]
            orden = sorted(libres, key=lambda j: d[hueco, j])
            if orden and mias[orden[0]] == era and ahora - visto <= RECUERDA and d[hueco, orden[0]] <= BRILLO:
                vale[hueco], vale[hueco, era] = False, True
                cartas[hueco, era] = PARECIDO
                continue
            if vale[hueco].any() and cartas[hueco, vale[hueco]].min() <= CLARA:      # no es mía: ``run`` decide si es otro mazo
                continue
            if len(orden) > 1 and d[hueco, orden[0]] <= min(DUDOSA, vacio[hueco, 0]) and d[hueco, orden[1]] - d[hueco, orden[0]] >= VENTAJA_DUDOSA:
                vale[hueco] = False
                vale[hueco, mias[orden[0]]] = True
                cartas[hueco, mias[orden[0]]] = PARECIDO

    def _bajada(self, image):
        """La foto con la carta elegida puesta en su sitio, si de verdad está levantada."""
        x0, y0, x1, y1 = CARD_BOXES[self.elegida + 1]
        quieta, subida = image[y0:y1, x0:x1], image[y0 - SUBE:y1 - SUBE, x0:x1]
        a, b = (1 - self.embed([quieta, subida]) @ np.concatenate([self.art_vectors[:-1], self.extra]).T).min(1)
        if a <= b:
            return image
        image = image.copy()
        image[y0:y1, x0:x1] = subida.copy()
        return image

    def run(self, image):
        self.foto = image if self.elegida is None else self._bajada(image)
        cartas, listas = super().run(self.foto)
        nuevas, ahora = [], self.reloj()
        if self.fijo:
            return self._solo_las_mias(cartas, listas, ahora)
        espera = SEGUNDOS if len(self.conocidas) >= self.HAND_SIZE - 1 else 0      # las cuatro primeras están quietas
        for i, c in enumerate(cartas):
            antes, veces, desde = self.seguidas[i]
            self.seguidas[i] = (c, veces + 1, desde) if c is antes else (c, 1, ahora)
            if i and c is not None and c not in self.conocidas:      # la siguiente no se da por segura hasta que entra en la mano
                if self.seguidas[i][1] >= VECES and ahora - self.seguidas[i][2] >= espera:
                    nuevas.append(c)
                else:
                    cartas[i] = None                       # aún no es segura: no se juega
        if nuevas:
            if len(self.conocidas) + len(nuevas) > 8:
                firme = any(c in nuevas and ahora - desde >= FIRME for c, _, desde in self.seguidas[1:])
                if len(nuevas) > 1 or firme or len(self.conocidas) < 8:      # otro mazo, y no se vio el final de la partida anterior
                    nuevas = [c for c in cartas if c is not None]
                    self._saber([])
                else:                                      # una sola, un momento, es una mala lectura
                    cartas = [c if c in self.conocidas else None for c in cartas]
                    nuevas = []
            self._saber(self.conocidas + nuevas)
        return cartas, [i for i in listas if cartas[i + 1] is not None]


    def _solo_las_mias(self, cartas, listas, ahora):
        """Mazo sabido: lo que no es suyo no se juega. Si una carta ajena sigue ahí ``FIRME`` segundos, se avisa: el mazo es otro."""
        for i, c in enumerate(cartas):
            antes, veces, desde = self.seguidas[i]
            self.seguidas[i] = _, veces, desde = (c, veces + 1, desde) if c is antes else (c, 1, ahora)
            if c is None or c in self.conocidas:
                continue
            cartas[i] = None
            if i and veces > 1 and ahora - desde >= FIRME and c.name not in self.ajenas:
                self.ajenas.add(c.name)
                logger.warning(f"En la mano hay una carta que no es del mazo Hog 2.6: {c.name}. Con otro mazo, para y usa 'jugar' sin 'hog'.")
        return cartas, [i for i in listas if cartas[i + 1] is not None]


def leer_mano_libre(lector, al_saber=lambda cartas: None, fijo=()) -> ManoLibre:
    """Cambia el lector de cartas del ``StateReader``. Mis tropas solo pueden salir de las cartas que ya he tenido en la mano."""
    tropas, seguidor = lector.unit_detector, lector.unit_tracker

    def saber(cartas):
        mias = {u.name for c in cartas for u in c.units}
        tropas.deck_units = np.array([i for i, u in enumerate(tropas.units) if u.name in mias], np.int64)
        seguidor.ally_units = frozenset(u for c in cartas for u in c.units)
        if len(cartas) == 8:
            logger.info(f"Mazo de esta partida: {', '.join(c.name for c in cartas)}")
        al_saber(cartas)

    mano = ManoLibre(saber, fijo=fijo)
    lector._battle_memory[lector._battle_memory.index(lector.card_detector)] = mano
    lector.card_detector = mano
    saber(list(mano.fijo))
    return mano


def guardado(ajustes, archivo: Path = ARCHIVO) -> list[str]:
    """El último mazo visto, o el de los ajustes si aún no se ha visto ninguno. Solo sirve de relleno hasta ver las 8 cartas."""
    try:
        mazo = json.loads(Path(archivo).read_text(encoding="utf-8"))
        if len(mazo) == 8 and all(F.carta_id(c) for c in separa(mazo)[0]):
            return mazo
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return list(ajustes)


def guardar(mazo, archivo: Path = ARCHIVO):
    Path(archivo).write_text(json.dumps(mazo), encoding="utf-8")
