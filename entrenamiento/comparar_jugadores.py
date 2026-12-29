"""En qué se aparta el bot de los buenos jugadores (encargo 3): cuánto guarda cada carta, con cuánto elixir la tira, cuánto tarda en responder y dónde la pone.

Las mismas cuentas para los dos, sacadas solo de qué carta salió, cuándo y dónde. De IL_Replay salen promedios; nunca partidas.

    python -m entrenamiento.comparar_jugadores --partes 0-51 --mazo mega_knight,royal_hogs,... --salida jugadores.json
    python -m entrenamiento.comparar_jugadores --bot runs/mazo/x.jsonl --contra jugadores.json
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from cerebro import features as F
from simulador.nombres import separa

TICKS = 20
AMENAZA = 13.0        # casillas desde mi fondo: lo que el rival suelte por debajo de su puente (o en mi lado) pide respuesta
HASTA = 12.0          # segundos después de los cuales ya no se cuenta como respuesta


def coste(c: int) -> int:
    from clashroyalebuildabot.game import game_data
    return game_data.data()["cards"].get(NOMBRE.get(c, ""), {}).get("cost") or 0


def _nombres():
    from clashroyalebuildabot.game import game_data
    return {F.carta_id(n): n for n in game_data.data()["cards"] if F.carta_id(n)}


NOMBRE = _nombres()


def medir(jugadas, yo, fin, cuenta) -> None:
    """``jugadas``: (segundo, lado, carta, x, y) en casillas vistas por el lado 0. Va sumando en ``cuenta`` lo del lado ``yo``."""
    mias = [(t, c, x, y) if yo == 0 else (t, c, 18 - x, 32 - y) for t, l, c, x, y in jugadas if l == yo]
    suyas = [(t, c, x, y) if yo == 0 else (t, c, 18 - x, 32 - y) for t, l, c, x, y in jugadas if l != yo]
    elixir, antes, lleno = 6.0, 0.0, 0.0
    vuelta = {}                                            # carta -> desde cuándo la tiene otra vez en la mano
    orden = []
    cuenta["segundos"].append(fin)
    cuenta["cartas"].append(len(mias))
    for t, c, x, y in mias:
        e = F.elixir_tras(elixir, antes, t)
        if e >= 9.99:                                      # cuánto tiempo estuvo sin caberle más
            paso = np.arange(antes, t, 0.25)
            lleno += 0.25 * sum(F.elixir_tras(elixir, antes, float(s)) >= 9.99 for s in paso)
        cuenta["elixir"].append(e)
        n = NOMBRE.get(c, "?")
        cuenta["elixir/" + n].append(e)
        cuenta["y/" + n].append(y)
        cuenta["x/" + n].append(abs(x - 9))
        if c in vuelta:
            cuenta["guarda/" + n].append(t - vuelta.pop(c))
        orden.append(c)
        if len(orden) >= 5:                                # vuelve a la mano cuando han salido otras cuatro
            vuelta[orden[-5]] = t
        elixir, antes = max(0.0, e - coste(c)), t
    cuenta["lleno"].append(lleno)
    for t, c, x, y in suyas:
        if y > 32 - AMENAZA:                               # la suelta atrás: no hay prisa
            continue
        previo = [m for m in mias if m[0] < t]
        e = 6.0
        a = 0.0
        for m in previo:
            e, a = max(0.0, F.elixir_tras(e, a, m[0]) - coste(m[1])), m[0]
        if F.elixir_tras(e, a, t) < 4 or t > fin - HASTA:
            continue                                       # sin elixir no hay nada que medir
        r = next((m[0] - t for m in mias if m[0] > t + 0.5), HASTA)
        cuenta["responde"].append(min(r, HASTA))


def leer(tarea):
    import polars as pl
    parte, mazo, comunes = tarea
    cuenta, n = collections.defaultdict(list), 0
    for t in pl.read_parquet(f"datos/replays/part-{parte:06d}.parquet", columns=["payload_json"])["payload_json"]:
        p = json.loads(t)
        b = p["battle"]
        lados = [b["team"], b["opponent"]]
        if b["battle_type"] != "pathOfLegend" or any(len(x["players"]) != 1 or any(c["level"] != 16 for c in x["players"][0]["deck"]) for x in lados):
            continue
        jug = None
        for yo in (0, 1):
            j = lados[yo]["players"][0]
            suyo = {F.carta_id(re.sub("-(ev1|hero)", "", c["card_key"])) for c in j["deck"]}
            fin = p["replay"]["duration"]["timeline_seconds"]
            if len(suyo & mazo) < comunes or lados[yo]["crowns"] <= lados[1 - yo]["crowns"] or (j.get("elixir_leaked") or 0) / max(1, fin / 60) >= 1:
                continue
            if jug is None:
                jug = [(e["replay_tick_20hz"] / TICKS, int(e["side"] == "opponent"), F.carta_id(re.sub("-(ev1|hero)", "", e["card_key"])),
                        e["coordinates"]["native_world_units"]["x"] / 1000, e["coordinates"]["native_world_units"]["y"] / 1000)
                       for e in p["events"] if e["kind"] == "play_card" and e.get("coordinates")]
                jug.sort()
            medir(jug, yo, fin, cuenta)
            n += 1
    return n, dict(cuenta)


def resumir(n, cuenta) -> dict:
    d = {"partidas": n, "cartas por minuto": round(60 * sum(cuenta["cartas"]) / max(1, sum(cuenta["segundos"])), 2),
         "segundos lleno por partida": round(float(np.mean(cuenta["lleno"])), 1)}
    r = np.array(cuenta["responde"])
    d["responde"] = {"veces": len(r), "mediana": round(float(np.median(r)), 1), "media": round(float(r.mean()), 1), "más de 6 s": round(float((r > 6).mean()), 2)}
    d["elixir al tirar"] = round(float(np.mean(cuenta["elixir"])), 1)
    d["con 9 o más"] = round(float((np.array(cuenta["elixir"]) >= 9).mean()), 2)
    for k in sorted(cuenta):
        if k.startswith("y/") and len(cuenta[k]) >= 20:
            c, y = k[2:], np.array(cuenta[k])
            d[c] = {"veces": round(len(y) / n, 1), "guarda s": round(float(np.mean(cuenta["guarda/" + c] or [0])), 1), "elixir": round(float(np.mean(cuenta["elixir/" + c])), 1),
                    "atrás/medio/puente/su lado": [round(float(v), 2) for v in np.histogram(y, [0, 7, 13, 17, 33])[0] / len(y)],
                    "al centro": round(float((np.array(cuenta["x/" + c]) < 3).mean()), 2)}
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partes", default="0-51")
    ap.add_argument("--mazo", default="mega_knight,royal_hogs,minipekka,mother_witch,zappies,fireball,barbarian_barrel,skeletons")
    ap.add_argument("--comunes", type=int, default=4, help="cartas que debe compartir con ese mazo")
    ap.add_argument("--bot", type=Path, help="partidas de evaluacion.variado, en vez de repeticiones")
    ap.add_argument("--gana", type=int, help="solo las que el bot ganó (1) o perdió (0)")
    ap.add_argument("--procesos", type=int, default=2)
    ap.add_argument("--salida", type=Path)
    o = ap.parse_args()
    cuenta, n = collections.defaultdict(list), 0
    if o.bot:
        for f in map(json.loads, o.bot.read_text().splitlines()):
            if f["mazo"] and "diario" in f and (o.gana is None or f["gana"] == o.gana):
                medir([(t / TICKS, l, F.carta_id(c), x / 1000, y / 1000) for t, l, c, x, y in f["diario"]], f["lado"], f["segundos"], cuenta)
                n += 1
    else:
        a, _, b = o.partes.partition("-")
        mazo = {F.carta_id(c) for c in separa(o.mazo.split(","))[0]}
        with Pool(o.procesos) as pool:
            for k, c in pool.imap_unordered(leer, [(i, mazo, o.comunes) for i in range(int(a), int(b or a) + 1)]):
                n += k
                for q, v in c.items():
                    cuenta[q] += v
    d = resumir(n, cuenta)
    for k, v in d.items():
        print(k, v)
    if o.salida:
        o.salida.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
