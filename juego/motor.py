"""Enciende y apaga el bot que juega, en un hilo aparte para que Discord siga respondiendo."""
from __future__ import annotations

import threading

from juego.grabar import Grabadora
from juego.kata import PoliticaKata


TARDANZA = 0.35       # segundos: si pensar una jugada tarda más en este PC, prueba menos jugadas


def clase_bot():
    """El ``Bot`` del framework pulsa "jugar otra vez" al terminar aunque no deba buscar rivales. Aquí no."""
    from clashroyalebuildabot.bot.bot import Bot
    from clashroyalebuildabot.game import ScreenName

    class BotSinRepetir(Bot):
        def _click_screen(self, name, state=None):
            if name == ScreenName.END_OF_GAME and not self.auto_start:
                return
            super()._click_screen(name, state)

    return BotSinRepetir


def torres_16():
    """La tabla del framework acaba en el nivel 15: una torre de nivel 16 intacta no se leía hasta dañarla."""
    from clashroyalebuildabot.game.game_data import TOWER_HITPOINTS as VIDA
    for torre, vida in (("princess", 4858), ("king", 7728)):      # medidas en IL_Replay
        if len(VIDA[torre]) == 15:
            VIDA[torre] += (vida,)


class Motor:
    def __init__(self, mazo: list[str], serial: str, ganas: float = 0.0, piensa: int = 0):
        from simulador.nombres import separa
        self.mazo_puesto = list(mazo)
        self.mazo, self.formas = separa(mazo)              # "cannon_ev1" es el cañón evolucionado; "musketeer_hero", el héroe
        self.serial, self.ganas, self.piensa = serial, ganas, piensa
        self.bot = None
        self.hilo: threading.Thread | None = None
        self.politica: PoliticaKata | None = None
        self.error: str | None = None

    @property
    def encendido(self) -> bool:
        return self.hilo is not None and self.hilo.is_alive()

    def encender(self, buscar_partidas: bool = False) -> None:
        """``buscar_partidas``: toca el botón Batalla solo (juega contra personas reales)."""
        if self.encendido:
            raise RuntimeError("ya está encendido")
        from clashroyalebuildabot.actions import actions_for_deck
        from clashroyalebuildabot.config import load_config

        torres_16()
        config = load_config()
        config.adb.device_serial = self.serial
        config.bot.auto_start_game = buscar_partidas
        config.bot.load_deck = False
        config.bot.log_level = "INFO"
        acciones = actions_for_deck(self.mazo)
        self.politica = PoliticaKata(self.mazo, ganas=self.ganas, piensa=self.piensa, limite=TARDANZA)
        self.politica.formas = self.formas
        grabadora = Grabadora(self.politica, self.mazo_puesto)
        self.bot = clase_bot()(acciones, config, policy=grabadora, visualizer=grabadora)
        self.error = None

        def correr():
            try:
                self.bot.run()
            except Exception as e:  # que Discord pueda contar qué pasó
                self.error = f"{type(e).__name__}: {e}"

        self.hilo = threading.Thread(target=correr, daemon=True)
        self.hilo.start()

    def apagar(self) -> None:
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
        if not self.encendido:
            return "Apagado." + (f" Último error: {self.error}" if self.error else "")
        obs = self.bot.observation
        pantalla = obs.state.screen if obs else "iniciando"
        extra = f", elixir {obs.state.elixir}" if obs and obs.state.cards else ""
        return f"Encendido. Pantalla: {pantalla}{extra}. Cartas jugadas: {self.politica.jugadas}." + (
            f" Fallos al decidir: {self.politica.fallos['error']} ({self.politica.ultimo_error})."
            if self.politica.fallos.get("error") else "")
