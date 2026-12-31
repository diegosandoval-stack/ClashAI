"""Adaptar el framework al celular del dueño, un TCL 40 XL: tiene Android 13, y el juego sale con otras medidas."""
from __future__ import annotations

import time
from collections import deque
from dataclasses import replace
from pathlib import Path

LECTOR = Path(__file__).parent / "lector" / "lector.jar"      # se compila con juego/lector/construir.sh
DICE = deque(maxlen=5)                                        # lo último que dijo el lector, por si se cae
ANDROID_MINIMO = 33                                           # Android 13


def usar_lector_propio(por_pedido: bool = False) -> None:
    """En Android 14 o más, ``lector.jar`` hace lo mismo que el del framework; en Android 13 copia la pantalla de otra forma.

    ``por_pedido`` (``foto_por_pedido`` en ``ajustes.yaml``, solo Android 13): el celular copia la pantalla una vez por cada foto pedida, en
    vez de 90 veces por segundo."""
    from clashroyalebuildabot import emulator, jpeg_screen

    emulator.MIN_SDK = ANDROID_MINIMO
    jpeg_screen.JPEG_SERVER_PATH = str(LECTOR)
    jpeg_screen.QUALITY = "80 pedido" if por_pedido else 80        # el framework lo pone al final de la orden que abre el lector

    def apunta(process) -> None:
        for linea in process.stdout or ():
            DICE.append(linea.rstrip())
    jpeg_screen.JpegScreen._log_output = staticmethod(apunta)


# El framework se midió en un celular donde el juego deja una franja libre arriba. En otros (el TCL del dueño, a 720x1280) no la deja:
# el campo sale un 2 % más grande y lo de arriba, más arriba. Todo en píxeles de la foto de 368x652, medido con el ajedrezado del césped
# (28-12-2026): x de la primera casilla, ancho, y del borde de abajo, alto.
CAMPO = {"normal": (33.5, 16.64, 506.9, 13.36), "sin_franja": (32.5, 16.86, 505.0, 13.64)}
SUBE = {"enemy_princess": -11, "enemy_king": -13}             # cuánto suben los recuadros de la vida de las torres del rival
SUBE_RELOJ = -13
# En la prórroga el reloj sale sobre un cuadro rojo que late, y a ratos el framework no se fía de lo que lee: creía acabada la partida y dormía un
# segundo. El 29-12-2026 pasó a ciegas del 11 al 28 % de tres prórrogas. La barra de elixir desaparece en cuanto acaba de verdad: si hace menos de
# SIGUE segundos estaba en partida y la barra está, sigue en partida.
SIGUE = 8.0


class Medidas:
    """Dónde está cada cosa en la foto. Cambia sola a la forma en la que se lee el reloj de la partida."""

    def __init__(self):
        from clashroyalebuildabot.constants import screenshot as C
        self.forma = "normal"
        self.reloj = {"normal": C.TIMER_BOX, "sin_franja": _baja(C.TIMER_BOX, SUBE_RELOJ)}
        self.torres = {**C.PRINCESS_TOWER_BOXES, **C.KING_TOWER_BOXES}

    def poner(self, forma: str) -> None:
        from clashroyalebuildabot.bot import bot
        from clashroyalebuildabot.constants import device_screen as D
        from clashroyalebuildabot.detectors import screen_detector, timer_reader, tower_hp_reader

        self.forma = forma
        screen_detector.TIMER_BOX = timer_reader.TIMER_BOX = self.reloj[forma]
        for torre, caja in self.torres.items():
            sube = next((v for k, v in SUBE.items() if torre.endswith(k)), 0) if forma == "sin_franja" else 0
            tower_hp_reader.TOWER_BOXES[torre] = _baja(caja, sube)
        x, ancho, y, alto = CAMPO[forma]
        ex, ey = D.DISPLAY_WIDTH / D.SCREENSHOT_WIDTH, D.DISPLAY_HEIGHT / D.SCREENSHOT_HEIGHT
        bot.TILE_INIT_X, bot.TILE_WIDTH = x * ex, ancho * ex                      # dónde toca para poner la carta
        bot.TILE_INIT_Y, bot.TILE_HEIGHT = D.DISPLAY_HEIGHT - y * ey, alto * ey

    def campo(self, foto):
        """La foto con el campo del tamaño que conoce el detector de tropas."""
        if self.forma == "normal":
            return foto
        import cv2
        import numpy as np
        (x, ancho, y, alto), (x0, ancho0, y0, alto0) = CAMPO[self.forma], CAMPO["normal"]
        ex, ey = ancho / ancho0, alto / alto0
        m = np.float32([[ex, 0, x - x0 * ex], [0, ey, y - y0 * ey]])
        return cv2.warpAffine(foto, m, (foto.shape[1], foto.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_REPLICATE)


def _baja(caja, y):
    return caja[0], caja[1] + y, caja[2], caja[3] + y


def _elixir(pantalla, foto):
    """El elixir que marca la barra, o ``None`` si no hay barra."""
    from clashroyalebuildabot.constants.screenshot import ELIXIR_NUMBER_BOX
    from clashroyalebuildabot.detectors import elixir_reader
    from clashroyalebuildabot.utils.image import crop

    if not elixir_reader.bar_shows(foto):
        return None
    (numero,) = pantalla.elixir.read([crop(foto, ELIXIR_NUMBER_BOX)])
    return numero if numero is not None and numero <= elixir_reader.MAX_ELIXIR else elixir_reader.elixir_from_bar(foto)


def adaptar_medidas(lector, reloj=time.monotonic) -> Medidas:
    """Conecta las medidas al ``StateReader`` del framework."""
    medidas = Medidas()
    medidas.poner("normal")
    pantalla, tropas = lector.screen_detector, lector.unit_detector.run
    leido, visto = pantalla.in_battle, None                # ``visto``: el último reloj leído con seguridad, y cuándo

    def en_partida(foto):
        nonlocal visto
        if leido(foto):
            visto = pantalla.last_timer, reloj()
            return True
        return False

    def sigue(foto):
        if visto is None or reloj() - visto[1] > SIGUE or (elixir := _elixir(pantalla, foto)) is None:
            return False
        pantalla.last_elixir = elixir
        pantalla.last_timer = replace(visto[0], time_left=max(0.0, visto[0].time_left - int(reloj() - visto[1])))
        return True

    def in_battle(foto):
        if en_partida(foto):
            return True
        antes = medidas.forma
        medidas.poner("sin_franja" if antes == "normal" else "normal")
        if en_partida(foto):
            return True
        medidas.poner(antes)
        return sigue(foto)

    lector.screen_detector.in_battle = in_battle
    lector.unit_detector.run = lambda foto, *a, **k: tropas(medidas.campo(foto), *a, **k)
    return medidas
