"""¿El rival congelado sigue siendo el mismo? Juega una partida fija de ``hoy`` contra ``hoy`` y compara cada carta que sale con la apuntada en
``evaluacion/hoy.json``.

Siempre en precisión completa, aunque esté puesto ``RAPIDO``: con el atajo de bfloat16 la nube juega otra partida que Kaggle o el PC (30-12-2026).

    python -m evaluacion.huella            # compara
    python -m evaluacion.huella --apuntar  # solo al congelar
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ARCHIVO = Path(__file__).with_name("hoy.json")
MAZOS = ["cannon_ev1 fireball hog_rider ice_golem ice_spirit musketeer_hero skeletons_ev1 the_log",
         "mega_knight_ev1 royal_hogs_ev1 minipekka mother_witch zappies fireball barbarian_barrel skeletons"]
SEMILLA = 424242


def pesos() -> dict:
    from juego.babaaini import archivo
    from juego.mastermind import CARPETA
    suyos = {"mastermind_v1.pt": CARPETA / "weights" / "mastermind_v1.pt", archivo().name: archivo()}
    return {n: hashlib.sha256(f.read_bytes()).hexdigest() for n, f in suyos.items()}


def huella() -> dict:
    from evaluacion import comparar
    from evaluacion.bots import crear
    from simulador.partida import jugar
    os.environ.pop("RAPIDO", None)      # antes de preparar nada: el atajo, una vez puesto, ya no se quita
    comparar._preparar(0, 0, 0, 0, 1)
    comparar._motor.parpadea = 1, 1
    r = jugar(comparar._motor, [crear("hoy"), crear("hoy")], [m.split() for m in MAZOS], SEMILLA, diario=(diario := []))
    return {"cartas": len(diario), "coronas": list(r.coronas), "sha256": hashlib.sha256(json.dumps(diario).encode()).hexdigest()}


def main():
    ahora = {"pesos": pesos(), "partida": huella()}
    if "--apuntar" in sys.argv:
        import subprocess
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        from evaluacion.bots import HOY
        ARCHIVO.write_text(json.dumps({"congelado": "30-12-2026", "commit": commit, "bot": HOY, **ahora}, indent=1) + "\n", encoding="utf-8")
        print("Apuntado", ahora["partida"])
        return
    antes = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    for que in ("pesos", "partida"):
        print(que, "igual" if antes[que] == ahora[que] else f"DISTINTO: era {antes[que]} y es {ahora[que]}")
    sys.exit(0 if all(antes[q] == ahora[q] for q in ("pesos", "partida")) else 1)


if __name__ == "__main__":
    main()
