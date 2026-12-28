"""Lector de pantalla propio: el del framework exige Android 14 y el celular del dueño tiene Android 13 (TCL 40 XL)."""
from __future__ import annotations

from pathlib import Path

LECTOR = Path(__file__).parent / "lector" / "lector.jar"      # se compila con juego/lector/construir.sh
ANDROID_MINIMO = 33                                           # Android 13


def usar_lector_propio() -> None:
    """En Android 14 o más, ``lector.jar`` hace lo mismo que el del framework; en Android 13 copia la pantalla de otra forma."""
    from clashroyalebuildabot import emulator, jpeg_screen

    emulator.MIN_SDK = ANDROID_MINIMO
    jpeg_screen.JPEG_SERVER_PATH = str(LECTOR)
