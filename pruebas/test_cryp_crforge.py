import pytest

from entrenamiento import cryp_crforge as cc


def test_parecida():
    x = {"coronas": [1, 0], "coronas_de_verdad": [1, 0], "torres": [[100, 4858, 6000], [50, 0, 7000]],
         "torres_de_verdad": [[6000, 100, 4858], [7000, 90, 0]]}
    assert not cc.parecida(x) and cc.parecida(x, 100)
    assert not cc.parecida({**x, "coronas": [0, 0]}, 100)


@pytest.mark.skipif(not cc.TABLAS.exists(), reason="sin las tablas del juego (solo en la nube)")
def test_nombres_de_cryp():
    assert cc.carta("mega-minion-hero")["nombre"] == "MegaMinion"
    assert cc.carta("the-log")["nombre"] == "Log"
    assert cc.carta("skeleton-barrel-ev1")["nombre"] == "SkeletonBalloon"


def test_las_habilidades_van_en_su_hora():
    ej = {"cmd": [{"ct": 153, "c": {"t": 10}}, {"ct": 153, "c": {"t": 90}}], "endTick": 100}
    r = cc.con_habilidades(ej, [cc.orden_de_habilidad(50, 1, 5000006)])
    assert [o["c"]["t"] for o in r["cmd"]] == [10, 50, 90] and r["cmd"][1]["c"]["t2"] == 70 and len(ej["cmd"]) == 2
