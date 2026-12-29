"""Emotes y gestos: cuándo sí, cuándo nunca, y que no se quede el panel abierto encima de las cartas."""
import random
import threading
from types import SimpleNamespace as N

import numpy as np
import pytest

from juego import emotes as E

LLENA = float("inf")


def foto(abierto):
    f = np.full((652, 368, 3), (40, 110, 60), np.uint8)
    f[503:526, 20:58] = 255 if abierto else 60
    f[545:568, 20:58] = (10, 90, 170) if abierto else 255
    return f


def estado(queda=100, elixir=2, nivel=11, enemigos=(), mia=3000.0, suya=3000.0, extra=False):
    torres = {n: N(hp=mia, level=nivel) for n in E.MIAS} | {n: N(hp=suya, level=nivel) for n in E.RIVALES}
    return N(timer=N(time_left=queda, overtime=extra), elixir=elixir, towers=N(**torres), cards=["sig", "a", "b", "c", "d"],
             enemies=[N(position=N(tile_x=3, tile_y=y)) for y in enemigos])


class Reloj:
    t = 0.0

    def __call__(self):
        return self.t


def juega(e, reloj, segundos, **k):
    """Lo que manda mirando dos veces por segundo."""
    salen = []
    for _ in range(int(segundos * 2)):
        s = estado(**k)
        amiga = e.amistosa(s)                              # como en el motor
        if p := e.saluda(s) or (amiga and e.emote(s)):
            salen.append(p)
        reloj.t += 0.5
    return salen


@pytest.fixture
def e():
    reloj = Reloj()
    x = E.Emotes(random.Random(1), reloj)
    x.r = reloj
    return x


def test_a_un_desconocido_solo_le_desea_suerte(e):
    assert juega(e, e.r, 600, nivel=5, queda=173, elixir=6) == [E.SUERTE] and juega(e, e.r, 600, nivel=5) == []
    e.nueva()
    assert juega(e, e.r, 5, nivel=5, queda=160, elixir=2, mia=1750.0, suya=2184.0) == [E.SUERTE]      # aunque me saque nivel
    e.nueva()
    assert juega(e, e.r, 5, nivel=5, queda=160, elixir=2, enemigos=[12]) == []
    mezcla = estado()
    mezcla.towers.left_enemy_princess.level = 12
    assert not e.amistosa(mezcla)


def test_se_despide_de_todos_una_vez_si_la_partida_se_acaba(e):
    def fin(**k):
        s = estado(nivel=5, queda=5, **k)
        s.towers.left_enemy_princess.hp = 0.0
        return s
    assert e.saluda(estado(nivel=5, queda=5)) is None      # empatados: viene la prórroga
    assert e.saluda(fin(enemigos=[9])) is None and e.saluda(fin(elixir=8)) is None
    assert e.saluda(fin()) == E.BUENA and e.saluda(fin()) is None
    e.nueva()
    assert e.saluda(estado(nivel=5, queda=5, extra=True)) == E.BUENA


def test_saluda_una_vez_y_no_al_ir_a_tirar_la_primera(e):
    assert juega(e, e.r, 10, queda=173, elixir=6) == [E.SUERTE]
    e.nueva()
    assert juega(e, e.r, 10, queda=177, elixir=6) == []    # aún se ve la animación
    assert juega(e, e.r, 10, queda=172, elixir=9) == []
    assert juega(e, e.r, 5, queda=165, elixir=2) == [E.SUERTE]            # después de tirarla


def test_en_apuros_nada(e):
    assert juega(e, e.r, 600, enemigos=[10]) == []         # hay alguien en mi lado
    assert juega(e, e.r, 600, mia=1000.0) == []            # va perdiendo
    assert juega(e, e.r, 600, elixir=7) == []              # podría querer tirar


def test_se_burla_siempre_que_va_ganando(e):
    salen = juega(e, e.r, 600)
    assert 7 <= len(salen) <= 15 and E.RISA not in salen   # empatados no se burla
    e.nueva()
    s = estado()
    s.towers.left_enemy_princess.hp = 0.0
    total, burlas = 0, 0
    for _ in range(16000):
        if e.amistosa(s) and (p := e.emote(s)):
            total += 1
            burlas += p == E.RISA
        e.r.t += 0.5
    assert total >= 5 and burlas == total                  # cada emote que toca, mientras va ganando, es burla


def test_otra_partida_vuelve_a_saludar_y_la_prorroga_no(e):
    juega(e, e.r, 10, queda=173, elixir=6)
    juega(e, e.r, 5, queda=1)
    assert E.SUERTE not in juega(e, e.r, 5, queda=120, extra=True) and e.saludo
    assert juega(e, e.r, 10, queda=173, elixir=6) == [E.SUERTE]


def test_el_gesto_es_con_otra_carta_y_nunca_con_prisa(e):
    salen = [g for _ in range(300) if (g := e.gesto(estado(), 2))]
    assert 80 < len(salen) < 160 and {g[0] for g in salen} == {0, 1, 3} and all(g[1] <= 0.45 for g in salen)
    assert not any(e.gesto(estado(enemigos=[12]), 2) for _ in range(300))


class Celular:
    """Con el panel abierto, tocar una frase la manda y lo cierra; tocar el botón lo cierra."""

    def __init__(self, sordo=0, no_cierra=False):
        self.abierto, self.mandados, self.sordo, self.no_cierra = False, [], sordo, no_cierra

    def take_screenshot(self):
        return foto(self.abierto)

    def tap_sequence(self, puntos):
        for p in puntos:
            if self.sordo:
                self.sordo -= 1
            elif p == E.BOTON:
                self.abierto = not self.abierto
            elif self.abierto:
                self.mandados.append(p)
                self.abierto = self.no_cierra


@pytest.mark.parametrize("celular, manda, bien", [
    (Celular(), [E.SUERTE], True), (Celular(sordo=1), [], False), (Celular(no_cierra=True), [E.SUERTE], False)])
def test_el_panel_nunca_se_queda_abierto(celular, manda, bien, monkeypatch):
    monkeypatch.setattr(E, "PANEL", 0.2)
    bot = N(emulator=celular, _stop_event=threading.Event())
    assert E.mandar(bot, E.SUERTE) is bien
    assert celular.mandados == manda and not celular.abierto


@pytest.fixture
def bot(monkeypatch):
    """El bot de verdad, sin encenderlo: decide lo que diga ``bot.jugada``."""
    from clashroyalebuildabot.bot.bot import Bot
    from juego.motor import clase_bot
    b = object.__new__(clase_bot())
    b.emulator, b.toques = Celular(), []
    toca = b.emulator.tap_sequence
    b.emulator.tap_sequence = lambda p: (b.toques.append(list(p)), toca(p))
    b._stop_event, b.pending_play, b.auto_start, b.play_action_delay = threading.Event(), None, False, 1.0
    b.visualizer = N(foto=foto(False))
    b.jugada = None
    b.emotes = N(amistosa=lambda s: True, saluda=lambda s: None, emote=lambda s: E.PULGAR, gesto=lambda s, h: (0, 0.0), mantener=lambda s, proxima, elegida=None: None)
    b.state_reader = N(card_detector=N(elegida=None))
    monkeypatch.setattr(Bot, "_handle_game_step", lambda self, s: self.jugada and self._make(self.jugada, "carta", s))
    return b


def test_el_bot_manda_el_emote_solo_en_amistosas(bot):
    bot._handle_game_step(estado())
    assert bot.emulator.mandados == [E.PULGAR] and bot.duda_panel == 0
    for cambia in ({"auto_start": True}, {"emotes": None}, {"emotes": N(amistosa=lambda s: False, saluda=lambda s: None, mantener=lambda *a: None)}):
        bot.toques.clear()
        bot.auto_start, bot.emotes = False, bot.emotes
        for k, v in cambia.items():
            setattr(bot, k, v)
        bot._handle_game_step(estado())
        assert bot.toques == []


def test_con_batalla_saluda_pero_sin_gestos(bot):
    from clashroyalebuildabot.bot.plays import Play
    bot.auto_start, bot.emotes.saluda = True, lambda s: E.SUERTE
    bot._handle_game_step(estado())
    assert bot.emulator.mandados == [E.SUERTE]
    bot.toques.clear()
    bot.jugada = Play(hand_index=2, tile_x=3, tile_y=10)
    bot._handle_game_step(estado())
    assert bot.toques == [[bot._get_card_centre(2), bot._get_tile_centre(3, 10)]]


def test_el_gesto_va_antes_y_la_carta_sale_igual(bot):
    from clashroyalebuildabot.bot.plays import Play
    bot.jugada = Play(hand_index=2, tile_x=3, tile_y=10)
    bot._handle_game_step(estado())
    otra, tirada = bot.toques                              # sin emote: espera a que salga la carta
    assert otra == [bot._get_card_centre(0)] and tirada == [bot._get_card_centre(2), bot._get_tile_centre(3, 10)]


def test_deja_elegida_la_carta_que_piensa_tirar_y_no_cambia_sin_parar(e):
    e.saludo = True
    ideas, preguntas, toques, elegida = iter([None, 1, 1, 2, *[2] * 90]), [], [], None
    for _ in range(80):                                    # 8 segundos a diez miradas por segundo
        h = e.mantener(estado(enemigos=[12]), lambda: preguntas.append(e.r.t) or next(ideas), elegida)
        if h is not None:
            toques.append((round(e.r.t, 1), h))
            elegida = h
        e.r.t += 0.1
    assert [h for _, h in toques] == [1, 2] and toques[1][0] - toques[0][0] >= E.CAMBIA
    assert len(preguntas) <= 17                            # pensar cuesta: dos veces por segundo


def test_el_saludo_y_los_emotes_van_antes_que_mantener(e):
    assert e.mantener(estado(queda=172), lambda: 1) is None      # todavía no ha saludado
    e.saludo = True
    assert e.mantener(estado(queda=172), lambda: 1) == 1
    e.r.t, e.toca = 50.0, 40.0
    assert e.mantener(estado(), lambda: 1) is None and e.mantener(estado(elixir=7), lambda: 1) == 1


def test_la_carta_mantenida_no_estorba_a_la_siguiente(bot):
    from clashroyalebuildabot.bot.plays import Play
    mano = bot.state_reader.card_detector
    bot.emotes.emote, bot.emotes.mantener = lambda s: None, lambda s, proxima, elegida=None: None if elegida == 1 else 1
    bot._handle_game_step(estado())
    bot._handle_game_step(estado())                        # ya elegida: no la toca otra vez ni manda emotes
    assert bot.toques == [[bot._get_card_centre(1)]] and mano.elegida == 1
    bot.jugada = Play(hand_index=2, tile_x=3, tile_y=10)
    bot._handle_game_step(estado())
    assert bot.toques[1:] == [[bot._get_card_centre(2), bot._get_tile_centre(3, 10)]] and mano.elegida is None


def test_mantener_funciona_en_toda_partida_y_si_falla_sigue_jugando(bot):
    bot.emotes = E.Emotes(random.Random(1))
    bot.emotes.saludo, bot.emotes.emote, bot.emotes.amistosa = True, lambda s: None, lambda s: False
    bot.policy = N(politica=N(proxima=lambda s: 3))
    bot.auto_start = True                                  # también con /batalla: el rival no ve la carta elegida
    bot._handle_game_step(estado())
    assert bot.toques == [[bot._get_card_centre(3)]]
    bot.toques.clear()
    bot.state_reader.card_detector.elegida, bot.emotes.piensa = None, 0.0
    bot.policy.politica.proxima = lambda s: 1 / 0
    bot._handle_game_step(estado())
    assert bot.toques == [] and bot.sin_proxima


def test_espera_con_la_carta_en_toda_partida(bot):
    dichas = []
    bot.emotes = E.Emotes(random.Random(1))
    bot.emotes.saludo, bot.emotes.emote, bot.emotes.amistosa = True, lambda s: None, lambda s: False
    p = N(proxima=lambda s: 2, sujetar=dichas.append, paciente=None)
    bot.policy, bot.auto_start = N(politica=p), True
    s = estado()
    s.cards = [None, *(N(name=n) for n in "abcd")]
    bot._handle_game_step(s)
    assert p.paciente is True and dichas == ["c"]           # también con /batalla
    bot.auto_start = False
    bot.toques.clear()
    bot.state_reader.card_detector.elegida = None
    bot._handle_game_step(s)
    assert p.paciente is True


def test_si_el_panel_quedo_abierto_no_tira_nada_hasta_cerrarlo(bot):
    bot.duda_panel, bot.emulator.abierto, bot.jugada = float("inf"), True, "no se debe tirar"
    bot.visualizer.foto = foto(True)
    bot._handle_game_step(estado())
    assert bot.toques == [[E.BOTON]] and not bot.emulator.abierto and not bot.emulator.mandados
