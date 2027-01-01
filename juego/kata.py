"""El bot con el cerebro de CR-Kata-v2 (github.com/chen-006/CR-Kata-v2, licencia MIT; su simulador, Apache-2.0).

Su red necesita datos que la pantalla no da: vida de cada tropa, proyectiles, hacia dónde va cada una. Por eso se lleva en
paralelo una partida en su simulador, el ESPEJO (``espejo/``): se le meten mis jugadas y las que se ven del rival, y se
corrige con lo que se ve. La red mira el espejo.

``KATA`` es la carpeta de CR-Kata-v2, con sus redes en ``weights/``. En el PC es ``kata/``, que trae solo lo que hace falta; la red
(75 MB) la baja el instalador.
"""
from __future__ import annotations

import ctypes as C
import contextlib
import dataclasses
import functools
import importlib
import json
import os
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
from clashroyalebuildabot.bot.plays import Play, tiles_for
from clashroyalebuildabot.game import game_data
from clashroyalebuildabot.game.cards import Cards
from loguru import logger

from cerebro import features as F
from cerebro import tablero as T
from juego.defensa import Defensa
from juego.rastro import Rastro
from juego.bola import Bola
from juego import habilidad as H
from juego.remate import Remate
from juego.suelo_hechizos import Suelo
from juego.politica import CON_COPIAS, CRIAS, FAMILIA, MEMORIA_OCULTA, MITAD, GRUPOS, LANZAS, PADRES, PANDILLA, TROPA_A_CARTA, PoliticaCerebro, carta_de_grupo

RAIZ = Path(__file__).resolve().parents[1]
_NUBE = Path("/home/user/chen-006/cr-kata-v2")
KATA = Path(os.environ.get("KATA") or (_NUBE if _NUBE.exists() else RAIZ / "kata"))
BIBLIOTECA = RAIZ / "espejo" / ("espejo.dll" if sys.platform == "win32" else "libespejo.so")
VALORADOR = KATA / "weights" / "actor_u008100.npz"
TICKS_S = 20
MIA_VIVE = 45 * TICKS_S                                    # una tropa mía vista más tarde que esto desde que se tiró su carta no es ella
HECHIZOS, TOPE = 0.0, 10.0   # elixir por segundo que el rival gasta en hechizos, que no se ven, y lo más que se le supone
SEGURA = 1.6          # segundos con un nombre para no darlo ya por error: aquella murió y esta es otra que pasaba por allí
FIADO = 1.0           # elixir de más que se le consiente al rival: el reloj va por segundos
PACIENCIA = 4         # miradas sin ver una tropa hasta borrarla del espejo: el detector pierde tropas a ratos
_PI, _PU, _PF = C.POINTER(C.c_int), C.POINTER(C.c_uint32), C.POINTER(C.c_float)


MAX_ADELANTO, SIN_RESPUESTA = 12, 30     # ticks: lo más que se adelanta con futuro=-1, y cuándo se deja de esperar respuesta
ESPERA_TIRADA = 12    # ticks que se espera, como mucho, a que la imagen muestre que gasté el elixir
EMPERATRIZ, MONTADA = F.carta_id("spirit_empress"), "spirit_empress_mounted"   # con 6 de elixir vuela; con 3, a pie
IGUALES = {"phoenix_large": "phoenix_small"}         # el Fénix entero y el que renace son la misma tropa para el simulador
BAJO_TIERRA = {"goblindrill", "miner"}
NOMBRE_TROPA = {i: n for n, i in T.TIPOS.items()}


def _sueltas() -> set[int]:
    """Tropas cuya carta saca una sola: dos a la vista son dos cartas."""
    una = set()
    for tropa, cid in TROPA_A_CARTA.items():
        c = game_data.data()["cards"].get(F.NOMBRES[cid - 1])
        if c and [q.get("count") or 1 for q in c.get("summons") or []] == [1]:
            una |= {i for i, n in NOMBRE_TROPA.items() if F.normal(n) == tropa}
    return una


SUELTAS = _sueltas()


def _p(a, tipo):
    return a.ctypes.data_as(tipo)


class Tablas:
    """Datos de cartas del simulador de CR-Kata y cómo se llaman aquí. Una por proceso."""

    def __init__(self):
        lib = self.lib = C.CDLL(str(BIBLIOTECA))
        for nombre, sale, *entra in (
                ("crsim_v2_tables_load", C.c_void_p, C.c_char_p, _PI, _PI, _PI),
                ("espejo_crear", C.c_void_p, C.c_void_p), ("espejo_libre", None, C.c_void_p),
                ("espejo_inicio", C.c_int, C.c_void_p, _PI, _PI, _PF), ("espejo_tick", C.c_int, C.c_void_p),
                ("espejo_acabada", C.c_int, C.c_void_p), ("espejo_avanza", C.c_int, C.c_void_p, C.c_int, C.c_int, _PI, _PI, C.c_void_p),
                ("espejo_mano", C.c_int, C.c_void_p, _PI, C.c_int, C.c_int),
                ("espejo_mi_carta", C.c_int, C.c_void_p, C.c_int, C.c_int),
                ("espejo_mia", C.c_int, C.c_void_p, C.c_int, C.c_int),
                ("espejo_rival", C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int),
                ("espejo_mia_vista", C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int),
                ("espejo_alinear", None, C.c_void_p, C.c_int, _PI, _PI, C.c_int, _PI),
                ("espejo_torres", None, C.c_void_p, _PF), ("espejo_ver", C.c_int, C.c_void_p, _PU, _PU),
                ("espejo_del_rival", C.c_int, C.c_void_p, _PI),
                ("espejo_cuentas", None, C.c_void_p, _PI), ("espejo_tropas", C.c_int, C.c_void_p),
                ("espejo_nombre", C.c_int, C.c_void_p, C.c_int, C.c_char_p, C.c_int),
                ("espejo_v4", None, C.c_void_p, C.POINTER(_PI), C.c_int, C.c_float, C.c_int, _PI, C.c_void_p, _PI),
                ("espejo_salta", C.c_int, C.c_void_p, C.c_int), ("espejo_vuelve", None, C.c_void_p),
                ("espejo_gasta", None, C.c_void_p, C.c_int, C.c_int),
                ("espejo_olvida", C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int, _PI),
                ("espejo_prueba", C.c_int, C.c_void_p, C.POINTER(_PI), C.c_int, C.c_float, C.c_int, C.c_int, C.c_int, C.c_int, _PU, _PI, C.c_void_p),
                ("espejo_mi_mano", None, C.c_void_p, _PI),
                ("espejo_filas", C.c_int, C.c_void_p, C.c_int),
                ("espejo_fila", C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_char_p, C.c_int),
                ("espejo_lista", C.c_int, C.c_void_p, _PI, C.c_int),
                ("crsearch_revealed", C.c_int, C.c_void_p),
                ("crsearch_expand_v3", C.c_int, C.c_void_p, C.c_int, _PI, _PU, _PI, C.c_int, _PU, _PI, C.c_int)):
            fn = getattr(lib, nombre, None)
            if fn is None and nombre in ("espejo_prueba", "espejo_salta", "espejo_vuelve", "espejo_olvida", "espejo_gasta"):      # biblioteca anterior al 30-12-2026
                continue
            fn.restype, fn.argtypes = sale, entra
        v = json.loads((KATA / "runtime" / "card_vocab_v4.json").read_text(encoding="utf-8"))
        self.ptr = lib.crsim_v2_tables_load(
            str(KATA / "sim" / "build" / f"tables_{v['table_version']}.bin").encode(),
            (C.c_int * 256)(*v["v2_card_to_table_card"]), (C.c_int * 35)(*v["v2_ability_to_table"]),
            (C.c_int * 4)(*v["v2_tower_to_support"]))
        if not self.ptr:
            raise RuntimeError("no se pudieron abrir las tablas de CR-Kata")
        # carta: mi número <-> el suyo
        from simulador.nombres import CARTA_A_MOTOR, MOTOR_A_TROPA, tropa_base
        self.carta = {}
        for nombre, c in game_data.data()["cards"].items():
            suya = v["name_to_v2_card"].get(CARTA_A_MOTOR.get(nombre, c.get("game_name")))
            if suya and suya <= 124 and F.carta_id(nombre):
                self.carta[F.carta_id(nombre)] = suya
        self.carta_mia = {s: m for m, s in self.carta.items()}
        # tropa: la suya -> la clase con la que la reconoce la visión
        por_motor = {u["game_name"]: n for n, u in game_data.data()["units"].items() if u["game_name"]}
        por_motor.update(MOTOR_A_TROPA)
        nombre = C.create_string_buffer(80)
        self.nombres, clases = [], []
        for i in range(lib.espejo_tropas(self.ptr)):
            lib.espejo_nombre(self.ptr, i, nombre, 80)
            self.nombres.append(nombre.value.decode())
            suya = por_motor.get(tropa_base(self.nombres[-1]))
            clases.append(T.TIPOS.get(IGUALES.get(suya, suya), -1))
        self.clases = np.array(clases, np.int32)
        # Lo aprende entrenamiento/formas.py; aquí se pasa a la numeración de CR-Kata.
        self.costumbre = np.zeros((125, 2, 126), np.float32)
        with np.load(Path(__file__).parent / "formas.npz") as datos:
            peso, base = datos["w"], datos["b"]
        mias, suyas = np.array(list(self.carta.items())).T
        self.costumbre[suyas[:, None, None], np.arange(2)[None, :, None], suyas[None, None, :]] = peso[mias][:, :, mias]
        self.costumbre[suyas, :, 125] = base[mias]


class Espejo:
    def __init__(self, tablas: Tablas, mazo: list[int], formas=None, adivina=True):
        """``mazo``: mis 8 cartas, con mis números. ``formas``: cuáles llevo evolucionadas (1) o de héroe (2). ``adivina``:
        suponer las del rival por lo que suele llevar la gente."""
        self.t, self.lib = tablas, tablas.lib
        self.ptr = self.lib.espejo_crear(tablas.ptr)
        if self.lib.espejo_inicio(self.ptr, (C.c_int * 8)(*(tablas.carta[c] for c in mazo)),
                                  (C.c_int * 8)(*(formas or [0] * 8)), _p(tablas.costumbre, _PF) if adivina else None):
            raise RuntimeError("el espejo no acepta el mazo")
        self.palabras, self.efectos = self._alineado(3712), self._alineado(4 * 576 * 4).reshape(4, 576, 4)

    @staticmethod
    def _alineado(n):
        bruto = np.zeros(4 * n + 63, np.uint8)
        i = -bruto.ctypes.data % 64
        return bruto[i:i + 4 * n].view(np.uint32)

    def __del__(self):
        if getattr(self, "ptr", None):
            self.lib.espejo_libre(self.ptr)

    @property
    def tick(self):
        return self.lib.espejo_tick(self.ptr)

    @property
    def vive(self):
        return not self.lib.espejo_acabada(self.ptr)

    @staticmethod
    def filas(aliadas, enemigas):
        """Lo que se ve, como lo quiere la biblioteca: [clase, mía, x, y]."""
        return np.array([(T.TIPOS[IGUALES.get(d.unit.name, d.unit.name)], mia, d.position.tile_x * 1000 + 500, d.position.tile_y * 1000 + 500)
                         for mia, lista in ((1, aliadas), (0, enemigas)) for d in lista if d.unit.name in T.TIPOS],
                        np.int32).reshape(-1, 4)

    def avanza_hasta(self, tick, vistas=None, vidas=None):
        """Con ``vistas`` y ``vidas`` (lo que se ve en ``tick``), lo que sigue en pantalla no se muere en el espejo."""
        if (n := tick - self.tick) > 0:
            v = np.zeros((0, 4), np.int32) if vistas is None else vistas
            self.lib.espejo_avanza(self.ptr, n, len(v), _p(v, _PI), _p(self.t.clases, _PI),
                                   None if vidas is None else self._torres(vidas))

    def mano(self, cartas, sigue, elixir):
        c = self.t.carta
        return self.lib.espejo_mano(self.ptr, (C.c_int * 4)(*(c.get(x, 0) for x in cartas)), c.get(sigue, 0), elixir)

    def mi_carta(self, carta, cierta=True):
        """He tenido esa carta en la mano, o parece la siguiente (``cierta=False``). Distinto de 0: no cabe, ya conozco otras 8."""
        return self.lib.espejo_mi_carta(self.ptr, self.t.carta.get(carta, 0), cierta)

    def mia(self, hueco, casilla):
        return self.lib.espejo_mia(self.ptr, hueco, casilla)

    def sale(self, carta, x, y, mia=False, herida=False, forma=0):
        """Una carta que ya está en el tablero. ``herida``: ya se pagó y le queda poca vida. ``forma``: lo que cuesta la
        forma vista, en las cartas que tienen dos."""
        fn = self.lib.espejo_mia_vista if mia else self.lib.espejo_rival
        return fn(self.ptr, self.t.carta.get(carta, 0), x * 1000 + 500, y * 1000 + 500, herida, forma)

    def olvida(self, carta, nombre, x, y, pagada=True):
        """Esa carta del rival no era: la tropa se llamaba de otra manera. Recupera lo que gastó y su tropa sale del tablero."""
        if hasattr(self.lib, "espejo_olvida") and (clase := T.TIPOS.get(IGUALES.get(nombre, nombre))) is not None:
            self.lib.espejo_olvida(self.ptr, self.t.carta.get(carta, 0), clase, x * 1000 + 500, y * 1000 + 500, pagada, _p(self.t.clases, _PI))

    def gasta(self, elixir, tope=10.0):
        """El rival tira hechizos que no se ven: se le descuenta lo que gasta en ellos por término medio."""
        if hasattr(self.lib, "espejo_gasta"):
            self.lib.espejo_gasta(self.ptr, round(elixir * 10_000), round(tope * 10_000))

    def alinear(self, aliadas, enemigas, paciencia=PACIENCIA, dudosas=((), ())):
        """``dudosas``: (mías, suyas) que solo sirven para no borrar a la que el espejo ya tiene ahí."""
        v = self.filas(aliadas, enemigas)
        n = len(v)
        if dudosas[0] or dudosas[1]:
            v = np.vstack([v, self.filas(*dudosas)])
        pareja = np.zeros(len(v) + 1, np.int32)
        self.lib.espejo_alinear(self.ptr, len(v), _p(v, _PI), _p(self.t.clases, _PI), paciencia, _p(pareja, _PI))
        return v[:n], pareja[:n].astype(bool)

    @staticmethod
    def _torres(vidas):
        """Orden de ``Torres.leer``: suya izq., suya der., mía izq., mía der., rey suyo, rey mío."""
        si, sd, mi, md, sr, mr = vidas
        return (C.c_float * 6)(mi, md, mr, si, sd, sr)

    def torres(self, vidas):
        self.lib.espejo_torres(self.ptr, self._torres(vidas))

    def ver(self):
        mal = self.lib.espejo_ver(self.ptr, _p(self.palabras, _PU), _p(self.efectos, _PU))
        return None if mal else (self.palabras, self.efectos)

    def dentro_de(self, ticks):
        """Como ``ver``, pero de aquí a unos ticks si nadie tira nada más."""
        w, estado, ef = self.expand([[0, 0, ticks]], forecast=True, self_followup=True)
        return (w[0], ef[0]) if len(estado) and estado[0] == 0 else self.ver()

    @property
    def all_revealed(self):
        """¿Se conocen ya las 8 cartas del rival? (Nombre en inglés: lo usa el buscador de CR-Kata.)"""
        return bool(self.lib.crsearch_revealed(self.ptr))

    def expand(self, actions, max_us=0, *, forecast=False, responses=None, self_followup=False):
        """Copias del espejo en las que se prueba cada jugada: [hueco desde 1, casilla, ticks]. Mismo trato que ``PublicTree``."""
        a = np.ascontiguousarray(actions, np.int32)
        n = len(a)
        w, estado = self._alineado(n * 3712).reshape(n, 3712), np.full(n, -1, np.int32)
        ef = self._alineado(n * 4 * 576 * 4).reshape(n, 4, 576, 4) if forecast else None
        res = None if responses is None else np.ascontiguousarray(responses, np.int32)
        k = self.lib.crsearch_expand_v3(self.ptr, n, _p(a, _PI), _p(w, _PU), _p(estado, _PI), max_us,
                                        None if ef is None else _p(ef, _PU), None if res is None else _p(res, _PI),
                                        int(self_followup))
        if k < 0:
            raise RuntimeError("no se pudo pensar por adelantado")
        return (w[:k], estado[:k], ef[:k]) if forecast else (w[:k], estado[:k])

    @contextlib.contextmanager
    def dentro(self, ticks):
        """El espejo como estará de aquí a unos ticks; al salir vuelve a como estaba. Dentro no se le puede pedir ``espejo_v4`` ni ``prueba``."""
        salto = ticks > 0 and hasattr(self.lib, "espejo_salta") and self.lib.espejo_salta(self.ptr, ticks)
        try:
            yield
        finally:
            if salto:
                self.lib.espejo_vuelve(self.ptr)

    def prueba(self, jugadas, idioma, nivel, escala, adelante=0):
        """Cómo quedaría la partida con cada jugada [hueco desde 1, casilla, ticks], si se tira dentro de ``adelante`` ticks: contada para CR-Kata y en el
        formato de crforge. El espejo se queda como estaba."""
        n = len(jugadas)
        w, estado = self._alineado(n * 3712).reshape(n, 3712), np.zeros(n, np.int32)
        o, m = np.zeros((n, 7024), np.int32), np.zeros((n, 2307), np.uint8)
        for i, (hueco, casilla, ticks) in enumerate(np.asarray(jugadas).tolist()):
            estado[i] = self.lib.espejo_prueba(self.ptr, idioma, nivel, escala, adelante, hueco, casilla, ticks,
                                               _p(w[i], _PU), _p(o[i], _PI), m[i].ctypes.data)
        return w, o, m, estado

    def del_rival(self):
        """Lo que se deduce de él: elixir, cartas que puede tener en la mano y cartas que ya gastó y aún no le vuelven."""
        s = np.zeros((8, 2), np.int32)
        elixir = self.lib.espejo_del_rival(self.ptr, _p(s, _PI)) / 10000
        cartas = [(self.t.carta_mia.get(int(c), 0), bool(m)) for c, m in s if c]
        return elixir, [c for c, m in cartas if m], [c for c, m in cartas if not m]

    def lista(self):
        s = np.zeros((128, 5), np.int32)
        return s[:self.lib.espejo_lista(self.ptr, _p(s, _PI), 128)]

    def cuentas(self):
        """Correcciones hechas: tropas borradas, recolocadas, vistas que el espejo no tenía y salvadas de morir."""
        s = np.zeros(4, np.int32)
        self.lib.espejo_cuentas(self.ptr, _p(s, _PI))
        return s


class Kata:
    """La red, su forma de decidir y las tablas. Pesa 76 MB: una por proceso."""

    def __init__(self):
        import torch
        if str(KATA) not in sys.path:
            sys.path.insert(0, str(KATA))
        from runtime.apex18m_decision import Settings, _public, choose
        from runtime.apex18m_torch import Apex18MActor, init_seat_rng
        torch.set_num_threads(1)      # el emulador también usa el procesador: con más hilos se estorban y tarda mucho más
        meta = json.loads((KATA / "weights" / "decision.json").read_text())
        self.red = Apex18MActor(KATA / "weights" / meta["actor"], device="cpu")
        self.ajustes, self.publico, self.elige, self.semilla = Settings(**meta["settings"]), _public, choose, init_seat_rng
        self.tablas = Tablas()


    @functools.cached_property
    def valor(self):
        """La red que dice cómo va una partida. Son otros 76 MB: solo se abre si se piensa por adelantado."""
        from runtime.search_inference import Forward, load_value
        return Forward(load_value("cpu"), value=True)


kata = functools.cache(Kata)


# Lo que cambia entre el PC y el simulador. ``paciencia`` va en miradas: 7 en el PC (9 por segundo) son las 4 del simulador (5 por segundo),
# con las que se ha medido todo. ``rastrea``: ``juego/rastro.py``; apagado desde el 30-12-2026 por decisión del dueño (jugaba peor en sus partidas).
EN_EL_PC = {"rastrea": 0, "firme": 1, "paciencia": 7}
PIENSA_CONSEJO = False                                     # probar jugadas en el espejo antes de tirar: al consejo no le ha hecho ganar más
TRIO = True                                                # CRYPtonite de tercer voto: el dueño lo apagó el 30-12-2026 para comparar y lo volvió a encender el 31


def abrir(cerebro, mazo, piensa=0, **ajustes):
    """El bot con el cerebro de ``ajustes.yaml`` (o el especialista, si se pide ``jugar hog``). Si no está bien instalado: el siguiente de la
    lista, y al final CR-Kata. Es el que juega en el PC."""
    ajustes = {**EN_EL_PC, **ajustes}
    for c in {"especialista": ("especialista", "consejo", "mastermind"), "consejo": ("consejo", "mastermind"), "mastermind": ("mastermind",), "babaaini": ("babaaini",)}.get(cerebro, ()):
        try:
            clase = getattr(importlib.import_module(f"juego.{c}"), f"Politica{c.capitalize()}")
            propios = {"trio": TRIO} if c == "consejo" else {}
            if c == "consejo" and PIENSA_CONSEJO:
                propios["piensa"] = piensa
            p = clase(mazo, **propios, **ajustes)
            p.vigila = True
            return p
        except Exception:
            logger.exception(f"No se pudo abrir {c}: se prueba con el siguiente")
    return PoliticaKata(mazo, piensa=piensa, **ajustes)


ACABA = 180.0         # segundos del tiempo normal


def empatadas(vidas):
    """Vidas en el orden de ``Torres.leer``. Si a uno le faltan más torres que al otro, alguna se ha leído mal: la caída de más se da por no leída (-1)."""
    suyas, mias = [i for i in (0, 1) if vidas[i] == 0], [i for i in (2, 3) if vidas[i] == 0]
    if len(suyas) == len(mias):
        return vidas
    return [-1.0 if i in max(suyas, mias, key=len) else v for i, v in enumerate(vidas)]


class PoliticaKata(PoliticaCerebro):
    """Reutiliza de ``PoliticaCerebro`` el reloj y cómo se deduce qué jugó el rival."""

    prorroga = True                                        # ``empatadas`` y ``_reabre``; se apaga solo para medir

    def __init__(self, mazo, reloj=None, semilla: int = 0, paciencia: int = PACIENCIA, cada: int = 5, ganas: float = 0.0,
                 piensa: int = 0, adelanta: int = 35, salva: int = 1, limite: float = 0.0, futuro: int = 0, adivina: int = 0,
                 rastrea: int = 0, firme: int = 2, bola: float = 0.0, habilidad: int = 0):
        self.heroes: list[str] = []                         # las cartas de héroe de mi mazo, por su nombre
        """``ganas``: 0 es como fue entrenada; más alto tira cartas más seguido.

        ``piensa``: cuántas jugadas prueba en el espejo antes de tirar una carta (0: ninguna). ``adelanta``: cuántos ticks mira.
        ``adivina``: evoluciones y héroes. 0: ninguno (lo que más gana al pensar); 1: los míos (``formas``) y los que se suponen al
        rival; 2: solo los míos.
        ``futuro``: la imagen llega tarde; decide con el espejo adelantado esos ticks. Con -1 lo mide él solo: lo que pasa entre
        tirar una carta y ver bajar el elixir.
        ``limite``: si pensar tarda más de esos segundos, desde ahí prueba la mitad (0: sin límite).
        ``rastrea``: 1, sigue a cada tropa y vota su nombre durante toda su vida (``juego/rastro.py``); 2, además devuelve la carta que
        se le apuntó al rival con un nombre que resultó ser malo. ``firme``: miradas que se espera para creerse una tropa nueva.
        """
        self.rastrea, self.firme = rastrea, firme
        self.umbral_bola = bola                             # ``juego/bola.py``; 0, apagada
        self.minimo_habilidad, self.sin_habilidad = habilidad, 0.0       # ``juego/habilidad.py``; 0, apagada
        self.k, self.semilla, self.paciencia, self.cada = kata(), semilla, paciencia, cada
        self.ajustar(ganas)
        self.futuro, self.adivina, self.formas = futuro, adivina, None
        self.solo_tiradas = True                           # no creerse tropas mías cuya carta no he tirado (False: el bot congelado, como era)
        self.retrasos = deque(maxlen=9)                    # últimos retrasos medidos; siguen de una partida a otra
        self.salva = salva                                 # 0: como antes, para comparar
        self.piensa, self.limite = None, limite
        if piensa >= 2 and not VALORADOR.exists():
            logger.warning("Falta la red que valora la partida: juega sin pensar por adelantado")
        elif piensa >= 2:
            from runtime.kata_search import SearchConfig
            self.piensa = SearchConfig(evals=piensa, ticks=adelanta, reply_ticks=adelanta)
            self.k.valor                                   # se abre ahora, no en plena partida
        self.ultimo_error = None
        super().__init__(mazo, cerebro=object(), reglas=Defensa(), **({"reloj": reloj} if reloj else {}))

    def ajustar(self, ganas: float) -> None:
        self.ajustes = dataclasses.replace(self.k.ajustes, b=round(self.k.ajustes.b + ganas, 2))

    def _nueva_partida(self):
        super()._nueva_partida()
        self.azar = self.k.semilla(self.semilla, 0)
        self.torres = T.Torres()
        self.espejo = None
        self.remate = Remate()
        self.bola = Bola(self.umbral_bola)
        self.suelo = Suelo()
        self.rastro = Rastro(self.firme)
        self.apuntadas = deque(maxlen=20)                  # (segundo, carta, pagada) de las últimas del rival
        self.descontado = 0.0                              # hasta qué segundo se le han descontado los hechizos que no se ven
        self.bolsa = 0.0, 6.0                              # (segundo, elixir) del rival, por lo alto
        self.seguras = set()                               # mis cartas que ya han pasado por la mano
        self.vistos = 0
        self.ultimo_tick = -99
        self.fallos = {}
        self.repite = None                                 # (hasta qué tick, hueco, casilla) de la carta que el espejo no aceptó
        self.tirada = -99, 0                               # tick de mi última carta y el elixir que se veía
        self.midiendo = None                               # (tick, elixir, ticks que la imagen lleva sin cambiar) de mi última carta
        self.pensadas = self.cambiadas = 0
        self.recobrada = False                             # en esta mirada ha entrado una tropa mía que la copia había perdido
        self.huerfanas = {}                                # (tropa, mía) que el espejo no tiene -> miradas seguidas
        self.vivas = {}                                    # (tropa, mía) -> último tick en que el espejo la tenía viva
        self.metida = {}                                   # (carta, mía) -> tick en que se metió en el espejo
        self.tiradas = {}                                  # carta -> tick en que la tiró el bot
        self.en_mano = {}                                  # carta -> último tick en que se vio en la mano

    def habilidad(self, state, coste: float) -> bool:
        """¿Pulso ahora la habilidad de mi héroe? Solo lo pregunta el simulador."""
        t = self.reloj()
        if t < self.sin_habilidad or not H.conviene(state, self.heroes, coste, self.minimo_habilidad):
            return False
        self.sin_habilidad = t + H.ESPERA
        return True

    def choose(self, state) -> Play | None:
        """Un fallo suelto no puede dejar al bot quieto el resto de la partida: se apunta y se sigue mirando."""
        if len(state.cards) < 5:                           # la mano aún no se lee
            return None
        try:
            return self._decidir(state)
        except Exception as e:
            self.ultimo_error = f"{type(e).__name__}: {e}"
            self.fallos["error"] = self.fallos.get("error", 0) + 1
            if self.fallos["error"] == 1:
                logger.exception("Falló una decisión; sigo jugando")
            return None

    def _decidir(self, state) -> Play | None:
        t = self.segundo_de_partida(state)
        tick = round(t * TICKS_S)
        cartas = [F.carta_id(c.name) if c else 0 for c in state.cards]
        if self.espejo is None:
            if sum(c > 0 for c in cartas[1:]) < 3:         # sin saber qué cartas me han tocado no se empieza
                return None
            self.espejo = Espejo(self.k.tablas, self.mazo, self.formas if self.adivina else None, self.adivina == 1)
        if self.rastrea:
            try:
                self.rastro.propias = self._propias(tuple(self.mazo))
                state = self.rastro.ordena(state, t)
            except Exception:
                self.rastrea = 0
                logger.exception("No se pudo seguir a las tropas; el bot juega con lo que ve en cada mirada")
        self.suelo.mira(state.enemies, t)
        vidas = self.torres.leer(state.towers)
        if self.prorroga and t > ACABA + 1:                                  # se sigue jugando: es la prórroga, y a ella se llega empatados
            vidas = empatadas(vidas)
            if not self.espejo.vive:
                self._reabre(tick)
        e = self.espejo
        self.montada = {mia for mia, us in ((True, state.allies), (False, state.enemies)) for u in us if u.unit.name == MONTADA}
        e.avanza_hasta(tick, *((e.filas(state.allies, state.enemies), vidas) if self.salva else ()))
        if self.rastrea > 1 and self.rastro.cambios:
            self._corrige(t)
        self._ver_rival(state, t)
        for _, cid, _, x, y in self.eventos[self.vistos:]:
            self._mete(cid, 0, x, y, tick)
        self.vistos = len(self.eventos)
        if self.rastrea and (HECHIZOS or TOPE < 10):
            hace = min(1.0, max(0.0, t - self.descontado))
            e.gasta(HECHIZOS * hace * (1 if t < 120 else 2), TOPE)
        self.descontado = t
        self._mis_cartas(cartas)
        if self.repite and not e.mia(*self.repite[1:]):
            self.repite = None
        elif self.repite and tick > self.repite[0]:
            self.repite = None
            self.fallos["mia"] = self.fallos.get("mia", 0) + 1
        self._mide(tick, int(state.elixir))
        # La imagen llega tarde: hasta que baje el elixir de lo que acabo de tirar, la mano y el elixir que muestra son viejos.
        vieja = bool(self.salva) and tick - self.tirada[0] < ESPERA_TIRADA and int(state.elixir) >= self.tirada[1]
        if not vieja:
            self.tirada = -99, 0
            e.mano(cartas[1:], cartas[0], int(state.elixir))
        e.torres(vidas)
        self.vivas.update(((int(self.k.tablas.clases[u]), m), tick) for u, m, *_ in e.lista().tolist())
        dudosas = (self.rastro.dudosas[True], self.rastro.dudosas[False]) if self.rastrea else ((), ())
        self.recobrada = False
        self.en_mano.update((FAMILIA.get(c, c), tick) for c in cartas[1:] if c)
        self._recupera(*e.alinear(state.allies, state.enemies, self.paciencia, dudosas), tick)
        if self.recobrada and not vieja:                   # al meter una tropa mía la copia gasta su carta y su elixir: ya estaban gastados
            e.avanza_hasta(tick + 1)
            e.mano(cartas[1:], cartas[0], int(state.elixir))
        if vieja or tick - self.ultimo_tick < self.cada:
            return None
        self.ultimo_tick = tick
        if r := self.remate.elegir(state, t):
            hueco, x, y = r                                # el espejo lleva la mano en el mismo orden que la pantalla
            return self._tirar(cartas[hueco + 1], hueco, y * F.W + x, hueco, state, tick)
        if self.remate.guarda:
            return None
        if r := self.bola.elegir(state, t):
            hueco, x, y = r
            return self._tirar(cartas[hueco + 1], hueco, y * F.W + x, hueco, state, tick)
        return self._elegir(state, cartas, tick)

    def _donde(self, carta, cartas, state):
        """En qué hueco de la pantalla está esa carta y en qué casillas se puede soltar: (hueco, [576]), o None."""
        if not carta or carta not in cartas[1:]:
            return None
        i, vale = cartas[1:].index(carta), np.zeros(576, bool)
        if i in state.ready:
            for x, y in tiles_for(state.cards[i + 1], state):
                vale[y * F.W + x] = self.suelo.sirve(state.cards[i + 1].name, x, y)
        return i, vale

    def _reabre(self, tick):
        """El espejo dio la partida por acabada y no lo estaba: uno nuevo, ya en la prórroga. El 29-12-2026 la torre cayó en el último segundo, no dio
        tiempo a leerlo, y el bot jugó toda la prórroga a ciegas. Se pierde lo que se sabía de las cartas del rival."""
        self.espejo = Espejo(self.k.tablas, self.mazo, self.formas if self.adivina else None, self.adivina == 1)
        self.espejo.avanza_hasta(max(tick - 1, round(ACABA * TICKS_S) + 5), np.zeros((0, 4), np.int32), [1.0] * 6)
        seguras, self.seguras = self.seguras, set()
        self._mis_cartas([0, *seguras])
        self.repite = self.midiendo = None
        self.huerfanas, self.vivas, self.metida = {}, {}, {}
        self.fallos["reabierta"] = self.fallos.get("reabierta", 0) + 1

    def _elegir(self, state, cartas, tick) -> Play | None:
        e = self.espejo
        futuro = self.adelanto if self.futuro < 0 else self.futuro
        visto = (e.dentro_de(futuro) if futuro else e.ver()) if e.vive else None
        if visto is None:                                  # el espejo se perdió: defiende el bot de reglas
            self.fallos["ciego"] = self.fallos.get("ciego", 0) + 1
            return self.reglas.choose(state)
        w, ef = visto
        legal, celdas = self.k.publico(w, ef)
        legal, celdas = legal.copy(), celdas.copy()
        legal[4:] = False                                  # habilidades: el puente aún no las pulsa
        donde = {}
        for h in range(4):
            sitio = legal[h] and self._donde(self.k.tablas.carta_mia.get(self._carta(w, h), 0), cartas, state)
            if not sitio:
                legal[h] = False
                continue
            donde[h], permitidas = sitio
            celdas[h] &= permitidas
            legal[h] = celdas[h].any()
        if not legal.any():
            return None
        z, casillas = self.k.red.forward_batch(w[None], ef[None])
        hueco, casilla, self.azar = self.k.elige(w, ef, z[0], casillas[0], legal, celdas, self.azar, self.ajustes)
        if not hueco:
            return None
        if self.piensa:
            try:
                hueco, casilla = self._pensar(w, ef, z[0], casillas[0], legal, celdas, (hueco, casilla))
            except Exception as error:                     # tira la primera idea antes que quedarse sin jugar
                self.fallos["pensar"] = self.fallos.get("pensar", 0) + 1
                self.ultimo_error = f"{type(error).__name__}: {error}"
        cid = self.k.tablas.carta_mia[self._carta(w, hueco - 1)]
        return self._tirar(cid, hueco - 1, casilla, donde[hueco - 1], state, tick)

    def _tirar(self, cid, hueco, casilla, en_pantalla, state, tick) -> Play:
        if self.espejo.mia(hueco, casilla):                # al decidir mirando adelante puede faltarle un instante de elixir
            self.repite = tick + 6, hueco, casilla
        self.metida[FAMILIA.get(cid, cid), 1] = tick + 21       # sale dentro de ~1 s
        self.tiradas[FAMILIA.get(cid, cid)] = tick
        self.jugadas += 1
        self.tirada = tick, int(state.elixir)
        if F.COSTO[cid] >= 2:                              # con 1 de elixir la bajada puede no llegar a verse
            self.midiendo = tick, int(state.elixir), 0
        return Play(en_pantalla, casilla % F.W, casilla // F.W)

    def _mis_cartas(self, cartas):
        """El mazo puede ser otro, o al azar: se va sabiendo por lo que pasa por la mano."""
        for c in {*cartas[1:]} - {0} - self.seguras:
            if self.espejo.mi_carta(c):
                self.fallos["mazo"] = self.fallos.get("mazo", 0) + 1
                continue
            self.seguras.add(c)
        if cartas[0] and cartas[0] not in self.seguras:
            self.espejo.mi_carta(cartas[0], False)
        if len(self.seguras) <= 8 and not self.seguras <= set(self.mazo):
            self.mazo = sorted([*self.seguras, *[c for c in self.mazo if c not in self.seguras][:8 - len(self.seguras)]])

    def _mide(self, tick, elixir):
        """Retraso de ida y vuelta: la última mirada en que mi carta aún no se notaba."""
        if self.midiendo is None:
            return
        cuando, habia, sin_cambio = self.midiendo
        if elixir < habia:
            # Mientras espera ver salir la carta, el bot no pregunta: entonces solo se sabe cuándo se notó.
            hueco = tick - cuando - sin_cambio
            self.retrasos.append(tick - cuando - 2 if hueco > 6 else sin_cambio)
            self.midiendo = None
        elif tick - cuando > SIN_RESPUESTA:                # el toque no llegó al juego: no dice nada del retraso
            self.midiendo = None
        else:
            self.midiendo = cuando, habia, tick - cuando

    @property
    def adelanto(self) -> int:
        """Ticks que hay que mirar adelante según lo medido. Hasta tener 3 medidas, ninguno."""
        return min(int(np.median(self.retrasos)), MAX_ADELANTO) if len(self.retrasos) >= 3 else 0

    def _pensar(self, w, ef, z, casillas, legal, celdas, idea):
        """Prueba la jugada elegida y otras parecidas en copias del espejo, y se queda con la que deja mejor la partida."""
        from runtime.kata_search import evaluate_many, propose
        t0 = time.perf_counter()
        plan = propose(w, ef, z, casillas, legal, celdas, idea, self.piensa, self.ajustes.finish,
                       revealed=self.espejo.all_revealed)
        if plan is None:
            return idea
        (hueco, casilla), *_ = next(evaluate_many(self.k.valor, [self.espejo], [plan], actor=self.k.red.forward_batch,
                                                  cfg=self.piensa))
        if self.limite and time.perf_counter() - t0 > self.limite:
            self.piensa = dataclasses.replace(self.piensa, evals=self.piensa.evals // 2)      # con menos de 2 no prueba nada
        self.pensadas += 1
        self.cambiadas += (hueco, casilla) != idea
        return (hueco, casilla) if hueco else idea

    @staticmethod
    @functools.lru_cache(8)
    def _propias(mazo):
        """Los nombres de tropa que pueden salir de estas cartas, con sus crías."""
        salen = {u.name for c in mazo if c for u in getattr(Cards, F.NOMBRES[c - 1].upper()).units}
        normales = {F.normal(n) for n in salen}
        return frozenset(n for n in game_data.data()["units"] if n in salen or F.normal(n) in normales or PADRES.get(F.normal(n), set()) & normales)

    def _paga(self, cid, tick):
        """¿Le llega el elixir al rival para esta carta? Se cuenta por lo alto. Si no, no es una carta nueva: es una tropa que se dejó de ver o de leer."""
        t, (te, e) = tick / TICKS_S, self.bolsa
        def sale(t):
            return (t + max(0.0, t - 120) + max(0.0, t - 240)) / 2.8
        e, cuesta = min(10.0, e + max(0.0, sale(t) - sale(te))), game_data.data()["cards"][F.NOMBRES[cid - 1]]["cost"] or 0
        puede = cuesta <= e + FIADO
        self.bolsa = max(t, te), max(0.0, e - cuesta) if puede else e
        return puede

    def _corrige(self, t):
        """Tropas del rival que resultan ser otra: se borra la carta que se le apuntó con el nombre malo."""
        siguen = {F.normal(v.dicho.name): v.nace for v in self.rastro.vivas[False] if v.dicho}
        for vieja, nueva, x, y, nace, dicha in self.rastro.cambios:
            nombre = F.normal(vieja.name)
            cid, otra = (TROPA_A_CARTA.get(F.normal(u.name), 0) if u else 0 for u in (vieja, nueva))
            familia = FAMILIA.get(cid, cid)
            if not cid or familia == FAMILIA.get(otra, otra) or dicha > SEGURA:
                continue
            k = next((k for k in range(len(self.apuntadas) - 1, -1, -1) if FAMILIA.get(self.apuntadas[k][1], self.apuntadas[k][1]) == familia), None)
            if k is None or self.apuntadas[k][0] < nace - 0.5 or siguen.get(nombre, 1e9) <= self.apuntadas[k][0] + 0.5:
                continue                                   # con ese nombre no se apuntó nada, o fue por otra tropa que sigue ahí
            te, carta, pagada = self.apuntadas[k]
            del self.apuntadas[k]
            for j in range(len(self.eventos) - 1, -1, -1):
                if self.eventos[j][1] == carta and not self.eventos[j][2] and self.eventos[j][0] >= te - 0.1:
                    del self.eventos[j]
                    self.vistos -= 1
                    break
            self.vistas.pop(cid, None)
            self.sitios.pop(cid, None)
            self.metida.pop((familia, 0), None)
            if pagada:
                cuesta = game_data.data()["cards"][F.NOMBRES[carta - 1]]["cost"] or 0
                self.bolsa = self.bolsa[0], min(10.0, self.bolsa[1] + cuesta)
            self.espejo.olvida(carta, vieja.name, x, y, pagada)
            self.fallos["corregida"] = self.fallos.get("corregida", 0) + 1

    def _mete(self, cid, mia, x, y, tick, herida=False):
        if self.rastrea and not mia and not herida:
            pagada = self._paga(cid, tick)
            self.apuntadas.append((tick / TICKS_S, cid, pagada))
            if not pagada:
                herida = 2                                 # entra en el tablero, pero ni gasta elixir ni cuenta como jugada
        forma = 6 if cid == EMPERATRIZ and bool(mia) in self.montada else 3
        self.metida[FAMILIA.get(cid, cid), mia] = tick
        self.recobrada |= bool(mia)
        if cid == PANDILLA:
            self.metida[LANZAS, mia] = tick
        if r := self.espejo.sale(cid, x, y, mia, herida, forma):
            self.fallos[r] = self.fallos.get(r, 0) + 1

    def _pude_tirarla(self, familia, tick):
        """Una tropa mía solo existe si tiré su carta o si su carta ha salido de mi mano (a veces sale otra que la que quise). El 31-12-2026 una
        planta fue un Megacaballero mío, con su carta aún en la mano, y el bot creyó que defendía. Si no he tirado nada, pudo encenderse tarde."""
        if not self.tiradas or tick - self.tiradas.get(familia, -9999) <= MIA_VIVE:
            return True
        return TICKS_S <= tick - self.en_mano.get(familia, -9999) <= MIA_VIVE

    def _recupera(self, vistas, pareja, tick):
        """Una tropa que se ve y el espejo no tiene es una jugada que se escapó: se mete ahora."""
        solas, con = {}, set()
        for (clase, mia, x, y), ok in zip(vistas.tolist(), pareja):
            con.add((clase, mia)) if ok else solas.setdefault((clase, mia), []).append((x // 1000, y // 1000))
        # Si el espejo tiene parte del grupo, no se mete la carta entera otra vez.
        self.huerfanas = {k: self.huerfanas.get(k, 0) + 1 for k in solas
                          if k not in con or k[0] in SUELTAS or len(solas[k]) >= 4}
        for (clase, mia), veces in self.huerfanas.items():
            nombre = F.normal(NOMBRE_TROPA[clase])
            juntas = {F.normal(NOMBRE_TROPA[c]) for c, m in (*con, *solas) if m == mia}
            cid = TROPA_A_CARTA.get(nombre)
            if veces < 2 or not cid or nombre in CRIAS or (nombre in CON_COPIAS and (clase, mia) in con) or PADRES.get(nombre, set()) & juntas or (not mia and self.crias.get(nombre)):
                continue
            if nombre in GRUPOS:
                cid = self.de_mi_mazo(nombre) if mia else carta_de_grupo(nombre, len(solas[clase, mia]), solas[clase, mia])
            if not cid or tick - self.metida.get((FAMILIA.get(cid, cid), mia), -999) < self.espera(nombre):
                continue
            if mia and self.solo_tiradas and not self._pude_tirarla(FAMILIA.get(cid, cid), tick):
                self.fallos["inventada"] = self.fallos.get("inventada", 0) + 1
                continue
            # Si el espejo la tenía hace nada, no es una carta nueva: allí murió y aquí sobrevivió por poco.
            herida = bool(self.salva) and tick - self.vivas.get((clase, mia), -999) < 2 * TICKS_S
            # El Fantasma que reaparece en mi lado es el de antes: no gasta otro uso.
            ultima = max((te for te, c, m, _, _ in self.eventos if c == cid and not m), default=-99)
            if nombre in CON_COPIAS and not mia and tick / TICKS_S - ultima < MEMORIA_OCULTA and all(y <= MITAD for _, y in solas[clase, mia]):
                herida = 2
            self._mete(cid, mia, *solas[clase, mia][0], tick, herida)
            self.fallos["recuperada"] = self.fallos.get("recuperada", 0) + 1

    def de_mi_mazo(self, nombre):
        """Cuál de mis cartas saca esa tropa. Mi mazo se conoce: no hay que adivinar."""
        return next((c for c in self.mazo if any(F.normal(u.name) == nombre for u in getattr(Cards, F.NOMBRES[c - 1].upper()).units)), 0)

    def espera(self, nombre):
        """Las que llegan bajo tierra tardan en salir también en el espejo: no se meten otra vez mientras tanto."""
        return 6 * TICKS_S if self.salva and nombre in BAJO_TIERRA else TICKS_S

    @staticmethod
    def _carta(w, h):
        """Número (suyo) de la carta en el hueco ``h``: columna 22 de su fila, en BF16."""
        medio = np.uint32((int(w[384 + 32 * (h + 1) + 11]) & 0xffff) << 16)
        return round(float(medio.view(np.float32)) * 256)
