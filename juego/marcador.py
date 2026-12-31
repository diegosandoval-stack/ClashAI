"""Quién va ganando la serie de amistosas. Lo dice el dueño: leer el final en la pantalla no es de fiar. Lo anota el Claude del PC:

    python -m juego.marcador bot|dueño|empate|borrar        (sin nada: cómo va)

Se guarda en el PC (``marcador.jsonl``, fuera de git) y viaja dentro del .zip de ``juego/grabar.py``.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import yaml

ARCHIVO = Path(__file__).resolve().parents[1] / "marcador.jsonl"
META = 40             # la primera meta: que el bot gane al menos la mitad de 40 amistosas
QUIEN = ("bot", "dueño", "empate")


def _leer(archivo) -> list[dict]:
    try:
        lineas = Path(archivo).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [json.loads(x) for x in lineas if x.strip()]


def version() -> str:
    """Cambia si cambia el código con el que juega: la serie que cuenta para la meta es con la misma versión."""
    raiz, h = ARCHIVO.parent, hashlib.sha256()
    for f in sorted([*raiz.glob("juego/*.py"), *raiz.glob("espejo/*.cpp"), raiz / "ajustes.yaml"]):
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:8]


def anotar(quien: str, mazo, archivo: Path = ARCHIVO) -> str:
    if quien not in QUIEN:
        raise ValueError(f"resultado desconocido: {quien}")
    with open(archivo, "a", encoding="utf-8") as f:
        f.write(json.dumps({"fecha": time.strftime("%Y-%m-%d %H:%M"), "gana": quien, "mazo": list(mazo), "version": version()}, ensure_ascii=False) + "\n")
    return texto(archivo)


def borrar_ultimo(archivo: Path = ARCHIVO) -> str:
    """Por si se anotó mal."""
    partidas = _leer(archivo)[:-1]
    Path(archivo).write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in partidas), encoding="utf-8")
    return texto(archivo)


def texto(archivo: Path = ARCHIVO) -> str:
    partidas = _leer(archivo)
    if not partidas:
        return "Aún no hay amistosas anotadas."
    def cuenta(ps):
        return [sum(p["gana"] == q for p in ps) for q in QUIEN]
    bot, yo, empates = cuenta(partidas)
    linea = f"Amistosas: bot {bot}, tú {yo}" + (f", empates {empates}" if empates else "") + f". Van {len(partidas)}."
    if len(partidas) >= META:
        ultimas = cuenta(partidas[-META:])[0]
        linea += f" En las últimas {META} el bot ganó {ultimas}: " + ("meta cumplida." if ultimas * 2 >= META else f"le faltan {META // 2 - ultimas}.")
    return linea


def main(args):
    if not args:
        return print(texto())
    if args[0] == "borrar":
        return print(borrar_ultimo())
    from juego.mazo import guardado
    ajustes = yaml.safe_load((ARCHIVO.parent / "ajustes.yaml").read_text(encoding="utf-8"))
    print(anotar(args[0], guardado(ajustes["mazo"])))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
