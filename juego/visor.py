"""El segundo visor: una red que encuentra las tropas por su dibujo entero (con cartas nuevas, evoluciones y héroes) y se junta con el detector.

El detector del framework dice de quién es cada tropa y dónde pisa, pero confunde nombres y se deja muchas. Esta red acierta más el nombre y no
dice de quién es. Se juntan casilla a casilla, antes de que el framework lea el resultado: lo demás del bot no se entera del cambio.
Cómo se entrenó y cuánto acierta: ``docs/VISOR.md``.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
from loguru import logger

from juego.pantalla import CAMPO

RAIZ = Path(__file__).parents[1]
CARPETA = RAIZ / "visor"                                   # fuera de git: lo prepara ``juego/comprobar.py``
RED = CARPETA / "visor.onnx"
CLASES = CARPETA / "visor.json"                            # cada clase de la red: a qué tropa nuestra corresponde (o nada) y si vuela
X0, ANCHO, Y0, ALTO = CAMPO["normal"]
ENTRA = (640, 480)                                         # alto y ancho de lo que mira
MIRA = 0.05                                                # por debajo no hay tropa
NOMBRA = 0.30                                              # con cuánta seguridad manda su nombre sobre el del detector
CUENTA = 0.28                                              # con cuánta seguridad, juntando a los dos, se da por vista una tropa
SOLA, SUELTA = 0.8, 0.9                                    # lo que vale lo que ve uno y el otro no: solo esta red, solo el detector
CERCA = 1.1                                                # casillas entre los pies que dicen uno y otro para que sean la misma
VUELA = 1.2                                                # lo que pisa por debajo de su dibujo una tropa que vuela, en casillas
JUNTAS = 0.6                                               # dos avisos más cerca que esto son la misma tropa (como en el framework)
RASTRO = 0.03                                              # con menos que esto, el detector no ve nada en la casilla
CORTE = 0.4                                                # el del framework: por debajo no cuenta


def sin_repetir(cajas, notas, solape=0.5):
    """De las cajas que se pisan, solo la más segura."""
    quedan, orden = [], np.argsort(-notas)
    area = (cajas[:, 2] - cajas[:, 0]) * (cajas[:, 3] - cajas[:, 1])
    while len(orden):
        i, orden = orden[0], orden[1:]
        quedan.append(i)
        a = np.maximum(cajas[i, :2], cajas[orden, :2])
        z = np.minimum(cajas[i, 2:], cajas[orden, 2:])
        comun = np.clip(z - a, 0, None).prod(1)
        orden = orden[comun / (area[i] + area[orden] - comun + 1e-9) < solape]
    return quedan


class Visor:
    def __init__(self, tropas: list[str], red: Path = RED, clases: Path = CLASES):
        import openvino as ov
        c = json.loads(clases.read_text(encoding="utf-8"))
        self.tropa = np.array([tropas.index(n) if n in tropas else -1 for n, _ in c])
        self.vuela = np.array([v for _, v in c], bool)
        m = ov.Core().read_model(str(red))
        p = ov.preprocess.PrePostProcessor(m)
        p.input().tensor().set_element_type(ov.Type.u8).set_layout(ov.Layout("NHWC")).set_shape([1, 480, 352, 3])
        p.input().preprocess().convert_element_type(ov.Type.f32).resize(ov.preprocess.ResizeAlgorithm.RESIZE_LINEAR).scale(255.0)
        p.input().model().set_layout(ov.Layout("NCHW"))
        self.pedido = ov.Core().compile_model(p.build(), "CPU", {"INFERENCE_NUM_THREADS": 2, "ENABLE_CPU_PINNING": False}).create_infer_request()

    def mirar(self, foto):
        """[(tropa, seguridad, columna, fila, si vuela)] de la más segura a la menos. Los pies, en casillas de 18x32 desde arriba a la izquierda."""
        self.pedido.infer({0: foto})
        d = self.pedido.get_output_tensor(0).data[0].T     # centro, tamaño y una nota por clase
        cual = d[:, 4:].argmax(1)
        nota = d[np.arange(len(d)), 4 + cual]
        j = np.flatnonzero(nota > MIRA)
        centro, medio, cual, nota = d[j, :2], d[j, 2:4] / 2, cual[j], nota[j].copy()
        cajas = np.concatenate([centro - medio, centro + medio], 1)
        sale = []
        for i in sin_repetir(cajas, nota):
            if (tropa := self.tropa[cual[i]]) >= 0:        # los hechizos y las torres los conoce, para no tomarlos por tropas
                x, y = 8 + centro[i, 0] / ENTRA[1] * 352, 33 + cajas[i, 3] / ENTRA[0] * 480
                sale.append((int(tropa), float(nota[i]), (x - X0) / ANCHO, 31.5 - (Y0 - y) / ALTO, bool(self.vuela[cual[i]])))
        return sale

    def juntar(self, foto, p, pies):
        """Cambia ``p`` [2 x tropas, filas, columnas] y ``pies`` [2, filas, columnas] del detector por lo que ven los dos juntos."""
        c, h, w = p.shape
        plano = p.reshape(c // 2, 2, h * w)                # tropa, lado, casilla
        fila = (np.arange(h * w) // w + pies[0].ravel()) / 2
        col = (np.arange(h * w) % w + pies[1].ravel()) / 2
        fuerza = plano.max((0, 1))
        vistas = []                                        # [casilla, seguridad, tropa o nada]
        for i in sorted(np.flatnonzero(fuerza > RASTRO), key=lambda i: -fuerza[i]):
            if all(np.hypot(fila[i] - fila[k], col[i] - col[k]) > JUNTAS for k, _, _ in vistas):
                vistas.append([i, float(fuerza[i]), None])
        libres, nuevas = set(range(len(vistas))), []
        for tropa, nota, x, y, vuela in self.mirar(foto):
            alto = VUELA * vuela
            lejos = {k: np.hypot(x - col[i], min(abs(y + alto - fila[i]), abs(y - fila[i]))) for k in libres for i in [vistas[k][0]]}
            k = min(lejos, key=lejos.get, default=None)
            if k is not None and lejos[k] < CERCA:
                libres.discard(k)
                vistas[k][1] = 1 - (1 - vistas[k][1]) * (1 - nota)
                if nota > NOMBRA:
                    vistas[k][2] = tropa
            else:
                nuevas.append((tropa, nota * SOLA, x, y + alto))
        for k in libres:
            vistas[k][1] *= SUELTA
        sale = np.zeros_like(plano)
        for i, nota, tropa in vistas:
            lado = int(plano[:, 1, i].max() > plano[:, 0, i].max())
            reparto = plano[:, lado, i] / max(plano[:, lado, i].max(), 1e-6)
            if tropa is not None:
                reparto *= 0.5
                reparto[tropa] = 1
            sale[:, lado, i] = reparto * _escala(nota)
        for tropa, nota, x, y in nuevas:
            if not (0 <= x < 18 and 0 <= y < 32) or nota < CUENTA:
                continue
            cerca = np.hypot(fila - y, col - x) < 1.5
            suyo, mio = (plano[:, lado][:, cerca].max(initial=0) for lado in (1, 0))
            if max(suyo, mio) <= 0:
                continue
            i = min(int(y * 2), h - 1) * w + min(int(x * 2), w - 1)
            if sale[:, :, i].max() < CORTE:
                sale[:, :, i] = 0
                sale[tropa, int(suyo > mio), i] = _escala(nota)
                pies[0].reshape(-1)[i], pies[1].reshape(-1)[i] = y * 2 - i // w, x * 2 - i % w
        p[:] = sale.reshape(c, h, w)


def _escala(nota):
    """Pone nuestro corte donde el framework tiene el suyo."""
    return CORTE * nota / CUENTA if nota < CUENTA else CORTE + (1 - CORTE) * (min(nota, 1) - CUENTA) / (1 - CUENTA)


def _base(paquete, piezas):
    """Un peso de la red de JANOWN, leído de su archivo sin abrirlo como programa. Con varias piezas, junta el filtro con su normalización."""
    t = [np.frombuffer(paquete.read(n), tipo).reshape(forma).astype(np.float32) for n, tipo, forma in piezas]
    if len(t) == 1:
        return t[0]
    if len(t) == 3:
        filtro, escala, varianza = t
        return filtro * (escala / np.sqrt(varianza + np.float32(1e-3))).reshape(-1, *[1] * (filtro.ndim - 1))
    escala, suma, media, varianza = t
    return suma - media * escala / np.sqrt(varianza + np.float32(1e-3))


def montar(suya: Path, nuestra: Path, carpeta: Path = CARPETA) -> None:
    """La red del visor = la de JANOWN, bajada de su página, más lo que cambió al entrenarla nosotros (``entrenamiento/visor.py``)."""
    z = np.load(nuestra)
    red = bytearray(z["molde"].tobytes())
    with zipfile.ZipFile(suya) as paquete:
        for i, (_, piezas, forma, sitio) in enumerate(json.loads(str(z["plan"]))):
            cambio = z[f"d{i}"].astype(np.float32)
            if z[f"e{i}"].size:
                cambio = cambio * z[f"e{i}"]
            peso = (cambio + (_base(paquete, piezas).reshape(forma) if piezas else 0)).astype("<f2").tobytes()
            red[sitio:sitio + len(peso)] = peso
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "visor.json").write_text(str(z["clases"]), encoding="utf-8")
    parte = carpeta / "visor.parte"
    parte.write_bytes(red)
    parte.replace(carpeta / "visor.onnx")


def abrir(tropas: list[str]) -> Visor | None:
    if not RED.exists():
        return None
    try:
        return Visor(tropas)
    except Exception:                                      # mejor jugar viendo como antes que no jugar
        logger.exception("No se pudo abrir el segundo visor")
        return None
