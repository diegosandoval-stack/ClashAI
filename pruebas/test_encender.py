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
    monkeypatch.setattr(M, "usar_lector_propio", lambda *a: None)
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


class CelularCortado(Celular):
    """Al quinto vistazo se suelta el cable, y vuelve a los dos intentos."""

    def __init__(self, device_serial):
        super().__init__(device_serial)
        self.screen, self.input_shell, self._input_lock, self._last_frame = None, None, threading.Lock(), None
        self.tamanos, self.arranques, self.roto = 0, 0, False

    def take_screenshot(self):
        from clashroyalebuildabot.utils.error_handling import WikifiedError
        if self.miradas == 4 and not self.arranques:
            self.roto = True
        if self.roto:
            raise WikifiedError("008", "Lost the connection to the screen server.")
        return super().take_screenshot()

    def _stop_input_shell(self):
        pass

    def _set_display(self):
        self.tamanos += 1

    def _start_screen(self):
        self.arranques += 1
        if self.arranques < 2:
            raise OSError("sin celular")
        self.roto = False


def test_si_se_corta_la_imagen_vuelve_solo(motor, monkeypatch):
    import clashroyalebuildabot.bot.bot as B
    monkeypatch.setattr(B, "Emulator", CelularCortado)
    motor.encender()
    celular = motor.bot.emulator
    assert espera(lambda: celular.miradas >= 8)
    assert motor.encendido and celular.arranques == 2 and not celular.cerrado.is_set()
    assert "se cortó 1 veces" in motor.resumen()


def test_si_no_vuelve_se_apaga_y_dice_por_que(motor, monkeypatch):
    import clashroyalebuildabot.bot.bot as B

    import juego.motor as M

    class Muerto(CelularCortado):
        def _start_screen(self):
            self.arranques += 1
            raise OSError("sin celular")
    monkeypatch.setattr(B, "Emulator", Muerto)
    monkeypatch.setattr(M, "REINTENTA", 1.5)
    motor.encender()
    celular = motor.bot.emulator
    assert espera(lambda: not motor.encendido)
    assert celular.cerrado.is_set() and "Lost the connection" in motor.error
