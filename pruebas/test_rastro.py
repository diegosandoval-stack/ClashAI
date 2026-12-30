"""La misma tropa conserva su nombre aunque el detector le cambie el suyo, y el rival no puede gastar más elixir del que tiene."""
from types import SimpleNamespace

import pytest
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from juego.rastro import Rastro


def ve(nombre, x, y, conf=0.8):
    return UnitDetection(getattr(Units, nombre), Position(conf, x, y))


def mira(r, t, suyas=(), mias=()):
    s = r.ordena(SimpleNamespace(allies=list(mias), enemies=list(suyas)), t)
    return [u.unit.name for u in s.enemies], [u.unit.name for u in s.allies]


def test_un_nombre_suelto_no_cambia_a_la_tropa():
    r = Rastro()
    nombres = "WIZARD WIZARD LAVA_PUP WIZARD WIZARD WIZARD WIZARD FIRE_SPIRIT FIRE_SPIRIT WIZARD".split()
    vistos = []
    for i, n in enumerate(nombres):                        # mientras se duda no sale ninguna nueva, pero la de siempre no se da por muerta
        vistos.append(mira(r, i / 5, [ve(n, 7, 26 - i // 3)])[0] + [u.unit.name for u in r.dudosas[False]])
    assert vistos == [[]] + [["wizard"]] * 9


def test_la_que_ocupa_el_sitio_de_una_muerta_es_otra():
    r = Rastro(firme=1)
    for i in range(20):
        mira(r, i / 5, [ve("KNIGHT", 7, 20)])
    vistos = [mira(r, 4 + i / 5, [ve("SKELETON", 7, 20 - i // 3)])[0] for i in range(6)]
    assert vistos[0] == [] and vistos[-3:] == [["skeleton"]] * 3


def test_lo_que_asoma_una_vez_no_cuenta():
    r = Rastro()
    assert mira(r, 1.0, [ve("ELITE_BARBARIAN", 3, 14, 0.45)]) == ([], [])
    assert mira(r, 5.0, [ve("ELITE_BARBARIAN", 15, 20, 0.45)]) == ([], [])


def test_dos_tropas_juntas_siguen_siendo_dos():
    r = Rastro()
    for i in range(6):
        visto = mira(r, i / 5, [ve("KNIGHT", 5, 20 - i // 2), ve("MUSKETEER", 6, 22 - i // 2)])[0]
    assert sorted(visto) == ["knight", "musketeer"]


def test_la_figura_de_la_torre_no_es_una_tropa():
    r = Rastro()
    for i in range(30):
        visto = mira(r, i / 5, [ve("FIRE_SPIRIT", 3, 27, 0.5), ve("KNIGHT", 14, 27 - i // 5)])[0]
    assert visto == ["knight"]                             # el que anda desde detrás de la torre sí cuenta
    assert mira(r, 40.0, [ve("FIRE_SPIRIT", 3, 27, 0.5)])[0] == mira(r, 40.2, [ve("FIRE_SPIRIT", 3, 27, 0.5)])[0] == []


def test_ante_la_duda_gana_la_carta_que_el_rival_ya_enseno():
    r = Rastro()
    for i in range(20):
        mira(r, i / 5, [ve("NIGHT_WITCH", 5, 25 - i // 5)])
    for i in range(6):                                     # la mitad de las veces se lee mal, y con algo más de seguridad
        visto = mira(r, 20 + i / 5, [ve(("NIGHT_WITCH", "GOLDEN_KNIGHT")[i % 2], 13, 24, 0.7 + 0.1 * (i % 2))])[0]
    assert visto == ["night_witch"]


def test_en_mi_lado_mandan_mis_cartas():
    r = Rastro()
    r.propias = {"hog_rider"}
    for i in range(6):
        visto = mira(r, i / 5, mias=[ve(("HOG_RIDER", "ROYAL_HOG")[i % 2], 4, 12 + i, 0.6 + 0.2 * (i % 2))])[1]
    assert visto == ["hog_rider"]


def test_el_reloj_que_retrocede_no_hace_olvidar():
    r = Rastro()
    mira(r, 10.0, [ve("KNIGHT", 5, 20)])
    assert mira(r, 9.4, [ve("KNIGHT", 5, 20)])[0] == ["knight"]


def test_el_rival_no_gasta_mas_elixir_del_que_tiene():
    kata = pytest.importorskip("juego.kata")
    from cerebro import features as F
    p = SimpleNamespace(bolsa=(0.0, 6.0))
    paga = lambda carta, segundo: kata.PoliticaKata._paga(p, F.carta_id(carta), segundo * 20)
    assert [paga("golem", 6), paga("golem", 7), paga("knight", 12), paga("golem", 32), paga("golem", 40)] == [True, False, True, True, False]


def test_de_mi_mazo_salen_tambien_sus_crias():
    kata = pytest.importorskip("juego.kata")
    from cerebro import features as F
    propias = kata.PoliticaKata._propias(tuple(F.carta_id(c) for c in ("witch", "hog_rider", "goblin_barrel")))
    assert {"witch", "skeleton", "hog_rider", "goblin"} <= propias and "golem" not in propias


def test_la_carta_mal_apuntada_se_devuelve():
    """Un Mago leído dos veces como Príncipe: el rival recupera ese elixir y su Príncipe deja de contar."""
    kata = pytest.importorskip("juego.kata")
    from cerebro import features as F
    if not (kata.KATA / "sim").exists():
        pytest.skip("falta CR-Kata")
    e = kata.Espejo(kata.Tablas(), [F.carta_id(c) for c in "knight archers minions arrows fireball giant musketeer cannon".split()])
    if not hasattr(e.lib, "espejo_olvida"):
        pytest.skip("biblioteca anterior")
    e.avanza_hasta(200)
    antes = e.del_rival()[0]
    e.sale(F.carta_id("prince"), 5, 22)
    e.avanza_hasta(203)
    elixir, mano, fuera = e.del_rival()
    assert elixir < antes - 4 and F.carta_id("prince") in fuera and len(e.lista()) == 1
    e.olvida(F.carta_id("prince"), "prince", 5, 22)
    e.avanza_hasta(204)
    elixir, mano, fuera = e.del_rival()
    assert abs(elixir - antes) < 0.3 and F.carta_id("prince") not in mano + fuera and not len(e.lista())


def test_en_una_partida_larga_se_siguen_borrando_las_que_ya_no_estan():
    """Con más de 192 tropas perdidas de vista, el espejo dejaba de borrar: 44 de cada 100 tropas del rival no existían (30-12-2026)."""
    kata = pytest.importorskip("juego.kata")
    from cerebro import features as F
    if not (kata.KATA / "sim").exists():
        pytest.skip("falta CR-Kata")
    e = kata.Espejo(kata.Tablas(), [F.carta_id(c) for c in "knight archers minions arrows fireball giant musketeer cannon".split()])
    for k in range(230):
        e.sale(F.carta_id(("knight", "hog_rider", "giant")[k % 3]), 5, 20, herida=2)
        e.avanza_hasta(e.tick + 2, None, [1.0] * 6)
        for _ in range(4):
            e.alinear([], [], 3)
        e.avanza_hasta(e.tick + 1, None, [1.0] * 6)
    assert len(e.lista()) == 0


def test_donde_muere_una_puede_pasar_otra():
    """Tras un Caballero de 10 segundos, un esqueleto en el mismo sitio se llama esqueleto en menos de un segundo."""
    r = Rastro()
    for i in range(50):
        mira(r, i / 5, [ve("KNIGHT", 5, 20)])
    vistos = [mira(r, 10 + i / 5, [ve("SKELETON", 5, 20)])[0] for i in range(6)]
    assert vistos[4:] == [["skeleton"]] * 2


def test_el_pc_usa_sus_propios_ajustes(monkeypatch):
    kata = pytest.importorskip("juego.kata")
    visto = {}
    monkeypatch.setattr(kata, "PoliticaKata", lambda mazo, **a: visto.update(a))
    monkeypatch.setattr(kata, "EN_EL_PC", {"rastrea": 2, "firme": 1})
    kata.abrir("kata", [], futuro=-1)
    assert visto["rastrea"] == 2 and visto["firme"] == 1
