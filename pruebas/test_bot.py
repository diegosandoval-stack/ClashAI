"""Pruebas sin celular y sin Discord: el framework real con un dispositivo falso."""
import asyncio
import dataclasses

import numpy as np
import pytest
from clashroyalebuildabot.actions import actions_for_deck
from clashroyalebuildabot.bot.bot import Bot
from clashroyalebuildabot.bot.plays import Play, check
from clashroyalebuildabot.config import load_config
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import Timer
from clashroyalebuildabot.game.towers import Towers
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from cerebro import features as F
from juego.politica import PoliticaCerebro

MAZO = ["hog_rider", "musketeer", "ice_golem", "cannon", "fireball", "the_log", "skeletons", "ice_spirit"]


def estado(elixir=10, quedan=150, mano=("hog_rider", "musketeer", "fireball", "skeletons"), rivales=()):
    cartas = [getattr(Cards, n.upper()) for n in ("cannon", *mano)]
    return State(allies=[], enemies=list(rivales), elixir=elixir, towers=Towers(), timer=Timer(time_left=quedan),
                 cards=cartas, ready=[0, 1, 2, 3], screen=ScreenName.IN_GAME)


def test_todas_las_cartas_del_juego_se_reconocen():
    assert all(F.carta_id(n) for n in F.CARTAS)
    assert F.carta_id("the-log") == F.carta_id("the_log") != 0
    assert F.carta_id("mini-pekka") == F.carta_id("minipekka") != 0


def test_elige_una_jugada_legal():
    p = PoliticaCerebro(MAZO, umbral=0.0, reloj=lambda: 100.0)
    s = estado()
    jugada = p.choose(s)
    assert isinstance(jugada, Play)
    check(s, jugada)                      # lanza si las reglas del framework no la permiten


def test_no_juega_sin_elixir():
    p = PoliticaCerebro(MAZO, umbral=0.0, reloj=lambda: 100.0)
    assert p.choose(estado(elixir=0)) is None


def test_la_jugada_entra_al_historial_solo_cuando_la_carta_sale():
    p = PoliticaCerebro(MAZO, umbral=0.0, reloj=lambda: 100.0)
    s = estado()
    jugada = p.choose(s)
    assert p.jugadas == 0
    carta = s.cards[jugada.hand_index + 1].name
    mano = tuple("ice_golem" if c.name == carta else c.name for c in s.cards[1:])
    p.choose(estado(elixir=5, quedan=149, mano=mano))
    assert p.jugadas == 1 and p.eventos[-1][2] is True


def test_anota_tropas_rivales_y_reinicia_en_otra_partida():
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 100.0)
    caballero = UnitDetection(Units.KNIGHT, Position(0.9, 4, 20))
    p.choose(estado(elixir=3, quedan=150, rivales=[caballero]))
    p.choose(estado(elixir=3, quedan=149, rivales=[caballero]))
    assert [(e[1], e[2]) for e in p.eventos] == [(F.carta_id("knight"), False)]
    for quedan in (30, 30, 179):                    # una sola lectura rara no basta
        p.choose(estado(elixir=5, quedan=quedan))
    assert p.eventos
    p.choose(estado(elixir=5, quedan=179))
    assert p.eventos == []


def test_la_prorroga_no_es_otra_partida():
    """La primera lectura de la prórroga llega sin el "+": el bot lo olvidaba todo y no volvió a tirar una carta (28-12-2026)."""
    ahora = [0.0]
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 500 + ahora[0])
    caballero = UnitDetection(Units.KNIGHT, Position(0.9, 4, 20))
    lecturas = [(k / 10, 180 - k // 10, False) for k in range(1700, 1797)]
    lecturas += [(180.3 + k / 10, 120, False) for k in range(4)] + [(181 + k / 10, 119 - k // 10, True) for k in range(80)]
    for ahora[0], quedan, extra in lecturas:
        s = estado(elixir=3, quedan=quedan, rivales=[caballero])
        p.choose(dataclasses.replace(s, timer=Timer(time_left=quedan, overtime=extra)))
        assert abs(p.t - ahora[0]) < 1.1, (ahora[0], p.t)
    assert len(p.eventos) == 1                      # sigue recordando lo que jugó el rival
    ahora[0] += 40
    for quedan in (178, 178, 177):                  # y la siguiente partida sí se nota
        p.choose(estado(elixir=5, quedan=quedan))
    assert p.eventos == [] and p.t < 5


def test_el_reloj_no_va_a_saltos():
    """La pantalla solo da segundos enteros, y a veces se queda pegada o lee mal."""
    ahora = [0.0]
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 500 + ahora[0])
    for i in range(400):
        real = ahora[0] = 20 + i / 10
        leido = 180 - int(real)
        if 30 < real < 34:
            leido = 150                             # pegada
        if i == 300:
            leido = 9                               # mal leída una vez
        t = p.segundo_de_partida(estado(quedan=leido))
        assert abs(t - real) < 0.15, (real, t)


def test_un_corte_de_internet_no_es_otra_partida():
    """El 29-12-2026 el juego se quedó parado 46 s en 2:41 y volvió en 2:44: el bot creyó que era otra partida."""
    ahora = [0.0]
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 500 + ahora[0])
    caballero = UnitDetection(Units.KNIGHT, Position(0.9, 4, 20))
    lecturas = [(k / 10, 175 - k // 10, 3 + k // 28) for k in range(150)] + [(15 + k / 10, 161, 8) for k in range(460)]
    lecturas += [(61 + k / 10, 164 - k // 4, 8) for k in range(100)]                       # y al volver corre a más del doble
    for ahora[0], quedan, elixir in lecturas:
        p.choose(estado(elixir=elixir, quedan=quedan, rivales=[caballero]))
        assert not 20 < ahora[0] < 61 or p.t <= 20
    assert len(p.eventos) == 1 and abs(p.t - (180 - quedan)) <= 1.1


def test_con_el_bot_real_toca_la_carta_y_luego_la_casilla():
    toques = []

    class Celular:
        def take_screenshot(self):
            return np.zeros((652, 368, 3), np.uint8)

        def click(self, x, y):
            toques.append((x, y))

        def tap_sequence(self, puntos):
            toques.extend(puntos)

        def swipe(self, *a, **k):
            pass

        def load_deck(self, cartas):
            pass

        def close(self):
            pass

    class Lector:
        def run(self, imagen):
            return estado()

        def record_play(self, *a):
            pass

        def close(self):
            pass

    class SinDibujo:
        def run(self, *a):
            pass

    bot = Bot(actions_for_deck(MAZO), load_config(), policy=PoliticaCerebro(MAZO, umbral=0.0),
              device=Celular(), state_reader=Lector(), visualizer=SinDibujo())
    bot.step(None)
    assert len(toques) == 2
    (xc, yc), (xt, yt) = toques
    assert yc > 1000 and 0 < xc < 720                    # la mano está abajo de la pantalla
    assert 0 < xt < 720 and 150 < yt < 1000              # la casilla está en el tablero


def test_discord_registra_los_comandos():
    from bot.discord_bot import crear

    class Falso:
        pass

    async def correr():
        cliente = crear(1, 2, Falso(), Falso())
        arbol = cliente._connection._command_tree
        import discord
        return {c.name for c in arbol.get_commands(guild=discord.Object(id=2))}

    nombres = asyncio.run(correr())
    assert nombres == {"estado", "jugar", "batalla", "parar", "captura", "tocar", "agresividad", "informe", "resultado"}


def test_la_captura_se_puede_dibujar_y_tocar_valida(monkeypatch):
    import io

    from PIL import Image

    from juego.adb import Adb

    png = io.BytesIO()
    Image.new("RGB", (720, 1280)).save(png, "PNG")
    llamadas = []

    def correr(self, *args, **k):
        llamadas.append(args)
        return png.getvalue() if "screencap" in args else b"Physical size: 1080x2400\nOverride size: 720x1280\n"

    monkeypatch.setattr(Adb, "_correr", correr)
    a = Adb("x", ruta="adb")
    assert a.captura()[:4] == b"\x89PNG"
    a.tocar(50, 25)
    assert llamadas[-1] == ("shell", "input", "tap", "360", "320")
    with pytest.raises(ValueError):
        a.tocar(101, 0)


def test_sin_batalla_no_vuelve_a_jugar_solo():
    from juego.motor import clase_bot

    toques = []

    class Celular:
        def click(self, x, y):
            toques.append((x, y))

        def close(self):
            pass

    class Nada:
        def run(self, *a):
            return None

        def close(self):
            pass

    config = load_config()
    config.bot.auto_start_game = False
    bot = clase_bot()(actions_for_deck(MAZO), config, policy=PoliticaCerebro(MAZO), device=Celular(),
                      state_reader=Nada(), visualizer=Nada())
    bot._click_screen(ScreenName.END_OF_GAME)
    bot._click_screen(ScreenName.BYPASS_END_OF_GAME)       # el botón OK, que también sale en los menús
    assert toques == []
    bot.auto_start = True
    bot._click_screen(ScreenName.END_OF_GAME)
    assert len(toques) == 1


def test_una_tropa_que_parpadea_no_cuenta_dos_veces():
    ahora = [0.0]
    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: ahora[0])
    caballero = UnitDetection(Units.KNIGHT, Position(0.9, 4, 20))
    for seg in range(20):                     # se ve, se pierde un segundo de cada tres, se vuelve a ver
        rivales = [] if seg % 3 == 2 else [caballero]
        p.choose(estado(elixir=3, quedan=150 - seg, rivales=rivales))
    assert [e[1] for e in p.eventos] == [F.carta_id("knight")]


def test_con_tropas_en_mi_lado_defienden_las_reglas():
    from clashroyalebuildabot.bot.policy import ScoringPolicy

    p = PoliticaCerebro(MAZO, umbral=1.1, reloj=lambda: 100.0, reglas=ScoringPolicy(actions_for_deck(MAZO)))
    hog = UnitDetection(Units.HOG_RIDER, Position(0.9, 3, 11))
    s = estado(mano=("cannon", "musketeer", "fireball", "skeletons"), rivales=[hog])
    jugada = p.choose(s)
    check(s, jugada)
    assert jugada.tile_y <= 14 and p.pendiente is not None


def test_un_token_malo_avisa_con_su_codigo(monkeypatch):
    import discord

    from bot import discord_bot as D

    class Cliente:
        def run(self, token):
            raise discord.LoginFailure("no")

    class Apagado:
        def __init__(self, *a, **k):
            pass

        def apagar(self):
            pass

    for k, v in (("DISCORD_TOKEN", "x"), ("DISCORD_DUENO_ID", "1"), ("DISCORD_SERVIDOR_ID", "2")):
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(D, "crear", lambda *a: Cliente())
    monkeypatch.setattr(D, "Motor", Apagado)
    monkeypatch.setattr(D, "Adb", Apagado)
    with pytest.raises(SystemExit) as e:
        D.main()
    assert e.value.code == D.TOKEN_MALO == 3


def test_el_token_se_limpia_de_caracteres_invisibles():
    from bot.discord_bot import limpio
    assert limpio("\x16abc.DE-f.g_1\u200b\ufeff ") == "abc.DE-f.g_1"


def test_lee_las_torres_de_nivel_16():
    import numpy as np
    from clashroyalebuildabot.detectors import tower_hp_reader as L

    from juego.motor import torres_16
    torres_16()
    torres_16()                                           # repetirlo no añade otro nivel
    lector = L.TowerHPReader.__new__(L.TowerHPReader)
    lector._clock = lambda: 0.0
    lector._model = type("Red", (), {"read": lambda _, recortes: [4858.0] * 4 + [None] * (len(recortes) - 4)})()
    lector.reset()
    for _ in range(2):
        t = lector.run(np.zeros((1280, 720, 3), np.uint8))
    assert t.left_enemy_princess.hp == 4858 and t.enemy_king.hp == 7728 and t.enemy_king.level == 16


@pytest.mark.parametrize("salida, dice", [
    ("", "No veo ningún celular"),
    ("R5CT\tunauthorized\n", "Permitir depuración"),
    ("R5CT\toffline\n", "No veo ningún celular"),
])
def test_si_el_celular_no_esta_listo_lo_dice_claro(monkeypatch, salida, dice):
    from types import SimpleNamespace

    from juego import adb
    monkeypatch.setattr(adb.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout="List of devices attached\n" + salida))
    with pytest.raises(RuntimeError, match=dice):
        adb.Adb("emulator-5554", ruta="adb").comprobar()


def test_usa_el_celular_conectado_aunque_no_sea_el_de_ajustes(monkeypatch):
    from types import SimpleNamespace

    from juego import adb
    monkeypatch.setattr(adb.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout="List of devices attached\nR5CT\tdevice\n\n"))
    assert adb.Adb("emulator-5554", ruta="adb")._serial_real() == "R5CT"


def test_el_lector_de_pantalla_sirve_en_android_13(monkeypatch):
    """El celular del dueño es un TCL 40 XL con Android 13 y el framework pide 14."""
    import zipfile

    from clashroyalebuildabot import emulator, jpeg_screen
    from clashroyalebuildabot.utils.error_handling import WikifiedError

    from juego.pantalla import LECTOR, usar_lector_propio
    monkeypatch.setattr(emulator, "MIN_SDK", emulator.MIN_SDK)
    monkeypatch.setattr(jpeg_screen, "JPEG_SERVER_PATH", jpeg_screen.JPEG_SERVER_PATH)
    celular = emulator.Emulator.__new__(emulator.Emulator)
    celular._run_command = lambda orden: "33\n"
    with pytest.raises(WikifiedError):
        celular._check_android_version()
    usar_lector_propio()
    celular._check_android_version()
    assert jpeg_screen.JPEG_SERVER_PATH == str(LECTOR)
    dex = zipfile.ZipFile(LECTOR).read("classes.dex")
    assert b"setDisplayProjection" in dex and b"createVirtualDisplay" in dex
