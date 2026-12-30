from types import SimpleNamespace as C

from juego.bola import Bola


def estado(tropas, elixir=6, carta="fireball"):
    bola = C(name=carta, cost=4)
    torre = C(hp=3000)
    return C(ready=[0], elixir=elixir, cards=[None, bola, None, None, None],
             enemies=[C(position=C(tile_x=x, tile_y=y), unit=C(name=n)) for n, x, y in tropas],
             towers=C(left_enemy_princess=torre, right_enemy_princess=torre))


def test_tira_a_un_grupo_que_vale_mas_que_ella():
    b = Bola(6)
    assert b.elegir(estado([("musketeer", 9, 20), ("wizard", 10, 20)]), 10.0) == (0, 9, 19)
    assert b.elegir(estado([("musketeer", 9, 20), ("wizard", 10, 20)]), 11.0) is None      # la anterior aún va por el aire


def test_no_la_gasta_en_poca_cosa_ni_apagada():
    assert Bola(6).elegir(estado([("skeleton", 9, 20), ("skeleton", 10, 20)]), 10.0) is None
    assert Bola(6).elegir(estado([("musketeer", 2, 8), ("wizard", 9, 29)]), 10.0) is None
    assert Bola(0).elegir(estado([("musketeer", 9, 20), ("wizard", 10, 20)]), 10.0) is None
    assert Bola(6).elegir(estado([("musketeer", 9, 20), ("wizard", 10, 20)], elixir=3), 10.0) is None
