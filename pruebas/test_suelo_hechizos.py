from types import SimpleNamespace as N

from clashroyalebuildabot.game.units import Units

from juego.suelo_hechizos import Suelo


def ve(tropa, x, y):
    return N(unit=tropa, position=N(tile_x=x, tile_y=y))


def test_no_tira_el_tronco_a_lo_que_vuela():
    """29-12-2026: lo tiró a dos Dragones esqueleto."""
    s = Suelo()
    s.mira([ve(Units.SKELETON_DRAGON, 4, 11), ve(Units.SKELETON_DRAGON, 5, 11)], 10.0)
    assert not s.sirve("the_log", 4, 8) and not s.sirve("earthquake", 4, 11)
    assert s.sirve("fireball", 4, 11) and s.sirve("knight", 4, 8)
    s.mira([ve(Units.SKELETON_DRAGON, 4, 11), ve(Units.KNIGHT, 5, 14)], 10.2)
    assert s.sirve("the_log", 4, 8)
    assert not s.sirve("the_log", 14, 8)                     # rueda recto: por el otro lado no le da


def test_no_tira_la_bola_de_fuego_donde_no_hay_nadie():
    """29-12-2026 a 0:37: a la casilla donde había visto a un Bárbaro 5 segundos antes."""
    s = Suelo()
    s.mira([ve(Units.BARBARIAN, 14, 8)], 10.0)
    s.mira([], 12.5)
    assert s.sirve("fireball", 14, 9)                        # el detector la pierde a ratos
    s.mira([], 15.4)
    assert not s.sirve("fireball", 14, 9) and not s.sirve("poison", 14, 9)
    assert s.sirve("fireball", 14, 25) and s.sirve("fireball", 9, 28)      # a una torre, siempre
    assert s.sirve("goblin_barrel", 14, 9) and s.sirve("knight", 14, 9)
    s.mira([ve(Units.MINION, 13, 12)], 15.5)                 # y a lo que vuela también le da
    assert s.sirve("fireball", 14, 9) and not s.sirve("fireball", 4, 9)


def test_se_acuerda_un_momento_de_la_que_el_detector_pierde():
    s = Suelo()
    s.mira([ve(Units.KNIGHT, 5, 14)], 10.0)
    s.mira([], 10.6)
    assert s.sirve("the_log", 4, 8)
    s.mira([], 11.5)
    assert not s.sirve("the_log", 4, 8)
