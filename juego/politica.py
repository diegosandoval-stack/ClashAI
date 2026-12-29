"""El puente entre lo que ve ClashRoyaleBuildABot y el cerebro entrenado."""
from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for
from clashroyalebuildabot.game import game_data
from clashroyalebuildabot.game.cards import Cards

from cerebro import features as F
from cerebro.modelo import Cerebro
from juego.defensa import Defensa

RAIZ = Path(__file__).resolve().parents[1]
CADA = 0.5            # segundos entre decisiones
PAUSA = 1.0           # descanso tras jugar
MITAD = 14            # última fila de mi lado


def cargar_cerebro(ruta: Path = RAIZ / "modelo" / "cerebro.pt") -> Cerebro:
    m = Cerebro()
    m.load_state_dict(torch.load(ruta, map_location="cpu", weights_only=True)["modelo"])
    return m.eval()


def _carta_de_cada_tropa() -> dict[str, int]:
    """Qué carta delata cada tropa. Las que salen de varias cartas y no tienen una con su nombre se ignoran."""
    duenas: dict[str, set[int]] = {}
    for nombre in F.CARTAS:
        carta = getattr(Cards, nombre.upper(), None)
        for u in carta.units if carta else ():
            duenas.setdefault(F.normal(u.name), set()).add(F.carta_id(nombre))
    mapa = {}
    for tropa, ids in duenas.items():
        directa = F.ID.get(tropa) or F.ID.get(tropa + "s")
        if directa:
            mapa[tropa] = directa
        elif len(ids) == 1:
            mapa[tropa] = next(iter(ids))
    mapa.pop("brawler", None)          # sale de la jaula al romperse: no es una jugada nueva
    return mapa


TROPA_A_CARTA = _carta_de_cada_tropa()
# Salen de otra tropa, no de la mano: verlas no es una carta nueva.
CRIAS = {"hog", "golemite", "lavapup", "phoenixegg", "phoenixsmall", "elixirgolemmedium", "elixirgolemsmall", "royalguardian"}
# Con una de estas a la vista (o vista hace poco), las ha puesto ella.
PADRES = {
    "skeleton": {"witch", "tombstone", "nightwitch", "skeletonbarrel", "skeletonking", "graveyard"},
    "goblin": {"goblindrill", "suspiciousbush"}, "speargoblin": {"goblinhut", "goblingiant"},
    "barbarian": {"battleram", "barbarianhut"}, "bat": {"nightwitch"}, "firespirit": {"furnace"},
}
# Estas las sacan de una en una (el Mortero evolucionado dispara duendes); si aparecen varias de golpe, es una carta.
PADRES_DE_UNO = {"goblin": {"mortar"}}
# Evolucionado, saca copias suyas al pegar: no son otra carta.
CON_COPIAS = {"royalghost"}
# Tropas que salen de varias cartas: se distinguen por cuántas hay y dónde caen.
GRUPOS = {"skeleton", "goblin", "speargoblin", "minion", "barbarian", "musketeer", "royalrecruit"}
FAMILIA = {F.carta_id(otra): F.carta_id(base) for base, otras in {
    "skeletons": ["skeleton_army"], "goblins": ["goblin_gang", "goblin_barrel"], "minions": ["minion_horde"],
    "barbarians": ["barbarian_barrel"], "musketeer": ["three_musketeers"], "royal_recruits": ["royal_delivery"]}.items()
    for otra in otras}
PANDILLA, LANZAS = F.carta_id("goblin_gang"), F.carta_id("spear_goblins")


def carta_de_grupo(nombre, n, sitios, lanzas=()) -> int:
    """Qué carta sacó ``n`` tropas iguales en ``sitios`` (las del rival, con mi lado abajo). 0: ninguna.

    ``lanzas``: dónde hay duendes con lanza recién salidos; la Pandilla saca de los dos."""
    fondo = min(y for _, y in sitios)
    carta = None
    if nombre == "skeleton" and n >= 6:
        carta = "skeleton_army"
    elif nombre == "minion" and n >= 4:
        carta = "minion_horde"
    elif nombre == "musketeer" and n >= 3:
        carta = "three_musketeers"
    elif nombre == "royalrecruit" and n < 3:
        carta = "royal_delivery"
    elif nombre == "barbarian" and n < 3:
        if n == 2:
            return 0                                       # aún faltan por salir, o son los del ariete
        carta = "barbarian_barrel"
    elif nombre == "goblin" and n < 4 and any(abs(x - a) + abs(y - b) <= 4 for x, y in sitios for a, b in lanzas):
        carta = "goblin_gang"
    elif nombre == "goblin" and fondo < 12:                # en mi campo solo caen los del barril
        carta = "goblin_barrel"
    return F.carta_id(carta) if carta else TROPA_A_CARTA.get(nombre, 0)


RETROCEDE = 3         # casillas: más de lo que empuja un golpe
_CASAS = {F.normal(n) for n, d in game_data.data()["units"].items() if d["building"]}
EDIFICIOS = {c for tropa, c in TROPA_A_CARTA.items() if tropa in _CASAS}
CONGELADO = 3.5       # segundos sin moverse ni el reloj ni el elixir: se cortó internet y el juego está parado
MEMORIA_VISTA = 4.0   # el detector pierde tropas a ratos; no es una jugada nueva si vuelve pronto
MEMORIA_CRIA = 2.0    # una cría que se deja de ver más que esto ya no se reconoce como cría
MEMORIA_OCULTA = 20.0  # el Fantasma se esconde y reaparece en mi lado, donde el rival no puede sacar cartas


class PoliticaCerebro:
    """Cumple la interfaz ``Policy`` del framework: ``choose(state) -> Play | None``."""

    def __init__(self, mazo: list[str], cerebro: Cerebro | None = None, umbral: float = 0.38, reloj=time.monotonic,
                 reglas=None):
        self.mazo = sorted(F.carta_id(c) for c in mazo)
        if len(self.mazo) != 8 or 0 in self.mazo:
            raise ValueError(f"el mazo debe tener 8 cartas conocidas: {mazo}")
        self.cerebro = cerebro or cargar_cerebro()
        self.umbral = umbral          # más bajo = más agresivo
        self.reloj = reloj
        self.reglas = reglas          # política que defiende: la red no ve dónde están las tropas
        self.jugadas = 0              # total desde que arrancó (para el informe)
        self._nueva_partida()

    def _nueva_partida(self):
        self.eventos: list[tuple[float, int, bool, int, int]] = []
        self.inicio = None
        self.leido, self.cambio, self.veces = None, 0.0, 0
        self.gotas = None, 0.0                             # elixir que se lee y desde cuándo
        self.t = 0.0
        self.ultima_decision = -9.0
        self.pausa_hasta = -9.0
        self.presentes: dict[str, float] = {}      # tropa rival -> último segundo en que se vio
        self.crias: dict[str, list] = {}           # tropa -> [(segundo, cuántas)] que salieron de otra tropa
        self.dudas: dict[int, tuple] = {}          # carta -> (desde cuándo, miradas, cuántas tropas)
        self.vistas: dict[int, list[tuple[float, int]]] = {}
        self.sitios = {}                                   # carta -> dónde se vio en los últimos segundos
        self.pendiente = None         # (id, x, y, elixir_antes, t)

    def segundo_de_partida(self, state) -> float:
        """La pantalla da segundos enteros y a veces falla: los decimales los pone el reloj del PC, y lo leído lo corrige."""
        ahora = self.reloj()
        quedan, extra = state.timer.time_left, state.timer.overtime
        t = None if self.inicio is None else ahora - self.inicio
        if state.elixir != self.gotas[0]:
            self.gotas = state.elixir, ahora
        if t is not None and t >= 175 and abs(300 - quedan - t) <= 10:
            extra = True                                      # al empezar la prórroga se lee "2:00" sin el "+": no es otra partida
        if 0 <= quedan <= 180:
            leido = (300.0 if extra else 180.0) - quedan          # van entre ``leido`` y ``leido + 1`` segundos
            if leido != self.leido:
                self.leido, self.cambio, self.veces = leido, ahora, 0
            self.veces += 1
            if t is not None and 0 < leido < 175 and state.elixir < 10 and ahora - max(self.cambio, self.gotas[1]) > CONGELADO:
                t = min(t, leido + 1)                             # si no, al volver la conexión parecería otra partida y lo olvidaría todo
            fresco = ahora - self.cambio < 1.5 or leido == 0      # si no se lee, el framework repite lo último
            if t is None:
                t = leido
            elif fresco and abs(leido - t) <= 3:
                t = min(max(t, leido), leido + (1.6 if leido else 1))      # margen: una lectura puede faltar
            elif fresco and self.veces >= 2:                      # un salto así hay que verlo dos veces
                if leido < t - 20:                                # el reloj retrocedió: empezó otra partida
                    self._nueva_partida()
                t = leido
        self.t = t or 0.0
        self.inicio = ahora - self.t
        return self.t

    def _ver_rival(self, state, t):
        """Una tropa rival nueva cuenta como que jugó esa carta. Los hechizos que no dejan tropas no se ven."""
        grupos: dict[str, list] = {}
        for d in state.enemies:
            grupos.setdefault(F.normal(d.unit.name), []).append((d.position.tile_x, d.position.tile_y))
        self.presentes.update((n, t) for n in grupos)
        nombres = {n for n, tv in self.presentes.items() if t - tv < MEMORIA_VISTA}
        ahora: Counter = Counter()
        sitio = {}
        for nombre, sitios in grupos.items():
            cid = TROPA_A_CARTA.get(nombre)
            if cid and nombre not in CRIAS and not self._es_cria(nombre, len(sitios), t, nombres):
                ahora[cid] += len(sitios)
                sitio[cid] = nombre, sitios
        for cid in sorted(ahora, key=lambda c: F.NOMBRES[c - 1] == "spear_goblins"):       # la Pandilla se decide por los duendes
            n, (nombre, sitios) = ahora[cid], sitio[cid]
            if nombre in CON_COPIAS:
                n, sitios = 1, sitios[:1]
            memoria = MEMORIA_OCULTA if nombre in CON_COPIAS and all(y <= MITAD for _, y in sitios) else MEMORIA_VISTA
            antes = [(tv, nv) for tv, nv in self.vistas.get(cid, []) if t - tv < memoria]
            otra = nombre not in GRUPOS and self._aparece_atras(cid, sitios, t)
            if n > max((nv for _, nv in antes), default=0) or otra:
                if nombre in GRUPOS:                       # varias cartas la sacan: se cuenta en dos miradas antes de decidir
                    t0, veces, mas = self.dudas.get(cid, (t, 0, 0))
                    if t - t0 > 1:
                        t0, veces, mas = t, 0, 0
                    self.dudas[cid] = t0, veces + 1, max(mas, n)
                    if not veces:
                        continue
                    n = self.dudas.pop(cid)[2]
                lanzas = grupos.get("speargoblin", ()) if not self.vistas.get(LANZAS) or t - self.vistas[LANZAS][-1][0] > 1 else ()
                carta = carta_de_grupo(nombre, n, sitios, lanzas)
                ultima = max(((te, c) for te, c, mia, _, _ in self.eventos
                              if not mia and (FAMILIA.get(c, c) == FAMILIA.get(cid, cid) or (c, cid) == (PANDILLA, LANZAS))),
                             default=None)
                # Si acaba de salir una de la familia, solo cuenta si ahora se ve que era la grande.
                if carta and (ultima is None or t - ultima[0] >= 6 or (ultima[1] == cid != carta and t - ultima[0] < 2)):
                    x, y = sitios[-1]
                    self.eventos.append((t, carta, False, int(np.clip(x, 0, F.W - 1)), int(np.clip(y, 0, F.H - 1))))
            self.vistas[cid] = [(t, n)] if otra else [*antes, (t, n)]
            self.sitios[cid] = [] if otra else [s for s in self.sitios.get(cid, []) if t - s[0] < MEMORIA_VISTA]
            self.sitios[cid] += [(t, x, y) for x, y in sitios]

    def _es_cria(self, nombre, n, t, nombres) -> bool:
        """La sacó otra tropa. Lo sigue siendo mientras se vea, aunque su madre ya haya muerto, si no aparecen más."""
        if nombre not in PADRES:
            return False
        antes = [(tv, nv) for tv, nv in self.crias.get(nombre, []) if t - tv < MEMORIA_CRIA]
        habia = max((nv for _, nv in antes), default=0)
        si = bool(PADRES[nombre] & nombres) or n <= habia + bool(PADRES_DE_UNO.get(nombre, set()) & nombres)
        self.crias[nombre] = [*antes, (t, n)] if si else []
        return si

    def _aparece_atras(self, cid, sitios, t):
        """¿Hay una lejos y por detrás de donde se vio la última? Las tropas no retroceden: murió aquella y repitió la carta."""
        antes = [(x, y) for tv, x, y in self.sitios.get(cid, []) if t - tv < MEMORIA_VISTA]
        if cid in EDIFICIOS:                               # no se mueven: en otro sitio, es otro
            return bool(antes) and any(all(max(abs(x - a), abs(y - b)) >= RETROCEDE for a, b in antes) for x, y in sitios)
        return bool(antes) and any(all(y > b + RETROCEDE or (y >= b and abs(x - a) > 2 * RETROCEDE) for a, b in antes)
                                   for x, y in sitios)

    def _confirmar(self, state, t):
        """Mi carta solo entra al historial cuando la pantalla muestra que salió."""
        if self.pendiente is None:
            return
        cid, x, y, antes, tp = self.pendiente
        en_mano = {F.carta_id(c.name) for c in state.cards[1:] if c is not None}
        if cid not in en_mano or state.elixir < antes:
            self.eventos.append((tp, cid, True, x, y))
            self.jugadas += 1
            self.pendiente = None
        elif t - tp > 2.0:
            self.pendiente = None

    @torch.no_grad()
    def choose(self, state) -> Play | None:
        t = self.segundo_de_partida(state)
        self._ver_rival(state, t)
        self._confirmar(state, t)
        if self.pendiente is not None or t < self.pausa_hasta or t - self.ultima_decision < CADA:
            return None
        self.ultima_decision = t
        propia = isinstance(self.reglas, Defensa)          # la propia vigila también antes de que crucen el río
        if self.reglas is not None and (propia or any(d.position.tile_y <= MITAD for d in state.enemies)):
            jugada = self.reglas.choose(state)
            if jugada is not None:
                carta = state.cards[jugada.hand_index + 1]
                return self._apuntar(F.carta_id(carta.name), jugada, state, t)
            if state.elixir < 10 and not (propia and self.reglas.deja_atacar):
                return None
        disponibles = {F.carta_id(c.name): (i, c) for i, c in affordable_hand(state)}
        if propia:
            disponibles = {k: v for k, v in disponibles.items() if self.reglas.puede_atacar(v[1], state)}
        mascara = np.array([c in disponibles for c in self.mazo])
        if not mascara.any():
            return None
        ult_mia = next((e[0] for e in reversed(self.eventos) if e[2]), None)
        ult_suya = next((e[0] for e in reversed(self.eventos) if not e[2]), None)
        h_ids, h_feat = F.historial(self.eventos, t)
        esc = torch.tensor([F.escalares(t, float(state.elixir), ult_mia, ult_suya)], dtype=torch.float32)
        mazo = torch.tensor([self.mazo])
        en_mano = {F.carta_id(c.name) for c in state.cards[1:] if c is not None}
        mano = torch.tensor([[c in en_mano for c in self.mazo]])
        c = self.cerebro.contexto(torch.from_numpy(h_ids).long()[None], torch.from_numpy(h_feat)[None], esc, mazo, mano)
        ganas = float(torch.sigmoid(self.cerebro.momento(c))[0])
        if ganas < self.umbral and state.elixir < 10:
            return None
        puede = torch.from_numpy(mascara)[None]
        indice = int(self.cerebro.cartas(c, esc, mazo, puede).argmax())
        cid = self.mazo[indice]
        posicion, carta = disponibles[cid]
        logits = self.cerebro.casillas(c, torch.tensor([cid]))[0]
        legales = torch.full_like(logits, float("-inf"))
        for x, y in tiles_for(carta, state):
            legales[y * F.W + x] = 0.0
        casilla = int((logits + legales).argmax())
        x, y = casilla % F.W, casilla // F.W
        return self._apuntar(cid, Play(posicion, x, y), state, t)

    def _apuntar(self, cid, jugada, state, t):
        self.pendiente = (cid, jugada.tile_x, jugada.tile_y, state.elixir, t)
        self.pausa_hasta = t + PAUSA
        return jugada
