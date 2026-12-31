"""Las dos órdenes del dueño, desde PowerShell (las llama ``bot.ps1``):

    python -m bot.control jugar [hog]    juega la partida que él empiece; no busca rivales. Sigue hasta la orden de parar o la tecla P
    python -m bot.control parar          apaga el bot que esté jugando, desde otra ventana

``jugar``: el consejo de siempre, con cualquier mazo. ``jugar hog``: el especialista, con el mazo Hog 2.6 (``mazo_hog`` en ajustes.yaml).
El bot que juega escucha en una puerta del propio PC (127.0.0.1): así ``parar`` lo encuentra y no puede haber dos a la vez.
"""
from __future__ import annotations

import socket
import sys
import threading
from pathlib import Path

import yaml

from juego.adb import Adb
from juego.grabar import REGISTRO
from juego.mazo import guardado
from juego.motor import Motor

RAIZ = Path(__file__).resolve().parents[1]
PUERTA = 47653        # solo se abre dentro del PC: no se ve desde la red
ESPERA_PARAR = 45.0   # segundos que ``parar`` espera a que el otro se apague (él espera hasta 20 a la partida)


def registrar():
    """En la ventana, solo lo importante (el framework escribe diez líneas por segundo); lo mismo queda en un archivo para analizarlo."""
    from loguru import logger
    def util(r):                                           # en el menú, el framework repite "Waiting on..." dos veces por segundo
        return r["function"] != "_log_and_wait"

    logger.remove()
    logger.add(sys.stderr, level="INFO", format="{time:HH:mm:ss} {level} {message}", filter=util)
    logger.add(REGISTRO, level="INFO", rotation="500 KB", retention=1, encoding="utf-8", filter=util)


def con_prioridad() -> bool:
    """Que Windows atienda antes al bot que a los demás programas: con el procesador ocupado miraba 6 veces por segundo en vez de 9."""
    if sys.platform != "win32":
        return False
    import ctypes
    nucleo = ctypes.WinDLL("kernel32")
    nucleo.GetCurrentProcess.restype = ctypes.c_void_p
    nucleo.SetPriorityClass.argtypes = ctypes.c_void_p, ctypes.c_uint32
    return bool(nucleo.SetPriorityClass(nucleo.GetCurrentProcess(), 0x8000))      # un punto por encima de lo normal


class Puerta:
    """Lo que escucha el bot que está jugando. ``pedido`` se enciende cuando alguien manda parar."""

    def __init__(self, puerto: int = PUERTA):
        self.s = socket.socket()
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):         # Windows: que un segundo bot no pueda abrir la misma puerta
            self.s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:                                              # Linux: que se pueda volver a abrir justo después de cerrarla
            self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.s.bind(("127.0.0.1", puerto))
        self.s.listen()
        self.s.settimeout(0.3)                             # cerrarla no despierta a quien espera en ella: mira cada poco si toca irse
        self.pedido, self.cerrada, self.esperan = threading.Event(), threading.Event(), []
        self.hilo = threading.Thread(target=self._atiende, daemon=True)
        self.hilo.start()

    def _atiende(self):
        while not self.cerrada.is_set():
            try:
                c, _ = self.s.accept()
            except TimeoutError:
                continue
            try:
                c.settimeout(5)
                if c.recv(16).startswith(b"parar"):
                    self.esperan.append(c)
                    self.pedido.set()
                else:                                      # "¿hay alguien?"
                    c.close()
            except OSError:
                c.close()

    def cierra(self, respuesta: str = ""):
        self.cerrada.set()
        self.hilo.join(6)
        self.s.close()
        for c in self.esperan:
            try:
                c.sendall(respuesta.encode())
            except OSError:
                pass
            c.close()


def _llama(mensaje: bytes, puerto: int, espera: float):
    """La respuesta del bot que está jugando, o ``None`` si no hay ninguno."""
    try:
        c = socket.create_connection(("127.0.0.1", puerto), timeout=2)
    except OSError:                                        # también si tarda: Windows insiste 2 s en una puerta cerrada, y parecía que había un bot
        return None
    try:
        with c:
            c.settimeout(espera)
            c.sendall(mensaje)
            trozos = []
            while t := c.recv(4096):
                trozos.append(t)
            return b"".join(trozos).decode(errors="replace")
    except TimeoutError:
        return "Sigue apagándose. Espera un poco."
    except OSError:
        return None


def activo(puerto: int = PUERTA) -> bool:
    return _llama(b"hay", puerto, 5) is not None


def parar(puerto: int = PUERTA) -> int:
    r = _llama(b"parar", puerto, ESPERA_PARAR)
    print("No hay ningún bot jugando." if r is None else r or "Apagado.")
    return 0


def crear_motor(cerebro: str, ajustes: dict) -> Motor:
    """``cerebro``: "" (el de ``ajustes.yaml``, con el mazo que vea) o "hog" (el especialista, con su mazo sabido)."""
    hog = cerebro == "hog"
    mazo = ajustes["mazo_hog"] if hog else guardado(ajustes["mazo"])
    return Motor(mazo, ajustes["dispositivo"], piensa=int(ajustes.get("piensa", 0)),
                 cerebro="especialista" if hog else ajustes.get("cerebro", "kata"), vista=bool(ajustes.get("vista", True)),
                 emotes=bool(ajustes.get("emotes", True)), foto_por_pedido=bool(ajustes.get("foto_por_pedido", False)), fijo=hog,
                 visor=bool(ajustes.get("visor", True)))


def pulsada(tecla: str = "p") -> bool:
    """Si se ha pulsado esa tecla en la ventana. Solo en Windows; no espera."""
    try:
        import msvcrt
    except ImportError:
        return False
    si = False
    while msvcrt.kbhit():
        si |= msvcrt.getwch().lower() == tecla
    return si


def jugar(cerebro: str = "", puerto: int = PUERTA) -> int:
    try:
        puerta = Puerta(puerto)
    except OSError:
        print("Ya hay un bot jugando. Para apagarlo: bot.ps1 parar")
        return 1
    from loguru import logger
    motor, texto, codigo = None, "Apagado.", 0
    try:
        ajustes = yaml.safe_load((RAIZ / "ajustes.yaml").read_text(encoding="utf-8"))
        motor = crear_motor(cerebro, ajustes)
        motor.serial = Adb(motor.serial).comprobar()       # con otro serial, el framework reinicia adb y tarda 5 s más
        motor.encender()
        from juego.motor import quien_decide
        elegido = quien_decide(motor.politica)
        logger.info(f"Juega {elegido}.")
        if cerebro == "hog" and type(motor.politica).__name__ != "PoliticaEspecialista":
            print(f"OJO: el especialista no abre; juega {elegido}. Manda una foto de esta ventana.")
        print(f"\nEncendido: juega {elegido}. Empieza la amistosa desde tu celular.\n"
              "Para apagarlo o cambiar de bot: pulsa P en esta ventana. No la cierres con la X.\n", flush=True)
        while motor.encendido and not puerta.pedido.wait(0.5) and not pulsada():
            pass
    except KeyboardInterrupt:
        pass
    except Exception as e:
        texto, codigo = f"Falló: {e}" if type(e) is RuntimeError else f"Falló: {type(e).__name__}: {e}", 1
        logger.exception("No se pudo jugar")
    finally:
        if motor is not None:
            print("Apagando...", flush=True)
            motor.apagar()
            if codigo == 0:
                texto, codigo = motor.resumen(), 1 if motor.error else 0
                logger.info(texto.replace("\n", " "))
        print(texto)
        puerta.cierra(texto)
    return codigo


def main(args=None) -> int:
    orden, *resto = list(sys.argv[1:] if args is None else args) or ["jugar"]
    if orden == "parar":
        return parar()
    if orden == "activo":                                  # para bot.ps1: 0 si ya hay uno jugando
        return 0 if activo() else 1
    cerebro = resto[0] if resto else ""
    if orden != "jugar" or cerebro not in ("", "normal", "hog"):
        print(__doc__)
        return 2
    con_prioridad()
    registrar()
    return jugar("hog" if cerebro == "hog" else "")


if __name__ == "__main__":
    raise SystemExit(main())
