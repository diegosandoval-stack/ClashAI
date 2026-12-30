"""Mazos reales para fabricar datos -> ``datos/mazos_cryp.json``: [[mazo, veces], ...], de crip-torium/cryp_replays_v17 (Hugging Face; sus
aportaciones, Apache-2.0). Baja solo las tres partes de prueba (20 MB): sobran para saber qué mazos se juegan.

    python -m entrenamiento.mazos_cryp
"""
import collections
import json
import urllib.request
from pathlib import Path

import polars as pl

from simulador.nombres import separa
from simulador.partida import Motor

SITIO = "https://huggingface.co/datasets/crip-torium/cryp_replays_v17/resolve/c238d2b7ab28f7b9fa5a8155c8ad2aac2ddd2c25/replays"
CARPETA, SALIDA = Path("datos/cryp"), Path("datos/mazos_cryp.json")


def main():
    CARPETA.mkdir(parents=True, exist_ok=True)
    motor, cuenta = Motor(), collections.Counter()
    for i in range(3):
        archivo = CARPETA / f"test-{i:06}.parquet"
        if not archivo.exists():
            urllib.request.urlretrieve(f"{SITIO}/{archivo.name}", f"{archivo}.parte")
            Path(f"{archivo}.parte").rename(archivo)
        for texto in pl.read_parquet(archivo, columns=["payload_json"])["payload_json"]:
            for lado in ("team", "opponent"):
                mazo = [c["card_key"].replace("-", "_") for c in json.loads(texto)["battle"][lado]["players"][0]["deck"]]
                cartas, _ = separa(mazo)
                if len(set(cartas)) == 8 and all(c in motor.id_de for c in cartas) and not {"mirror", "spirit_empress"} & set(cartas):
                    cuenta[tuple(sorted(mazo))] += 1
    SALIDA.write_text(json.dumps([[list(m), n] for m, n in cuenta.most_common()]))
    print(sum(cuenta.values()), "mazos jugados,", len(cuenta), "distintos")


if __name__ == "__main__":
    main()
