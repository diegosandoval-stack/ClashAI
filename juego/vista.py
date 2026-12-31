"""La partida en la ventana de PowerShell: el campo visto desde arriba, lo que ve el bot y lo que está pensando.

Dibuja en un hilo aparte: si la ventana se atasca (al seleccionar texto con el ratón se congela), el bot sigue jugando.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from collections import deque

from cerebro import features as F

CADA = 0.4            # segundos entre dibujos
ANCHO, FILAS = 18, 16                  # cada renglón son dos casillas de alto
AZUL, ROJO, AMARILLO, VERDE, GRIS, MORADO, NADA = ("\x1b[96m", "\x1b[91m", "\x1b[93m", "\x1b[92m", "\x1b[90m", "\x1b[95m", "\x1b[0m")
TORRES = (("left_enemy_princess", 3, 25), ("right_enemy_princess", 14, 25), ("enemy_king", 8, 29),
          ("left_ally_princess", 3, 6), ("right_ally_princess", 14, 6), ("ally_king", 8, 2))
ESPANOL = {
    "archers": "Arqueras", "archer": "Arquera", "arrows": "Flechas", "baby_dragon": "Bebé dragón", "balloon": "Globo", "barbarian": "Bárbaro",
    "bat": "Murciélago", "bats": "Murciélagos", "bomber": "Bombardero", "cannon": "Cañón", "dark_prince": "Príncipe oscuro",
    "electro_wizard": "Mago eléctrico", "fireball": "Bola de fuego", "giant": "Gigante", "giant_snowball": "Bola de nieve",
    "goblin": "Duende", "goblin_barrel": "Barril de duendes", "goblin_cage": "Jaula del forzudo", "goblin_giant": "Gigante duende",
    "goblins": "Duendes", "golem": "Gólem", "guard": "Guardia", "hog_rider": "Montapuercos", "ice_golem": "Gólem de hielo",
    "ice_spirit": "Espíritu de hielo", "ice_wizard": "Mago de hielo", "knight": "Caballero", "lightning": "Rayo", "lumberjack": "Leñador",
    "mega_knight": "Megacaballero", "mega_minion": "Megaesbirro", "minion": "Esbirro", "minions": "Esbirros", "minipekka": "Mini P.E.K.K.A",
    "musketeer": "Mosquetera", "night_witch": "Bruja nocturna", "pekka": "P.E.K.K.A", "poison": "Veneno", "prince": "Príncipe",
    "princess": "Princesa", "royal_giant": "Gigante noble", "skeleton": "Esqueleto", "skeletons": "Esqueletos", "sparky": "Chispitas",
    "spear_goblin": "Duende lanza", "the_log": "Tronco", "tombstone": "Lápida", "valkyrie": "Valquiria", "witch": "Bruja",
    "wizard": "Mago", "zap": "Descarga"}


def nombre(carta) -> str:
    if isinstance(carta, int):
        carta = F.NOMBRES[carta - 1] if carta > 0 else ""
    return ESPANOL.get(carta, carta.replace("_", " ").capitalize())


def dibuja(d: dict) -> str:
    """El texto de la pantalla a partir de lo apuntado en ``Vista.mirar``."""
    campo = [[f"{GRIS} . {NADA}"] * ANCHO for _ in range(FILAS)]
    rio = FILAS // 2 - 1
    for x in range(ANCHO):
        campo[rio][x] = f"{GRIS}{' = ' if x in (3, 14) else '~~~'}{NADA}"
    for x, y, vida, mia in d["torres"]:
        if vida != 0:
            campo[FILAS - 1 - y // 2][x] = f"{AZUL if mia else ROJO}[#]{NADA}"
    for n, x, y, mia in d["tropas"]:
        campo[FILAS - 1 - min(max(y, 0), 31) // 2][min(max(x, 0), 17)] = f"{AZUL if mia else ROJO}{nombre(n)[:3]:3}{NADA}"
    if d["marca"]:
        x, y = d["marca"]
        campo[FILAS - 1 - y // 2][x] = f"{AMARILLO}(X){NADA}"
    lado = [f"{AMARILLO}EL BOT{NADA}   quedan {int(d['queda']) // 60}:{int(d['queda']) % 60:02}{' extra' if d['extra'] else ''}",
            f"Elixir  {MORADO}{'#' * d['elixir']}{GRIS}{'-' * (10 - d['elixir'])}{NADA} {d['elixir']}",
            "Mano    " + ", ".join(nombre(c) if c else "?" for c in d["mano"]),
            f"Sigue   {nombre(d['sigue']) if d['sigue'] else '?'}", "",
            f"{AMARILLO}LO QUE CREE DE TI{NADA}"]
    if d["rival"]:
        elixir, tiene, gasto = d["rival"]
        lado += [f"Elixir  {MORADO}{'#' * round(elixir)}{GRIS}{'-' * (10 - round(elixir))}{NADA} {elixir:.0f}",
                 "Tienes  " + (", ".join(map(nombre, tiene[:4])) or "aún no sabe"),
                 "Gastaste " + (", ".join(map(nombre, gasto[:4])) or "nada")]
    lado += ["", f"{AMARILLO}QUÉ PIENSA{NADA}"]
    if d["idea"]:
        tirar, cartas = d["idea"]
        lado.append(f"{'Ganas de tirar' if tirar >= .5 else 'Prefiere esperar'}: {100 * max(tirar, 1 - tirar):.0f} %")
        lado += [f"  {nombre(c):18.18}{VERDE}{'#' * round(12 * p)}{NADA} {100 * p:.0f} %" for c, p in cartas]
    else:
        lado.append("Junta elixir")
    lado += ["", f"{AMARILLO}ÚLTIMAS JUGADAS{NADA}", *(f"  {t}  {nombre(c)} en ({x}, {y})" for t, c, x, y in d["jugadas"])]
    filas = ["".join(f) for f in campo]
    alto = max(len(filas), len(lado))
    filas += [" " * 3 * ANCHO] * (alto - len(filas))
    lado += [""] * (alto - len(lado))
    return "\n".join(f"{a}  {b}" for a, b in zip(filas, lado)) + f"\n{AZUL}azul: el bot{NADA}   {ROJO}rojo: tú{NADA}   {AMARILLO}(X): última carta{NADA}   {GRIS}P: parar o cambiar de bot{NADA}"


class Vista:
    def __init__(self, sale=None, reloj=time.monotonic):
        self.sale, self.reloj = sale or sys.stdout, reloj
        self.jugadas, self.marca, self.ultima, self.rota = deque(maxlen=4), None, -99.0, False
        self.dato, self.hay, self.hilo = None, threading.Event(), None

    def mirar(self, state, jugada, politica) -> None:
        """Apunta lo que hay que dibujar. Nunca espera a la ventana ni lanza errores."""
        if self.rota:
            return
        try:
            t = self.reloj()
            if jugada is not None:
                x, y = jugada.tile_x, jugada.tile_y
                queda = int(state.timer.time_left)
                self.jugadas.appendleft((f"{queda // 60}:{queda % 60:02}", state.cards[jugada.hand_index + 1].name, x, y))
                self.marca = t, (x, y)
            elif t - self.ultima < CADA:
                return
            self.ultima = t
            self.dato = self._dato(state, politica, t)
            self.hay.set()
            if self.hilo is None:
                self.hilo = threading.Thread(target=self._pinta, daemon=True)
                self.hilo.start()
        except Exception:
            from loguru import logger
            self.rota = True
            logger.exception("La vista falló; el bot sigue jugando")

    def _dato(self, s, politica, t):
        espejo = getattr(politica, "espejo", None)
        return {
            "queda": s.timer.time_left, "extra": s.timer.overtime, "elixir": min(10, max(0, int(s.elixir))),
            "mano": [c.name if c else None for c in s.cards[1:]], "sigue": s.cards[0].name if s.cards and s.cards[0] else None,
            "torres": [(x, y, getattr(s.towers, n).hp, "ally" in n) for n, x, y in TORRES],
            "tropas": [(u.unit.name, u.position.tile_x, u.position.tile_y, mia) for mia, us in ((False, s.enemies), (True, s.allies)) for u in us],
            "marca": self.marca[1] if self.marca and t - self.marca[0] < 2 else None,
            "rival": espejo.del_rival() if espejo is not None else None, "idea": getattr(politica, "idea", None),
            "jugadas": list(self.jugadas)}

    def _pinta(self):
        try:
            os.system("")                                  # la consola de Windows enciende así los colores
            if hasattr(self.sale, "reconfigure"):
                self.sale.reconfigure(errors="replace")
            while True:
                self.hay.wait()
                self.hay.clear()
                self.sale.write("\x1b[H\x1b[2J" + dibuja(self.dato) + "\n")
                self.sale.flush()
        except Exception:
            self.rota = True
