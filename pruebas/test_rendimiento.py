"""Que nada le quite procesador al bot mientras juega."""
import os
import subprocess
import sys
import time

import pytest

from pruebas.conftest import hay_partida


def test_sabe_si_hay_partida(tmp_path):
    assert not hay_partida(tmp_path)
    for n in ("2026-12-28_230000", "2026-12-28_231000"):
        (tmp_path / n).mkdir()
        (tmp_path / n / "miradas.jsonl").write_text("{}")
    assert hay_partida(tmp_path)
    hace = time.time() - 60
    os.utime(tmp_path / "2026-12-28_231000" / "miradas.jsonl", (hace, hace))
    assert not hay_partida(tmp_path)


@pytest.mark.skipif(sys.platform != "win32", reason="solo en Windows")
def test_el_bot_va_con_prioridad():
    mira = ("import ctypes; from bot.discord_bot import con_prioridad as c; k = ctypes.WinDLL('kernel32'); k.GetCurrentProcess.restype = ctypes.c_void_p; "
            "k.GetPriorityClass.argtypes = [ctypes.c_void_p]; print(c(), k.GetPriorityClass(k.GetCurrentProcess()))")
    r = subprocess.run([sys.executable, "-c", mira], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": os.getcwd()})
    assert r.stdout.split() == ["True", str(0x8000)], r.stderr
