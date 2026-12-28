"""El tablero espejo y el bot con el cerebro de CR-Kata. Se salta si no están su carpeta o la biblioteca compilada."""
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from clashroyalebuildabot.game.units import Position, UnitDetection, Units  # noqa: E402

from cerebro import features as F  # noqa: E402

HOG = ["hog_rider", "musketeer", "ice_golem", "ice_spirit", "skeletons", "cannon", "fireball", "the_log"]
ID = [F.carta_id(c) for c in HOG]


@pytest.fixture(scope="module")
def tablas():
    return K.Tablas()


@pytest.fixture
def espejo(tablas):
    e = K.Espejo(tablas, ID)
    e.avanza_hasta(100)
    return e


def ve(tropa, x, y):
    return UnitDetection(getattr(Units, tropa), Position(1.0, x, y))


def tropas(e, mias):
    return [(e.t.nombres[u], x // 1000, y // 1000) for u, m, x, y, _ in e.lista().tolist() if m == mias]


def test_conoce_casi_todas_las_cartas(tablas):
    faltan = [n for n in F.CARTAS if F.carta_id(n) not in tablas.carta]
    assert all(c in tablas.carta for c in ID) and len(faltan) <= 3, faltan


def test_la_carta_del_rival_aparece_donde_se_vio(espejo):
    assert espejo.sale(F.carta_id("musketeer"), 9, 31) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert tropas(espejo, 0) == [("Musketeer", 9, 31)] and not tropas(espejo, 1)


def test_corrige_el_sitio_y_borra_lo_que_ya_no_se_ve(espejo):
    espejo.sale(F.carta_id("musketeer"), 9, 31)
    espejo.avanza_hasta(espejo.tick + 2)
    _, pareja = espejo.alinear([], [ve("MUSKETEER", 11, 28)])
    assert pareja.all()
    (_, x, y), = tropas(espejo, 0)
    assert abs(x - 11) <= 1 and abs(y - 28) <= 1
    for i in range(K.PACIENCIA):
        assert tropas(espejo, 0), f"borrada demasiado pronto: {i}"
        espejo.alinear([], [])
    espejo.avanza_hasta(espejo.tick + 1)
    assert not tropas(espejo, 0)


@pytest.mark.parametrize("x, y", [(8, 28), (3, 25), (4, 9), (0, 15)])
def test_una_casilla_prohibida_no_pierde_la_carta(espejo, x, y):
    """Encima de una torre o ya cruzado el río: se pone cerca y se lleva a donde se ve."""
    assert espejo.sale(F.carta_id("knight"), x, y) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert espejo.alinear([], [ve("KNIGHT", x, y)])[1].all()
    (_, a, b), = tropas(espejo, 0)
    assert abs(a - x) <= 1 and abs(b - y) <= 1


def test_avisa_de_lo_que_no_tiene(espejo):
    vistas, pareja = espejo.alinear([ve("HOG_RIDER", 3, 10)], [ve("CANNON", 9, 20)])
    assert len(vistas) == 2 and not pareja.any()


def test_recupera_mi_carta_aunque_no_estuviera_en_la_mano(espejo):
    for c in ID[:6]:
        espejo.avanza_hasta(espejo.tick + 60)
        assert espejo.sale(c, 9, 8, mia=True) == 0
        espejo.avanza_hasta(espejo.tick + 2)
        assert tropas(espejo, 1)


def test_mano_elixir_y_torres_llegan_a_la_red(espejo):
    mano = ID[4:8]
    assert espejo.mano(mano, ID[0], 7) == 0
    espejo.torres((1.0, 0.0, 0.5, 1.0, 1.0, 1.0))
    espejo.avanza_hasta(espejo.tick + 1)
    w, _ = espejo.ver()
    assert [espejo.t.carta_mia[K.PoliticaKata._carta(w, h)] for h in range(4)] == mano
    assert w[179] * 2 == pytest.approx(w[180], abs=2) and w[183] == 0 and w[182] > 0


def test_la_comprobacion_del_pc_pasa():
    from juego.comprobar import main
    assert main() == 0


def test_la_agresividad_cambia_cuanto_juega():
    import dataclasses

    k = K.kata()
    from runtime.apex18m_decision import gate_logits
    import numpy as np
    z, legal = np.zeros(7, np.float32), np.array([True] * 4 + [False] * 2)
    espera = [float(gate_logits(z, legal, 0, 50000, dataclasses.replace(k.ajustes, b=b)).softmax(0)[0]) for b in (-1.2, 0.0, 1.2)]
    assert espera[0] > espera[1] > espera[2]


def test_un_fallo_suelto_no_apaga_el_bot(monkeypatch):
    from test_bot import MAZO, estado

    p = K.PoliticaKata(MAZO, reloj=lambda: 100.0)
    sin_mano = estado()
    sin_mano.cards.clear()
    assert p.choose(sin_mano) is None and not p.fallos
    monkeypatch.setattr(K.Espejo, "torres", lambda *a: 1 / 0)
    assert p.choose(estado()) is None
    assert p.fallos["error"] == 1 and "ZeroDivisionError" in p.ultimo_error
