"""Fabrica los datos para entrenar: partidas del simulador en las que cada jugador ve como el celular y su maestro ve limpio (``maestro.py``).

    python -m entrenamiento.mazos_cryp
    python -m entrenamiento.fabricar --salida datos/destilar --decisiones 2500000 --horas 11

Una partida, un archivo por jugador (``p<semilla>_<lado>.npz``). Se puede cortar y repetir: sigue donde iba. Los dos jugadores son el bot de hoy y los
fallos de vista salen de ``simulador/baile_entreno.json`` (sin las grabadas apartadas para el examen). Solo necesita procesador.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import random
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from entrenamiento.secuencia import APARTE

BASE = 2_000_000          # semillas de estos datos: no se usan para medir
RAIZ = Path(__file__).parents[1]
MAZOS = RAIZ / "datos" / "mazos_cryp.json"
BAILE = RAIZ / "simulador" / "baile_entreno.json"


def empaqueta(pasos) -> dict:
    """Los pasos de una partida en tablas. Las fichas de cada paso van seguidas; ``n`` dice cuántas tiene cada uno."""
    junta = lambda k, tipo: np.stack([p[k] for p in pasos]).astype(tipo)                  # noqa: E731
    n = np.array([len(p["role"]) for p in pasos], np.int16)
    fichas = lambda k, tipo: np.concatenate([p[k] for p in pasos]).astype(tipo)           # noqa: E731
    cartas = np.maximum(junta("cartas", np.float32), -1e4)
    donde = [(i, h) for i, p in enumerate(pasos) for h in np.flatnonzero(p["hechas"])]
    return {"n": n, "role": fichas("role", np.uint8), "identity": fichas("identity", np.int16), "buff_ids": fichas("buff_ids", np.int16),
            "nums": fichas("nums", np.float16), "prev": junta("prev", np.float32), "ability_card": junta("ability_card", np.int16),
            "ability_unit_slot": junta("ability_unit_slot", np.int16), "legal_cand": junta("legal_cand", bool),
            "puerta": junta("puerta", np.float32), "falta": np.array([p["falta"] for p in pasos], np.float32), "cartas": cartas,
            "donde": np.array(donde, np.int32).reshape(-1, 2),
            "casillas": np.array([pasos[i]["casillas"][h] for i, h in donde], np.float16).reshape(-1, 576),
            "se_puede": np.packbits(junta("se_puede", bool), axis=2),
            "alumno_puerta": junta("alumno_puerta", np.float32),
            "alumno_cartas": np.maximum(junta("alumno_cartas", np.float32), -1e4),
            "alumno_casillas": np.array([pasos[i]["alumno_casillas"][h] for i, h in donde], np.float16).reshape(-1, 576),
            "encima": np.array([p["encima"] for p in pasos], bool)}


def guarda(archivo: Path, pasos):
    parte = archivo.with_suffix(".parte")
    with open(parte, "wb") as f:
        np.savez_compressed(f, **empaqueta(pasos))
    os.replace(parte, archivo)


PLAZO = 1800          # segundos: una partida tarda unos minutos


def _preparar(baile):
    from evaluacion.comparar import _preparar as preparar
    from simulador import partida
    partida.BAILE = json.loads(Path(baile).read_text(encoding="utf-8"))
    preparar(0.0, 0.0, 0.0, 0, 1)


def una(t):
    semilla, salida = t
    from entrenamiento.maestro import Doble
    from evaluacion import comparar
    from evaluacion.bots import HOY, crear
    from simulador.partida import jugar
    motor = comparar._motor
    motor.parpadea = 1, 1
    todos = json.loads(MAZOS.read_text(encoding="utf-8"))
    azar = random.Random(semilla)
    mazos = [m for m, _ in azar.choices(todos, [n ** 0.5 for _, n in todos], k=2)]      # los muy usados salen más, sin comerse a los demás
    dobles = [None, None]

    def doble(lado):
        def crea(mazo, reloj):
            d = dobles[lado] = Doble(crear(HOY), mazo, reloj, todas=semilla % 20 == APARTE)
            d.alumno.suerte = random.Random(f"{semilla} {lado}")
            return d
        return crea
    jugar(motor, [doble(0), doble(1)], mazos, semilla)
    total = 0
    for lado, d in enumerate(dobles):
        if d.pasos:
            guarda(Path(salida) / f"p{semilla}_{lado}.npz", d.pasos)
            total += len(d.pasos)
    del dobles
    gc.collect()                                           # si no, la memoria de cada partida se va acumulando
    return semilla, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, default=RAIZ / "datos" / "destilar")
    ap.add_argument("--decisiones", type=int, default=2_500_000)
    ap.add_argument("--horas", type=float, default=11.0, help="para antes de este tiempo y deja lo hecho")
    ap.add_argument("--procesos", type=int, default=os.cpu_count())
    ap.add_argument("--semilla", type=int, default=BASE, help="distinta en cada máquina que fabrique a la vez")
    o = ap.parse_args()
    o.salida.mkdir(parents=True, exist_ok=True)
    hechas, total = set(), 0
    for f in o.salida.glob("p*.npz"):
        hechas.add(int(f.stem[1:].split("_")[0]))
        with np.load(f) as z:
            total += len(z["n"])
    print(f"Ya hay {total} decisiones de {len(hechas)} partidas.", flush=True)
    empezado, avisado, semilla, nuevas = time.time(), time.time(), o.semilla, 0

    def siguiente():
        nonlocal semilla
        if total >= o.decisiones or time.time() - empezado >= o.horas * 3600:
            return None
        while semilla in hechas:
            semilla += 1
        semilla += 1
        return semilla - 1, o.salida

    with Pool(o.procesos, _preparar, (BAILE,), maxtasksperchild=10) as pool:
        for r in repartir(pool, una, siguiente, o.procesos):
            if r:
                total, nuevas = total + r[1], nuevas + r[1]
            if time.time() - avisado > 600:
                avisado = time.time()
                print(f"{total} decisiones; {nuevas / (time.time() - empezado):.1f} por segundo", flush=True)
    print(f"{total} decisiones; {nuevas / (time.time() - empezado):.1f} por segundo", flush=True)


def repartir(pool, tarea, siguiente, a_la_vez: int, plazo: float = PLAZO, pausa: float = 1.0):
    """Va repartiendo ``siguiente()`` (None: no hay más) y entrega cada resultado, o None cada vez que mira. Si un trabajador muere a media partida
    (falta de memoria, un fallo del simulador), el Pool pone otro pero esa tarea no vuelve nunca: pasado ``plazo`` se abandona en vez de esperarla
    para siempre."""
    en_marcha = {}
    while True:
        while len(en_marcha) < a_la_vez and (t := siguiente()) is not None:
            en_marcha[pool.apply_async(tarea, (t,))] = time.time(), t
        if not en_marcha:
            return
        time.sleep(pausa)
        yield None
        for r, (desde, t) in list(en_marcha.items()):
            if r.ready():
                del en_marcha[r]
                yield r.get()
            elif time.time() - desde > plazo:
                del en_marcha[r]
                print(f"Partida abandonada (su trabajador murió o se atascó): {t}", flush=True)


if __name__ == "__main__":
    main()
