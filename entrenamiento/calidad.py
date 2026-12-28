"""Quién jugó bien en IL_Replay. No trae nombres ni trofeos: no se puede saber quién es profesional.

Se considera BUENO a quien ganó una partida clasificatoria, con todas las cartas de los dos al máximo, desperdiciando menos de ``FUGA``
de elixir por minuto. ``imitar.py`` da más peso a sus jugadas, o entrena solo con ellas (``--solo-buenos``).

    python -m entrenamiento.calidad          # crea datos/calidad/NNN.npz, unos segundos por parte
"""
from __future__ import annotations

import json
import re
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

from cerebro import features as F

FUGA = 1.0
CARPETA = Path("datos/calidad")


def buenos(payload: dict) -> list[tuple[tuple[int, ...], bool]]:
    """Por jugador: su mazo ordenado (como en ``extraer.py``) y si jugó bien."""
    b = payload["battle"]
    lados = [b["team"], b["opponent"]]
    if any(len(x["players"]) != 1 for x in lados):
        return []
    minutos = max(1.0, payload["replay"]["duration"]["timeline_seconds"] / 60)
    seria = b["battle_type"] == "pathOfLegend" and all(c["level"] == 16 for x in lados for c in x["players"][0]["deck"])
    salida = []
    for yo, rival in (lados, lados[::-1]):
        j = yo["players"][0]
        mazo = tuple(sorted(F.carta_id(re.sub("-(ev1|hero)", "", c["card_key"])) for c in j["deck"]))
        fuga = j.get("elixir_leaked")
        salida.append((mazo, bool(seria and yo["crowns"] > rival["crowns"] and fuga is not None
                                  and fuga / minutos < FUGA)))
    return salida


def parte(n: int):
    destino = CARPETA / f"{n:03d}.npz"
    if destino.exists():
        return n, "ya estaba"
    textos = pl.read_parquet(f"datos/replays/part-{n:06d}.parquet", columns=["payload_json"])["payload_json"]
    mazo, bien = np.zeros((len(textos), 8), np.uint8), np.zeros(len(textos), bool)
    for k, t in enumerate(textos):                    # como solo gana uno, basta apuntar el mazo del bueno
        for m, si in buenos(json.loads(t)):
            if si and len(m) == 8:
                mazo[k], bien[k] = m, True
    np.savez(destino, mazo=mazo, bien=bien)
    return n, round(float(bien.mean()), 3)


def de(n: int, partida, mazo, gana) -> np.ndarray:
    """Para cada ejemplo de la parte ``n``, si quien decide es de los buenos."""
    z = np.load(CARPETA / f"{n:03d}.npz")
    k = partida - n * 10_000
    return z["bien"][k] & (gana > 0) & (z["mazo"][k] == mazo).all(1)


if __name__ == "__main__":
    CARPETA.mkdir(parents=True, exist_ok=True)
    partes = [int(p.stem[5:]) for p in sorted(Path("datos/replays").glob("part-*.parquet"))]
    with Pool(2) as pool:
        for r in pool.imap_unordered(parte, partes):
            print(*r, flush=True)
