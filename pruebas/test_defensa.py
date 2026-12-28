"""La defensa propia: situaciones sueltas, sin simulador."""
import pytest
from clashroyalebuildabot.bot.plays import check
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from juego.defensa import Defensa
from juego.politica import PoliticaCerebro
from test_bot import MAZO, estado


def ve(nombre, x, y):
    return UnitDetection(getattr(Units, nombre), Position(0.9, x, y))


def carta(s, jugada):
    return s.cards[jugada.hand_index + 1].name


@pytest.mark.parametrize("mano", [("ice_golem", "skeletons", "ice_spirit", "hog_rider"),
                                  ("ice_golem", "skeletons", "ice_spirit", "the_log")])
def test_defiende_un_montapuercos_con_cualquier_mano(mano):
    """El prototipo no hacía nada en este caso."""
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 100.0, reglas=Defensa())
    s = estado(elixir=9, mano=mano, rivales=[ve("HOG_RIDER", 3, 11)])
    jugada = p.choose(s)
    check(s, jugada)
    assert carta(s, jugada) != "hog_rider" and jugada.tile_y <= 14


def test_el_canon_va_al_centro_contra_un_montapuercos():
    s = estado(elixir=9, mano=("cannon", "skeletons", "ice_spirit", "hog_rider"), rivales=[ve("HOG_RIDER", 3, 19)])
    jugada = Defensa().choose(s)
    assert carta(s, jugada) == "cannon" and jugada.tile_x in (8, 9)


def test_al_aire_no_le_pone_canon_ni_esqueletos():
    s = estado(elixir=9, mano=("cannon", "skeletons", "musketeer", "hog_rider"), rivales=[ve("BABY_DRAGON", 4, 13)])
    assert carta(s, Defensa().choose(s)) == "musketeer"


def test_el_tronco_solo_sale_si_hay_a_quien_pegar():
    mano = ("the_log", "fireball", "hog_rider", "musketeer")
    assert Defensa().choose(estado(elixir=9, mano=mano)) is None
    duendes = [ve("GOBLIN", x, y) for x, y in ((2, 8), (3, 8), (4, 8), (3, 9))]
    s = estado(elixir=3, mano=mano, rivales=duendes)
    assert carta(s, Defensa().choose(s)) == "the_log"


def test_sin_peligro_deja_atacar_a_la_red():
    d = Defensa()
    assert d.choose(estado()) is None and d.deja_atacar


def test_con_peligro_y_sin_cartas_utiles_guarda_elixir():
    d = Defensa()
    s = estado(elixir=5, mano=("hog_rider", "cannon", "skeletons", "the_log"), rivales=[ve("BABY_DRAGON", 4, 13)])
    assert d.choose(s) is None and not d.deja_atacar


def test_no_se_rompe_con_ninguna_carta():
    from cerebro import features as F
    from clashroyalebuildabot.game.cards import Cards
    from clashroyalebuildabot.game.towers import Tower, Towers

    rivales = [ve(n, x, y) for n, x, y in (("GOBLIN", 3, 9), ("GOBLIN", 4, 9), ("BABY_DRAGON", 4, 12), ("GIANT", 14, 20),
                                           ("TESLA", 9, 22), ("SKELETON_KING", 9, 13))]
    for nombre in F.CARTAS:
        if getattr(Cards, nombre.upper(), None) is None:
            continue
        s = estado(elixir=10, mano=(nombre, "cannon", "musketeer", "knight"), rivales=rivales)
        s.towers = Towers(left_enemy_princess=Tower(hp=10))
        s.ready = [0]
        jugada = Defensa().choose(s)
        if jugada:
            check(s, jugada)
