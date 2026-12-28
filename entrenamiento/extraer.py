"""Convierte repeticiones humanas en ejemplos CON el tablero (fase 3). Un archivo de salida por parte; se puede cortar y
volver a lanzar: las partes ya hechas se saltan.

    python -m entrenamiento.extraer --partes 0-51 --salida datos/tablero

Cada ejemplo es lo que un jugador veía al decidir. La repetición anota cuándo SALE la carta; la decisión fue ``ANTES``
ticks antes, y ahí se toma la foto. Si el simulador se aparta de la partida (rechaza una jugada), se deja ahí.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

from cerebro import features as F
from cerebro import tablero as T
from entrenamiento.repetir import Repeticion
from simulador.partida import CASILLA, RETRASO, TICKS_S, Motor

ANTES = RETRASO
TIPOS = {"tropas": np.uint8, "h_ids": np.uint8, "h_feat": np.float16, "esc": np.float16, "mazo": np.uint8,
         "mano": bool, "sigue": np.uint8, "y_carta": np.int8, "y_casilla": np.int16, "falta": np.float16,
         "gana": np.int8, "partida": np.int32}


def ejemplos(motor: Motor, payload: dict, rng: random.Random):
    """(filas, motivo). ``y_carta`` = -1 en los momentos al azar, donde solo cuenta ``falta``."""
    r = Repeticion(motor, payload)
    if r.error:
        return [], r.error
    coronas = [payload["battle"][s]["crowns"] for s in ("team", "opponent")]
    gana = [int(np.sign(coronas[i] - coronas[1 - i])) for i in (0, 1)]
    mazo = [sorted(m) for m in r.mazos]
    # Lo que cada jugador recuerda: lo suyo desde que toca, lo del rival desde que sale.
    memoria = []
    for yo in (0, 1):
        ev = []
        for lado in (0, 1):
            for tk, c, x, y in r.jugadas[lado]:
                cx, cy = min(x // CASILLA, 17), min(y // CASILLA, 31)
                if yo:
                    cx, cy = 17 - cx, 31 - cy
                ev.append(((tk - ANTES if lado == yo else tk) / TICKS_S, c, lado == yo, cx, cy))
        memoria.append(sorted(ev))
    salen = sorted((tk, lado, c, x, y) for lado in (0, 1) for tk, c, x, y in r.jugadas[lado])
    if not salen:
        return [], "sin jugadas"
    fotos = [(max(0, tk - ANTES), 0, lado, c, x, y) for tk, lado, c, x, y in salen]
    fotos += [(rng.randrange(20, max(21, salen[-1][0])), 1, -1, 0, 0, 0) for _ in range(len(salen) // 2)]
    pasos = sorted([(t, 1, f) for f in fotos for t in (f[0],)] + [(s[0], 0, s) for s in salen], key=lambda p: p[:2])
    filas, tick, torres = [], 0, [T.Torres(), T.Torres()]

    def fila(s, yo, y_carta, y_casilla):
        t = s["tick"] / TICKS_S
        estado = motor.estado(s, yo)
        # Ya toqué estas cartas pero aún no han salido: el juego ya me las descuenta.
        pendientes = [p for p in r.jugadas[yo] if s["tick"] < p[0] < s["tick"] + ANTES]
        en_mano = {F.carta_id(c.name) for c in estado.cards[1:] if c}
        sigue = F.carta_id(estado.cards[0].name) if estado.cards[0] else 0
        elixir = s["players"][yo]["elixir_milli"] // 1000
        for p in pendientes:
            elixir -= int(F.COSTO[p[1]])
            en_mano.discard(p[1])
            en_mano.add(sigue)
        pasadas = [e for e in memoria[yo] if e[0] < t or (not e[2] and e[0] <= t)]
        mia = next((e[0] for e in reversed(pasadas) if e[2]), None)
        suya = next((e[0] for e in reversed(pasadas) if not e[2]), None)
        h_ids, h_feat = F.historial(pasadas, t)
        prox = next((e[0] - t for e in memoria[yo] if e[2] and e[0] >= t), 25.0)
        if y_carta >= 0 and mazo[yo][y_carta] not in en_mano:
            return
        filas.append((T.tropas(estado), h_ids, h_feat,
                      F.escalares(t, max(0, elixir), mia, suya) + torres[yo].leer(estado.towers), mazo[yo],
                      [c in en_mano for c in mazo[yo]], sigue, y_carta, y_casilla, min(prox, 25.0), gana[yo], 0))

    for t, clase, dato in pasos:
        if t > tick:
            motor.b.step([], t - tick)
            tick = t
        s = motor.foto()
        if s["game_over"]:
            return filas, "acaba antes"
        if clase == 0:
            _, lado, c, x, y = dato
            if not r.poner(lado, c, x, y, s["players"][lado]["hand"]):
                return filas, "rechazo"
        else:
            _, azar, lado, c, x, y = dato
            if azar:
                fila(s, 0, -1, 0)
                fila(s, 1, -1, 0)
            else:
                cx, cy = min(x // CASILLA, 17), min(y // CASILLA, 31)
                if lado:
                    cx, cy = 17 - cx, 31 - cy
                fila(s, lado, mazo[lado].index(c), cy * F.W + cx)
    return filas, "entera"


def parte(args):
    datos, salida, n, limite = args
    destino = Path(salida) / f"{n:03d}.npz"
    if destino.exists():
        return n, "ya estaba", 0
    motor, rng, filas, motivos, t0 = Motor(), random.Random(n), [], collections.Counter(), time.time()
    textos = pl.read_parquet(f"{datos}/part-{n:06d}.parquet", columns=["payload_json"])["payload_json"][:limite]
    trozos = []
    for k, texto in enumerate(textos):
        f, motivo = ejemplos(motor, json.loads(texto), rng)
        motivos[motivo] += 1
        filas += [(*x[:-1], n * 10_000 + k) for x in f]
        if len(filas) > 50_000 or k == len(textos) - 1:      # a matrices, que las tuplas llenan la memoria
            trozos.append([np.asarray(np.stack(c) if i < 3 else c, dtype=d)
                           for i, (c, d) in enumerate(zip(zip(*filas), TIPOS.values()))])
            filas = []
    todo = {nom: np.concatenate([x[i] for x in trozos if x]) for i, nom in enumerate(TIPOS)}
    parcial = destino.with_suffix(".tmp.npz")
    np.savez(parcial, **todo)
    parcial.rename(destino)
    return n, dict(motivos.most_common(5)), len(todo["gana"]), round(time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="datos/replays")
    ap.add_argument("--salida", default="datos/tablero")
    ap.add_argument("--partes", default="0-51")
    ap.add_argument("--limite", type=int, default=None, help="partidas por parte, para probar")
    ap.add_argument("--procesos", type=int, default=4)
    a = ap.parse_args()
    ini, fin = map(int, a.partes.split("-"))
    Path(a.salida).mkdir(parents=True, exist_ok=True)
    with Pool(a.procesos, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(parte, [(a.datos, a.salida, n, a.limite) for n in range(ini, fin + 1)]):
            print(*r, flush=True)


if __name__ == "__main__":
    main()
