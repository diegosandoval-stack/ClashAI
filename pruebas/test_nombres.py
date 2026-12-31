import numpy as np
import pytest


@pytest.fixture(scope="module")
def detector():
    from clashroyalebuildabot.detectors.unit_detector import UnitDetector
    from clashroyalebuildabot.game.cards import Cards
    return UnitDetector([Cards.KNIGHT])


@pytest.fixture(scope="module")
def nombres(detector):
    from juego.nombres import Nombres
    return Nombres(detector.model, [u.name for u in detector.units])


def test_solo_cambia_el_nombre(detector, nombres):
    """Dónde hay tropa y de qué lado es siguen saliendo del detector."""
    foto = np.random.default_rng(0).integers(0, 255, (1, 480, 352, 3), np.uint8)
    antes, ahora = detector.model.run_all(foto), nombres.run_all(foto)
    assert antes.keys() == ahora.keys()
    for salida in antes:
        assert antes[salida].shape == ahora[salida].shape
    p = np.zeros((3, 110, 2), np.float32)
    p[0, 7, 1], p[1, 20, 0], p[2, 40, 1] = 0.9, 0.6, 0.3
    r = nombres.nombrar(p, np.zeros((3, 192), np.float32))
    assert np.allclose(r.max(1), p.max(1), atol=1e-5)


def test_cree_al_detector_en_las_que_no_ha_aprendido(detector, nombres):
    for tropa, clara in (("phoenix_large", 0.8), ("boss_bandit", 0.45), ("goblinstein_doctor", 0.45)):
        i = [u.name for u in detector.units].index(tropa)
        p = np.zeros((1, 110, 2), np.float32)
        p[0, i, 1] = clara
        assert nombres.nombrar(p, np.random.default_rng(1).normal(size=(1, 192)).astype(np.float32))[0, :, 1].argmax() == i


def test_cuenta_los_duendes_que_apenas_asoman_junto_a_mi_torre(detector, nombres):
    """29-12-2026: tres duendes pegándole a la torre, vistos con 0,35, y el bot sin enterarse."""
    tropas = [u.name for u in detector.units]
    duende, caballero = tropas.index("goblin"), tropas.index("knight")
    p = np.zeros((6, 110, 2), np.float32)
    p[0, duende, 1] = p[1, duende, 1] = p[2, duende, 0] = p[3, caballero, 1] = p[5, duende, 1] = 0.35
    p[4, duende, 1], p[5, caballero, 0] = 0.2, 0.38
    r = nombres.asoman(p.copy(), np.array([True, False, True, True, True, True]))
    assert r[0, duende, 1] > detector.OFFSET_CONF
    assert np.array_equal(r[1:], p[1:])                    # en su mitad, mío, otra tropa, casi nada, o más bien uno mío: como estaba


def test_crias_de_lava_solo_si_hubo_sabueso(detector, nombres):
    """31-12-2026: las sombras de los Murciélagos salían como crías de lava, y el rival no llevaba Sabueso."""
    tropas = [u.name for u in detector.units]
    sabueso, cria, murcielago = (tropas.index(n) for n in ("lava_hound", "lava_pup", "bat"))
    nombres.ultimo_sabueso = [-np.inf, -np.inf]
    p = np.zeros((3, 110, 2), np.float32)
    p[0, cria, 1], p[1, murcielago, 1], p[2, cria, 0] = 0.7, 0.6, 0.7
    r = nombres.sin_crias_falsas(p.copy(), 100.0)
    assert r[0].max() == r[2].max() == 0 and np.array_equal(r[1], p[1])
    visto = np.zeros((1, 110, 2), np.float32)
    visto[0, sabueso, 1] = 0.8
    nombres.sin_crias_falsas(visto, 110.0)
    r = nombres.sin_crias_falsas(p.copy(), 130.0)
    assert np.array_equal(r[0], p[0]) and r[2].max() == 0  # las del rival ya valen; las mías, no
    assert nombres.sin_crias_falsas(p.copy(), 300.0)[0].max() == 0
    nombres.ultimo_sabueso = [-np.inf, -np.inf]


def test_si_cambia_la_lista_de_tropas_avisa(detector):
    from juego.nombres import Nombres
    with pytest.raises(ValueError):
        Nombres(detector.model, [u.name for u in detector.units][::-1])


def test_si_falla_se_queda_como_estaba(detector):
    from types import SimpleNamespace

    from juego.nombres import poner_nombres
    falso = SimpleNamespace(model=SimpleNamespace(path="no-existe.xml"), units=detector.units)
    red = falso.model
    poner_nombres(SimpleNamespace(unit_detector=falso))
    assert falso.model is red
