"""El especialista en Hog 2.6. Las que necesitan su red (77 MB, fuera de git) se saltan si no está."""
from types import SimpleNamespace as N

import numpy as np
import pytest
from clashroyalebuildabot.game.cards import Cards

from cerebro import features as F
from juego import especialista as E
from juego import mazo as M
from simulador.nombres import separa

CARTAS, FORMAS = separa(E.MAZO)
con_red = pytest.mark.skipif(not E.archivo().exists(), reason="falta la red del especialista (ESPECIALISTA)")


def test_ajustes_lleva_el_mazo_con_el_que_se_entreno():
    from pathlib import Path

    import yaml
    ajustes = yaml.safe_load((Path(__file__).parents[1] / "ajustes.yaml").read_text(encoding="utf-8"))
    assert separa(ajustes["mazo_hog"])[0] == CARTAS and len(CARTAS) == 8 and all(F.carta_id(c) for c in CARTAS)


def test_bot_ps1_baja_la_misma_red():
    from pathlib import Path
    texto = (Path(__file__).parents[1] / "bot.ps1").read_text(encoding="utf-8-sig")
    assert E.SUMA in texto and E.ARCHIVO in texto


def _mano(monkeypatch, ahora):
    m = M.ManoLibre(reloj=lambda: ahora[0], fijo=CARTAS)
    leida = []
    monkeypatch.setattr(M.CardDetector, "run", lambda self, foto: (list(leida), [0, 1, 2, 3]))
    return m, leida


def test_con_el_mazo_sabido_no_aprende_ni_olvida(monkeypatch):
    ahora = [0.0]
    m, leida = _mano(monkeypatch, ahora)
    mias = [getattr(Cards, c.upper()) for c in CARTAS]
    assert m.conocidas == mias
    leida[:] = mias[:5]
    assert m.run(None) == (mias[:5], [0, 1, 2, 3])         # desde la primera mirada, sin esperar a creérselas
    leida[:] = [*mias[:4], Cards.KNIGHT]
    for _ in range(60):                                    # seis segundos con una carta que no es suya
        ahora[0] += 0.1
        cartas, listas = m.run(None)
    assert cartas == [*mias[:4], None] and listas == [0, 1, 2] and m.conocidas == mias and m.ajenas == {"knight"}
    m.reset()
    assert m.conocidas == mias


def test_una_mala_lectura_corta_no_avisa(monkeypatch):
    ahora = [0.0]
    m, leida = _mano(monkeypatch, ahora)
    for i in range(60):
        ahora[0] += 0.1
        leida[:] = [None, Cards.KNIGHT if i % 20 < 10 else Cards.CANNON, None, None, None]
        m.run(None)
    assert not m.ajenas


def _suelto(**k):
    p = E.PoliticaEspecialista.__new__(E.PoliticaEspecialista)
    p.__dict__.update(atasco=1, lleno=None, atascado=False, ultima=None, idea=None, **k)
    return p


def test_con_el_elixir_lleno_no_espera_mas(monkeypatch):
    p = _suelto()
    monkeypatch.setattr(E.PoliticaMastermind, "_elegir", lambda self, s, c, t: self.atascado)
    def mira(elixir, tick):
        return p._elegir(N(elixir=elixir), None, tick)
    assert not mira(10, 100) and not mira(10, 100 + E.ATASCO - 1) and mira(10, 100 + E.ATASCO)
    assert not mira(7, 200) and not mira(10, 210)
    p.atasco = 0
    assert not mira(10, 900)


def test_deja_elegida_la_que_mas_le_gusta_y_calla_si_duda():
    p, ids = _suelto(), [F.carta_id(c) for c in ("fireball", "hog_rider", "the_log", "cannon")]
    s = N(cards=[None, *(getattr(Cards, c.upper()) for c in ("cannon", "the_log", "hog_rider", "fireball"))])
    assert p.proxima(s) is None
    p.ultima = np.zeros(2), np.array([0.0, 3.0, 0.0, 9.0]), np.array([1, 1, 1, 0], bool), ids      # el Cañón no se puede pagar
    assert p.proxima(s) == 2
    p.ultima = np.zeros(2), np.zeros(4), np.ones(4, bool), ids
    assert p.proxima(s) is None


@con_red
def test_la_red_abre_y_sabe_sus_evoluciones():
    from juego.comprobar import main
    from juego.kata import abrir
    p = abrir("especialista", CARTAS, reloj=lambda: 0.0, futuro=-1)
    assert type(p) is E.PoliticaEspecialista and p.adivina == 2
    assert main(["hog"]) == 0
