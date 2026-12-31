"""Enciende y apaga el bot que juega, en un hilo aparte para que la ventana siga atendiendo a la orden de parar."""
from __future__ import annotations

import subprocess
import threading
import time

import numpy as np
from loguru import logger

from juego import emotes as E
from juego import mazo as M
from juego.grabar import Grabadora
from juego.kata import PoliticaKata, abrir
from juego.nombres import poner_nombres
from juego.pantalla import DICE, adaptar_medidas, usar_lector_propio
from juego.suelo import quitar_rojo
from juego.torres import torres_firmes
from juego.toques import preparar, usar_toques_propios
from juego.vista import Vista
from simulador.nombres import separa


ESPERA_TOQUE = 2.5    # segundos hasta dar por perdido un toque. Con 1 (el del framework) y toques lentos, el 19 % salía con otra carta
REINTENTA = 120.0     # segundos que intenta volver a ver el celular si se corta la imagen
TARDANZA = 0.35       # segundos: si pensar una jugada tarda más en este PC, prueba menos jugadas


def clase_tirada():
    from clashroyalebuildabot.bot.bot import PendingPlay

    class Tirada(PendingPlay):
        def landed(self, state) -> bool:
            """El framework se conforma con leer 1 de elixir menos, y un número mal leído basta. Aquí tiene que faltar la carta o casi todo
            su precio: si se toca otra vez antes de tiempo, en ese hueco ya hay otra carta y sale esa."""
            if len(state.cards) > self.index + 1 and (hay := state.cards[self.index + 1]) is not None and hay != self.card:
                return True
            return state.elixir <= self.elixir - max(1, self.card.cost - 1)

    return Tirada


def es_del_celular(error: Exception) -> bool:
    from clashroyalebuildabot.jpeg_screen import ScreenServerError
    from clashroyalebuildabot.utils.error_handling import WikifiedError
    return isinstance(error, (WikifiedError, ScreenServerError, OSError, EOFError, subprocess.SubprocessError))


def clase_bot():
    """El ``Bot`` del framework pulsa "Batalla", "jugar otra vez" y "OK" él solo. Aquí, fuera de una partida no toca nada: no busca rivales."""
    from clashroyalebuildabot.bot.bot import Bot

    Tirada = clase_tirada()

    class BotSinRepetir(Bot):
        cortes = ()                                        # por qué se cortó la imagen, cada vez
        emotes = None                                      # ``Emotes``, solo si juega contra el dueño
        sin_proxima, policy = False, None
        amistosa, duda_panel = False, 0.0                  # ``duda_panel``: hasta cuándo puede seguir abierto el panel de emotes

        def step(self, state):
            try:
                return super().step(state)
            except Exception as e:
                if not es_del_celular(e) or self._stop_event.is_set() or not self._reconectar(e):
                    raise
                return state

        def _reconectar(self, error) -> bool:
            """El framework se apaga al primer corte de imagen (un cable que se mueve basta). Aquí se vuelve a abrir solo el lector: cambiar
            otra vez el tamaño de la pantalla recargaría el juego en plena partida."""
            motivo = " ".join(str(error).split())[:160] + (f" [{DICE[-1]}]" if DICE else "")
            self.cortes = (*self.cortes, f"{time.strftime('%H:%M:%S')} {motivo}")
            logger.warning(f"Se cortó la imagen del celular: {motivo}. La vuelvo a abrir.")
            e, hasta = self.emulator, time.monotonic() + REINTENTA
            while not self._stop_event.is_set() and time.monotonic() < hasta:
                try:
                    if e.screen is not None:
                        e.screen.close()
                    with e._input_lock:
                        e._stop_input_shell()
                    e._last_frame = None
                    e._set_display()                       # no hace nada si sigue como estaba
                    e._start_screen()
                    preparar(e)
                    logger.info("Vuelvo a ver el celular.")
                    return True
                except Exception as otro:
                    if not es_del_celular(otro):
                        raise
                    self._stop_event.wait(1.0)
            return False

        def _click_screen(self, name, state=None):
            return

        def _handle_game_step(self, state):
            if self.emotes is None:
                return super()._handle_game_step(state)
            if self.duda_panel > time.monotonic():         # con el panel abierto, tirar una carta mandaría una frase
                if E.panel_abierto(self.visualizer.foto):
                    E.cerrar(self)
                    return
                self.duda_panel = min(self.duda_panel, time.monotonic() + 5)
            self.amistosa = self.emotes.amistosa(state)
            politica = getattr(self.policy, "politica", None)
            if hasattr(politica, "sujetar"):               # deja la carta elegida más o menos tiempo según la prisa, en toda partida
                politica.paciente = not self.sin_proxima
            super()._handle_game_step(state)
            mano = self.state_reader.card_detector
            if self.pending_play is not None:
                return
            punto = None                                   # con una carta elegida no se abre el panel
            if mano.elegida is None:
                punto = self.emotes.saluda(state) or (self.emotes.emote(state) if self.amistosa else None)
            if punto:
                self.duda_panel = float("inf")             # si se corta el cable a medias, al volver se mira
                self.duda_panel = 0.0 if E.mandar(self, punto) else time.monotonic() + 5
            elif (hueco := self.emotes.mantener(state, lambda: self._proxima(state), mano.elegida)) is not None:
                self.emulator.tap_sequence([self._get_card_centre(hueco)])
                mano.elegida = hueco
                if hasattr(politica, "sujetar"):
                    politica.sujetar(state.cards[hueco + 1].name)

        def _proxima(self, state):
            """Qué carta piensa tirar. Es un adorno: si falla, se deja de preguntar y el bot sigue jugando."""
            pregunta = getattr(getattr(self.policy, "politica", None), "proxima", None)      # CR-Kata no lo sabe decir
            if pregunta is None or self.sin_proxima:
                return None
            try:
                return pregunta(state)
            except Exception:
                self.sin_proxima = True
                logger.exception("No se pudo saber la próxima carta: no la dejo elegida")
                return None

        def _make(self, play, card, state):
            mano = self.state_reader.card_detector
            if self.amistosa and self.emotes is not None and getattr(mano, "elegida", None) is None and (g := self.emotes.gesto(state, play.hand_index)):
                self.emulator.tap_sequence([self._get_card_centre(g[0])])
                self._stop_event.wait(g[1])
            super()._make(play, card, state)
            mano.elegida = None
            self.pending_play = Tirada(**vars(self.pending_play))

    return BotSinRepetir


def quien_decide(politica) -> str:
    return {"PoliticaEspecialista": "el especialista en Hog 2.6", "PoliticaConsejo": "el consejo de siempre",
            "PoliticaMastermind": "Mastermind solo", "PoliticaKata": "CR-Kata"}.get(type(politica).__name__, type(politica).__name__)


def torres_16():
    """La tabla del framework acaba en el nivel 15: una torre de nivel 16 intacta no se leía hasta dañarla."""
    from clashroyalebuildabot.game.game_data import TOWER_HITPOINTS as VIDA
    for torre, vida in (("princess", 4858), ("king", 7728)):      # medidas en IL_Replay
        if len(VIDA[torre]) == 15:
            VIDA[torre] += (vida,)


class Motor:
    def __init__(self, mazo: list[str], serial: str, ganas: float = 0.0, piensa: int = 0, cerebro: str = "kata", vista: bool = False,
                 emotes: bool = False, foto_por_pedido: bool = False, fijo: bool = False, visor: bool = True):
        """``fijo``: el mazo es ese seguro (``jugar hog``): se sabe desde el principio y no se aprende de la mano."""
        self.fijo, self.mano = fijo, None
        self.poner(mazo)
        self.foto_por_pedido = foto_por_pedido             # que el celular copie la pantalla solo cuando se pide (calienta menos)
        self.vistas: list[str] = []                        # las cartas ya conocidas de esta partida
        self.serial, self.ganas, self.piensa, self.cerebro = serial, ganas, piensa, cerebro
        self.vista = vista                                 # dibujar la partida en la ventana
        self.visor = visor                                 # el segundo visor, si está bajado
        self.emotes = emotes                               # buena suerte en todas; emotes y gestos, solo contra el dueño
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

    def encender(self) -> None:
        """Juega la partida que empiece el dueño. No busca rivales."""
        if self.encendido:
            raise RuntimeError("ya está encendido")
        self.error = None
        self._armar()

        def correr():
            try:
                self.bot.run()
            except Exception as e:  # para contar qué pasó al parar
                self.error = f"{type(e).__name__}: {e}"

        self.hilo = threading.Thread(target=correr, daemon=True)
        self.hilo.start()

    def _sabe(self, cartas):
        self.vistas = [c.name for c in cartas]
        if not self.fijo and len(cartas) == 8 and set(self.vistas) != set(self.mazo):
            formas = {c.removesuffix("_ev1").removesuffix("_hero"): c for c in self.mazo_puesto}
            self.poner([formas.get(c, c) for c in self.vistas])
            M.guardar(self.mazo_puesto)

    def _armar(self):
        from clashroyalebuildabot.actions import actions_for_deck
        from clashroyalebuildabot.config import load_config

        torres_16()
        usar_lector_propio(self.foto_por_pedido)
        usar_toques_propios()
        config = load_config()
        config.adb.device_serial = self.serial
        config.bot.auto_start_game = False
        config.bot.load_deck = False
        config.ingame.play_action = ESPERA_TOQUE
        config.bot.log_level = "INFO"
        acciones = actions_for_deck(self.mazo)
        self.politica = abrir(self.cerebro, self.mazo, ganas=self.ganas, piensa=self.piensa, limite=TARDANZA, futuro=-1)
        self.politica.formas = self.formas
        grabadora = Grabadora(self.politica, self.mazo_puesto, vista=Vista() if self.vista else None)
        self.bot = clase_bot()(acciones, config, policy=grabadora, visualizer=grabadora)
        self.bot.emotes = E.Emotes() if self.emotes else None
        adaptar_medidas(self.bot.state_reader)
        poner_nombres(self.bot.state_reader, self.visor)
        torres_firmes(self.bot.state_reader)
        self.mano = M.leer_mano_libre(self.bot.state_reader, self._sabe, self.mazo if self.fijo else ())
        quitar_rojo(self.bot.state_reader)
        preparar(self.bot.emulator)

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
        mazo = (f"\nCartas de esta partida: {', '.join(self.vistas)}." if self.vistas else
                f"\nÚltimo mazo: {', '.join(self.mazo_puesto)}. En cada partida mira la mano y usa las cartas que le toquen.")
        if not self.encendido:
            return "Apagado." + mazo + (f" Último error: {self.error}" if self.error else "")
        obs = self.bot.observation
        pantalla = obs.state.screen if obs else "iniciando"
        extra = f", elixir {obs.state.elixir}" if obs and obs.state.cards else ""
        return f"Encendido. Pantalla: {pantalla}{extra}. Cartas jugadas: {self.politica.jugadas}." + (
            " Deciden tres cerebros." if getattr(self.politica, "mas", ()) else "") + (
            f" Juega {quien_decide(self.politica)}.") + (
            f" OJO: en la mano se vieron cartas que no son de este mazo: {', '.join(sorted(self.mano.ajenas))}." if getattr(self.mano, "ajenas", None) else "") + (
            f" Fallos al decidir: {self.politica.fallos['error']} ({self.politica.ultimo_error})."
            if self.politica.fallos.get("error") else "") + (
            f" Retraso de la pantalla: {np.median(self.politica.retrasos) / 20:.1f} s." if len(self.politica.retrasos) >= 3 else "") + (
            f" La imagen se cortó {len(c)} veces y volvió (la última: {c[-1]})." if (c := getattr(self.bot, "cortes", ())) else "") + (
            f" Cada jugada tarda {np.median(ms) / 1000:.2f} s en tocar." if (ms := getattr(getattr(self.bot, "emulator", None), "toques_ms", None)) else "") + mazo
