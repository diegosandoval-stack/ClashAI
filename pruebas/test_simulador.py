"""El puente con RoyaleSim. Se salta si no está instalado (en el PC no hace falta)."""
import pytest

pytest.importorskip("royalesim")
from evaluacion.bots import azar, prototipo  # noqa: E402
from evaluacion.comparar import MAZOS, margen  # noqa: E402
from simulador.partida import Motor, jugar  # noqa: E402


@pytest.fixture(scope="module")
def motor():
    return Motor()


def test_conoce_todas_las_cartas_de_los_mazos(motor):
    for mazo in MAZOS.values():
        assert len(set(mazo)) == 8 and all(c in motor.id_de for c in mazo)


def test_reconoce_las_tropas_que_antes_no_veia(motor):
    for nombre in ("Goblin_Stab", "BarrelGoblin", "Skeleton", "HogRider"):
        assert motor.tropa_de[motor.tipos.index(nombre)] is not None


def test_cada_jugador_ve_lo_suyo_abajo(motor):
    motor.empezar([MAZOS["hog_26"]] * 2, 1)
    motor.b.step([], 100)
    s = motor.foto()
    hueco = next(i for i, c in enumerate(s["players"][1]["hand"]) if motor.nombres[c] not in ("Fireball", "Log"))
    motor.b.step([(1, hueco, 15 * 18000 + 9000, 21 * 18000 + 9000)], 45)
    s = motor.foto()
    suya, mia = motor.estado(s, 1).allies, motor.estado(s, 0).enemies
    assert suya and len(suya) == len(mia)
    assert all(d.position.tile_y < 16 for d in suya) and all(d.position.tile_y > 15 for d in mia)
    assert sorted((17 - d.position.tile_x, 31 - d.position.tile_y) for d in suya) == \
        sorted((d.position.tile_x, d.position.tile_y) for d in mia)


def test_la_misma_semilla_da_la_misma_partida(motor):
    mazos = [MAZOS["hog_26"], MAZOS["barril"]]
    assert jugar(motor, [prototipo, azar], mazos, 7) == jugar(motor, [prototipo, azar], mazos, 7)


def test_el_margen_de_error():
    bajo, alto = margen(10, 20)
    assert round(bajo, 2) == 0.30 and round(alto, 2) == 0.70


def test_la_vista_se_puede_empeorar():
    m = Motor(desvia=1.0)
    m.empezar([MAZOS["hog_26"]] * 2, 1)
    m.b.step([], 100)
    hueco = next(i for i, c in enumerate(m.foto()["players"][0]["hand"]) if m.nombres[c] not in ("Fireball", "Log"))
    m.b.step([(0, hueco, 9 * 18000 + 9000, 9 * 18000 + 9000)], 45)
    s = m.foto()
    corridas = m.estado(s, 0).allies
    m.desvia = 0.0
    exactas = m.estado(s, 0).allies
    assert exactas and all(abs(a.position.tile_y - b.position.tile_y) == 1 for a, b in zip(corridas, exactas))


def test_el_fenix_entero_no_se_confunde_con_el_que_renace():
    from simulador.partida import Motor
    m = Motor()
    nombre = {t: u.name for t, u in zip(m.tipos, m.tropa_de) if u}
    assert nombre["Phoenix"] == "phoenix_large" and nombre["PhoenixNoRespawn"] == "phoenix_small"


def test_confunde_siempre_igual_a_la_misma_tropa():
    """El detector no baila: a la Mosquetera la llama murciélago durante toda su vida. Solo las del rival."""
    from simulador.partida import Motor
    mazo = ["knight", "archers", "giant", "musketeer", "minions", "minipekka", "fireball", "arrows"]
    motor = Motor()
    motor.empezar([mazo, mazo], 3)
    motor.b.step([(1, 0, 9 * 18000, 25 * 18000), (0, 0, 9 * 18000, 6 * 18000)], 40)
    s = motor.foto()
    bien = motor.estado(s, 0)
    motor.confunde = 1.0, 0.0
    nombres = [[u.unit.name for u in motor.estado(s, 0).enemies] for _ in range(4)]
    assert all(n == nombres[0] for n in nombres)
    assert [u.unit.name for u in motor.estado(s, 0).allies] == [u.unit.name for u in bien.allies]
    assert len(motor.estado(s, 1).enemies) == len(bien.allies)


def test_el_nombre_baila_como_en_el_celular(motor):
    from collections import Counter

    from clashroyalebuildabot.game.units import Units
    motor.partida, motor.parpadea = 7, (1, 1)
    veces = [Counter(motor._baila(quien, 0, Units.KNIGHT, 8 * k).name for k in range(60)) for quien in range(300)]
    motor.parpadea = 0, 0
    firmes = sum(v["knight"] == 60 for v in veces)
    assert 100 < firmes < 220                              # a muchas las lee siempre bien
    assert 0.65 < sum(v["knight"] for v in veces) / (60 * 300) < 0.9
    assert veces[3] == Counter(dict(veces[3]))


def test_una_carta_nueva_tarda_en_leerse(motor):
    motor.empezar([["knight", "archers", "giant", "musketeer", "minions", "minipekka", "fireball", "arrows"]] * 2, 5)
    motor.parpadea = 1, 1
    try:
        antes = [motor._reparte(4 * k, 0, "abcde") for k in range(200)]
        ratos = []
        for vez in range(60):
            mano = ["a", object(), "c", "d", "e"]
            nuevas = [motor._reparte(4000 * (vez + 1) + 4 * k, 0, mano) for k in range(60)]
            ratos.append(sum(n[1] is None for n in nuevas) / 5)
    finally:
        motor.parpadea = 0, 0
    assert sum(c is None for m in antes for c in m) < 100                # las de siempre se leen casi siempre
    assert 0.8 < sorted(ratos)[30] < 1.8


def test_mis_tropas_solo_se_confunden_con_las_de_mi_mazo(motor):
    from clashroyalebuildabot.game.units import Units
    motor.empezar([["bats", "skeletons", "giant", "musketeer", "minions", "minipekka", "fireball", "arrows"]] * 2, 5)
    motor.parpadea = 2, 2
    try:
        salen = {motor._baila(q, 0, Units.BAT, 8 * k, True).name for q in range(200) for k in range(20)}
        suyas = {motor._baila(q, 0, Units.BAT, 8 * k).name for q in range(200) for k in range(20)}
    finally:
        motor.parpadea = 0, 0
    assert {"bat", "skeleton"} <= salen <= {"bat", "skeleton", "giant", "musketeer", "minion", "minipekka"} and "night_witch" in suyas
