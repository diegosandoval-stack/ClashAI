"""La red que ve el tablero: que lo que recibe jugando sea lo mismo que recibió entrenando."""
import torch
from clashroyalebuildabot.bot.plays import check
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from cerebro import tablero as T
from cerebro.vidente import Vidente, cargar, guardar
from juego.vidente import PoliticaVidente
from test_bot import MAZO, estado


def rival(nombre, x, y):
    return UnitDetection(getattr(Units, nombre), Position(0.9, x, y))


def test_elige_una_jugada_legal():
    s = estado(rivales=[rival("KNIGHT", 4, 12)])
    jugada = PoliticaVidente(MAZO, red=Vidente().eval(), umbral=0.0, reloj=lambda: 100.0).choose(s)
    check(s, jugada)


def test_las_tropas_cambian_lo_que_piensa():
    torch.manual_seed(0)
    p = PoliticaVidente(MAZO, red=Vidente().eval(), reloj=lambda: 100.0)
    con = p.cerebro(*p.entrada(estado(rivales=[rival("KNIGHT", 4, 12)]), 30.0))[0]
    sin = p.cerebro(*p.entrada(estado(), 30.0))[0]
    assert not torch.allclose(con, sin)


def test_los_huecos_vacios_no_influyen():
    """En un lote, una foto con pocas tropas va junto a otras con muchas."""
    torch.manual_seed(0)
    p = PoliticaVidente(MAZO, red=Vidente().eval(), reloj=lambda: 100.0)
    una = p.entrada(estado(rivales=[rival("KNIGHT", 4, 12)]), 30.0)
    muchas = p.entrada(estado(rivales=[rival("GOBLIN", x, 12) for x in range(10)]), 30.0)
    juntas = p.cerebro(*[torch.cat([a, b]) for a, b in zip(una, muchas)])
    solas = p.cerebro(*una)
    for a, b in zip(juntas, solas):
        assert torch.allclose(a[:1], b, atol=1e-5)


def test_guardar_y_cargar(tmp_path):
    m = Vidente(32, 1).eval()
    guardar(m, tmp_path / "m.pt")
    otra = cargar(tmp_path / "m.pt")
    assert all(torch.equal(a, b) for a, b in zip(m.state_dict().values(), otra.state_dict().values()))


def test_vida_de_torres():
    from clashroyalebuildabot.game.towers import Tower, Towers
    t = T.Torres()
    assert t.leer(Towers()) == [1.0] * 6
    t.leer(Towers(left_enemy_princess=Tower(hp=3000)))
    assert t.leer(Towers(left_enemy_princess=Tower(hp=1500)))[0] == 0.5
