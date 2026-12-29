"""Las torres tapadas o mal leídas no se dan por caídas (juego/torres.py)."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

MIA, SUYA = "left_ally_princess", "right_enemy_princess"


@pytest.fixture()
def ojos():
    from clashroyalebuildabot.detectors.state_reader import StateReader
    from clashroyalebuildabot.game.cards import Cards

    from juego.pantalla import adaptar_medidas
    from juego.torres import torres_firmes
    lector = StateReader([Cards.KNIGHT, Cards.ARCHERS, Cards.GIANT, Cards.MINIONS, Cards.ARROWS, Cards.FIREBALL, Cards.MINIPEKKA,
                          Cards.MUSKETEER])
    adaptar_medidas(lector)
    torres_firmes(lector)
    foto = np.asarray(Image.open(Path(__file__).parent / "fotos" / "tcl_entrenamiento.jpg").convert("RGB")).copy()
    assert lector.screen_detector.in_battle(foto)
    t, hora = lector.tower_hp_reader, [0.0]
    t._clock = lambda: hora[0]

    def mirar(foto, segundos):
        for _ in range(round(segundos * 10)):
            hora[0] += 0.1
            torres = t.run(foto)
        return torres
    return t, foto, mirar


def rosa(foto, torre):
    """La Furia del Leñador: tiñe la torre y tapa el número y la barra."""
    from juego.torres import CUERPO, H
    foto = foto.copy()
    a, b, c, d = CUERPO[torre]
    foto[b - 5:d + 5, a - 5:c + 5] = foto[b - 5:d + 5, a - 5:c + 5] // 2 + np.array([110, 20, 100], np.uint8)
    a, b, c, d = H.TOWER_BOXES[torre]
    foto[b + 5:d, a:c] = (230, 60, 210)
    return foto


def test_tapada_por_la_furia_sigue_en_pie(ojos):
    _, foto, mirar = ojos
    vida = getattr(mirar(foto, 1), MIA).hp
    assert vida > 1000
    assert getattr(mirar(rosa(foto, MIA), 8), MIA).hp == vida


def test_los_escombros_cuentan_como_caida(ojos):
    from juego.torres import CUERPO, H
    _, foto, mirar = ojos
    mirar(foto, 1)
    rota = foto.copy()
    for a, b, c, d in (CUERPO[MIA], H.TOWER_BOXES[MIA]):
        rota[b - 3:d + 3, a - 3:c + 3] = np.random.default_rng(0).integers(120, 170, (d - b + 6, c - a + 6, 1), np.uint8)
    assert getattr(mirar(rota, 3), MIA).hp == 0
    assert getattr(mirar(foto, 0.5), MIA).hp == 0            # un instante no la levanta
    assert getattr(mirar(foto, 2), MIA).hp > 1000            # si se la ve en pie, sí


def test_gana_la_lectura_repetida_con_mas_cifras():
    from juego.torres import votar
    assert votar([538.0] * 10 + [1538.0] * 3 + [None] * 12) == 1538
    assert votar([538.0] * 10 + [11538.0]) == 538            # una sola vez puede ser casualidad
    assert votar([4.0] * 20) is None
    assert votar([None] * 25) is None


def test_lee_todas_las_torres_de_la_foto(ojos):
    _, foto, mirar = ojos
    torres = mirar(foto, 1)
    from juego.torres import CUERPO
    assert all(1000 < getattr(torres, n).hp < 6000 for n in CUERPO)
