"""Tocar el celular deprisa.

El framework manda ``input tap``, que abre un programa por cada toque. Aquí un programa se queda abierto en el celular
(``lector/Toques.java``) y solo recibe los puntos. Si el celular no lo admite, se vuelve a ``input tap``.
"""
from __future__ import annotations

import subprocess
import threading
from collections import deque

from loguru import logger

ARRANQUE = 15.0       # segundos, como mucho, para que el programa conteste


def usar_toques_propios() -> None:
    from clashroyalebuildabot import emulator
    from clashroyalebuildabot.jpeg_screen import REMOTE_PATH

    E = emulator.Emulator
    if getattr(E, "toques_propios", False):
        return
    E.toques_propios, E.sin_toques, E.toques_ms = True, False, None
    toca_antes, abre_antes, desliza_antes = E.tap_sequence, E._start_input_shell, E.swipe

    def abre(self):
        if self.sin_toques:
            return abre_antes(self)
        p = subprocess.Popen([emulator.ADB_PATH, "-s", self.device_serial, "shell", "-T",
                              f"CLASSPATH={REMOTE_PATH} app_process / Toques"], cwd=emulator.DATA_DIR,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        listo, self.toques_ms = threading.Event(), deque(maxlen=20)

        def lee(ms):
            for linea in p.stdout:
                linea = linea.decode(errors="replace").strip()
                if linea == "listo":
                    listo.set()
                elif linea.startswith("ok "):
                    ms.append(int(linea[3:]))
                elif linea:
                    logger.warning(f"Toques: {linea}")
        threading.Thread(target=lee, args=(self.toques_ms,), daemon=True).start()
        if not listo.wait(ARRANQUE):
            logger.warning("El celular no admite los toques rápidos: uso los normales.")
            p.kill()
            p.wait()
            self.sin_toques = True
            return abre_antes(self)
        return p

    def toca(self, puntos):
        with self._input_lock:
            if self._closed.is_set():
                return
            for _ in range(2):
                if self.sin_toques:
                    break
                if self.input_shell is None:
                    self.input_shell = self._start_input_shell()
                if not self.sin_toques and self._send_to_input_shell(" ".join(f"{round(x)} {round(y)}" for x, y in puntos)):
                    return
                if not self.sin_toques:
                    self._stop_input_shell()                   # se murió, por ejemplo al soltarse el cable: se abre otro
        toca_antes(self, puntos)

    def desliza(self, x1, y1, x2, y2, duration_ms=300):
        if self.sin_toques:
            return desliza_antes(self, x1, y1, x2, y2, duration_ms)
        self._run_command(["shell", f"input swipe {round(x1)} {round(y1)} {round(x2)} {round(y2)} {duration_ms}"])

    E._start_input_shell, E.tap_sequence, E.swipe = abre, toca, desliza


def preparar(emulador) -> None:
    """Abre ya el programa de los toques, para que la primera carta no lo espere."""
    if getattr(emulador, "toques_propios", False):
        with emulador._input_lock:
            if emulador.input_shell is None:
                emulador.input_shell = emulador._start_input_shell()
