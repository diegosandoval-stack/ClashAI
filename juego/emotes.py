"""Emotes y gestos, que pidió el dueño (28-12-2026). En todas las partidas, buena suerte al empezar y "Good game!" al acabar. Lo demás, solo en las amistosas contra él:
con desconocidos sería hacer pasar al bot por persona.

El panel de emotes tapa la mano: una carta tirada con él abierto mandaría una frase. Por eso se abre, se toca y se comprueba que se cerró
sin jugar entre medias, y solo cuando no hay prisa. Sitios medidos en el TCL, en puntos de 720x1280.
"""
from __future__ import annotations

import random
import time

import numpy as np

BOTON = 77, 1097                                           # abre el panel, y con él abierto lo cierra
SUERTE, BIEN, VAYA, GRACIAS, BUENA = (238, 1111), (423, 1111), (607, 1111), (238, 1177), (423, 1177)
PULGAR, RISA = (191, 965), (563, 965)
AMABLES = BIEN, VAYA, GRACIAS, PULGAR, PULGAR
NIVEL = 11                                                 # el de las seis torres en una amistosa
SEGURO = 3.0          # segundos seguidos viéndolas así
CADA = 40.0, 80.0     # segundos entre emotes
BURLA = 0.12          # de los que tocan yendo por delante; como mucho una por partida
GESTO = 0.4           # de las jugadas sin nadie en mi lado, cuántas tocan antes otra carta
PIENSA = 0.5          # segundos entre una vez y otra que mira qué carta piensa tirar
CAMBIA = 1.5          # segundos que deja elegida una carta, como poco, antes de cambiar de idea
DUDA = 0.1, 0.35      # segundos que la deja elegida
PANEL = 1.5           # segundos que se espera a que se abra o se cierre
RIVALES = "left_enemy_princess", "right_enemy_princess", "enemy_king"
MIAS = "left_ally_princess", "right_ally_princess", "ally_king"


def panel_abierto(foto) -> bool:
    """Abierto, el bocadillo blanco del botón desaparece y sale otro más arriba, el de callar."""
    def blanco(x0, y0, x1, y1):
        return (np.asarray(foto)[y0:y1, x0:x1, :3].min(axis=2) > 215).mean()
    return bool(blanco(20, 503, 58, 526) > 0.35 and blanco(20, 545, 58, 568) < 0.15)


class Emotes:
    """Decide cuándo toca un emote o un gesto. No toca la pantalla: eso es ``mandar`` y ``BotSinRepetir``."""

    def __init__(self, azar=None, reloj=time.monotonic):
        self.azar, self.reloj = azar or random.Random(), reloj
        self.nueva()

    def nueva(self):
        self.desde = self.queda = self.toca = None
        self.piensa = 0.0
        self.caidas, self.saludo, self.despedida, self.burla = 0, False, False, False

    def amistosa(self, s) -> bool:
        """Hay que llamarla en cada mirada: cuenta cuánto llevan las torres a nivel 11 y nota si empieza otra partida."""
        ahora, t = self.reloj(), s.timer.time_left
        if t is not None:
            if self.queda is not None and t > self.queda + 20 and not s.timer.overtime and t > 125:      # la prórroga empieza en 2:00
                self.nueva()
            self.queda = t
        if any(getattr(s.towers, n).level != NIVEL for n in RIVALES + MIAS):
            self.desde = None
            return False
        if self.desde is None:
            self.desde = ahora
        return ahora - self.desde >= SEGURO

    @staticmethod
    def despejado(s) -> bool:
        """Nadie del rival en mi lado ni llegando al puente."""
        return all(d.position.tile_y > 18 for d in s.enemies)

    def saluda(self, s):
        """``SUERTE`` una vez por partida, pasada la animación del principio, y ``BUENA`` en los últimos segundos; si no, ``None``."""
        t = s.timer.time_left
        if t is not None and not self.despedida and t <= 6 and s.elixir <= 3 and self.despejado(s):
            def caidas(nombres):
                return sum(getattr(s.towers, n).hp == 0 for n in nombres)
            if s.timer.overtime or caidas(RIVALES) != caidas(MIAS):          # empatados, viene la prórroga
                self.despedida = True
                return BUENA
        if self.saludo or t is None or s.timer.overtime or not 150 <= t <= 174 or not self.despejado(s):
            return None
        if s.elixir > (8 if t >= 170 else 3):              # está a punto de tirar la primera carta: después de ella
            return None
        self.saludo = True
        return SUERTE

    def tranquilo(self, s) -> bool:
        """Despejado, y mis torres no van peor que las suyas."""
        def torres(nombres):
            v = [getattr(s.towers, n).hp for n in nombres]
            return sum(h > 0 for h in v), sum(h for h in v if h != float("inf"))
        (mias, mi_vida), (suyas, su_vida) = torres(MIAS), torres(RIVALES)
        return self.despejado(s) and (mias, mi_vida) >= (suyas, su_vida * 0.9)

    def emote(self, s):
        """En una amistosa, el punto que hay que tocar, o ``None``."""
        ahora, t = self.reloj(), s.timer.time_left
        caidas = sum(getattr(s.towers, n).hp == 0 for n in RIVALES)
        if self.toca is None:
            self.toca = ahora + self.azar.uniform(*CADA)
        if caidas > self.caidas:                           # le acaba de tumbar una torre
            self.toca = min(self.toca, ahora + self.azar.uniform(2, 5))
        self.caidas = caidas
        if t is None or not self.tranquilo(s):
            return None
        if s.elixir > 3:                                   # podría querer tirar algo
            return None
        gana = caidas > sum(getattr(s.towers, n).hp == 0 for n in MIAS)
        if not self.despedida and t <= 6 and gana:
            self.despedida = True
            return BUENA
        if ahora < self.toca or t <= 10:
            return None
        self.toca = ahora + self.azar.uniform(*CADA)
        if gana and not self.burla and self.azar.random() < BURLA:
            self.burla = True
            return RISA
        return self.azar.choice(AMABLES)

    def mantener(self, s, proxima, elegida=None):
        """El hueco de la carta que piensa tirar, para dejarla elegida desde ya; o ``None``. ``proxima()`` dice cuál es y ``elegida``, la que
        ya lo está. No retrasa nada: cuando toca tirar se tira igual, sea esa u otra (tocar otra vez la elegida no la suelta)."""
        ahora, t = self.reloj(), s.timer.time_left
        if ahora < self.piensa:
            return None
        # Con una carta elegida no se abren los emotes: si hay uno pendiente, va antes.
        if elegida is None and self.despejado(s) and (
                (not self.saludo and t is not None and not s.timer.overtime and 150 <= t <= 178)
                or (self.toca is not None and ahora >= self.toca and s.elixir <= 3 and self.tranquilo(s))):
            return None
        self.piensa = ahora + PIENSA
        hueco = proxima()
        if hueco is None or hueco == elegida:
            return None
        self.piensa = ahora + CAMBIA
        return hueco

    def gesto(self, s, hueco: int):
        """Otro hueco de la mano que tocar antes de tirar la carta, y cuánto dejarlo elegido; o ``None``."""
        otros = [i for i in range(4) if i != hueco and len(s.cards) > i + 1 and s.cards[i + 1] is not None]
        if not otros or any(d.position.tile_y <= 15 for d in s.enemies) or self.azar.random() >= GESTO:
            return None
        return self.azar.choice(otros), self.azar.uniform(*DUDA)


def _espera(bot, abierto: bool) -> bool:
    hasta = time.monotonic() + PANEL
    while time.monotonic() < hasta and not bot._stop_event.wait(0.05):
        foto = bot.emulator.take_screenshot()
        if foto is not None and panel_abierto(foto) == abierto:
            return True
    return False


def mandar(bot, punto) -> bool:
    """Abre el panel, toca y no vuelve hasta verlo cerrado. Si algo no sale como se espera, lo cierra sin tocar nada más."""
    bot.emulator.tap_sequence([BOTON])
    if _espera(bot, True):
        bot.emulator.tap_sequence([punto])
        if _espera(bot, False):
            return True
        cerrar(bot)
    return False


def cerrar(bot) -> bool:
    bot.emulator.tap_sequence([BOTON])
    return _espera(bot, False)
