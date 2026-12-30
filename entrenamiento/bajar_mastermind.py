"""Baja Mastermind v1 (AGPL-3.0) de la página de su autor, con las mismas direcciones que el instalador. Para el cuaderno que entrena.

    MASTERMIND=/donde python -m entrenamiento.bajar_mastermind
"""
import hashlib
import urllib.request

from entrenamiento.secuencia import CARPETA

SITIO = "https://raw.githubusercontent.com/Mr-Badass2/mastermind-v1/ca07ef4e56e1af3bc80d3e6a61b13f8f03bda0f8"
ARCHIVOS = ["bot.py", "LICENSE", *(f"mastermind/{n}.py" for n in ("__init__", "encoder", "features", "history", "model", "tables")),
            "mastermind/data/tables.json.gz", "weights/mastermind_v1.pt"]
SHA_PESOS = "b6cdfdbeb722ad5202749f63187d874ef12c1113d7c7d38af689fc4946186514"


def main():
    for nombre in ARCHIVOS:
        destino = CARPETA / nombre
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(f"{SITIO}/{nombre}", f"{destino}.parte")
            destino.with_name(destino.name + ".parte").rename(destino)
    if hashlib.sha256((CARPETA / "weights" / "mastermind_v1.pt").read_bytes()).hexdigest() != SHA_PESOS:
        raise SystemExit("Los pesos de Mastermind no son los esperados")
    print("Mastermind en", CARPETA)


if __name__ == "__main__":
    main()
