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


def _politica_de_mentira(monkeypatch, nombre):
    """El cerebro pedido, sin su red (77 MB): basta con que el motor lo encienda y diga quién juega."""
    from juego import kata as K
    pedido = {}

    def abrir(cerebro, mazo, **ajustes):
        pedido.update(cerebro=cerebro, mazo=list(mazo))
        p = K.PoliticaKata(mazo)
        p.__class__ = type(nombre, (K.PoliticaKata,), {})
        return p
    import juego.motor as M
    monkeypatch.setattr(M, "abrir", abrir)
    return pedido


@pytest.fixture
def mandos(motor, monkeypatch):
    """``bot/control.py`` con el celular de mentira y en otra puerta. Devuelve (jugar en un hilo, módulo, puerta)."""
    import socket

    from bot import control as C
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerta = s.getsockname()[1]
    monkeypatch.setattr(C, "Adb", lambda serial: type("A", (), {"comprobar": lambda self: "x"})())
    monkeypatch.setattr(C, "guardado", lambda ajustes: MAZO)
    motores, crea = [], C.crear_motor
    monkeypatch.setattr(C, "crear_motor", lambda *a: motores.append(crea(*a)) or motores[-1])
    salidas = []

    def juega(cerebro=""):
        hilo = threading.Thread(target=lambda: salidas.append(C.jugar(cerebro, puerta)), daemon=True)
        hilo.start()
        assert espera(lambda: motores and motores[-1].bot is not None and motores[-1].bot.emulator.miradas >= 3, 60)
        return hilo, motores[-1], salidas
    yield juega, C, puerta
    C.parar(puerta)


def test_jugar_y_parar_desde_otra_ventana(mandos, monkeypatch, capsys):
    juega, C, puerta = mandos
    pedido = _politica_de_mentira(monkeypatch, "PoliticaConsejo")
    assert not C.activo(puerta)
    assert C.parar(puerta) == 0 and "No hay ningún bot" in capsys.readouterr().out
    hilo, motor, salidas = juega()
    assert pedido["cerebro"] == "consejo" and pedido["mazo"] == MAZO and not motor.fijo
    assert C.activo(puerta) and motor.encendido            # preguntar si hay uno no lo apaga
    assert C.jugar("", puerta) == 1                        # dos a la vez, no
    assert C.parar(puerta) == 0
    hilo.join(30)
    assert salidas == [0] and not motor.encendido and not C.activo(puerta)
    dicho = capsys.readouterr().out
    assert "Ya hay un bot jugando" in dicho and "Apagado." in dicho


def test_jugar_hog_sabe_su_mazo_desde_el_principio(mandos, monkeypatch):
    juega, C, puerta = mandos
    from juego.especialista import MAZO as HOG
    pedido = _politica_de_mentira(monkeypatch, "PoliticaEspecialista")
    hilo, motor, _ = juega("hog")
    assert pedido["cerebro"] == "especialista" and motor.mazo_puesto == HOG and motor.politica.formas == [1, 1, 2, 0, 0, 0, 0, 0]
    assert {c.name for c in motor.mano.conocidas} == set(pedido["mazo"]) == set(motor.mazo)
    assert "el especialista en Hog 2.6" in motor.resumen()


def test_sin_celular_lo_dice_y_no_se_queda_abierto(mandos, monkeypatch, capsys):
    _, C, puerta = mandos

    def sin_celular(serial):
        raise RuntimeError("No veo ningún celular.")
    monkeypatch.setattr(C, "Adb", sin_celular)
    assert C.jugar("", puerta) == 1
    assert "Falló: No veo ningún celular." in capsys.readouterr().out and not C.activo(puerta)


def test_nada_pide_discord():
    raiz = Path(__file__).parents[1]
    for f in ("bot.ps1", "requirements-pc.txt", "bot/control.py", "juego/motor.py"):
        texto = (raiz / f).read_text(encoding="utf-8-sig").lower()
        assert "discord_token" not in texto and "import discord" not in texto and "discord.py" not in texto


def test_la_tecla_p_para(monkeypatch):
    import sys
    from types import SimpleNamespace
    from bot.control import pulsada
    teclas = list("xP")
    monkeypatch.setitem(sys.modules, "msvcrt", SimpleNamespace(kbhit=lambda: bool(teclas), getwch=lambda: teclas.pop(0)))
    assert pulsada() and not teclas                        # la última también se gasta: no le llega al menú
    assert not pulsada()
    teclas[:] = "ab"
    assert not pulsada()
