"""Partidas en RoyaleSim con el mismo código que juega en el PC.

Traduce el estado del simulador al ``State`` del framework (lo que el bot leería de la pantalla) y las jugadas
del bot a órdenes del simulador. Cada jugador ve el tablero desde su lado, con el suyo abajo.

La vista es mejor que la real: el simulador no se equivoca al leer tropas, mano ni elixir. ``pierde`` la empeora:
es la probabilidad de no ver cada tropa en cada mirada, y ``desvia`` la de verla corrida una casilla. ``lee_mal`` es la de no
leer una carta de la mano, la de confundirla con otra del mazo y la de ver un elixir de más o de menos. ``tarde``: cuántas miradas
(de 0,2 s) de retraso lleva la imagen.
"""
from __future__ import annotations

import json
import math
import random
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import royalesim
from clashroyalebuildabot.bot.plays import PlayRejected, check
from clashroyalebuildabot.game import game_data
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import Timer
from clashroyalebuildabot.game.towers import Tower, Towers
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from juego.motor import clase_tirada
from simulador.nombres import CARTA_A_MOTOR, MOTOR_A_TROPA, separa, tropa_base

CASILLA = 18_000
TICKS_S = 20
Tirada = clase_tirada()
MIRADA = 4                # ticks entre miradas: 5 por segundo
RETRASO = 21              # lo que tarda un toque en hacer efecto, según RoyaleSim
ELIXIR_INICIAL = 6000
FIN = 300 * TICKS_S
TROPA, EDIFICIO = 0, 1    # clases de entidad; el resto son torres
BAILE = json.loads((Path(__file__).parent / "baile.json").read_text(encoding="utf-8"))
SIEMPRE_MAL = 0.12        # tropas a las que el celular les ve otro nombre toda la vida: con nombres puestos a mano, acertaba 48 de 59


# Los números de las cartas desde el 7-12-2026 (RoyaleSim usa por defecto los de noviembre) y lo que su autor midió en esa versión del juego.
TEMPORADA = {k: json.dumps(v) for k, v in {
    "cards.CARD_TABLE": "client172612006_20261207", "status.BUFF_PULSE_AMOUNT": "per_pulse",
    "combat.LOST_TARGET_SHOT": "client172612006_kept_point", "combat.STRAIGHT_SHOT_RANGE_END": "client172612006_spark_aim_tested"}.items()}


BOTON = 4                                                 # la "carta" de la orden que pulsa la habilidad del héroe


class Motor:
    """Un motor por proceso: crearlo cuesta mucho más que empezar una partida."""

    def __init__(self, pierde: float = 0.0, desvia: float = 0.0, lee_mal: float = 0.0, tarde: int = 0, toque: int = 0, espera: float = 2.5):
        self.pierde, self.desvia, self.azar = pierde, desvia, random.Random(0)
        self.lee_mal, self.tarde = lee_mal, tarde
        self.toque, self.espera = toque, espera           # miradas que tarda el toque en llegar, y segundos hasta darlo por perdido
        self.confunde = 0.0, 0.0                          # a cada jugador, qué parte de las tropas del rival le salen con otro nombre
        self.parpadea = 0, 0                              # 1: a ese jugador le baila el nombre de las tropas como en el celular; 2, al doble
        self.sin = "", ""                                 # con ``parpadea``, lo que ese jugador sí ve bien: n, nombres del rival; p, los míos; m, la mano; f, sin fantasmas
        self.tira_torre = 0, 0                           # 1: a ese jugador se le da por caída su primera torre que baje de dos tercios
        self.caidas = [None, None]
        self.lentos = 0, 1                                # a qué lados les tarda el toque
        self.otra_carta = [0, 0]                          # toques que llegaron cuando en ese hueco ya había otra carta
        self.habilidades = [0, 0]                         # habilidades de héroe pulsadas
        self.b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]], calibration_overrides=TEMPORADA)
        self.b.set_command_delay_ticks(RETRASO, RETRASO)
        self.nombres = [fila[0] for fila in json.loads(self.b.catalogue_json())]
        ids = {n: i for i, n in enumerate(self.nombres)}
        self.id_de = {}                                   # carta del framework -> id del motor
        for nombre, c in game_data.data()["cards"].items():
            motor = CARTA_A_MOTOR.get(nombre, c.get("game_name"))
            if motor in ids:
                self.id_de[nombre] = ids[motor]
        self.carta_de = {i: getattr(Cards, n.upper()) for n, i in self.id_de.items()}
        por_motor = {u["game_name"]: n for n, u in game_data.data()["units"].items() if u["game_name"]}
        por_motor.update(MOTOR_A_TROPA)
        self.tipos = [t if isinstance(t, str) else t.get("name") for t in json.loads(self.b.unit_types_json())]
        self.tropa_de = [getattr(Units, por_motor[b].upper()) if (b := tropa_base(t)) in por_motor else None
                         for t in self.tipos]
        self.parecidas = {}                               # las que se pueden confundir entre sí: tropas con tropas, edificios con edificios
        for u in sorted({t for t in self.tropa_de if t}, key=lambda t: t.name):
            self.parecidas.setdefault(u.category, []).append(u)
        self.torres = self.b.tower_positions()

    def empezar(self, mazos, semilla: int, nivel=11):
        """``nivel``: el de los dos, o una pareja, uno para cada lado."""
        niveles = [nivel, nivel] if isinstance(nivel, int) else list(nivel)
        separados = [separa(m) for m in mazos]
        ids = [[self.id_de[c] for c in m] for m, _ in separados]
        self.azar.seed(semilla)
        self.partida = semilla
        self.caidas = [None, None]
        self.leidas = {}, {}                              # con ``parpadea``: hueco -> (carta que hay, tick en que se vuelve a leer)
        self.propias = [{u.name for c in m for u in getattr(Cards, c.upper()).units or ()} for m, _ in separados]
        self.b.reset(seed=semilla, decks=ids, shuffle=1, start_tick=0, elixir_milli=[ELIXIR_INICIAL] * 2,
                     tower_hp=None, spawns=[], forms=[f for _, f in separados], levels=[[n] * 8 for n in niveles], tower_levels=niveles)

    # ``baile.json`` sale de las partidas grabadas con el celular (``entrenamiento/baile.py``): cuánto le baila el nombre a cada tropa y con cuáles la
    # confunde. ``parpadea`` 1 es lo medido; 2, al doble. Además hay tropas que no existen y, en 1 de cada 25 partidas, figuras encima de las torres.
    def _baila(self, quien, yo, tropa, tick, mia=False):
        suerte = random.Random(f"{self.partida} {quien} {yo}")
        otras = BAILE["malas"].get(tropa.name) or BAILE["todas"]
        if mia:                                            # las mías solo se confunden con otras de mi mazo: el lector del PC ya no admite más
            otras = {k: v for k, v in BAILE["malas"].get(tropa.name, {}).items() if k in self.propias[yo]}
            if not otras:
                return tropa
        def otra(r):
            return getattr(Units, r.choices(list(otras), otras.values())[0].upper())
        if suerte.random() < SIEMPRE_MAL:                  # a esta le ve otro nombre desde el principio
            tropa = otra(suerte)
        mal = suerte.choice(BAILE["falla"]) * self.parpadea[yo]
        rato = random.Random(f"{self.partida} {quien} {yo} {tick // 8}")      # los fallos vienen a rachas de dos miradas
        return otra(rato) if rato.random() < mal else tropa

    def _reparte(self, tick, yo, cartas):
        """Una carta nueva tarda en leerse (1,2 s de media) y a veces deja de leerse una que ya estaba."""
        salen = []
        for h, c in enumerate(cartas):
            antes, hasta = self.leidas[yo].get(h, (c, 0))
            if c is not antes and antes is not None:
                hasta = tick + self.parpadea[yo] * TICKS_S * self.azar.choice(BAILE["carta_nueva"])
            elif tick >= hasta and self.azar.random() < BAILE["misma_por_segundo"] * MIRADA / TICKS_S:
                hasta = tick + self.parpadea[yo] * TICKS_S * self.azar.choice(BAILE["carta_misma"])
            self.leidas[yo][h] = c, hasta
            salen.append(None if tick < hasta else c)
        return salen

    def _fantasmas(self, tick, yo, mias, suyas):
        fija = random.Random(f"{self.partida} torres {yo}")
        for x in (3, 14):
            if fija.random() < 0.03 and self.azar.random() < 0.6:
                suyas.append(UnitDetection(Units.FIRE_SPIRIT, Position(0.5, x, 27)))
        rato = random.Random(f"{self.partida} {yo} {tick // 8}")
        if rato.random() < 0.02:                          # 3 por minuto entre los dos lados
            lado = rato.choice((mias, suyas))
            lado.append(UnitDetection(rato.choice(self.parecidas[Units.FIRE_SPIRIT.category]), Position(0.45, rato.randrange(18), rato.randrange(32))))

    def foto(self) -> dict:
        return json.loads(self.b.state_json())

    def limpio(self, s: dict, yo: int) -> State:
        """Lo mismo que ``estado``, pero sin ningún error de vista. No mueve el azar: la partida sigue igual."""
        antes = self.parpadea, self.confunde, self.pierde, self.desvia, self.lee_mal
        self.parpadea, self.confunde, self.pierde, self.desvia, self.lee_mal = (0, 0), (0.0, 0.0), 0.0, 0.0, 0.0
        try:
            return self.estado(s, yo)
        finally:
            self.parpadea, self.confunde, self.pierde, self.desvia, self.lee_mal = antes

    def estado(self, s: dict, yo: int) -> State:
        """Lo que vería el jugador ``yo`` (0 abajo, 1 arriba)."""
        mias, suyas = [], []
        for e in s["entities"]:
            equipo, clase, x, y, banderas, tipo = e[1], e[2], e[5], e[6], e[20], e[27]
            tropa = self.tropa_de[tipo] if clase in (TROPA, EDIFICIO) and tipo >= 0 else None
            if tropa is None or (equipo != yo and banderas & 0b111):     # bajo tierra, invisible u oculta
                continue
            if equipo != yo and self.confunde[yo]:         # siempre el mismo error con la misma tropa, como el detector
                suerte = random.Random(f"{e[0]} {yo}")
                if suerte.random() < self.confunde[yo]:
                    tropa = suerte.choice(self.parecidas[tropa.category])
            confianza = 1.0
            if self.parpadea[yo]:
                buena = tropa
                tropa = tropa if ("p" if equipo == yo else "n") in self.sin[yo] else self._baila(e[0], yo, tropa, s["tick"], equipo == yo)
                confianza = min(0.95, max(0.4, self.azar.gauss(0.57 if tropa is buena else 0.51, 0.08)))
            if self.pierde and self.azar.random() < self.pierde:
                continue
            cx, cy = min(max(x // CASILLA, 0), 17), min(max(y // CASILLA, 0), 31)
            if yo:
                cx, cy = 17 - cx, 31 - cy
            if self.desvia and self.azar.random() < self.desvia:
                cx = min(max(cx + self.azar.choice((-1, 0, 1)), 0), 17)
                cy = min(max(cy + self.azar.choice((-1, 1)), 0), 31)
            (mias if equipo == yo else suyas).append(UnitDetection(tropa, Position(confianza, cx, cy)))
        if self.parpadea[yo] and "f" not in self.sin[yo]:
            self._fantasmas(s["tick"], yo, mias, suyas)
        j = s["players"][yo]
        elixir = max(0, j["elixir_milli"] - 1000 * j["pending_cost"]) // 1000
        mano = [self.carta_de.get(c) for c in j["hand"]]
        sigue = self.carta_de.get(j["next_card"])
        if self.parpadea[yo] and "m" not in self.sin[yo]:
            sigue, *mano = self._reparte(s["tick"], yo, [sigue, *mano])
        if self.lee_mal:
            todas = [c for c in (*mano, sigue) if c]
            mano = [None if (v := self.azar.random()) < self.lee_mal else self.azar.choice(todas) if todas and v < 2 * self.lee_mal else c
                    for c in mano]
            if self.azar.random() < self.lee_mal:
                elixir = min(10, max(0, elixir + self.azar.choice((-1, 1))))
        t = s["tick"] / TICKS_S
        vida = [list(p["tower_hp"]) for p in s["players"]]
        if self.tira_torre[yo]:                           # como hacía el lector del framework en el celular (juego/torres.py)
            if self.caidas[yo] is None:
                self.enteras = getattr(self, "enteras", None) or vida[yo][1]
                self.caidas[yo] = next((k for k in (1, 2) if vida[yo][k] < self.enteras * 2 / 3), None)
            if self.caidas[yo]:
                vida[yo][self.caidas[yo]] = 0
        izq, der = (1, 2) if yo == 0 else (2, 1)          # al girar el tablero, izquierda y derecha se cambian
        el = 1 - yo
        return State(
            allies=mias, enemies=suyas, elixir=int(elixir),
            towers=Towers(left_enemy_princess=Tower(hp=vida[el][izq]), right_enemy_princess=Tower(hp=vida[el][der]),
                          left_ally_princess=Tower(hp=vida[yo][izq]), right_ally_princess=Tower(hp=vida[yo][der]),
                          enemy_king=Tower(hp=vida[el][0]), ally_king=Tower(hp=vida[yo][0], level=11)),
            timer=Timer(time_left=math.ceil(max(0.0, (300 if s["overtime"] else 180) - t)), overtime=s["overtime"]),
            cards=[sigue, *mano],
            ready=[i for i, c in enumerate(mano) if c is not None and elixir >= c.cost],
            screen=ScreenName.IN_GAME)


@dataclass
class Resultado:
    ganador: int              # 0, 1 o -1 si empatan
    coronas: tuple[int, int]
    segundos: float
    jugadas: tuple[int, int]  # aceptadas por el simulador
    rechazadas: tuple[int, int]


def jugar(motor: Motor, politicas, mazos, semilla: int, nivel=11, al_mirar=None, diario=None) -> Resultado:
    """``politicas``: dos funciones ``crear(mazo, reloj)`` que devuelven algo con ``choose(state)``. ``diario``: una lista donde apuntar
    cada carta que sale, (tick, lado, carta, x, y) en milésimas de casilla."""
    random.seed(semilla)                                  # las reglas del framework desempatan al azar
    motor.empezar(mazos, semilla, nivel)
    s = motor.foto()
    reloj = lambda: s["tick"] / TICKS_S                   # noqa: E731
    jugadores = []
    for crear, mazo in zip(politicas, mazos):
        cartas, formas = separa(mazo)
        jugadores.append(crear(cartas, reloj))
        jugadores[-1].formas = formas                     # cada uno sabe cuáles de las suyas evolucionan
        jugadores[-1].heroes = [c for c, f in zip(cartas, formas) if f == 2]
    bien, mal = [0, 0], [0, 0]
    vistas = [deque(maxlen=motor.tarde + 1), deque(maxlen=motor.tarde + 1)]
    cola, pendiente = [], [None, None]                    # toques en camino, y la carta que cada bot espera ver salir
    limpias = [deque(maxlen=motor.tarde + 1), deque(maxlen=motor.tarde + 1)]     # para quien pide ver también sin errores
    while not s["game_over"] and s["tick"] <= FIN + 200:
        ordenes, de = [], []
        for yo, p in enumerate(jugadores):
            vistas[yo].append(motor.estado(s, yo))
            estado = vistas[yo][0]                        # con retraso, la imagen de hace un momento
            if getattr(p, "quiere_limpio", False):
                limpias[yo].append(motor.limpio(s, yo))
                p.limpio = limpias[yo][0]
            lento = motor.toque and yo in motor.lentos
            if lento and (q := pendiente[yo]):      # como el framework: no decide nada hasta verla salir o cansarse
                if not q.landed(estado) and reloj() < q.deadline:
                    continue
                pendiente[yo] = None
            if (pulsa := getattr(p, "habilidad", None)) and (lista := s["players"][yo]["abilities"]) and lista[0][0]:
                if pulsa(estado, lista[0][2]):
                    ordenes.append((yo, BOTON, 0, 0))
                    de.append(yo)
            jugada = p.choose(estado)
            if jugada is None:
                continue
            try:
                check(estado, jugada)
            except PlayRejected:
                mal[yo] += 1
                continue
            x, y = jugada.tile_x, jugada.tile_y
            if yo:
                x, y = 17 - x, 31 - y
            orden = yo, jugada.hand_index, x * CASILLA + CASILLA // 2, y * CASILLA + CASILLA // 2
            if lento:
                carta = estado.cards[jugada.hand_index + 1]
                cola.append((s["tick"] + motor.toque * MIRADA, orden, motor.id_de[carta.name]))
                pendiente[yo] = Tirada(carta, jugada.hand_index, x, y, estado.elixir, reloj(), reloj() + motor.espera)
                continue
            ordenes.append(orden)
            de.append(yo)
        for _, orden, carta in [q for q in cola if q[0] <= s["tick"]]:
            motor.otra_carta[orden[0]] += s["players"][orden[0]]["hand"][orden[1]] != carta
            ordenes.append(orden)
            de.append(orden[0])
        cola = [q for q in cola if q[0] > s["tick"]]
        manos = [p["hand"] for p in s["players"]]
        for yo, o, r in zip(de, ordenes, motor.b.step(ordenes, MIRADA)):
            if o[1] == BOTON:
                motor.habilidades[yo] += r[1] == 0
            elif r[1] == 0:
                if diario is not None and (c := motor.carta_de.get(manos[yo][o[1]])):
                    diario.append((s["tick"], yo, c.name, o[2] * 1000 // CASILLA, o[3] * 1000 // CASILLA))
                bien[yo] += 1
            else:
                mal[yo] += 1
        s = motor.foto()
        if al_mirar:
            al_mirar(s)
    return Resultado(s["winner"], tuple(p["crowns"] for p in s["players"]), s["tick"] / TICKS_S,
                     tuple(bien), tuple(mal))
