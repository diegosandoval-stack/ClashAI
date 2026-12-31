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


def test_si_no_cabe_achica_la_tanda_y_repite_el_lote(monkeypatch):
    torch = pytest.importorskip("torch")
    from entrenamiento import destilar, secuencia

    red = torch.nn.Linear(2, 1, bias=False)
    visto = []

    def perdida(red, x, y, maximo, azar):
        visto.append((secuencia.TANDA, maximo, len(y["donde"])))
        if secuencia.TANDA > 16 and len(visto) % 2 == 0:          # el segundo trozo no cabe
            raise torch.cuda.OutOfMemoryError("no cabe")
        error = red(torch.ones(1, 2)).sum() * x["role"].float().mean()
        return error, (error.detach(), error.detach(), error.detach())

    monkeypatch.setattr(destilar, "perdida", perdida)
    monkeypatch.setattr(secuencia, "TANDA", 64)
    x = {"role": torch.tensor([[1.0] * 3, [3.0] * 3])}                  # dos trozos de 3 pasos
    y = {"donde": torch.tensor([[0, 1], [4, 2], [5, 0]]), "casillas": torch.zeros(3, 576), "alumno_casillas": torch.zeros(3, 576)}
    destilar.aprende(red, x, y, torch.amp.GradScaler(enabled=False), torch.device("cpu"), maximo=384)
    assert secuencia.TANDA == 16                                        # 64 -> 32 -> 16
    assert visto[-2:] == [(16, 192, 1), (16, 192, 2)]                   # cada trozo con sus casillas
    assert torch.allclose(red.weight.grad, torch.full((1, 2), 2.0))     # la media de los dos, sin restos de los intentos


def test_si_a_una_gpu_se_le_desborda_no_se_mueve_ninguna(monkeypatch):
    torch = pytest.importorskip("torch")
    from entrenamiento import destilar

    red = torch.nn.Linear(2, 1, bias=False)
    antes = red.weight.detach().clone()
    opt = torch.optim.AdamW(red.parameters(), lr=0.1)
    scaler = torch.amp.GradScaler("cpu", init_scale=8.0)
    # la otra tarjeta trae un infinito; en la mía todo bien
    monkeypatch.setattr(torch.distributed, "all_reduce", lambda t: t.add_(torch.tensor([float("inf"), 0.0])))
    scaler.scale(red(torch.ones(1, 2)).sum()).backward()
    destilar.aplica(red, opt, scaler, 2)
    assert torch.equal(red.weight, antes) and scaler.get_scale() == 4.0

    monkeypatch.setattr(torch.distributed, "all_reduce", lambda t: t.mul_(2))
    scaler.scale(red(torch.ones(1, 2)).sum()).backward()
    destilar.aplica(red, opt, scaler, 2)
    assert torch.isfinite(red.weight).all() and not torch.equal(red.weight, antes)


def test_se_para_si_el_error_no_es_un_numero():
    pytest.importorskip("torch")
    from entrenamiento import destilar

    nan = [float("nan")] * 3
    with pytest.raises(SystemExit):
        destilar.vigila(nan, 1, 0)
    assert destilar.vigila(nan, 100, 0) == 1 and destilar.vigila([1.0, 1.0, 1.0], 101, 5) == 0
    with pytest.raises(SystemExit):
        destilar.vigila(nan, 100, destilar.MALOS_SEGUIDOS - 1)
