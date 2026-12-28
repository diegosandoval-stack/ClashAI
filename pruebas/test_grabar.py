"""La grabación de cada partida, que se repite en la nube tal como la vio el bot."""
import io

import numpy as np
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from evaluacion.comparar import con_formas  # noqa: E402
from evaluacion.repasar import lee, repasa  # noqa: E402
from juego.grabar import Grabadora, informe  # noqa: E402
from simulador.nombres import separa  # noqa: E402


def test_lo_grabado_se_repite_igual(tmp_path):
    from simulador.partida import Motor
    motor, mazo = Motor(), con_formas("hog_26")
    motor.empezar([mazo] * 2, 5)
    s = motor.foto()
    cartas, formas = separa(mazo)
    p = K.PoliticaKata(cartas, reloj=lambda: s["tick"] / 20)
    p.formas = formas
    g = Grabadora(p, mazo, tmp_path, reloj=lambda: s["tick"] / 20)
    jugadas = []
    for _ in range(200):
        s = motor.foto()
        e = motor.estado(s, 0)
        g.run(np.zeros((1280, 720, 3), np.uint8), e)
        orden = []
        if j := g.choose(e):
            jugadas.append((s["tick"] / 20, j))
            orden = [(0, j.hand_index, j.tile_x * 18000 + 9000, j.tile_y * 18000 + 9000)]
        motor.b.step(orden, 4)
    assert jugadas and not g.rota
    nombre, datos = informe(tmp_path)
    assert nombre.endswith(".zip") and len(datos) < 2_000_000
    guardado, miradas = lee(io.BytesIO(datos))
    _, otra_vez = repasa(guardado, miradas)
    assert otra_vez == jugadas


def test_si_no_puede_grabar_el_bot_sigue(tmp_path):
    class Falsa:
        espejo, formas, fallos = object(), None, {}
        def choose(self, state):
            return "jugada"
    g = Grabadora(Falsa(), [], tmp_path / "no" / "existe")
    assert g.choose(object()) == "jugada" and g.rota and g.choose(object()) == "jugada"
