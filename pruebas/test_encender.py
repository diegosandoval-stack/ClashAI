"""El bot entero, encendido como en el PC pero con un celular de mentira. El 28-12-2026 faltaba una línea y solo se notó en el PC."""
import threading
import time
from pathlib import Path

import numpy as np
import pytest

MAZO = ["knight", "archers", "minions", "musketeer", "giant", "minipekka", "fireball", "arrows"]


class Celular:
    toques_ms = None

    def __init__(self, device_serial):
        from PIL import Image
        foto = next(iter(sorted((Path(__file__).parent / "fotos").glob("*.jpg"))))
        self.foto, self.miradas, self.cerrado = np.array(Image.open(foto).convert("RGB")), 0, threading.Event()

    def take_screenshot(self):
        self.miradas += 1
        return self.foto

    def tap_sequence(self, puntos):
        pass

    def click(self, x, y):
        pass

    def close(self):
        self.cerrado.set()


@pytest.fixture
def motor(monkeypatch, tmp_path):
    import clashroyalebuildabot.bot.bot as B

    import juego.grabar as G
    import juego.motor as M
    monkeypatch.setattr(B, "Emulator", Celular)
    monkeypatch.setattr(M, "usar_lector_propio", lambda: None)
    monkeypatch.setattr(M, "usar_toques_propios", lambda: None)
    monkeypatch.setattr(M.M, "guardar", lambda mazo: None)
    monkeypatch.setattr(G.Grabadora.__init__, "__defaults__", (tmp_path, *G.Grabadora.__init__.__defaults__[1:]))
    m = M.Motor(MAZO, "x")
    yield m
    m.apagar()


def espera(cosa, segundos=20):
    hasta = time.monotonic() + segundos
    while not cosa() and time.monotonic() < hasta:
        time.sleep(0.05)
    return cosa()


def test_enciende_mira_y_se_apaga(motor):
    from juego.nombres import Nombres
    motor.encender()
    celular = motor.bot.emulator
    assert isinstance(motor.bot.state_reader.unit_detector.model, Nombres)
    assert espera(lambda: celular.miradas >= 5)
    assert motor.encendido and motor.error is None
    motor.apagar()
    assert celular.cerrado.is_set() and not motor.encendido
