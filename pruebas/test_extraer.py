"""De una repetición a ejemplos con tablero. La partida es inventada: IL_Replay no se sube."""
import random

import pytest

from cerebro import features as F
from cerebro import tablero as T
from entrenamiento.extraer import ANTES, ejemplos
from entrenamiento.repetir import Repeticion, reparto
from simulador.partida import Motor

HOG = ["hog-rider", "musketeer", "ice-golem", "ice-spirit", "skeletons", "cannon", "fireball", "the-log"]


@pytest.fixture(scope="module")
def motor():
    return Motor()


def partida(jugadas):
    """``jugadas``: (tick, lado, carta, casilla x, casilla y), vistas desde abajo ("team")."""
    def lado(coronas):
        return {"crowns": coronas, "players": [{"deck": [{"card_key": c, "level": 11} for c in HOG],
                                                "tower_card": {"card_key": "tower-princess", "level": 11}}]}
    return {"battle": {"team": lado(1), "opponent": lado(0)},
            "events": [{"kind": "play_card", "side": s, "card_key": c, "replay_tick_20hz": t, "source_index": i,
                        "coordinates": {"native_world_units": {"x": x * 1000 + 500, "y": y * 1000 + 500}}}
                       for i, (t, s, c, x, y) in enumerate(jugadas)]}


PARTIDA = partida([(100, "team", "hog-rider", 3, 14), (160, "opponent", "cannon", 9, 21),
                   (300, "opponent", "hog-rider", 3, 17), (400, "team", "musketeer", 9, 5)])


def jugadas_de(filas):
    return [f for f in filas if f[7] >= 0]


def test_reparto():
    assert reparto(list("abcdefgh"), list("abcde")) is not None
    assert reparto(list("abcdefgh"), list("aa")) is None          # no se repite carta sin dar la vuelta


def test_se_repite_entera(motor):
    r = Repeticion(motor, PARTIDA)
    assert r.error is None
    filas, motivo = ejemplos(motor, PARTIDA, random.Random(0))
    assert motivo == "entera"
    assert len(jugadas_de(filas)) == 4


def test_la_foto_es_de_antes_de_la_jugada(motor):
    primera = jugadas_de(ejemplos(motor, PARTIDA, random.Random(0))[0])[0]
    assert primera[3][0] * 300 == pytest.approx((100 - ANTES) / 20)
    assert not primera[0].any()                                   # todavía no hay ninguna tropa
    assert primera[4][primera[7]] == F.carta_id("hog_rider")
    assert primera[8] == 14 * F.W + 3


def test_cada_uno_lo_ve_desde_su_lado(motor):
    canon, hog = jugadas_de(ejemplos(motor, PARTIDA, random.Random(0))[0])[1:3]
    assert canon[8] == 10 * F.W + 8                               # (9, 21) girado
    tipo, mia, _, y = canon[0][0]
    assert (tipo, mia) == (T.TIPOS["hog_rider"], 0) and y >= 14   # el Montapuercos rival viene desde arriba
    assert hog[8] == 14 * F.W + 14
    assert canon[10] == -1                                        # el de arriba perdió


def test_rechaza_lo_imposible(motor):
    filas, motivo = ejemplos(motor, partida([(5, "team", "hog-rider", 3, 14), (6, "team", "fireball", 9, 20)]),
                             random.Random(0))
    assert motivo == "rechazo"                                    # 8 de elixir con 6
