"""En el PC del dueño, las pruebas esperan a que acabe la partida: el 28-12-2026 le quitaron al bot el 28 % de las miradas."""
import os
import time
from pathlib import Path

RECIENTE = 5.0        # segundos: jugando, el bot escribe varias veces por segundo


def hay_partida(carpeta) -> bool:
    ultimas = sorted(Path(carpeta).glob("2*/miradas.jsonl"))[-1:]
    return any(time.time() - f.stat().st_mtime < RECIENTE for f in ultimas)


def espera():
    carpeta = os.environ.get("CLASHAI_PARTIDAS")           # la pone pasar.ps1; en la nube no existe
    while carpeta and hay_partida(carpeta):
        time.sleep(2)


def pytest_sessionstart(session):
    espera()


def pytest_runtest_setup(item):
    espera()
