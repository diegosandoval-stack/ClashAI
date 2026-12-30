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


def test_los_escombros_con_el_color_de_la_barra_tambien_cuentan(ojos):
    """Los de las torres moradas del dueño: la torre caída se quedó en 57 de vida el resto de la partida (29-12-2026)."""
    from juego.torres import CUERPO, H
    _, foto, mirar = ojos
    mirar(foto, 1)
    rota = foto.copy()
    for a, b, c, d in (CUERPO[SUYA], H.TOWER_BOXES[SUYA]):
        rota[b - 3:d + 3, a - 3:c + 3] = np.random.default_rng(0).integers(120, 170, (d - b + 6, c - a + 6, 1), np.uint8)
    a, b, c, d = H.TOWER_BOXES[SUYA]
    rota[d - 6:d - 2, a:c] = (220, 60, 120)
    assert H.bar_share(rota[b:d, a:c], True) >= H.BAR_SHARE
    assert getattr(mirar(rota, 2), SUYA).hp > 1000           # una tropa puede taparla un rato
    assert getattr(mirar(rota, 3), SUYA).hp == 0
    assert getattr(mirar(rota, 9), SUYA).hp == 0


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


class CifrasDeMentira:
    """Lee ``vida`` si el recorte contiene entera la franja roja, y ``nivel`` si contiene la azul."""
    def __init__(self, vida, nivel=11.0):
        self.vida, self.nivel, self.recortes = vida, nivel, 0

    def read(self, recortes):
        self.recortes += len(recortes)
        return [self.vida if (r[:, 37] == (255, 0, 0)).all(1).sum() >= 6 else self.nivel if (r[:, 37] == (0, 0, 255)).all(1).any() else None
                for r in recortes]


def test_la_vida_del_rey_rival_se_busca_a_la_altura_que_este():
    """28-12-2026: el número salía más arriba de lo esperado y el bot creyó que el rey tenía 3096 cuando le quedaban 219."""
    from juego.torres import REY, Votante, H
    x = H.TOWER_BOXES[REY][0]
    for fila in (14, 30, 46):
        foto = np.zeros((652, 368, 3), np.uint8)
        v = Votante(CifrasDeMentira(219.0))
        v.imagen, v.ahora = foto, 1.0
        foto[fila:fila + 6, x - 5:x + 79] = (0, 0, 255)      # sin barra solo se ve el nivel
        assert v.rey() is None and v.altura is None
        foto[fila:fila + 6, x - 5:x + 79] = (255, 0, 0)
        assert v.rey() is None                             # aún no toca mirar otra vez
        for _ in range(3):
            v.ahora += 1
            assert v.rey() == 219
        assert v.altura <= fila <= v.altura + 26           # el número cae dentro del recuadro


def test_la_vida_del_rey_llega_a_las_torres_y_se_olvida_en_la_siguiente(ojos):
    t, foto, mirar = ojos
    entera = mirar(foto, 1).enemy_king.hp
    t._model.rey = lambda: 219.0
    assert mirar(foto, 3).enemy_king.hp == 219
    del t._model.rey
    assert mirar(foto, 1).enemy_king.hp == 219             # si deja de leerse, se queda con lo último
    t._model.altura = 7
    t.reset()
    assert t._model.altura is None and mirar(foto, 1).enemy_king.hp == entera


def test_la_vida_de_sus_torres_se_busca_a_la_altura_que_este():
    """29-12-2026: con otro castillo el número sale hasta 17 píxeles más arriba, y el bot jugó una partida sin saber su vida."""
    from juego.torres import CUERPO, POSICIONES, Votante, H
    suyas = [n for n in CUERPO if "enemy" in n]
    x, y = H.TOWER_BOXES[suyas[0]][:2]
    for sube in (-16, 0, 10):
        foto = np.zeros((652, 368, 3), np.uint8)
        foto[y + 12 + sube:y + 18 + sube, x - 5:x + 79] = (255, 0, 0)
        v = Votante(CifrasDeMentira(2703.0))
        v.imagen = foto
        assert v._votada(H.TOWER_BOXES[suyas[0]], True) == 2703 and v.sube is not None
        n = v.modelo.recortes
        assert v._votada(H.TOWER_BOXES[suyas[0]], True) == 2703
        assert v.modelo.recortes - n == len(POSICIONES)                 # ya no busca: repasa donde estaba
        v.olvidar_rey()
        assert v.sube is None


def test_los_colores_vivos_no_mueven_el_blanco():
    from juego.torres import vivos
    foto = np.array([[[255, 255, 255], [0, 0, 0], [150, 190, 230]]], np.uint8)
    r = vivos(foto)[0]
    assert (r[0] == 255).all() and (r[1] == 0).all() and int(r[2].max()) - int(r[2].min()) > 140


def test_una_torre_que_un_momento_no_se_lee_no_se_cura():
    from types import SimpleNamespace as N

    from cerebro.tablero import Torres
    def ve(vida):
        return N(**{n: N(hp=vida if n == "ally_king" else 3052.0) for n in Torres.ORDEN})
    t = Torres()
    assert t.leer(ve(float("inf")))[-1] == 1.0             # el rey no enseña su vida hasta que le pegan
    assert t.leer(ve(4824.0))[-1] == 1.0
    assert t.leer(ve(2412.0))[-1] == t.leer(ve(float("inf")))[-1] == 0.5


def test_no_se_come_la_ultima_cifra():
    """29-12-2026: 3501 leído 350 durante casi 5 segundos; el bot creía que la torre estaba a punto de caer."""
    from juego.torres import Filtro

    def tras(hp, lecturas):
        f = Filtro()
        for i, v in enumerate(lecturas):
            hp = f.update(hp, v, 10 + i * 0.12, 4032)
        return hp
    assert tras(3501.0, [350.0] * 60) == 3501.0
    assert tras(3501.0, [350.0] * 10 + [3383.0] * 10) == 3383.0
    assert tras(3581.0, [338.0] * 30) == 3581.0            # 3381 sin su última cifra
    assert tras(3581.0, [338.0] * 60) == 338.0             # tanto rato, ya será verdad
    assert tras(1681.0, [900.0] * 30) == 900.0             # un golpe grande de verdad sigue contando
    assert tras(350.0, [35.0] * 30) == 35.0                # con tan poca vida sí puede ser
