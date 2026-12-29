from types import SimpleNamespace as N

import numpy as np
import torch
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import Timer
from clashroyalebuildabot.game.towers import Tower, Towers

from cerebro import features as F
from cerebro.vidente import Vidente, guardar
from juego.humano import Humano

MAZO = ["hog_rider", "musketeer", "ice_golem", "ice_spirit", "cannon", "fireball", "the_log", "skeletons"]


def test_da_probabilidades_de_carta_y_casilla(tmp_path):
    torch.manual_seed(0)
    guardar(Vidente(), tmp_path / "h.pt")
    h = Humano(tmp_path / "h.pt")
    torres = Towers(**{n: Tower(hp=3052, level=11) for n in Towers.__dataclass_fields__})
    s = State(allies=[], enemies=[], elixir=7, towers=torres, timer=Timer(time_left=150, overtime=False),
              cards=[Cards.CANNON, Cards.HOG_RIDER, Cards.MUSKETEER, Cards.FIREBALL, Cards.THE_LOG], ready=[0, 1, 2, 3], screen=ScreenName.IN_GAME)
    ids = [F.carta_id(c) for c in MAZO]
    h.mira(N(eventos=[], mazo=sorted(ids), reloj=lambda: 30.0, inicio=0.0), s)
    mias = [ids[0], ids[1], ids[5], ids[6]]
    p = np.exp(h.cartas(mias, [True, True, False, True]))
    assert np.isclose(p[[0, 1, 3]].sum(), 1)               # entre las que se pueden tirar
    assert np.isclose(np.exp(h.casillas(ids[0])).sum(), 1)
    assert np.isfinite(h.cartas([ids[0], F.carta_id("zap"), 0, 0], [True, True, False, False])).all()      # una carta que no está en el mazo
    assert not h.casillas(F.carta_id("zap")).any()
