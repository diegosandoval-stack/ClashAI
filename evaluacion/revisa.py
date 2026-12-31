"""Busca sola los fallos ya conocidos en una partida grabada: unas 10 líneas, sin cargar ningún modelo ni gastar en leer la partida.

    python -m evaluacion.revisa C:\\ClashAI\\partidas\\FECHA            # o el .zip de juego/grabar.py
    python -m evaluacion.revisa C:\\ClashAI\\partidas\\FECHA --guarda   # y la deja en resultados/grabadas, sin fotos, para la nube

Cada línea empieza por "bien" o por "MIRAR", con el momento del reloj donde pasa.
"""
from __future__ import annotations

import argparse
import json
import statistics
import zipfile
from collections import Counter
from pathlib import Path

from evaluacion.resumen import leer, reloj, segundo

GRABADAS = Path(__file__).parents[1] / "resultados" / "grabadas"
DE_MAS, RATO = 5, 10             # tropas del rival en la copia que no se ven, y segundos seguidos: el ejército fantasma del 30-12-2026
LLENO, ESPERA = 6, 6             # segundos con el elixir lleno, o con el rival en mi mitad, sin tirar nada
MITAD = 14                       # hasta esta fila es mi mitad


def abre(ruta: Path) -> list[dict]:
    if ruta.suffix != ".zip":
        return leer(ruta)
    import tempfile
    with zipfile.ZipFile(ruta) as z, tempfile.TemporaryDirectory() as d:
        z.extract("miradas.jsonl", d)
        return leer(Path(d))


def rachas(miradas, pasa, minimo):
    """Ratos seguidos en que ``pasa``: [(mirada en que empieza, segundos)]."""
    salen, desde, antes = [], None, None
    for m in miradas:
        if pasa(m) and (antes is None or m["t"] - antes["t"] < 3):
            desde = desde or m
        else:
            if desde and antes["t"] - desde["t"] >= minimo:
                salen.append((desde, antes["t"] - desde["t"]))
            desde = m if pasa(m) else None
        antes = m
    if desde and antes["t"] - desde["t"] >= minimo:
        salen.append((desde, antes["t"] - desde["t"]))
    return salen


def cuando(lista) -> str:
    return ", ".join(f"{reloj(m)} ({s:.0f} s)" for m, s in lista[:6])


def revisa(miradas, cerebro: str = "") -> list[tuple[bool, str]]:
    """[(está bien, qué)], de lo más grave a lo menos."""
    fin, dura, sale = miradas[-1], miradas[-1]["t"] - miradas[0]["t"], []
    def di(bien, si, no):
        sale.append((bool(bien), si if bien else no))
    fallos = fin["fallos"]
    error = next((m["error"] for m in miradas if m.get("error")), None)
    di(not error and fallos.get("ciego", 0) < 4, "sin errores al decidir", f"errores al decidir: {error}; a ciegas {fallos.get('ciego', 0)} veces")
    di(fallos.get("mazo", 0) < 5, "la mano no se bloquea", f"mano bloqueada: mazo {fallos.get('mazo')} en fallos (juego/mazo.py)")
    if "cerebros" in fin and cerebro != "especialista":   # el consejo son dos; con CRYPtonite encendido, tres
        di(fin["cerebros"] >= 2, f"deciden {fin['cerebros']} cerebros", "solo decide un cerebro: el consejo no abrió (registro.txt)")
    pasos = [b["t"] - a["t"] for a, b in zip(miradas, miradas[1:])]
    ritmo = 1 / max(0.01, statistics.median(pasos)) if pasos else 0
    di(ritmo >= 6, f"{ritmo:.1f} miradas por segundo", f"va lento: {ritmo:.1f} miradas por segundo (lo normal, 8 o 9)")
    cortes = [(a, b["t"] - a["t"]) for a, b in zip(miradas, miradas[1:]) if b["t"] - a["t"] > 2]
    di(not cortes, "sin cortes de imagen", f"cortes de imagen: {cuando(cortes)}")
    de_mas = rachas(miradas, lambda m: sum(not e[1] for e in m.get("espejo", ())) - len(m["suyas"]) >= DE_MAS, RATO)
    di(not de_mas, "la copia no inventa tropas", f"tropas que no existen en la copia: {cuando(de_mas)}")

    ultima = [-99.0]
    def sin_tirar(m):                                      # además apunta cuándo se tiró la última
        if m["jugada"]:
            ultima[0] = m["t"]
        return m["t"] - ultima[0] > 1
    quieto = {m["t"]: sin_tirar(m) for m in miradas}
    parado = rachas(miradas, lambda m: m["elixir"] >= 10 and quieto[m["t"]] and segundo(m) > 12, LLENO)
    di(not parado, "no se queda parado con el elixir lleno", f"parado con el elixir lleno: {cuando(parado)}")
    deja = rachas(miradas, lambda m: m["elixir"] >= 5 and quieto[m["t"]] and any(y <= MITAD for _, _, y, _ in m["suyas"]), ESPERA)
    di(not deja, "responde a lo que entra", f"no responde con el rival en su lado y 5 o más de elixir: {cuando(deja)}")
    vacios = sum(c is None for m in miradas for c in m["cartas"][1:]) / max(1, 4 * len(miradas))
    di(vacios < 0.15, f"mano sin leer el {100 * vacios:.0f} % del tiempo", f"lee mal la mano: sin leer el {100 * vacios:.0f} % del tiempo (lo normal, 8)")
    mano = Counter()
    for m, s in zip(miradas, pasos):
        for c in m["cartas"][1:]:
            mano[c] += min(1, s)
    guardadas = [f"{c} {s:.0f} s" for c, s in mano.items() if c and s > 0.75 * dura and dura > 90]
    di(not guardadas, "todas las cartas se usan", f"cartas casi siempre en la mano: {', '.join(guardadas)}")
    return sale


def quien(ruta: Path) -> str:
    """Qué cerebro jugó esa partida ("" si se grabó antes de apuntarlo)."""
    try:
        if ruta.is_dir():
            return json.loads((ruta / "mazo.json").read_text(encoding="utf-8")).get("cerebro", "")
        with zipfile.ZipFile(ruta) as z:
            return json.loads(z.read("mazo.json")).get("cerebro", "")
    except (OSError, KeyError, ValueError):
        return ""


def guarda(carpeta: Path) -> Path:
    """Solo el mazo y las miradas: ni fotos ni nombres de nadie."""
    destino = GRABADAS / f"{carpeta.name}.zip"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for n in ("mazo.json", "miradas.jsonl"):
            z.write(carpeta / n, n)
    return destino


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--guarda", action="store_true")
    a = p.parse_args()
    puntos = revisa(abre(a.carpeta), quien(a.carpeta))
    for bien, texto in sorted(puntos):
        print("bien  " if bien else "MIRAR ", texto)
    if a.guarda:
        print("guardada en", guarda(a.carpeta))


if __name__ == "__main__":
    main()
