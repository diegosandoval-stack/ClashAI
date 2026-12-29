"""Otro cerebro para el mismo espejo: Mastermind v1 (Mr-Badass2/mastermind-v1, AGPL-3.0).

Aprendió con todo a nivel 11, como las amistosas. Su propio código (``bot.py``) corre sin tocar; aquí solo se le da la partida
en el formato de crforge que escribe ``espejo/v4.hpp`` y se recoge la jugada.
"""
from __future__ import annotations

import functools
import importlib.util
import os
from pathlib import Path
from types import SimpleNamespace as Cosa

import numpy as np

from .babaaini import PoliticaBabaaini
from .kata import _PI, Espejo, _p

CARPETA = Path(os.environ.get("MASTERMIND", Path(__file__).parents[1] / "mastermind-v1"))


def _esquema(meta):
    s, cab = meta["schema"], {}
    for i, n in enumerate(s["header_fields"]):
        cab.setdefault(n, []).append(i)
    return Cosa(header={k: tuple(v) for k, v in cab.items()}, entity={n: i for i, n in enumerate(s["entity_fields"])},
                entity_ints=s["entity_ints"], header_ints=s["header_ints"], max_entities=s["max_entities"], seat_ints=s["seat_ints"],
                actions=s["actions"], first_ability=s["first_ability"], buff_slots=s["buff_slots"], scales=s["scales"],
                kinds={"character": 1, "tower": 2, "projectile": 3, "area": 4}, slot_evolution=1, slot_hero=2,
                flags={n: 1 << i for i, n in enumerate(s["flag_names"])})


@functools.cache
def codigo():
    lugar = importlib.util.spec_from_file_location("mastermind_bot", CARPETA / "bot.py")
    modulo = importlib.util.module_from_spec(lugar)
    lugar.loader.exec_module(modulo)
    return modulo


class PoliticaMastermind(PoliticaBabaaini):
    nivel, escala = 11, 1.0

    def __init__(self, *args, **ajustes):
        super().__init__(*args, **ajustes)
        meta = self.idioma.meta
        nombres = meta["vocabulary"]["names"]
        self.nombres = nombres
        self.vector = Cosa(schema=_esquema(meta), metadata=meta, count=1, card_id=nombres.index,
                           observations=np.zeros((1, 2, 7024), np.int32), masks=np.zeros((1, 2, 2307), np.uint8))
        self.bot = self.red
        self.bot.bind(self.vector)

    def _abrir(self):
        return codigo().MastermindBot(device="cpu", threads=1)

    def _nueva_partida(self):
        super()._nueva_partida()
        self.empezada = False

    def _accion(self, o, m):
        if not self.empezada:
            self.empezada = True
            mazo = [self.nombres[i] for i in o[20:28]]
            self.bot.begin(0, 0, Cosa(deck=mazo, slots=o[81:89].tolist(), card_level=int(o[192]), rng=self.dado))
            self.sabido = mazo
            self._torres_del_principio(o)
        elif (mazo := [self.nombres[i] for i in o[20:28]]) != self.sabido:
            self._otro_mazo(mazo)
        self._velocidades(o)
        self.vector.observations[0, 0], self.vector.masks[0, 0] = o, m
        return int(self.bot.act(np.array([0]), np.array([0]))[0])

    def _torres_del_principio(self, o):
        """Su código necesita ver las seis torres en pie al empezar. Si el bot se enciende con alguna caída, se las da un campo nuevo."""
        enc, ent = self.bot.enc, self.vector.schema.entity
        def torres(o):
            filas = o[224:224 + 34 * o[48]].reshape(-1, 34)
            return filas[filas[:, ent["kind"]] == enc._k_tower]
        if len(torres(o)) == 6:
            return
        campo = Espejo(self.k.tablas, self.mazo, None, False)
        limpio, vale, mano = np.zeros(7024, np.int32), np.zeros(2307, np.uint8), np.zeros(4, np.int32)
        campo.lib.espejo_v4(campo.ptr, self.idioma.punteros, self.nivel, self.escala, 0, _p(limpio, _PI), vale.ctypes.data, _p(mano, _PI))
        filas = torres(limpio)
        filas = filas[np.lexsort((filas[:, ent["x"]], filas[:, ent["side"]]))]
        enc.tower_x[0], enc.tower_y[0], enc.tower_lvl[0] = filas[:, ent["x"]], filas[:, ent["y"]], filas[:, ent["level"]]
        enc.tower_ent[0] = enc._map_ents_vec(filas[:, ent["row"]])
        enc.tower_xy_known[0] = True

    def _velocidades(self, o):
        """Su código saca la velocidad de dos miradas separadas 5 ticks justos. Aquí el ritmo varía: se le pone dónde estaba cada
        una hace 5 ticks, según el desplazamiento que ya da el espejo."""
        enc, tick = self.bot.enc, int(o[0])
        if tick < int(enc.prev_tick[0]):                   # al final no hay más allá que mirar: sin esto creería que es otra partida
            enc.prev_tick[0] = tick
        if not 1 <= tick - int(enc.prev_tick[0]) <= 20:
            return
        filas = o[224:224 + 34 * o[48]].reshape(-1, 34)
        antes = enc.prev_ent_pos[0]
        enc.prev_ent_pos[0] = {i: ((x - dx) / 1000, (y - dy) / 1000)
                               for i, x, y, dx, dy in filas[:, [0, 4, 5, 12, 13]].tolist() if i in antes}
        enc.prev_tick[0] = tick - 5

    def _otro_mazo(self, mazo):
        """Ha aparecido una carta mía que no esperaba: se corrige el mazo sin que olvide lo que lleva visto de la partida."""
        enc, self.sabido = self.bot.enc, mazo
        ids = [enc.vocab.card_to_id.get(c, 1) for c in mazo]
        enc.deck_arr["card"][0] = ids
        enc.card_to_deck_pos[0, :] = -1
        for i, c in enumerate(ids):
            if 1 < c < 256:
                enc.card_to_deck_pos[0, c] = i
