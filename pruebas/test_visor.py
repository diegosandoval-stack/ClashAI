import numpy as np
import pytest

from juego import visor as V


@pytest.fixture
def junta():
    """El visor sin su red: lo que «ve» lo pone cada prueba."""
    v = V.Visor.__new__(V.Visor)
    v.ve = []
    v.mirar = lambda foto: v.ve
    return v


def tablero(*tropas):
    """``p`` y ``pies`` del detector con cada (tropa, lado, columna, fila, seguridad)."""
    p, pies = np.zeros((220, 64, 36), np.float32), np.zeros((2, 64, 36), np.float32)
    for tropa, lado, x, y, nota in tropas:
        p[2 * tropa + lado, int(y * 2), int(x * 2)] = nota
    return p, pies


def vistas(p):
    c, f, k = np.nonzero(p >= V.CORTE)
    return sorted((int(a // 2), int(a % 2), k_ / 2, f_ / 2) for a, f_, k_ in zip(c, f, k))


def test_cambia_el_nombre_y_no_el_lado(junta):
    p, pies = tablero((7, 1, 5, 10, 0.35))
    junta.ve = [(20, 0.8, 5.2, 10.3, False)]
    junta.juntar(None, p, pies)
    assert p[2 * 20 + 1].max() == p.max() and p[2 * 7 + 1].max() < p.max()
    assert not p[0::2].any()


def test_dos_dudas_que_coinciden_hacen_una_tropa(junta):
    p, pies = tablero((7, 1, 5, 10, 0.15), (9, 0, 12, 25, 0.15))
    junta.ve = [(7, 0.2, 5, 10, False)]
    junta.juntar(None, p, pies)
    assert vistas(p) == [(7, 1, 5, 10)]                    # la otra solo la veía uno, y mal


def test_la_que_solo_ve_esta_red_toma_el_lado_de_lo_que_asoma(junta):
    p, pies = tablero((7, 0, 9.5, 20.5, 0.02))
    junta.ve = [(30, 0.9, 9.0, 20.0, False), (31, 0.9, 2.0, 2.0, False)]
    junta.juntar(None, p, pies)
    assert vistas(p) == [(30, 0, 9.0, 20.0)]               # de la otra no hay forma de saber de quién es: no se cuenta


def test_la_que_vuela_pisa_mas_abajo(junta):
    p, pies = tablero((6, 1, 5, 10, 0.5))
    junta.ve = [(6, 0.6, 5, 10 - V.VUELA, True)]
    junta.juntar(None, p, pies)
    assert vistas(p) == [(6, 1, 5, 10)]


def test_sin_repetir():
    cajas = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [30, 30, 40, 40]], float)
    assert V.sin_repetir(cajas, np.array([0.5, 0.9, 0.3])) == [1, 2]


def test_si_falla_en_plena_partida_sigue_el_de_siempre():
    from clashroyalebuildabot.detectors.unit_detector import UnitDetector
    from clashroyalebuildabot.game.cards import Cards
    from juego.nombres import Nombres
    d = UnitDetector([Cards.KNIGHT])
    n = Nombres(d.model, [u.name for u in d.units], con_visor=False)
    foto = np.random.default_rng(0).integers(0, 255, (1, 480, 352, 3), np.uint8)
    antes = n.run_all(foto)

    class Roto:
        def juntar(self, *_):
            raise RuntimeError("roto")

    n.visor = Roto()
    ahora = n.run_all(foto)
    assert n.visor is None and all(np.array_equal(antes[k], ahora[k]) for k in antes)


@pytest.mark.skipif(not V.RED.exists(), reason="sin la red del visor")
def test_la_red_abre_y_da_tropas_con_sentido():
    from clashroyalebuildabot.detectors.unit_detector import UnitDetector
    from clashroyalebuildabot.game.cards import Cards
    from juego.nombres import Nombres
    d = UnitDetector([Cards.KNIGHT])
    tropas = [u.name for u in d.units]
    n = Nombres(d.model, tropas)
    assert n.visor is not None and (n.visor.tropa >= 0).sum() > 100
    r = n.run_all(np.random.default_rng(0).integers(0, 255, (1, 480, 352, 3), np.uint8))
    assert r[d.model.output_name].shape == (1, 220, 64, 36) and 0 <= r[d.model.output_name].min() <= r[d.model.output_name].max() <= 1


def test_la_red_se_monta_sumando_nuestro_cambio(tmp_path):
    """La de JANOWN se baja de su página; aquí solo se guarda la diferencia. Se lee como un zip: nunca se ejecuta."""
    import json
    import zipfile

    from juego import comprobar
    filtro = np.arange(8, dtype=np.float16).reshape(2, 1, 2, 2)
    escala, varianza = np.array([2, 4], np.float16), np.array([1, 3], np.float16)
    with zipfile.ZipFile(tmp_path / "suya.pt", "w") as z:
        for n, a in (("0", filtro), ("1", escala), ("2", varianza)):
            z.writestr(f"best/data/{n}", a.tobytes())
    piezas = [["best/data/0", "float16", [2, 1, 2, 2]], ["best/data/1", "float16", [2]], ["best/data/2", "float16", [2]]]
    plan = [["filtro", piezas, [2, 1, 2, 2], 3], ["propia", None, [2], 20]]
    np.savez(tmp_path / "nuestra.npz", molde=np.zeros(24, np.uint8), plan=np.array(json.dumps(plan)), clases=np.array('[["knight", false]]'),
             d0=np.full((2, 1, 2, 2), 10, np.int8), e0=np.full((2, 1, 1, 1), 0.1, np.float32), d1=np.array([5, 6], np.float16), e1=np.zeros(0, np.float16))
    suya, nuestra = ((r.as_uri(), comprobar.huella(r)) for r in (tmp_path / "suya.pt", tmp_path / "nuestra.npz"))
    sitio = tmp_path / "visor"
    assert not comprobar.baja_visor(suya, (nuestra[0], "0"), sitio, 0.1) and not (sitio / "visor.onnx").exists()
    assert comprobar.baja_visor(suya, nuestra, sitio, 0.1)
    red = (sitio / "visor.onnx").read_bytes()
    esperado = filtro * (escala / np.sqrt(varianza + 1e-3)).reshape(2, 1, 1, 1) + 1
    assert np.allclose(np.frombuffer(red[3:19], np.float16).reshape(2, 1, 2, 2), esperado, rtol=1e-2)
    assert np.frombuffer(red[20:24], np.float16).tolist() == [5, 6]
    assert comprobar.baja_visor(("file:///no/existe", "0"), nuestra, sitio, 0.1)      # ya está: no baja nada
