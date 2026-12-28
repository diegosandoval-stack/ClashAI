"""Enciende y apaga el bot que juega, en un hilo aparte para que Discord siga respondiendo."""
from __future__ import annotations

import threading
import time

import numpy as np
from loguru import logger

from juego import mazo as M
from juego.grabar import Grabadora
from juego.kata import PoliticaKata
from juego.pantalla import adaptar_medidas, usar_lector_propio
from simulador.nombres import separa


TARDANZA = 0.35       # segundos: si pensar una jugada tarda más en este PC, prueba menos jugadas


def clase_bot():
    """El ``Bot`` del framework pulsa "jugar otra vez" y "OK" aunque no deba buscar rivales. Aquí, fuera de una partida no toca nada."""
    from clashroyalebuildabot.bot.bot import Bot

    class BotSinRepetir(Bot):
        def _click_screen(self, name, state=None):
            if not self.auto_start:
                return
            super()._click_screen(name, state)

    return BotSinRepetir


def torres_16():
    """La tabla del framework acaba en el nivel 15: una torre de nivel 16 intacta no se leía hasta dañarla."""
    from clashroyalebuildabot.game.game_data import TOWER_HITPOINTS as VIDA
    for torre, vida in (("princess", 4858), ("king", 7728)):      # medidas en IL_Replay
        if len(VIDA[torre]) == 15:
            VIDA[torre] += (vida,)


class Visor:
    """Recibe cada foto del bot: la pasa a la grabadora y, una vez por segundo, comprueba qué cartas hay en la mano."""

    def __init__(self, grabadora, ojo, al_cambiar, reloj=time.monotonic):
        self.grabadora, self.ojo, self.al_cambiar, self.reloj, self.ultima = grabadora, ojo, al_cambiar, reloj, -9.0

    def run(self, foto, state) -> None:
        self.grabadora.run(foto, state)
        try:
            pantalla = state.screen.name
            if pantalla == "IN_GAME":
                if self.reloj() - self.ultima >= 1:
                    self.ultima = self.reloj()
                    self.ojo.mira(foto)
            elif pantalla != "UNKNOWN":                    # en plena partida puede salir UNKNOWN un momento
                if nuevo := self.ojo.otro():
                    self.al_cambiar(nuevo)
                self.ojo.empezar()
        except Exception:                                  # mirar el mazo es una ayuda: nunca para el juego
            logger.exception("No pude mirar el mazo")


class Motor:
    def __init__(self, mazo: list[str], serial: str, ganas: float = 0.0, piensa: int = 0):
        self.poner(mazo)
        self.ojo, self.cambio, self.parando = None, None, False
        self.serial, self.ganas, self.piensa = serial, ganas, piensa
        self.bot = None
        self.hilo: threading.Thread | None = None
        self.politica: PoliticaKata | None = None
        self.error: str | None = None

    def poner(self, mazo):
        self.mazo_puesto = list(mazo)
        self.mazo, self.formas = separa(mazo)              # "cannon_ev1" es el cañón evolucionado; "musketeer_hero", el héroe

    @property
    def encendido(self) -> bool:
        return self.hilo is not None and self.hilo.is_alive()

    def encender(self, buscar_partidas: bool = False) -> None:
        """``buscar_partidas``: toca el botón Batalla solo (juega contra personas reales)."""
        if self.encendido:
            raise RuntimeError("ya está encendido")
        self.error, self.cambio, self.parando = None, None, False
        self._armar(buscar_partidas)

        def correr():
            try:
                while True:
                    self.bot.run()
                    if self.cambio is None or self.parando:
                        break
                    self.poner(self.cambio)                # entre partidas: sigue con el mazo que tiene de verdad la cuenta
                    self.cambio = None
                    self._armar(buscar_partidas)
            except Exception as e:  # que Discord pueda contar qué pasó
                self.error = f"{type(e).__name__}: {e}"

        self.hilo = threading.Thread(target=correr, daemon=True)
        self.hilo.start()

    def _mazo_nuevo(self, mazo):
        logger.info(f"La cuenta lleva otro mazo: {mazo}")
        M.guardar(mazo)
        self.cambio = mazo
        self.bot.stop()

    def _armar(self, buscar_partidas):
        from clashroyalebuildabot.actions import actions_for_deck
        from clashroyalebuildabot.config import load_config

        torres_16()
        usar_lector_propio()
        config = load_config()
        config.adb.device_serial = self.serial
        config.bot.auto_start_game = buscar_partidas
        config.bot.load_deck = False
        config.bot.log_level = "INFO"
        acciones = actions_for_deck(self.mazo)
        self.politica = PoliticaKata(self.mazo, ganas=self.ganas, piensa=self.piensa, limite=TARDANZA)
        self.politica.formas = self.formas
        grabadora = Grabadora(self.politica, self.mazo_puesto)
        self.ojo = M.OjoMazo(self.mazo_puesto)
        self.bot = clase_bot()(acciones, config, policy=grabadora, visualizer=Visor(grabadora, self.ojo, self._mazo_nuevo))
        adaptar_medidas(self.bot.state_reader)

    def apagar(self) -> None:
        self.parando = True
        if self.bot is not None:
            self.bot.stop()
        if self.hilo is not None:
            self.hilo.join(timeout=20)
        if not self.encendido:
            self.bot = None

    def ajustar(self, ganas: float) -> None:
        """0 es lo normal; más alto tira cartas más seguido."""
        self.ganas = ganas
        if self.politica is not None:
            self.politica.ajustar(ganas)

    def resumen(self) -> str:
        mazo = f"\nMazo: {', '.join(self.mazo_puesto)}."
        if not self.encendido:
            return "Apagado." + mazo + (f" Último error: {self.error}" if self.error else "")
        obs = self.bot.observation
        pantalla = obs.state.screen if obs else "iniciando"
        extra = f", elixir {obs.state.elixir}" if obs and obs.state.cards else ""
        return f"Encendido. Pantalla: {pantalla}{extra}. Cartas jugadas: {self.politica.jugadas}." + (
            f" Fallos al decidir: {self.politica.fallos['error']} ({self.politica.ultimo_error})."
            if self.politica.fallos.get("error") else "") + (
            f" Retraso de la pantalla: {np.median(self.politica.retrasos) / 20:.1f} s." if len(self.politica.retrasos) >= 3 else "") + mazo + (
            f"\nOJO: en la mano veo {', '.join(ajenas)}, que no está en ese mazo. Al acabar la partida me lo aprendo."
            if (ajenas := self.ojo.ajenas()) else "")
