from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.units import Units

from juego import habilidad as H
from simulador.partida import BOTON, Motor


class _E:
    def __init__(self, unit, x, y):
        self.unit, self.position = unit, type("P", (), {"tile_x": x, "tile_y": y})()


class _S:
    def __init__(self, elixir, allies, enemies):
        self.elixir, self.allies, self.enemies = elixir, allies, enemies


def test_pulsa_solo_con_enemigos_cerca_y_elixir():
    mia = _E(Units.MUSKETEER, 5, 10)
    cerca, lejos = [_E(Units.KNIGHT, 6, 12), _E(Units.KNIGHT, 4, 11)], [_E(Units.KNIGHT, 15, 28)] * 3
    assert Cards.MUSKETEER and H.conviene(_S(5, [mia], cerca), ["musketeer"], 3, 2)
    assert not H.conviene(_S(2, [mia], cerca), ["musketeer"], 3, 2)
    assert not H.conviene(_S(5, [mia], lejos), ["musketeer"], 3, 2)
    assert not H.conviene(_S(5, [mia], cerca), ["knight"], 3, 2)        # el héroe es otro
    assert H.conviene(_S(9, [mia], cerca[:1]), ["musketeer"], 3, 2)     # con el elixir lleno basta uno
    assert not H.conviene(_S(9, [mia], cerca), ["musketeer"], 3, 0)     # apagada


def test_el_simulador_la_pulsa_y_la_cobra():
    m = Motor()
    mazo = "cannon_ev1 fireball hog_rider ice_golem ice_spirit musketeer_hero skeletons_ev1 the_log".split()
    m.empezar([mazo, mazo], 3)
    puesta = False
    for _ in range(400):
        s = m.foto()
        p = s["players"][0]
        if p["abilities"][0][0]:
            break
        h = next((i for i, c in enumerate(p["hand"]) if c is not None and m.carta_de[c].name == "musketeer"), None)
        if not puesta and h is not None and p["elixir_milli"] >= 8000:
            puesta = m.b.step([(0, h, 9 * 18000, 8 * 18000)], 1)[0][1] == 0
        elif not puesta and p["elixir_milli"] >= 9000:
            m.b.step([(0, 0, 3 * 18000, 3 * 18000)], 5)
        else:
            m.b.step([], 5)
    assert m.foto()["players"][0]["abilities"][0][0]
    antes = m.foto()["players"][0]["elixir_milli"]
    assert m.b.step([(0, BOTON, 0, 0)], 40)[0][1] == 0
    assert m.foto()["players"][0]["elixir_milli"] < antes
