"""Las piezas del plan de Kaggle que no necesitan los cerebros."""
from pathlib import Path

import numpy as np
import pytest

from evaluacion.cuanto_cambia import compara

RAIZ = Path(__file__).resolve().parents[1]


def paso(**cambios):
    puede = np.zeros((4, 576), bool)
    puede[:2, :] = True
    casillas = np.zeros((4, 576), np.float32)
    casillas[0, 5 * 18 + 3] = casillas[1, 100] = 5
    p = {"puerta": np.array([0.0, 1.0]), "falta": 0.0, "cartas": np.array([2.0, 0.0, -1e4, -1e4]), "casillas": casillas, "se_puede": puede,
         "alumno_puerta": np.array([0.0, 1.0]), "alumno_cartas": np.array([2.0, 0.0, -1e4, -1e4]), "alumno_casillas": casillas.copy(),
         "encima": False}
    return {**p, **cambios}


def test_el_criterio_no_ve_cambios_donde_no_los_hay():
    r = compara(paso())
    assert r["importa"] and not (r["ganas"] or r["carta"] or r["sitio"]) and r["distinta"] == pytest.approx(0, abs=1e-6)


def test_el_criterio_ve_cada_clase_de_cambio():
    assert compara(paso(alumno_puerta=np.array([3.0, -3.0])))["ganas"]
    assert compara(paso(alumno_cartas=np.array([0.0, 2.0, -1e4, -1e4])))["carta"]
    lejos = np.zeros((4, 576), np.float32)
    lejos[0, 20 * 18 + 3] = 5
    assert compara(paso(alumno_casillas=lejos))["sitio"]
    cerca = np.zeros((4, 576), np.float32)
    cerca[0, 6 * 18 + 3] = 5                                  # una casilla al lado no cuenta
    assert not compara(paso(alumno_casillas=cerca))["sitio"]


def test_la_mitad_de_las_grabadas_queda_para_el_examen():
    import json
    aparte = json.loads((RAIZ / "resultados" / "examen.json").read_text(encoding="utf-8"))["partidas"]
    assert len(aparte) == 17 and all((RAIZ / "resultados" / "grabadas" / n).exists() for n in aparte)


def test_cada_paso_cuenta_una_vez(tmp_path):
    pytest.importorskip("torch")
    from entrenamiento.destilar import trozos
    for n in (5, 192, 193, 700):
        np.savez(tmp_path / f"p{n}_0.npz", n=np.zeros(n, np.int16))
        vistos = [ini + s for _, ini, desde, m in trozos([tmp_path / f"p{n}_0.npz"]) for s in range(desde, m)]
        assert vistos == list(range(n))


def test_el_maestro_se_coloca_por_la_carta():
    pytest.importorskip("clashroyalebuildabot")
    from entrenamiento.maestro import al_hueco_del_alumno
    puede = np.ones((4, 576), bool)
    maestro = np.zeros(2), np.array([1.0, 2.0, 3.0, 4.0]), puede, np.array([10, 11, 12, 13])
    alumno = np.zeros(2), np.zeros(4), puede, np.array([13, 12, 99, 10])
    cartas, de, falta = al_hueco_del_alumno(maestro, alumno)
    assert de.tolist() == [3, 2, -1, 0] and cartas[[0, 1, 3]].tolist() == [4, 3, 1] and cartas[2] < -1e8
    assert falta == pytest.approx(np.exp(2) / np.exp([1, 2, 3, 4]).sum())
