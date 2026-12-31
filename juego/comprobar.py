"""¿Funciona el cerebro en este PC, y va rápido? No necesita el juego.

    python -m juego.comprobar          # el cerebro de ajustes.yaml
    python -m juego.comprobar hog      # el especialista en Hog 2.6
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from clashroyalebuildabot.game.cards import Cards
from clashroyalebuildabot.game.screens import ScreenName
from clashroyalebuildabot.game.state import State
from clashroyalebuildabot.game.timer import Timer
from clashroyalebuildabot.game.towers import Towers
from clashroyalebuildabot.game.units import Position, UnitDetection, Units

MAZO = ["hog_rider", "musketeer", "ice_golem", "cannon", "fireball", "the_log", "skeletons", "ice_spirit"]
PIENSA = 8
LIMITE = 0.25         # segundos por decisión: decide 4 veces por segundo


# CRYPtonite v0.6 (crip-torium/CRYPtonite, CC BY-NC 4.0, sin uso comercial), de la página de su autor.
TERCERO = ("https://huggingface.co/crip-torium/CRYPtonite/resolve/6e7163c49c5071b8f0346a6d1e5b0c1f5fc3adb1/CRYPtonite-v0.6.onnx",
           "7e237ef08dac2227ea7584c965257794314b90d7a912cd54c4a360ad7abfad08")
MINUTOS = 10          # lo que se espera como mucho: el bot juega sin él, y la próxima vez sigue por donde iba


def huella(ruta) -> str:
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def baja_tercero(url=TERCERO[0], suma=TERCERO[1], minutos=MINUTOS) -> bool:
    """Baja el tercer cerebro del consejo si no está. No es obligatorio: si no se puede, el bot juega con los otros dos."""
    from juego.cryptonite import archivo
    ruta = archivo()
    if ruta.exists():
        return True
    parte = ruta.with_suffix(".parte")
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        print(f"Bajando el tercer cerebro (69 MB, solo la primera vez). Si tarda más de {minutos} minutos, el bot arranca sin él y otro día sigue.", flush=True)
        curl = shutil.which("curl.exe") or shutil.which("curl")
        subprocess.run([curl, "-#", "-L", "--fail", "--retry", "5", "--retry-delay", "3", "--connect-timeout", "20", "--max-time", str(round(minutos * 60)),
                        "-C", "-", "-o", str(parte), url], timeout=minutos * 60 + 60)
        if parte.exists() and huella(parte) == suma:
            parte.replace(ruta)
            return True
        if parte.exists() and parte.stat().st_size >= 70_000_000:      # entero y distinto: se bajó mal
            parte.unlink()
    except Exception as error:
        print(f"({type(error).__name__}: {error})")
    print("Hoy juega con los otros dos cerebros.")
    return False


def main(args=()) -> int:
    import yaml

    from juego.kata import abrir
    ahora = [0.0]
    hog = "hog" in args
    pide = "especialista" if hog else yaml.safe_load((Path(__file__).parents[1] / "ajustes.yaml").read_text(encoding="utf-8")).get("cerebro", "kata")
    p = abrir(pide, MAZO, reloj=lambda: ahora[0], piensa=PIENSA, futuro=-1)
    if hog:
        p.formas = [1 if n in ("cannon", "skeletons") else 2 if n == "musketeer" else 0 for n in MAZO]
    if type(p).__name__.lower() != f"politica{pide}":
        print("OJO: el cerebro nuevo no abre; jugará con el de antes. Mándame estas líneas.")
    cartas = [getattr(Cards, n.upper()) for n in (MAZO[4], *MAZO[:4])]
    jugadas, tiempos, pensando = 0, [], []
    for i in range(80):
        ahora[0] = 10 + i / 4
        rival = [UnitDetection(Units.KNIGHT, Position(0.9, 4, max(9, 24 - i // 4)))]
        # El especialista espera a que juegue el otro: con el elixir lleno se comprueba también que entonces tira.
        s = State(allies=[], enemies=rival, elixir=10 if hog else 8, towers=Towers(), timer=Timer(time_left=180 - int(ahora[0])),
                  cards=cartas, ready=[0, 1, 2, 3], screen=ScreenName.IN_GAME)
        t = time.perf_counter()
        antes = p.pensadas
        jugadas += p.choose(s) is not None
        (pensando if p.pensadas > antes else tiempos).append(time.perf_counter() - t)
    lento = float(np.percentile(tiempos[5:], 95))
    bien = jugadas > 0 and lento < LIMITE and not p.fallos.get("error") and not p.fallos.get("pensar")
    nombre = type(p).__name__.removeprefix("Politica") + (" de tres" if getattr(p, "mas", ()) else "")
    print(f"Cerebro ({nombre}): {jugadas} cartas decididas; tarda {np.median(tiempos[5:]) * 1000:.0f} ms, y {lento * 1000:.0f} ms en los peores casos.")
    if pensando:
        print(f"Cuando piensa {PIENSA} jugadas antes de tirar tarda {np.median(pensando) * 1000:.0f} ms.")
    print("Todo bien." if bien else "OJO: va lento o no decide. Mándame estas líneas.")
    return 0 if bien else 1


if __name__ == "__main__":
    import yaml
    import sys
    if "hog" not in sys.argv and yaml.safe_load((Path(__file__).parents[1] / "ajustes.yaml").read_text(encoding="utf-8")).get("cerebro") == "consejo":
        baja_tercero()
    raise SystemExit(main(sys.argv[1:]))
