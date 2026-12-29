"""Los 400 mazos más usados en liga alta -> ``datos/mazos_liga.json`` (fuera de git), para ``evaluacion.variado``.

    python -m entrenamiento.mazos_liga          # necesita datos/liga/replays/*.parquet, de IL_Replay_1115: ver docs/RELEVO.md
"""
import collections
import glob
import json

import polars as pl

from simulador.nombres import separa
from simulador.partida import Motor


def main():
    motor, n = Motor(), collections.Counter()
    for f in sorted(glob.glob("datos/liga/replays/**/*.parquet", recursive=True))[:16]:
        d = pl.read_parquet(f, columns=["battle_type", "payload_json"]).filter(pl.col("battle_type") == "pathOfLegend")
        for texto in d["payload_json"]:
            for lado in ("team", "opponent"):
                mazo = [c["card_key"].replace("-", "_") for c in json.loads(texto)["battle"][lado]["players"][0]["deck"]]
                cartas, _ = separa(mazo)
                if len(set(cartas)) == 8 and all(c in motor.id_de for c in cartas) and not {"mirror", "spirit_empress"} & set(cartas):
                    n[tuple(sorted(mazo))] += 1
    with open("datos/mazos_liga.json", "w") as f:
        json.dump([list(m) for m, _ in n.most_common(400)], f)
    print(len(n), "mazos distintos; guardados los 400 más usados")


if __name__ == "__main__":
    main()
