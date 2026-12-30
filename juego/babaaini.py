"""Otro cerebro para el mismo espejo: Ss-babaaini (Ssbban/CR-General-Model, CC BY-NC 4.0, sin uso comercial).

Lee la partida en el formato público de crforge, que ``espejo/v4.hpp`` escribe desde nuestro espejo. Todo lo demás (seguir la
partida, saber mi mazo y lo que lleva el rival) es lo mismo que con CR-Kata.
"""
from __future__ import annotations

import ctypes as C
import functools
import json
import os
from pathlib import Path

import numpy as np

from .kata import PoliticaKata, _p, _PI, kata

ESQUEMA = Path(__file__).with_name("esquema_v4.json")
CARPETA = Path(os.environ.get("BABAAINI", Path(__file__).parents[1] / "babaaini"))


# Un hilo por red, y suelto: si no, OpenVINO deja al bot entero clavado en el primer núcleo del procesador (30-12-2026).
UN_HILO = {"INFERENCE_NUM_THREADS": 1, "ENABLE_CPU_PINNING": False}


class Idioma:
    """Los números con los que estas redes llaman a cada carta, tropa, proyectil, área y efecto."""

    def __init__(self, tablas):
        meta = self.meta = json.loads(ESQUEMA.read_text(encoding="utf-8"))
        nombres = {n: i for i, n in enumerate(meta["vocabulary"]["names"])}
        efectos = {n: i for i, n in enumerate(meta["vocabulary"]["buff_names"])}
        lib, nombre, self.voc = tablas.lib, C.create_string_buffer(120), []
        for que in range(5):
            fila = np.full(lib.espejo_filas(tablas.ptr, que), -1, np.int32)
            for i in range(len(fila)):
                lib.espejo_fila(tablas.ptr, que, i, nombre, 120)
                fila[i] = (efectos if que == 4 else nombres).get(nombre.value.decode(), -1)
            self.voc.append(fila)
        sin_barra = [nombres[n] for n in meta["sin_barra"]]
        self.voc.append(np.isin(self.voc[1], sin_barra).astype(np.int32))
        self.punteros = (_PI * 6)(*[_p(v, _PI) for v in self.voc])


def archivo() -> Path:
    """Ss-babaaini, o GolemSmash v2 (willyy5/GolemSmash, MIT), la red de la que salió: su autor retiró la suya el 30-12-2026 y ya no se puede bajar."""
    suya = CARPETA / "Ss-babaaini.onnx"
    return suya if suya.exists() else CARPETA / "golemsmash_v2.onnx"


class Red:
    def __init__(self):
        import openvino as ov
        # Precisión completa, como en el PC: en un procesador con bfloat16 (la nube) OpenVINO lo usa solo y la misma partida sale distinta.
        entera = {} if os.environ.get("RAPIDO") else {"INFERENCE_PRECISION_HINT": "f32"}
        self.modelo = ov.Core().compile_model(str(archivo()), "CPU", {**UN_HILO, **entera})

    def __call__(self, o, m):
        s = self.modelo({"observations": o[None], "masks": m[None].astype(np.int8)})
        return s["first_logp"][0], s["tile_logp"][0]


@functools.cache
def idioma():
    return Idioma(kata().tablas)


red = functools.cache(Red)


def con_niveles(o, nivel: int, saca: int):
    """La partida con el rival ``saca`` niveles por encima de mí (negativo: por debajo). Todo venía al mismo ``nivel``. Cuenta la diferencia, no los
    niveles de verdad: las redes casi no han visto niveles bajos. Cada nivel, un 10 % más de vida; el daño lo deducen ellas del nivel."""
    alto = min(16, nivel + abs(saca))
    mio, suyo = (alto - saca, alto) if saca > 0 else (alto, alto + saca)
    filas = o[224:224 + 34 * o[48]].reshape(-1, 34)
    for lado, n in ((0, mio), (1, suyo)):
        torres, suyas = o[36 + 6 * lado:42 + 6 * lado], filas[:, 2] == lado
        torres[torres > 0] = np.maximum(1, np.rint(torres[torres > 0] * 1.1 ** (n - nivel)))
        vidas = filas[suyas, 6:9]
        filas[suyas, 6:9] = np.where(vidas > 0, np.maximum(1, np.rint(vidas * 1.1 ** (n - nivel))), vidas)
        filas[suyas & (filas[:, 11] > 0), 11] = n
    o[192:200] = mio


class PoliticaBabaaini(PoliticaKata):
    saca = 0                         # cuántos niveles me lleva el rival (ver ``con_niveles``)
    nivel, escala = 16, 1.6          # aprendió con cartas de nivel 16; el espejo va al 11, y de uno a otro hay 1,6 veces más vida

    def __init__(self, *args, calma: float = 0.25, fija: int = 0, **ajustes):
        """``calma``: temperatura; más baja, más se ciñe a su jugada preferida. ``fija``: 1, siempre la preferida."""
        self.idioma, self.red, self.calma, self.fija = idioma(), self._abrir(), calma, fija
        super().__init__(*args, **ajustes)

    def _abrir(self):
        return red()

    def _nueva_partida(self):
        super()._nueva_partida()
        self.dado = np.random.default_rng(self.semilla)

    def mirar(self):
        """La partida tal como estará cuando la jugada llegue (``futuro``), y mis cuatro cartas entonces."""
        o, m, mano = np.zeros(7024, np.int32), np.zeros(2307, np.uint8), np.zeros(4, np.int32)
        self.espejo.lib.espejo_v4(self.espejo.ptr, self.idioma.punteros, self.nivel, self.escala,
                                  self.adelanto if self.futuro < 0 else self.futuro, _p(o, _PI), m.ctypes.data, _p(mano, _PI))
        self.mias = [self.k.tablas.carta_mia.get(int(c), 0) for c in mano]
        if self.saca:
            con_niveles(o, self.nivel, self.saca)
        return o, m

    def _escoge(self, logs, vale):
        z = np.where(vale, logs / self.calma, -np.inf)
        p = np.exp(z - z.max())
        return int(p.argmax()) if self.fija else int(self.dado.choice(len(p), p=p / p.sum()))

    def _elegir(self, state, cartas, tick):
        if not self.espejo.vive:
            self.fallos["ciego"] = self.fallos.get("ciego", 0) + 1
            return self.reglas.choose(state)
        o, m = self.mirar()
        m[2305:] = 0                                       # habilidades: el puente aún no las pulsa
        celdas, donde, mias = m[1:2305].reshape(4, 576), {}, self.mias
        for h in range(4):
            sitio = self._donde(mias[h], cartas, state)
            if sitio:
                donde[h], permitidas = sitio
                celdas[h] &= permitidas
            else:
                celdas[h] = 0
        accion = self._accion(o, m)
        if not accion:
            return None
        h, casilla = divmod(accion - 1, 576)
        return self._tirar(mias[h], h, casilla, donde[h], state, tick)

    def _accion(self, o, m) -> int:
        """0: esperar; si no, 1 + hueco * 576 + casilla."""
        celdas = m[1:2305].reshape(4, 576)
        if not (legal := celdas.any(1)).any():
            return 0
        primero, casillas = self.red(o, m)
        if self.dado.random() < np.exp(min(0.0, float(primero[0]))):
            return 0
        h = self._escoge(primero[1:5], legal)
        return 1 + h * 576 + self._escoge(casillas[h], celdas[h] > 0)
