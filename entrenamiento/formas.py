"""Aprende qué cartas lleva la gente evolucionadas o de héroe según las que las acompañan: ``juego/formas.npz``.

    python -m entrenamiento.formas --partes 1,4,6,9,12,17,20,25,28,33,36,40 --prueba 44,50      # de 5 a 10 minutos

En pantalla no se ve qué cartas del rival van en esos huecos hasta que salen. Solo se guardan los pesos, ninguna partida.
"""
from __future__ import annotations

import argparse
import json
from multiprocessing import Pool

import numpy as np
import polars as pl
import torch

from cerebro import features as F

N = len(F.CARTAS) + 1
FORMAS = {"-ev1": 1, "-hero": 2}


def leer(parte: int) -> list[list[tuple[int, int]]]:
    """Los mazos de una parte de IL_Replay: 8 pares (carta, forma) cada uno."""
    d = pl.read_parquet(f"datos/replays/part-{parte:06d}.parquet", columns=["battle_type", "payload_json"])
    mazos = []
    for s in d.filter(pl.col("battle_type").is_in(["friendly", "clanMate", "pathOfLegend"]))["payload_json"]:
        b = json.loads(s)["battle"]
        for lado in ("team", "opponent"):
            mazo = []
            for c in b[lado]["players"][0]["deck"]:
                k = c["card_key"]
                fin = next((f for f in FORMAS if k.endswith(f)), "")
                mazo.append((F.carta_id(k.removesuffix(fin)), FORMAS.get(fin, 0)))
            if len(mazo) == 8 and all(c for c, _ in mazo):
                mazos.append(mazo)
    return mazos


def aprender(mazos, pasos: int = 4000):
    """Una regresión por carta. Se le tapan cartas al azar: en la partida se van viendo poco a poco."""
    datos = torch.tensor(mazos)
    ids, formas = datos[..., 0], datos[..., 1]
    w, b = torch.zeros(N, 3, N, requires_grad=True), torch.zeros(N, 3, requires_grad=True)
    op, g, lote = torch.optim.Adam([w, b], lr=0.03), torch.Generator().manual_seed(0), 1024
    for _ in range(pasos):
        s = torch.randint(len(ids), (lote,), generator=g)
        i, vista = ids[s], torch.rand(lote, 8, generator=g).argsort(1) < torch.randint(2, 9, (lote, 1), generator=g)
        x = torch.zeros(lote, N).scatter_(1, i, vista.float())
        z = torch.einsum("bjfc,bc->bjf", w[i], x) + b[i]
        perdida = torch.nn.functional.cross_entropy(z[vista], formas[s][vista]) + 2e-6 * (w ** 2).sum()
        op.zero_grad()
        perdida.backward()
        op.step()
    w, b = w.detach(), b.detach()
    w = torch.where(w.abs() < 0.05, 0.0, w)
    return (w - w[:, :1])[:, 1:], (b - b[:, :1])[:, 1:]


def acierto(w, b, mazos) -> tuple[float, float]:
    """De las cartas que dice que van con forma, cuántas acierta; y de las que van, cuántas encuentra."""
    d = torch.tensor(mazos)
    ids, formas = d[..., 0], d[..., 1]
    x = torch.zeros(len(ids), N).scatter_(1, ids, 1.0)
    z = torch.cat([torch.zeros(*ids.shape, 1), torch.einsum("bjfc,bc->bjf", w[ids], x) + b[ids]], 2)
    p, dice = z.softmax(2).max(2)
    dice = torch.where(p > 0.5, dice, 0)
    bien = ((dice == formas) & (dice > 0)).sum().item()
    return bien / max(1, (dice > 0).sum().item()), bien / max(1, (formas > 0).sum().item())


def main():
    ap = argparse.ArgumentParser()
    lista = lambda s: [int(x) for x in s.split(",")]      # noqa: E731
    ap.add_argument("--partes", type=lista, default=[1, 4, 6, 9, 12, 17, 20, 25, 28, 33, 36, 40])
    ap.add_argument("--prueba", type=lista, default=[44, 50])
    ap.add_argument("--pasos", type=int, default=4000)
    ap.add_argument("--salida", default="juego/formas.npz")
    o = ap.parse_args()
    with Pool(3) as p:
        entreno, prueba = sum(p.map(leer, o.partes), []), sum(p.map(leer, o.prueba), [])
    w, b = aprender(entreno, o.pasos)
    print("acierta %.0f %%, encuentra %.0f %%" % tuple(100 * x for x in acierto(w, b, prueba)))
    np.savez_compressed(o.salida, w=w.numpy().astype(np.float16), b=b.numpy().astype(np.float16))


if __name__ == "__main__":
    main()
