"""Aprenderse el mazo de la cuenta mirando la mano."""
import time
from types import SimpleNamespace

import numpy as np
import pytest
from clashroyalebuildabot.game.screens import ScreenName

import juego.mazo as M
from juego.motor import Visor

ESCRITO = ["knight", "archers_ev1", "minions", "musketeer_hero", "giant", "minipekka", "fireball", "arrows"]
CARTAS = ["knight", "archers", "archers_ev1", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows", "cannon", "witch",
          "blank", "santa_hog_rider"]
HUELLAS = dict(zip(CARTAS, np.eye(len(CARTAS))))


def ojo(mazo=ESCRITO):
    # Aquí la "foto" ya es la lista de cartas de la mano; una desconocida no se parece a ninguna.
    return M.OjoMazo(mazo, HUELLAS, lambda mano: np.stack([HUELLAS.get(c, np.full(len(CARTAS), 0.2)) for c in mano]))


def juega(o, cartas, veces=6):
    for _ in range(veces):
        for i in range(8):
            o.mira([cartas[(i + k) % 8] for k in range(5)])


def test_con_el_mazo_bien_escrito_no_cambia_nada():
    o = ojo()
    juega(o, ["knight", "archers", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows"])
    assert o.otro() is None and o.ajenas() == [] and set(o.visto()) == set(ESCRITO)


def test_se_aprende_el_mazo_de_verdad_y_avisa_antes():
    o = ojo()
    verdad = ["knight", "archers_ev1", "minions", "musketeer", "cannon", "minipekka", "fireball", "arrows"]
    for _ in range(M.VECES):
        o.mira([*verdad[1:5], "blank"])
    assert o.ajenas() == ["cannon"] and o.otro() is None               # aún no ha visto las 8
    juega(o, verdad)
    assert set(o.otro()) == {*ESCRITO, "cannon"} - {"giant"}


def test_ve_que_una_carta_evoluciona():
    o = ojo([c.removesuffix("_ev1") for c in ESCRITO])
    juega(o, ["knight", "archers", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows"])
    assert o.otro() is None
    for _ in range(M.VECES):
        o.mira(["archers_ev1", "knight", "minions", "blank", "giant"])
    assert set(o.otro()) == set(ESCRITO)


def test_una_carta_que_no_conoce_no_estropea_el_mazo():
    o = ojo()
    juega(o, ["knight", "archers", "minions", "carta_rara", "giant", "minipekka", "fireball", "arrows"])
    assert o.visto() is None and o.otro() is None and o.ajenas() == []


def test_se_guarda_en_el_pc_y_manda_sobre_los_ajustes(tmp_path):
    f = tmp_path / "mazo_visto.json"
    assert M.guardado(ESCRITO, f) == ESCRITO
    nuevo = ["cannon" if c == "giant" else c for c in ESCRITO]
    M.guardar(nuevo, f)
    assert M.guardado(ESCRITO, f) == nuevo
    for roto in ('["knight"]', "{", '{"a": 1}', '["no_existe", 1, 2, 3, 4, 5, 6, 7]'):
        f.write_text(roto)
        assert M.guardado(ESCRITO, f) == ESCRITO


def test_solo_cambia_entre_partidas():
    ahora, cambios = [0.0], []
    grabadora = SimpleNamespace(run=lambda *a: None)
    v = Visor(grabadora, ojo(), cambios.append, reloj=lambda: ahora[0])
    verdad = ["knight", "archers", "minions", "musketeer", "cannon", "minipekka", "fireball", "arrows"]
    for i in range(80):
        ahora[0] += 1
        v.run([verdad[(i + k) % 8] for k in range(5)], SimpleNamespace(screen=ScreenName.IN_GAME))
    v.run(None, SimpleNamespace(screen=ScreenName.UNKNOWN))
    assert cambios == []
    v.run(None, SimpleNamespace(screen=ScreenName.END_OF_GAME))
    assert len(cambios) == 1 and "cannon" in cambios[0] and "giant" not in cambios[0]
    v.run(None, SimpleNamespace(screen=ScreenName.LOBBY))
    assert len(cambios) == 1


def test_el_motor_sigue_con_el_mazo_nuevo(tmp_path, monkeypatch):
    pytest.importorskip("juego.kata")
    from juego.motor import Motor
    monkeypatch.setattr(M, "guardar", lambda mazo: None)
    usados = []

    class Falso:
        def __init__(self, motor):
            self.motor, self.seguir = motor, True

        def run(self):
            usados.append(list(self.motor.mazo))
            if len(usados) == 1:
                self.motor._mazo_nuevo(["cannon" if c == "giant" else c for c in ESCRITO])
            while self.seguir:
                time.sleep(0.01)

        def stop(self):
            self.seguir = False

    motor = Motor(ESCRITO, "x")
    monkeypatch.setattr(motor, "_armar", lambda buscar: setattr(motor, "bot", Falso(motor)))
    motor.encender()
    for _ in range(200):
        if len(usados) == 2:
            break
        time.sleep(0.01)
    assert motor.encendido and "giant" in usados[0] and "cannon" in usados[1] and motor.formas == [0, 1, 0, 2, 0, 0, 0, 0]
    motor.apagar()
    assert not motor.encendido and len(usados) == 2
