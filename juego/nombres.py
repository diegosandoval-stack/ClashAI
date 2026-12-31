"""Pone mejor nombre a las tropas que ve el detector del framework.

El detector las encuentra bien, pero confunde muchas: a la Mosquetera del rival la llama murciélago, y casi nunca acierta con el Mago o los
Bárbaros de élite. Aquí se vuelve a decidir el nombre con lo que la red ya ha calculado por dentro (192 números por casilla), con una
red pequeña entrenada con partidas etiquetadas a mano (``entrenamiento/nombres.py``). Dónde está cada tropa y de quién es no cambian.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
from loguru import logger

from juego import visor

PESOS = Path(__file__).with_name("nombres.npz")
CAPA = "/model/norm/LayerNormalization"
DUDA = 0.04                                                # por debajo no hay tropa que nombrar
# De estas casi no hubo ejemplos al entrenar: si el detector las ve claras, se le cree.
RARAS = ("giant_snowball", "phoenix_large", "phoenix_small", "royal_guardian", "boss_bandit", "goblinstein_doctor",
         "spirit_empress_mounted", "bomb")
CREE = 0.5
# A estas dos las acierta también con menos: a la Jefa Bandida la ve entre 0,45 y 0,6, y al cambiarle el nombre el bot la tomó por un Caballero, un Gólem
# o un Puerco (29-12-2026). Con el Fénix no: en 270 fotos, por debajo de 0,5 se equivocaba.
CREE_ANTES = {"boss_bandit": 0.4, "goblinstein_doctor": 0.4}
# Los duendes del Barril, pegados a mi torre, los ve con 0,32 a 0,38, y por debajo de 0,4 el framework no los cuenta: tres pegándole y nada anotado
# (29-12-2026). Solo a los del rival y solo en mi mitad.
PEQUENAS, ASOMA, CUENTA = ("goblin", "spear_goblin"), 0.32, 0.405
# Las crías solo salen de un Sabueso de lava. Sin haberlo visto son la sombra de un Murciélago o suelo vacío: en la partida del 31-12-2026 en que perdió
# la torre, salían en 202 miradas y el rival no llevaba Sabueso.
SABUESO, CRIA, VISTO, DURAN = "lava_hound", "lava_pup", 0.3, 60.0      # con cuánta seguridad cuenta verlo y los segundos que se recuerda


def logit(p):
    p = np.clip(p, 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


class Nombres:
    """Se pone en el lugar de la red del detector (``UnitDetector.model``)."""

    def __init__(self, red, tropas: list[str], pesos: Path = PESOS, con_visor: bool = True):
        import openvino as ov
        from openvino import opset13 as op
        z = np.load(pesos)
        if tropas != z["tropas"].tolist():
            raise ValueError("el detector ha cambiado su lista de tropas: hay que volver a entrenar los nombres")
        self.raras = np.isin(tropas, RARAS)
        self.pequenas = np.flatnonzero(np.isin(tropas, PEQUENAS))
        self.cree = np.array([CREE_ANTES.get(n, CREE) for n in tropas])
        self.k = float(z["k"])
        self.sabueso, self.cria = tropas.index(SABUESO), tropas.index(CRIA)
        self.ultimo_sabueso = [-np.inf, -np.inf]           # mío y del rival
        # También con OpenVINO: las cuentas de numpy se pelean con él por el procesador y tardaban cuatro veces más que la red.
        w1, b1, w2, b2 = (z[n].astype(np.float32) for n in ("w1", "b1", "w2", "b2"))
        x = op.parameter([-1, w1.shape[1]], np.float32)
        h = op.gelu(op.add(op.matmul(x, op.constant(w1), False, True), op.constant(b1)), "tanh")
        capa_nueva = ov.Model([op.add(op.matmul(h, op.constant(w2), False, True), op.constant(b2))], [x])
        self.cabeza = ov.Core().compile_model(capa_nueva, "CPU", {"INFERENCE_NUM_THREADS": 1, "ENABLE_CPU_PINNING": False}).create_infer_request()
        m = ov.Core().read_model(red.path)
        capa = next(o for o in m.get_ordered_ops() if o.get_friendly_name() == CAPA)
        m.add_outputs([capa.output(0)])
        self.red = red
        self.dentro = ov.Core().compile_model(m, "CPU")
        self.salidas = {n: o for o in self.dentro.outputs[:-1] for n in o.get_names() if n in red.output_shapes}
        self.pedido = self.dentro.create_infer_request()
        self.visor = visor.abrir(tropas) if con_visor else None

    def __getattr__(self, nombre):
        return getattr(self.red, nombre)

    def nombrar(self, p, x):
        """``p``: [celdas, tropas, 2 lados] del detector; ``x``: lo que tiene por dentro. Devuelve lo mismo con otro reparto de nombres."""
        self.cabeza.infer({0: x})
        z = self.k * logit(p.max(2)) + self.cabeza.get_output_tensor(0).data
        q = np.exp(z - z.max(1, keepdims=True))
        nuevo = p.max(1, keepdims=True) * q[:, :, None]
        antes = p.max(2)
        igual = self.raras[antes.argmax(1)] & (antes.max(1) > self.cree[antes.argmax(1)])
        nuevo[igual] = p[igual]
        return nuevo

    def asoman(self, p, mi_mitad):
        """Sube lo justo para que cuenten las tropas pequeñas del rival que apenas se distinguen junto a mi torre."""
        suyo = p[:, :, 1]
        mejor = suyo.argmax(1)
        c = np.arange(len(p))
        v = suyo[c, mejor]
        si = mi_mitad & np.isin(mejor, self.pequenas) & (v >= ASOMA) & (v < CUENTA) & (p[:, :, 0].max(1) < v)
        p[c[si], mejor[si], 1] = CUENTA
        return p

    def sin_crias_falsas(self, p, ahora):
        """Borra las crías de lava del bando al que no se le ha visto antes un Sabueso."""
        for lado in (0, 1):
            suyas = p[:, :, lado]
            if len(p) and suyas[:, self.sabueso].max() > VISTO:
                self.ultimo_sabueso[lado] = ahora
            if ahora - self.ultimo_sabueso[lado] > DURAN:
                p[suyas.argmax(1) == self.cria, :, lado] = 0
        return p

    def run_all(self, foto):
        self.pedido.infer({0: foto})
        r = {n: self.pedido.get_tensor(o).data.copy() for n, o in self.salidas.items()}
        x = self.pedido.get_tensor(self.dentro.outputs[-1]).data[0]
        p = r[self.red.output_name][0]
        c, h, w = p.shape
        plano = p.reshape(c, h * w)
        j = np.flatnonzero(plano.max(0) > DUDA)
        if len(j):
            plano[:, j] = self.nombrar(plano[:, j].T.reshape(len(j), c // 2, 2), x[j]).reshape(len(j), c).T
        if self.visor is not None:
            try:
                self.visor.juntar(foto, p, r["foot_offsets"][0])
            except Exception:                              # en plena partida, mejor seguir con el de siempre
                logger.exception("El visor nuevo ha fallado: sigue el de siempre")
                self.visor = None
            j = np.flatnonzero(plano.max(0) > DUDA)
        if len(j):
            nuevo = self.sin_crias_falsas(plano[:, j].T.reshape(len(j), c // 2, 2).copy(), time.monotonic())
            plano[:, j] = self.asoman(nuevo, j // w >= h / 2).reshape(len(j), c).T      # la fila 0 es el fondo del rival
        return r


def poner_nombres(lector, con_visor: bool = True) -> None:
    """Lo conecta al ``StateReader`` del framework."""
    d = lector.unit_detector
    try:
        d.model = Nombres(d.model, [u.name for u in d.units], con_visor=con_visor)
        logger.info("Visor: " + ("el nuevo y el de siempre, juntos" if d.model.visor else "solo el de siempre"))
    except Exception:                                      # mejor jugar viendo como antes que no jugar
        logger.exception("No se pudieron mejorar los nombres de las tropas")
