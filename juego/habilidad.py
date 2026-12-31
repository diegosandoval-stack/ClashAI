"""Cuándo pulsar la habilidad del héroe. Regla simple y apagada por defecto (``habilidad=0``): mi héroe está en el campo y tiene enemigos cerca.

Solo sirve en el simulador: en el celular todavía no se sabe dónde está el botón (hace falta una foto de una partida con héroe).
"""
from __future__ import annotations

import math

CERCA = 5.0              # casillas
ESPERA = 3.0             # segundos sin volver a pedirla: la orden tarda en hacerse


def nombres_de(carta: str) -> set[str]:
    from clashroyalebuildabot.game.cards import Cards

    return {u.name for u in getattr(Cards, carta.upper()).units or ()}


def conviene(state, heroes: list[str], coste: float, minimo: int) -> bool:
    """``True`` si alguno de mis héroes tiene al menos ``minimo`` enemigos a ``CERCA`` casillas (con 9 de elixir o más, basta uno)."""
    if not minimo or state.elixir < coste:
        return False
    if state.elixir >= 9:
        minimo = 1
    mios = set().union(*(nombres_de(h) for h in heroes)) if heroes else set()
    return any(sum(math.hypot(a.position.tile_x - e.position.tile_x, a.position.tile_y - e.position.tile_y) <= CERCA
                   for e in state.enemies) >= minimo
               for a in state.allies if a.unit.name in mios)

