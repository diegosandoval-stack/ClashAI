"""Un trabajador que muere a media partida no deja la fábrica esperando para siempre (le pasó a la prueba de las 200 partidas, 30-12-2026)."""
import multiprocessing
import os
import sys

import pytest

from entrenamiento.fabricar import repartir


def _tarea(n):
    if n == 1:
        os._exit(1)
    return n


@pytest.mark.skipif(sys.platform == "win32", reason="la fábrica solo corre en Linux")
def test_un_trabajador_muerto_no_cuelga():
    pendientes = iter(range(6))
    with multiprocessing.get_context("fork").Pool(2, maxtasksperchild=10) as pool:
        hechas = [r for r in repartir(pool, _tarea, lambda: next(pendientes, None), 2, plazo=2, pausa=0.05) if r is not None]
    assert sorted(hechas) == [0, 2, 3, 4, 5]
