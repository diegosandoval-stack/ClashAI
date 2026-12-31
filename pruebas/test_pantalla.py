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


def test_un_reloj_que_no_se_lee_no_acaba_la_partida_si_sigue_la_barra_de_elixir():
    """29-12-2026: con el reloj rojo de la prórroga creía que había acabado y dormía un segundo, hasta 11 veces en una prórroga."""
    from clashroyalebuildabot.constants.screenshot import ELIXIR_BOX
    r, hora = StateReader([getattr(Cards, c.upper()) for c in MAZO]), [0.0]
    medidas = adaptar_medidas(r, lambda: hora[0])
    foto = np.asarray(Image.open(Path(__file__).parent / "fotos" / "tcl_entrenamiento.jpg").convert("RGB")).copy()
    x0, y0, x1, y1 = medidas.reloj["sin_franja"]
    tapada = foto.copy()
    tapada[max(0, y0 - 5):y1 + 18, x0:x1] = 90
    sin_barra = tapada.copy()
    sin_barra[ELIXIR_BOX[1] - 5:, :] = (30, 80, 40)
    try:
        assert not r.screen_detector.in_battle(tapada)     # no se sabía que hubiera partida
        assert r.run(foto).timer.time_left == 166
        hora[0] = 2.5
        s = r.run(tapada)
        assert s.screen == ScreenName.IN_GAME and s.timer.time_left == 164 and s.elixir == 10 and medidas.forma == "sin_franja"
        assert not r.screen_detector.in_battle(sin_barra)  # al acabar de verdad, la barra se va
        hora[0] = 9.0
        assert not r.screen_detector.in_battle(tapada)
    finally:
        medidas.poner("normal")


def test_foto_por_pedido_va_al_final_de_la_orden():
    from clashroyalebuildabot import emulator, jpeg_screen

    from juego.pantalla import usar_lector_propio

    antes = emulator.MIN_SDK, jpeg_screen.JPEG_SERVER_PATH, jpeg_screen.JpegScreen._log_output, jpeg_screen.QUALITY
    try:
        usar_lector_propio(True)
        assert jpeg_screen.QUALITY == "80 pedido"
        usar_lector_propio()
        assert jpeg_screen.QUALITY == 80
    finally:
        emulator.MIN_SDK, jpeg_screen.JPEG_SERVER_PATH, jpeg_screen.QUALITY = antes[0], antes[1], antes[3]
        jpeg_screen.JpegScreen._log_output = staticmethod(antes[2])
