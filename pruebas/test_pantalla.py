"""Las medidas del celular del dueño, con una foto suya de verdad (28-12-2026, partida de entrenamiento)."""
from pathlib import Path

import numpy as np
import pytest
from clashroyalebuildabot.bot import bot as B
from clashroyalebuildabot.detectors.state_reader import StateReader
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from PIL import Image

from juego.mazo import leer_mano_libre
from juego.pantalla import adaptar_medidas

MAZO = ["knight", "archers", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows"]


@pytest.fixture
def lector():
    r = StateReader([getattr(Cards, c.upper()) for c in MAZO])
    medidas = adaptar_medidas(r)
    yield r, medidas
    medidas.poner("normal")


def test_lee_la_partida_en_el_tcl(lector):
    r, medidas = lector
    foto = np.asarray(Image.open(Path(__file__).parent / "fotos" / "tcl_entrenamiento.jpg").convert("RGB")).copy()
    for _ in range(3):
        s = r.run(foto)
    assert medidas.forma == "sin_franja" and s.screen == ScreenName.IN_GAME
    assert s.timer.time_left == 166 and s.elixir == 10
    assert [c.name for c in s.cards] == ["arrows", "fireball", "giant", "musketeer", "archers"]
    assert {t.hp for n, t in vars(s.towers).items() if "princess" in n} == {1512}
    assert [d.unit.name for d in s.enemies] == ["giant"]
    x, y = B.Bot._get_tile_centre(3, 15)                      # el puente izquierdo, en la pantalla de 720x1280
    assert 150 < x < 205 and 530 < y < 600


def test_si_no_hay_partida_no_cambia_las_medidas(lector):
    r, medidas = lector
    antes = B.TILE_HEIGHT
    assert r.run(np.zeros((652, 368, 3), np.uint8)).screen == ScreenName.UNKNOWN
    assert medidas.forma == "normal" and B.TILE_HEIGHT == antes == pytest.approx(26.23, abs=0.01)


def test_lee_su_mano_aunque_le_hayan_dado_otro_mazo():
    """En los mazos clásicos las cartas tocan al azar. Antes las confundía todas y tiraba hechizos donde quería tirar tropas."""
    r = StateReader([getattr(Cards, c.upper()) for c in ["hog_rider", "ice_golem", "skeletons", "ice_spirit", "cannon", "the_log", "zap", "golem"]])
    medidas, sabidas = adaptar_medidas(r), []
    leer_mano_libre(r, sabidas.append)
    foto = np.asarray(Image.open(Path(__file__).parent / "fotos" / "tcl_entrenamiento.jpg").convert("RGB")).copy()
    try:
        assert not any(r.run(foto).cards[1:])                  # vista una sola vez no se juega
        s = r.run(foto)
    finally:
        medidas.poner("normal")
    assert [c.name for c in s.cards] == ["arrows", "fireball", "giant", "musketeer", "archers"] and s.ready == [0, 1, 2, 3]
    assert {c.name for c in sabidas[-1]} == {"fireball", "giant", "musketeer", "archers"}
    assert "giant" in {u.name for u in r.unit_tracker.ally_units} and "hog_rider" not in {u.name for u in r.unit_tracker.ally_units}
