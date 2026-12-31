"""Repite aquí una partida grabada en el PC (el .zip de juego/grabar.py) y dice qué leyó mal el bot.

    python -m evaluacion.repasar partida.zip
"""
from __future__ import annotations

import functools
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import UNKNOWN_TIME, Timer
from clashroyalebuildabot.game.towers import UNKNOWN_HP, Tower, Towers
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

from juego.grabar import TORRES
from simulador.nombres import separa


def lee(ruta, carpeta: str = "") -> tuple[dict, list[dict]]:
    with zipfile.ZipFile(ruta) as z:
        return (json.loads(z.read(carpeta + "mazo.json")),
                [json.loads(x) for x in z.read(carpeta + "miradas.jsonl").decode("utf-8").splitlines()])


def carpetas(ruta) -> list[str]:
    """Las partidas del informe: "" es la última y las demás van en ``otras/``."""
    with zipfile.ZipFile(ruta) as z:
        return sorted((n.removesuffix("miradas.jsonl") for n in z.namelist() if n.endswith("miradas.jsonl")), key=lambda n: (n != "", n))


def estado(m: dict) -> State:
    """Lo mismo que vio el bot en esa mirada."""
    def tropas(lista):
        return [UnitDetection(getattr(Units, n.upper()), Position(c, x, y)) for n, x, y, c in lista]
    return State(allies=tropas(m["mias"]), enemies=tropas(m["suyas"]), elixir=m["elixir"],
                 towers=Towers(**{n: Tower(hp=v, level=nivel) for n, (v, nivel) in zip(TORRES, m["torres"])}),
                 timer=Timer(time_left=m["queda"], overtime=m["extra"]),
                 cards=[getattr(Cards, c.upper()) if c else None for c in m["cartas"]], ready=m["listas"], screen=ScreenName.IN_GAME)


def repasa(mazo, miradas, crear=None):
    """Vuelve a pasar la partida por el bot de ahora. Devuelve la política y sus jugadas: [segundo, jugada]."""
    import yaml

    from juego.kata import abrir
    ahora = [0.0]
    cartas, formas = separa(mazo["mazo"])
    if crear is None:
        ajustes = yaml.safe_load((Path(__file__).parents[1] / "ajustes.yaml").read_text(encoding="utf-8"))
        quien = "especialista" if mazo.get("cerebro") == "especialista" else ajustes.get("cerebro", "kata")
        crear = functools.partial(abrir, quien)
    p = crear(cartas, reloj=lambda: ahora[0])
    p.formas = formas
    jugadas = []
    for m in miradas:
        ahora[0] = m["t"]
        if j := p.choose(estado(m)):
            jugadas.append((m["t"], j))
    return p, jugadas


def main():
    for carpeta in carpetas(sys.argv[1]):
        print(f"\n== {carpeta or 'última partida'}")
        cuenta(*lee(sys.argv[1], carpeta))


def cuenta(mazo, miradas):
    t0, t1 = miradas[0]["t"], miradas[-1]["t"]
    pausas = sorted((b["t"] - a["t"] for a, b in zip(miradas, miradas[1:])), reverse=True)
    tarda = sorted(m["tarda"] for m in miradas)
    print(f"{len(miradas)} miradas en {t1 - t0:.0f} s. Entre miradas: normal {pausas[len(pausas) // 2]:.2f} s, peor {pausas[0]:.2f} s")
    print(f"Decidir tarda: normal {tarda[len(tarda) // 2]:.2f} s, peor {tarda[-1]:.2f} s")
    print("Cartas tiradas:", sum(m["jugada"] is not None for m in miradas), " Fallos:", miradas[-1]["fallos"], miradas[-1].get("error", ""))
    print("Sin leer: carta", Counter(c is None for m in miradas for c in m["cartas"])[True],
          "torres", dict(Counter(n for m in miradas for n, v in zip(TORRES, m["torres"]) if v[0] == UNKNOWN_HP)),
          "reloj", sum(m["queda"] == UNKNOWN_TIME for m in miradas))
    print("Tropas vistas mías", Counter(u[0] for m in miradas for u in m["mias"]).most_common(12))
    print("Tropas vistas suyas", Counter(u[0] for m in miradas for u in m["suyas"]).most_common(16))
    p, jugadas = repasa(mazo, miradas)
    print(f"El bot de ahora, viendo lo mismo: {len(jugadas)} cartas, fallos {p.fallos} {p.ultimo_error or ''}")


if __name__ == "__main__":
    main()
