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


# El segundo visor: la red de JANOWN (de su página; no dice qué permite, así que no se reparte aquí) y lo que cambió al entrenarla nosotros.
# Lo nuestro se señala por su versión exacta y no va en el código de cada día: así no se vuelve a bajar en cada arranque.
VISOR_SUYO = ("https://huggingface.co/JANOWN/clash-royale-detector/resolve/f7e38b27a4f0ef528a18e57943224f133794124c/v8/best_185.pt",
              "74c2d785742693208d8b18f950dae19ad4de6e2a8d71163c047db03e1adbb02b")
VISOR_NUESTRO = ("https://raw.githubusercontent.com/diegosandoval-stack/ClashAI/720086b917841e08baf052d7b630105695049b71/juego/visor.npz",
                 "858b2b992b588f703b712648db9df2594c121b2e490d439a1935cf5c3f1568e8")


def _bajar(url: str, suma: str, ruta: Path, entero: int, minutos: float) -> bool:
    """Baja un archivo sin repetir lo ya bajado. ``entero``: con ese tamaño ya está completo, y si la suma no cuadra se bajó mal."""
    if ruta.exists() and huella(ruta) == suma:
        return True
    parte = ruta.with_name(ruta.name + ".parte") if ruta.suffix != ".onnx" else ruta.with_suffix(".parte")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    curl = shutil.which("curl.exe") or shutil.which("curl")
    subprocess.run([curl, "-#", "-L", "--fail", "--retry", "5", "--retry-delay", "3", "--connect-timeout", "20", "--max-time", str(round(minutos * 60)),
                    "-C", "-", "-o", str(parte), url], timeout=minutos * 60 + 60)
    if parte.exists() and huella(parte) == suma:
        parte.replace(ruta)
        return True
    if parte.exists() and parte.stat().st_size >= entero:  # entero y distinto: se bajó mal
        parte.unlink()
    return False


def baja_tercero(url=TERCERO[0], suma=TERCERO[1], minutos=MINUTOS) -> bool:
    """Baja el tercer cerebro del consejo si no está. No es obligatorio: si no se puede, el bot juega con los otros dos."""
    from juego.cryptonite import archivo
    ruta = archivo()
    if ruta.exists():
        return True
    try:
        print(f"Bajando el tercer cerebro (69 MB, solo la primera vez). Si tarda más de {minutos} minutos, el bot arranca sin él y otro día sigue.", flush=True)
        if _bajar(url, suma, ruta, 70_000_000, minutos):
            return True
    except Exception as error:
        print(f"({type(error).__name__}: {error})")
    print("Hoy juega con los otros dos cerebros.")
    return False


def baja_visor(suyo=VISOR_SUYO, nuestro=VISOR_NUESTRO, carpeta: Path | None = None, minutos=5) -> bool:
    """Prepara el segundo visor si falta o ha cambiado. No es obligatorio: sin él, el bot ve como antes."""
    from juego import visor
    carpeta = carpeta or visor.CARPETA
    version = carpeta / "version.txt"
    if (carpeta / "visor.onnx").exists() and version.exists() and version.read_text() == nuestro[1]:
        return True
    try:
        print("Bajando el visor nuevo (10 MB, solo la primera vez).", flush=True)
        a, b = carpeta / "janown.pt", carpeta / "visor.npz"
        if _bajar(*suyo, a, 6_988_254, minutos) and _bajar(*nuestro, b, 3_118_811, minutos):
            visor.montar(a, b, carpeta)
            version.write_text(nuestro[1])
            return True
    except Exception as error:
        print(f"({type(error).__name__}: {error})")
    print("El visor nuevo no está: hoy ve como antes, y la próxima vez lo vuelve a intentar.")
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
    baja_visor()
    raise SystemExit(main(sys.argv[1:]))
