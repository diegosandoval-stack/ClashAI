"""El tablero espejo y el bot con el cerebro de CR-Kata. Se salta si no están su carpeta o la biblioteca compilada."""
import numpy as np
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from clashroyalebuildabot.game.units import Position, UnitDetection, Units  # noqa: E402

from cerebro import features as F  # noqa: E402

HOG = ["hog_rider", "musketeer", "ice_golem", "ice_spirit", "skeletons", "cannon", "fireball", "the_log"]
ID = [F.carta_id(c) for c in HOG]


@pytest.fixture(scope="module")
def tablas():
    return K.Tablas()


@pytest.fixture
def espejo(tablas):
    e = K.Espejo(tablas, ID)
    e.avanza_hasta(100)
    return e


def ve(tropa, x, y):
    return UnitDetection(getattr(Units, tropa), Position(1.0, x, y))


def tropas(e, mias):
    return [(e.t.nombres[u], x // 1000, y // 1000) for u, m, x, y, _ in e.lista().tolist() if m == mias]


def test_conoce_casi_todas_las_cartas(tablas):
    faltan = [n for n in F.CARTAS if F.carta_id(n) not in tablas.carta]
    assert all(c in tablas.carta for c in ID) and len(faltan) <= 3, faltan


def test_la_carta_del_rival_aparece_donde_se_vio(espejo):
    assert espejo.sale(F.carta_id("musketeer"), 9, 31) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert tropas(espejo, 0) == [("Musketeer", 9, 31)] and not tropas(espejo, 1)


def test_corrige_el_sitio_y_borra_lo_que_ya_no_se_ve(espejo):
    espejo.sale(F.carta_id("musketeer"), 9, 31)
    espejo.avanza_hasta(espejo.tick + 2)
    _, pareja = espejo.alinear([], [ve("MUSKETEER", 11, 28)])
    assert pareja.all()
    (_, x, y), = tropas(espejo, 0)
    assert abs(x - 11) <= 1 and abs(y - 28) <= 1
    for i in range(K.PACIENCIA):
        assert tropas(espejo, 0), f"borrada demasiado pronto: {i}"
        espejo.alinear([], [])
    espejo.avanza_hasta(espejo.tick + 1)
    assert not tropas(espejo, 0)


@pytest.mark.parametrize("x, y", [(8, 28), (3, 25), (4, 9), (0, 15)])
def test_una_casilla_prohibida_no_pierde_la_carta(espejo, x, y):
    """Encima de una torre o ya cruzado el río: se pone cerca y se lleva a donde se ve."""
    assert espejo.sale(F.carta_id("knight"), x, y) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert espejo.alinear([], [ve("KNIGHT", x, y)])[1].all()
    (_, a, b), = tropas(espejo, 0)
    assert abs(a - x) <= 1 and abs(b - y) <= 1


def test_avisa_de_lo_que_no_tiene(espejo):
    vistas, pareja = espejo.alinear([ve("HOG_RIDER", 3, 10)], [ve("CANNON", 9, 20)])
    assert len(vistas) == 2 and not pareja.any()


def test_recupera_mi_carta_aunque_no_estuviera_en_la_mano(espejo):
    for c in ID[:6]:
        espejo.avanza_hasta(espejo.tick + 60)
        assert espejo.sale(c, 9, 8, mia=True) == 0
        espejo.avanza_hasta(espejo.tick + 2)
        assert tropas(espejo, 1)


def test_mano_elixir_y_torres_llegan_a_la_red(espejo):
    mano = ID[4:8]
    assert espejo.mano(mano, ID[0], 7) == 0
    espejo.torres((1.0, 0.0, 0.5, 1.0, 1.0, 1.0))
    espejo.avanza_hasta(espejo.tick + 1)
    w, _ = espejo.ver()
    assert [espejo.t.carta_mia[K.PoliticaKata._carta(w, h)] for h in range(4)] == mano
    assert w[179] * 2 == pytest.approx(w[180], abs=2) and w[183] == 0 and w[182] > 0


def test_la_comprobacion_del_pc_pasa():
    from juego.comprobar import main
    assert main() == 0


def test_la_agresividad_cambia_cuanto_juega():
    import dataclasses

    k = K.kata()
    from runtime.apex18m_decision import gate_logits
    import numpy as np
    z, legal = np.zeros(7, np.float32), np.array([True] * 4 + [False] * 2)
    espera = [float(gate_logits(z, legal, 0, 50000, dataclasses.replace(k.ajustes, b=b)).softmax(0)[0]) for b in (-1.2, 0.0, 1.2)]
    assert espera[0] > espera[1] > espera[2]


def test_un_fallo_suelto_no_apaga_el_bot(monkeypatch):
    from test_bot import MAZO, estado

    p = K.PoliticaKata(MAZO, reloj=lambda: 100.0)
    sin_mano = estado()
    sin_mano.cards.clear()
    assert p.choose(sin_mano) is None and not p.fallos
    monkeypatch.setattr(K.Espejo, "torres", lambda *a: 1 / 0)
    assert p.choose(estado()) is None
    assert p.fallos["error"] == 1 and "ZeroDivisionError" in p.ultimo_error


def test_probar_jugadas_no_cambia_el_espejo(espejo):
    import numpy as np
    espejo.mano(ID[:4], ID[4], 10)
    antes = (espejo.tick, espejo.lista().tolist())
    casilla = 10 * F.W + 8
    w, estado = espejo.expand(np.array([[1, casilla, 40], [0, 0, 40]]))
    assert estado.tolist() == [0, 0] and (w[0] != w[1]).any()                 # con y sin mi carta no es la misma partida
    assert (espejo.tick, espejo.lista().tolist()) == antes
    assert not espejo.all_revealed


@pytest.mark.skipif(not (K.KATA / "weights" / "actor_u008100.npz").exists(), reason="falta la red que valora la partida")
def test_pensar_por_adelantado_juega_y_un_fallo_no_lo_para(monkeypatch):
    from evaluacion.comparar import MAZOS
    from simulador.partida import Motor
    motor = Motor()

    def cartas_tiradas(rompe):
        p = K.PoliticaKata(MAZOS["hog_26"], reloj=lambda: s["tick"] / 20, piensa=4)
        if rompe:
            monkeypatch.setattr(p, "_pensar", lambda *a: 1 / 0)
        motor.empezar([MAZOS["hog_26"]] * 2, 3)
        s = motor.foto()
        n = 0
        while s["tick"] < 600:
            j = p.choose(motor.estado(s, 0))
            n += j is not None
            motor.b.step([(0, j.hand_index, j.tile_x * 18000 + 9000, j.tile_y * 18000 + 9000)] if j else [], 4)
            s = motor.foto()
        return n, p

    n, p = cartas_tiradas(False)
    assert n >= 2 and p.pensadas >= 2 and not p.fallos.get("pensar")
    n, p = cartas_tiradas(True)
    assert n >= 2 and p.fallos["pensar"] == n


def test_no_mata_en_el_espejo_lo_que_se_sigue_viendo(tablas):
    """Mis tropas y su torre pueden matarla en el espejo antes que en la realidad: si se ve, sigue viva."""
    def ticks_viva(viendo):
        e = K.Espejo(tablas, ID)
        e.avanza_hasta(100)
        assert e.sale(F.carta_id("archers"), 3, 10) == 0        # junto a mi torre
        e.avanza_hasta(130)
        for t in range(134, 500, 4):
            vivas = [f for f in e.lista().tolist() if not f[1]]
            if not vivas:
                return t, e
            f = [ve("ARCHER", x // 1000, y // 1000) for _, _, x, y, _ in vivas]
            e.avanza_hasta(t, e.filas([], f) if viendo else None)
        return 500, e

    muere, _ = ticks_viva(False)
    assert muere < 400
    aguanta, e = ticks_viva(True)
    assert aguanta == 500 and e.cuentas()[3] > 0


def test_la_que_vuelve_herida_no_se_cobra_ni_sale_entera(espejo):
    import numpy as np
    carta = F.carta_id("knight")
    assert espejo.sale(carta, 9, 20, herida=True) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    herida = espejo.lista()[0][4]
    otro = K.Espejo(espejo.t, ID)
    otro.avanza_hasta(100)
    assert otro.sale(carta, 9, 20) == 0
    otro.avanza_hasta(otro.tick + 2)
    assert np.isclose(herida / otro.lista()[0][4], 0.3, atol=0.02)


def test_mi_carta_con_el_elixir_justo_sale_tambien_en_el_espejo(espejo):
    """La pantalla descuenta el elixir al tocar; el espejo, al salir la carta. No puede quedarse sin con qué pagarla."""
    espejo.mano(ID[:4], ID[4], 4)
    assert espejo.mia(0, 14 * 18 + 3) == 0
    for elixir in (0, 0, 0, 0, 1, 1):
        espejo.avanza_hasta(espejo.tick + 4)
        espejo.mano([0] * 4, 0, elixir)
    assert tropas(espejo, 1), "el espejo anuló mi carta"


def test_una_cria_no_es_una_carta_nueva():
    import numpy as np
    from juego.politica import CRIAS, TROPA_A_CARTA
    assert CRIAS <= set(TROPA_A_CARTA)
    p = K.PoliticaKata(HOG, reloj=lambda: 0)
    p._nueva_partida()
    metidas = []
    p._mete = lambda cid, *a: metidas.append(F.NOMBRES[cid - 1])
    clase = {F.normal(n): c for c, n in K.NOMBRE_TROPA.items()}
    for tick in (100, 104, 108):
        p._recupera(np.array([[clase["hog"], 0, 8500, 20500], [clase["knight"], 0, 3500, 20500]]), [False, False], tick)
    assert set(metidas) == {"knight"}


def test_una_tropa_mia_que_no_he_tirado_es_un_adorno():
    """31-12-2026: una planta era un Megacaballero mío y el bot creyó que defendía. Pero si la carta salió de la mano (se tiró otra que la que quería), sí es."""
    import numpy as np
    p = K.PoliticaKata(HOG, reloj=lambda: 0)
    p._nueva_partida()
    metidas = []
    p._mete = lambda cid, *a: metidas.append(F.NOMBRES[cid - 1])
    clase = {F.normal(n): c for c, n in K.NOMBRE_TROPA.items()}
    planta = np.array([[clase["hogrider"], 1, 5500, 22500]])
    hog, golem = F.carta_id("hog_rider"), F.carta_id("ice_golem")

    def mira(desde):
        metidas.clear()
        for tick in range(desde, desde + 12, 4):
            p._recupera(planta, [False], tick)
        return bool(metidas)

    p.tiradas[golem] = 100
    p.en_mano[hog] = 2000
    assert not mira(2000) and p.fallos["inventada"]        # la carta sigue en la mano
    assert mira(2000 + 2 * K.TICKS_S)                      # acaba de salir de la mano
    p.en_mano[hog] = 5000
    p.tiradas[hog] = 4900
    assert mira(5000)                                      # la tiré y ha vuelto a la mano
    assert not mira(4900 + K.MIA_VIVE + 2 * K.TICKS_S + 3000)


def test_una_torre_solo_cae_si_la_pantalla_lo_dice(espejo):
    """Al rey de 1 de vida le pega el Montapuercos: en pantalla aguanta, así que la partida sigue."""
    espejo.torres((0, 0, 1, 1, 1e-9, 1))
    assert espejo.sale(F.carta_id("hog_rider"), 3, 14, mia=True) == 0
    for _ in range(150):
        espejo.avanza_hasta(espejo.tick + 4, vidas=(0, 0, 1, 1, 1e-9, 1))
        espejo.torres((0, 0, 1, 1, 1e-9, 1))
    assert espejo.vive
    assert espejo.sale(F.carta_id("hog_rider"), 3, 14, mia=True) == 0       # la primera ya murió
    for _ in range(150):
        espejo.avanza_hasta(espejo.tick + 4)
        if espejo.vive:
            espejo.torres((0, 0, 1, 1, 1e-9, 1))
    assert not espejo.vive, "sin mirar la pantalla el rey debía caer: la prueba no prueba nada"


def test_recuerda_a_la_tropa_invisible(espejo):
    """El Fantasma Real deja de verse, pero sigue ahí; un caballero que deja de verse es que murió."""
    assert espejo.sale(F.carta_id("royal_ghost"), 3, 24) == 0 and espejo.sale(F.carta_id("knight"), 14, 24) == 0
    espejo.avanza_hasta(espejo.tick + 40)
    for _ in range(10):
        espejo.avanza_hasta(espejo.tick + 4)
        espejo.alinear([], [])
    assert [n for n, *_ in tropas(espejo, 0)] == ["Ghost"]


def test_una_lectura_mala_no_deja_fuera_una_carta_del_rival(espejo):
    """Con 8 conocidas, la novena echa a la que menos se ha visto."""
    otras = ["knight", "archers", "giant", "minions", "valkyrie", "wizard", "bats"]
    for c in otras + otras + ["goblins", "witch"]:
        espejo.avanza_hasta(espejo.tick + 40)
        assert espejo.sale(F.carta_id(c), 9, 24) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert "Witch" in [n for n, *_ in tropas(espejo, 0)]


@pytest.mark.parametrize("carta, tropa, sitios", [
    ("skeletons", "SKELETON", [(8, 20), (9, 20), (9, 21)]), ("skeleton_army", "SKELETON", [(x, y) for x in range(6, 11) for y in (20, 21)]),
    ("minions", "MINION", [(8, 20)] * 3), ("minion_horde", "MINION", [(8, 20)] * 6),
    ("goblins", "GOBLIN", [(8, 20)] * 4), ("goblin_barrel", "GOBLIN", [(3, 7)] * 3),
    ("barbarian_barrel", "BARBARIAN", [(3, 14)]), ("barbarians", "BARBARIAN", [(8, 20)] * 5)])
def test_distingue_cartas_que_sacan_la_misma_tropa(carta, tropa, sitios):
    from types import SimpleNamespace
    from juego.politica import PoliticaCerebro
    p = PoliticaCerebro(HOG, cerebro=object(), reloj=lambda: 0)
    p._nueva_partida()
    for t in (10.0, 10.2, 10.4):
        p._ver_rival(SimpleNamespace(enemies=[ve(tropa, x, y) for x, y in sitios]), t)
    assert [F.NOMBRES[c - 1] for _, c, *_ in p.eventos] == [carta]


def test_la_pandilla_es_una_carta_y_no_dos():
    from types import SimpleNamespace
    from juego.politica import PoliticaCerebro
    p = PoliticaCerebro(HOG, cerebro=object(), reloj=lambda: 0)
    p._nueva_partida()
    todos = [ve("GOBLIN", x, 20) for x in (7, 8, 9)] + [ve("SPEAR_GOBLIN", x, 22) for x in (7, 8, 9)]
    for t in (10.0, 10.2, 10.4):
        p._ver_rival(SimpleNamespace(enemies=todos), t)
    assert [F.NOMBRES[c - 1] for _, c, *_ in p.eventos] == ["goblin_gang"]


def test_mira_un_poco_hacia_adelante_sin_mover_el_espejo(espejo):
    assert espejo.sale(F.carta_id("knight"), 9, 24) == 0
    espejo.avanza_hasta(espejo.tick + 40)
    ahora, _ = (a.copy() for a in espejo.ver())
    luego, _ = espejo.dentro_de(6)
    assert (luego != ahora).any()
    assert (espejo.ver()[0] == ahora).all()
    espejo.avanza_hasta(espejo.tick + 6)
    assert (espejo.ver()[0] == luego).mean() > 0.99


@pytest.mark.parametrize("forma, tropa", [(3, "SPIRIT_EMPRESS"), (6, "SPIRIT_EMPRESS_MOUNTED")])
def test_la_emperatriz_sale_en_la_forma_que_se_vio(espejo, forma, tropa):
    assert espejo.sale(K.EMPERATRIZ, 9, 24, forma=forma) == 0
    espejo.avanza_hasta(espejo.tick + 2)
    assert len(tropas(espejo, 0)) == 1
    _, pareja = espejo.alinear([], [ve(tropa, 12, 21)])
    (_, x, y), = tropas(espejo, 0)
    assert pareja.all() and abs(x - 12) <= 1 and abs(y - 21) <= 1


def test_sabe_cuando_le_toca_salir_evolucionada_a_una_carta_del_rival(espejo):
    """Casi todos llevan el Ariete evolucionado, y evoluciona cada tres usos."""
    salieron = []
    for _ in range(4):
        assert espejo.sale(F.carta_id("battle_ram"), 9, 28) == 0
        espejo.avanza_hasta(espejo.tick + 4)
        salieron.append({e for e, *_ in tropas(espejo, 0)})
        for _ in range(K.PACIENCIA + 1):
            espejo.alinear([], [])
            espejo.avanza_hasta(espejo.tick + 2)
    assert salieron == [{"BattleRam"}, {"BattleRam"}, {"BattleRam_EV1"}, {"BattleRam"}]


def test_sin_adivinar_las_cartas_del_rival_son_normales(tablas):
    e = K.Espejo(tablas, ID, adivina=False)
    e.avanza_hasta(100)
    for _ in range(3):
        e.sale(F.carta_id("battle_ram"), 9, 28)
        e.avanza_hasta(e.tick + 4)
    assert {n for n, *_ in tropas(e, 0)} == {"BattleRam"}


def test_mis_cartas_tambien_evolucionan(tablas):
    from simulador.nombres import separa
    cartas, formas = separa([c + "_ev1" if c == "cannon" else c + "_hero" if c == "musketeer" else c for c in HOG])
    assert cartas == HOG and formas == [0, 2, 0, 0, 0, 1, 0, 0]
    e = K.Espejo(tablas, ID, formas)
    e.avanza_hasta(100)
    e.sale(F.carta_id("musketeer"), 9, 8, mia=True)
    e.avanza_hasta(e.tick + 2)
    assert tropas(e, 1)[0][0] == "MusketeerHero"


@pytest.mark.parametrize("tropa", ["PHOENIX_LARGE", "PHOENIX_SMALL"])
def test_reconoce_al_fenix(espejo, tropa):
    espejo.sale(F.carta_id("phoenix"), 9, 24)
    espejo.avanza_hasta(espejo.tick + 2)
    _, pareja = espejo.alinear([], [ve(tropa, 9, 24)])
    assert pareja.all() and len(tropas(espejo, 0)) == 1


@pytest.mark.parametrize("tropa, antes, despues, cartas", [
    ("PRINCESS", (4, 14), (9, 25), 2),       # murió en el puente y la repite atrás
    ("PRINCESS", (4, 18), (4, 15), 1),       # la misma, que avanzó mientras no se veía
    ("PRINCESS", (4, 14), (5, 16), 1),       # la misma, empujada
    ("CANNON", (9, 22), (4, 21), 2),         # un edificio en otro sitio es otro
    ("CANNON", (9, 22), (10, 21), 1)])
def test_nota_que_repite_una_carta_enseguida(tropa, antes, despues, cartas):
    from types import SimpleNamespace
    from juego.politica import PoliticaCerebro
    p = PoliticaCerebro(HOG, cerebro=object(), reloj=lambda: 0)
    p._nueva_partida()
    for t, sitio in ((10.0, antes), (12.5, antes), (15.0, antes), (17.0, despues), (17.2, despues)):
        p._ver_rival(SimpleNamespace(enemies=[ve(tropa, *sitio)]), t)
    assert len(p.eventos) == cartas


def test_el_fantasma_que_reaparece_no_es_otra_carta():
    from types import SimpleNamespace
    from juego.politica import PoliticaCerebro
    p = PoliticaCerebro(HOG, cerebro=object(), reloj=lambda: 0)
    p._nueva_partida()
    for t, x, y in [(1, 3, 23), (2, 3, 22), (11, 3, 9), (12, 3, 9), (40, 14, 23)]:
        p._ver_rival(SimpleNamespace(enemies=[ve("ROYAL_GHOST", x, y)]), float(t))
    assert [e[0] for e in p.eventos] == [1, 40]


def test_reaparecer_no_gasta_un_uso(espejo):
    """El Fantasma evoluciona cada tres usos: el que vuelve a verse no cuenta."""
    acompanan = [F.carta_id(c) for c in ("battle_ram", "electro_wizard", "bandit")]
    for c in acompanan:
        assert espejo.sale(c, 9, 28) == 0
    salieron = []
    for herida in (False, 2, False, 2, False):
        for _ in range(K.PACIENCIA + 1):
            espejo.alinear([], [])
            espejo.avanza_hasta(espejo.tick + 2)
        assert espejo.sale(F.carta_id("royal_ghost"), 9, 28, herida=herida) == 0
        espejo.avanza_hasta(espejo.tick + 4)
        salieron.append("Ghost_EV1" in {n for n, *_ in tropas(espejo, 0)})
    assert salieron == [False, False, False, False, True]


def test_el_mazo_entero_decide_quien_va_evolucionado(tablas):
    """Con pocas cartas vistas manda la costumbre; con las que la acompañan se afina."""
    import numpy as np
    assert tablas.costumbre.shape == (125, 2, 126) and np.isfinite(tablas.costumbre).all()
    k = tablas.carta[F.carta_id("knight")]
    def p(cartas):
        z = tablas.costumbre[k, :, 125] + tablas.costumbre[k][:, [tablas.carta[F.carta_id(c)] for c in ("knight", *cartas)]].sum(1)
        return np.exp(z) / (1 + np.exp(z).sum())
    solo, globo = p(()), p(("balloon", "baby_dragon", "inferno_dragon", "bowler"))
    assert globo[1] > solo[1] and globo[0] < 0.2


@pytest.mark.parametrize("carta, tropa", [("goblin_drill", "GOBLIN_DRILL"), ("miner", "MINER")])
def test_la_que_cava_llega_cuando_se_la_ve_asomar(espejo, carta, tropa):
    """Solo se ve al salir del suelo: en el espejo no puede empezar entonces el viaje, que dura unos 4 segundos."""
    espejo.sale(F.carta_id(carta), 4, 9)
    for _ in range(4):
        espejo.avanza_hasta(espejo.tick + 4)
        _, pareja = espejo.alinear([], [ve(tropa, 4, 9)])
    assert pareja.all()
    (nombre, x, y), = tropas(espejo, 0)
    assert "Dig" not in nombre and abs(x - 4) <= 1 and abs(y - 9) <= 1


def test_mientras_cava_no_se_da_por_perdida(espejo):
    espejo.sale(F.carta_id("miner"), 4, 9)
    espejo.avanza_hasta(espejo.tick + 4)
    for _ in range(3 * K.PACIENCIA):
        espejo.alinear([], [])
    espejo.avanza_hasta(espejo.tick + 1)
    assert tropas(espejo, 0)


def cartas_vistas(miradas):
    """Las cartas que cree que sacó el rival. ``miradas``: (segundo, [(tropa, x, y), ...])."""
    from types import SimpleNamespace
    from juego.politica import PoliticaCerebro
    p = PoliticaCerebro(HOG, cerebro=object(), reloj=lambda: 0)
    p._nueva_partida()
    for t, us in miradas:
        p._ver_rival(SimpleNamespace(enemies=[ve(*u) for u in us]), float(t))
    return [F.NOMBRES[e[1] - 1] for e in p.eventos]


def test_la_cria_que_sobrevive_a_su_madre_no_es_otra_carta():
    duendes = [("GOBLIN", 4, 8), ("GOBLIN", 3, 8)]
    miradas = [(10 + i / 5, [("GOBLIN_DRILL", 4, 9), *duendes]) for i in range(5)] + [(11 + i / 5, duendes[:1]) for i in range(40)]
    assert cartas_vistas(miradas) == ["goblin_drill"]
    otra = [("GOBLIN", 9, 25), ("GOBLIN", 10, 25), ("GOBLIN", 9, 26), ("GOBLIN", 10, 26)]
    assert cartas_vistas(miradas + [(30 + i / 5, otra) for i in range(3)]) == ["goblin_drill", "goblins"]


def test_los_duendes_que_dispara_el_mortero_no_son_un_barril():
    mortero = ("MORTAR", 4, 18)
    uno_a_uno = [(10 + i / 5, [mortero, *[("GOBLIN", 5, 7), ("GOBLIN", 3, 8)][:1 + i // 20]]) for i in range(40)]
    assert cartas_vistas(uno_a_uno) == ["mortar"]
    barril = [("GOBLIN", 5, 7), ("GOBLIN", 3, 8), ("GOBLIN", 4, 8)]
    assert cartas_vistas([(10 + i / 5, [mortero]) for i in range(5)] + [(11 + i / 5, [mortero, *barril]) for i in range(3)]) == ["mortar", "goblin_barrel"]


@pytest.mark.parametrize("tarde", [0, 2])
def test_mide_solo_el_retraso_de_la_imagen(tarde):
    from evaluacion.comparar import MAZOS
    from simulador.partida import MIRADA, Motor, jugar
    bots = []

    def crear(mazo, reloj):
        bots.append(K.PoliticaKata(mazo, reloj=reloj, futuro=-1))
        return bots[-1]
    jugar(Motor(0, 0, 0, tarde), [crear, crear], [MAZOS["hog_26"]] * 2, 5)
    assert not bots[0].fallos.get("error"), bots[0].ultimo_error
    assert len(bots[0].retrasos) >= 3
    assert bots[0].adelanto == tarde * MIRADA


def test_un_toque_que_no_llega_no_cuenta_como_retraso():
    p = K.PoliticaKata(HOG, reloj=lambda: 0, futuro=-1)
    p.midiendo = 100, 5, 0
    for tick in range(104, 140, 4):
        p._mide(tick, 6)
    assert p.midiendo is None and not p.retrasos and p.adelanto == 0


def test_la_tesla_escondida_sigue_ahi(espejo):
    """Sin nadie cerca se mete en el suelo y deja de verse: no es que haya caído."""
    espejo.sale(F.carta_id("tesla"), 9, 21)
    for i in range(40):
        espejo.avanza_hasta(espejo.tick + 4)
        espejo.alinear([], [ve("TESLA", 9, 21)] if i < 7 else [])
    assert tropas(espejo, 0) == [("Tesla", 9, 21)]


def test_la_tesla_que_dispara_y_no_se_ve_ha_caido(espejo):
    espejo.sale(F.carta_id("tesla"), 9, 21)
    for i in range(40):
        if i == 6:
            espejo.sale(F.carta_id("musketeer"), 9, 14, mia=True)
        espejo.avanza_hasta(espejo.tick + 4)
        espejo.alinear([ve("MUSKETEER", 9, 14)] if i > 6 else [], [ve("TESLA", 9, 21)] if i < 14 else [])
    assert not tropas(espejo, 0)


def test_si_se_ven_las_crias_la_madre_ha_muerto_y_quedan_en_el_espejo(espejo):
    """El Gólem de elixir muere antes en el juego que en el espejo: allí tiene que partirse también."""
    espejo.sale(F.carta_id("elixir_golem"), 9, 21)
    for _ in range(10):
        espejo.avanza_hasta(espejo.tick + 4)
        espejo.alinear([], [ve("ELIXIR_GOLEM_LARGE", 9, 21)])
    for _ in range(8):
        espejo.avanza_hasta(espejo.tick + 4)
        _, pareja = espejo.alinear([], [ve("ELIXIR_GOLEM_MEDIUM", 8, 21), ve("ELIXIR_GOLEM_MEDIUM", 10, 21)])
    assert pareja.all() and len(tropas(espejo, 0)) == 2


def test_los_espiritus_del_horno_no_son_cartas():
    assert cartas_vistas([(0, [("FURNACE", 9, 21)]), (2, [("FURNACE", 9, 21), ("FIRE_SPIRIT", 9, 19)]),
                          (4, [("FURNACE", 9, 20), ("FIRE_SPIRIT", 9, 17)])]) == ["furnace"]


def test_juega_con_un_mazo_que_no_es_el_que_creia():
    """El mazo toca al azar: solo se conocen las cartas que van pasando por la mano."""
    from evaluacion.bots import crear
    from simulador.partida import Motor, jugar
    verdad = ["mega_knight", "bats", "zap", "tesla", "sparky", "goblin_gang", "royal_giant", "electro_spirit"]
    hechas = []

    def ciego(mazo, reloj):
        hechas.append(crear("kata")(["knight", "archers", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows"], reloj))
        return hechas[-1]
    r = jugar(Motor(), [ciego, crear("fase2")], [verdad, verdad], 5)
    p = hechas[0]
    assert r.jugadas[0] >= 10 and r.rechazadas[0] == 0 and p.ultimo_error is None and "mazo" not in p.fallos
    assert {F.NOMBRES[c - 1] for c in p.seguras} <= set(verdad) and len(p.seguras) >= 6


def test_a_la_prorroga_se_llega_empatados():
    assert K.empatadas([0, .9, .1, .8, 1, 1]) == [-1.0, .9, .1, .8, 1, 1]        # una caída de más: mal leída
    for bien in ([0, .9, .1, 0, 1, 1], [.5, .9, .1, .8, 1, 1]):
        assert K.empatadas(bien) == bien


def test_si_el_espejo_se_acaba_antes_de_tiempo_se_reabre_en_la_prorroga(tablas):
    """29-12-2026: mi torre cayó en el último segundo sin que diera tiempo a leerlo; el espejo se apagó y se jugó la prórroga a ciegas."""
    p = K.PoliticaKata(HOG, reloj=lambda: 0)
    p.espejo = K.Espejo(tablas, p.mazo)
    p._mis_cartas([0, *p.mazo[:5]])
    nada, vidas = np.zeros((0, 4), np.int32), [0, .9, .1, .8, 1, 1]
    p.espejo.avanza_hasta(3500, nada, vidas)
    p.espejo.torres(vidas)
    p.espejo.avanza_hasta(3610, nada, vidas)
    assert not p.espejo.vive
    p._reabre(3630)
    assert p.espejo.vive and p.espejo.tick == 3629 and p.seguras == set(p.mazo[:5]) and p.fallos["reabierta"] == 1
    p.espejo.torres([0, .9, .1, 0, 1, 1])
    p.espejo.avanza_hasta(3900, nada, [0, .9, .1, 0, 1, 1])
    assert p.espejo.vive


def mano(e):
    m = np.zeros(4, np.int32)
    e.lib.espejo_mi_mano(e.ptr, K._p(m, K._PI))
    return [F.NOMBRES[e.t.carta_mia[int(c)] - 1] if c else None for c in m]


def lee(e, *cartas, sigue=None):
    n = [F.carta_id(c) if c else 0 for c in cartas]
    return e.mano(n, F.carta_id(sigue) if sigue else 0, 5)


def test_la_mano_se_cuadra_aunque_falte_una_por_leer(espejo):
    """Una carta nueva tarda más de un segundo en leerse: mientras, las otras tres tienen que estar en su sitio."""
    lee(espejo, *HOG[:4], sigue=HOG[4])
    assert mano(espejo) == HOG[:4]
    lee(espejo, HOG[4], None, HOG[2], HOG[3], sigue=HOG[5])            # salió la primera y entró la quinta
    assert mano(espejo) == [HOG[4], HOG[1], HOG[2], HOG[3]]
    lee(espejo, HOG[1], None, None, HOG[3], sigue=HOG[6])              # la que se creía en el segundo hueco se ve en el primero
    assert mano(espejo)[0] == HOG[1] and mano(espejo)[3] == HOG[3] and len({*mano(espejo)}) == 4 and HOG[6] not in mano(espejo)


@pytest.mark.parametrize("huecos", [(0,), (0, 1)])
def test_recuperar_una_tropa_no_descoloca_la_mano(espejo, huecos):
    """La carta de una tropa mía que reaparece ocupaba el primer hueco hasta que se leían las cuatro a la vez: el bot no podía tirar esa carta."""
    lee(espejo, *HOG[:4], sigue=HOG[6])
    for k in huecos:
        assert espejo.sale(ID[4 + k], 5 + 6 * k, 8, mia=True) == 0
    espejo.avanza_hasta(espejo.tick + 1)
    assert {t for t, *_ in tropas(espejo, 1)} == {"Skeleton", "Cannon"} if len(huecos) == 2 else {"Skeleton"}
    lee(espejo, None, None, None, HOG[3], sigue=HOG[6])
    assert mano(espejo) == HOG[:4]
