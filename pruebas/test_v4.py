"""El espejo contado en el formato de crforge, el que leen Ss-babaaini y Mastermind."""
import ctypes as C

import numpy as np
import pytest

from cerebro import features as F
from juego.kata import BIBLIOTECA, _p, _PI

pytestmark = pytest.mark.skipif(not BIBLIOTECA.exists(), reason="falta compilar el espejo")
MAZO = ["hog_rider", "ice_golem", "ice_spirit", "musketeer", "cannon", "fireball", "the_log", "skeletons"]


@pytest.fixture(scope="module")
def tablas():
    from juego.kata import Tablas
    return Tablas()


def leer(e, tablas, escala=1.0, tapadas=0, adelante=0):
    """Cada fila se llama por su número: así se ve qué se escribe en cada sitio."""
    n = [tablas.lib.espejo_filas(tablas.ptr, q) for q in range(5)]
    voc = [np.arange(k, dtype=np.int32) for k in n] + [np.full(n[1], tapadas, np.int32)]
    o, m = np.zeros(7024, np.int32), np.zeros(2307, np.uint8)
    tablas.lib.espejo_v4(e.ptr, (_PI * 6)(*[_p(v, _PI) for v in voc]), 11, escala, adelante, _p(o, _PI), m.ctypes.data, _p(np.zeros(4, np.int32), _PI))
    return o, m, o[224:224 + 34 * o[48]].reshape(-1, 34)


@pytest.fixture
def espejo(tablas):
    from juego.kata import Espejo
    e = Espejo(tablas, sorted(F.carta_id(c) for c in MAZO), adivina=False)
    e.avanza_hasta(200)
    return e


def test_torres_reloj_y_mano(espejo, tablas):
    o, m, filas = leer(espejo, tablas, escala=2.0)
    assert o[0] == 200 and o[59] == 28000 and o[60] == 0
    assert o[36] == o[37] > o[38] == o[39] > 0                # mi rey tiene más vida que mis princesas
    assert (filas[:, 1] == 2).sum() == 6 and set(filas[:, 2]) == {0, 1}
    mias = filas[(filas[:, 1] == 2) & (filas[:, 2] == 0)]
    assert (mias[:, 5] < 16000).all()                         # las mías, abajo
    assert o[36] == 2 * leer(espejo, tablas)[0][36]           # la escala sube la vida
    assert m[0] and (o[7:11] >= 0).all()


def test_lo_que_saca_el_rival(espejo, tablas):
    assert not espejo.sale(F.carta_id("hog_rider"), 3, 20, 0)
    espejo.avanza_hasta(230)
    o, _, filas = leer(espejo, tablas)
    assert o[114] == 1 and o[28] >= 0 and o[29] == -1         # una jugada, una carta vista
    assert (o[116 + 4], o[116 + 5]) != (-1, -1) and o[116 + 6] == 1
    suya = filas[(filas[:, 1] == 1) & (filas[:, 2] == 1)]
    assert len(suya) == 1 and suya[0, 6] == suya[0, 7] > 0
    assert leer(espejo, tablas, tapadas=1)[2][-1, 6] == -1    # sin barra de vida hasta que le peguen


def test_la_velocidad_sale_de_dos_miradas(espejo, tablas):
    espejo.sale(F.carta_id("hog_rider"), 3, 20, 0)
    espejo.avanza_hasta(240)
    leer(espejo, tablas)
    antes = leer(espejo, tablas)[2][-1, 5]
    espejo.avanza_hasta(250)
    f = leer(espejo, tablas)[2][-1]
    assert f[13] == round((f[5] - antes) / 2) != 0            # en 10 ticks; se da por cada 5


def test_solo_se_puede_en_mi_lado_y_con_elixir(espejo, tablas):
    o, m, _ = leer(espejo, tablas)
    celdas = m[1:2305].reshape(4, 32, 18)
    nombres = [tablas.lib.espejo_fila(tablas.ptr, 0, int(c), b := C.create_string_buffer(80), 80) and b.value.decode() for c in o[7:11]]
    for h, n in enumerate(nombres):
        if o[11 + h] * 10000 <= o[2] and n not in ("Fireball", "Log"):
            assert celdas[h, 3:14].any() and not celdas[h, 18:].any()
    assert (celdas.any((1, 2)) == (o[11:15] * 10000 <= o[2])).all()


def test_mirar_adelante_no_mueve_la_partida(espejo, tablas):
    espejo.sale(F.carta_id("hog_rider"), 3, 20, 0)
    espejo.avanza_hasta(230)
    antes, y = espejo.lista().tolist(), leer(espejo, tablas)[2]
    luego, m, filas = leer(espejo, tablas, adelante=20)
    monta, montara = (f[(f[:, 1] == 1) & (f[:, 2] == 1)][0] for f in (y, filas))
    assert luego[0] == 250 and m[0] and montara[0] == monta[0] and montara[5] < monta[5] - 500
    assert espejo.lista().tolist() == antes and leer(espejo, tablas)[0][0] == 230


def test_preguntar_dos_veces_no_para_a_las_tropas(espejo, tablas):
    espejo.sale(F.carta_id("hog_rider"), 3, 20, 0)
    for t in (230, 235):
        espejo.avanza_hasta(t)
        una, otra = leer(espejo, tablas)[2], leer(espejo, tablas, escala=1.6)[2]
    assert una[-1, 13] < 0 and (una[:, 12:14] == otra[:, 12:14]).all()
