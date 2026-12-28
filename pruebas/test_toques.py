"""Los toques van a un programa abierto en el celular; si no lo admite, se toca como antes."""
import sys
import threading
import time
from types import SimpleNamespace

import pytest

BUENO = "import sys\nprint('listo',flush=True)\nfor l in sys.stdin:\n open(sys.argv[1],'a').write(l); print('ok 150',flush=True)\n"
MALO = "import sys\nprint('Error: no existe',flush=True)\n"


@pytest.fixture
def celular(monkeypatch, tmp_path):
    from clashroyalebuildabot import emulator

    import juego.toques as T
    E = emulator.Emulator
    for n in ("tap_sequence", "_start_input_shell", "swipe"):
        monkeypatch.setattr(E, n, getattr(E, n))
    monkeypatch.setattr(E, "toques_propios", False, raising=False)
    T.usar_toques_propios()
    c = E.__new__(E)
    c.device_serial, c.input_shell, c._input_lock, c._closed, c.sueltas = "x", None, threading.Lock(), threading.Event(), []
    c._run_command = c.sueltas.append
    abre = T.subprocess.Popen

    def popen(orden, **k):
        propio = "Toques" in orden[-1]
        k["cwd"] = tmp_path
        return abre([sys.executable, "-c", c.programa if propio else BUENO, str(tmp_path / ("rapido" if propio else "normal"))], **k)
    monkeypatch.setattr(T, "subprocess", SimpleNamespace(PIPE=T.subprocess.PIPE, STDOUT=T.subprocess.STDOUT, Popen=popen))
    monkeypatch.setattr(emulator, "subprocess", SimpleNamespace(**{**vars(emulator.subprocess), "Popen": popen}))
    monkeypatch.setattr(T, "ARRANQUE", 3.0)
    yield c, tmp_path
    if c.input_shell is not None:
        c.input_shell.kill()
        c.input_shell.wait()


def lee(f, lineas):
    for _ in range(100):
        if f.exists() and f.read_text().count("\n") >= lineas:
            break
        time.sleep(0.03)
    return f.read_text().splitlines()


def test_manda_solo_los_puntos_y_mide_lo_que_tarda(celular):
    c, sitio = celular
    c.programa = BUENO
    c.tap_sequence([(100.4, 1200), (360, 700.6)])
    c.click(5, 6)
    assert lee(sitio / "rapido", 2) == ["100 1200 360 701", "5 6"]
    time.sleep(0.1)
    assert list(c.toques_ms) == [150, 150] and not c.sueltas
    c.input_shell.kill()                                       # se suelta el cable: se abre otro
    c.input_shell.wait()
    c.click(7, 8)
    assert lee(sitio / "rapido", 3)[-1] == "7 8"


def test_si_el_celular_no_lo_admite_toca_como_antes(celular):
    c, sitio = celular
    c.programa = MALO
    c.tap_sequence([(100, 1200), (360, 700)])
    c.click(5, 6)
    assert lee(sitio / "normal", 2) == ["input tap 100 1200 && input tap 360 700", "input tap 5 6"]
