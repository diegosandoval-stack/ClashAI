"""Las cuentas del autojuego."""
import numpy as np
import torch

from entrenamiento import autojuego as A


def diario(valores, torres):
    x = (torch.zeros(1, 32, 4).long(), torch.zeros(1, 8).long(), torch.zeros(1, 8, 5), torch.zeros(1, 12),
         torch.zeros(1, 8).long(), torch.ones(1, 8, dtype=torch.bool), torch.zeros(1).long())
    return [{"t": float(i), "x": x, "puede": x[5], "legales": torch.zeros(1, 576, dtype=torch.bool), "accion": (-1, 0),
             "logp": -0.1, "valor": v, "torres": w} for i, (v, w) in enumerate(zip(valores, torres))]


def test_ganar_es_bueno_y_perder_malo():
    gana, pierde = (A._lecciones(diario([0.0] * 6, [0.0] * 6), g, 6.0)[9].numpy() for g in (1, -1))
    assert (gana > 0).all() and np.allclose(gana, -pierde)
    assert gana[-1] > gana[0]                    # lo último pesa más


def test_si_ya_lo_esperaba_no_hay_sorpresa():
    v = [A.OLVIDO ** (5 - i) for i in range(6)]      # el premio llega con la última decisión
    assert np.allclose(A._lecciones(diario(v, [0.0] * 6), 1, 6.0)[9], 0, atol=1e-6)


def test_perder_torre_duele():
    adv = A._lecciones(diario([0.0] * 6, [0, 0, 0, -0.25, -0.25, -0.25]), 0, 6.0)[9].numpy()
    assert adv[2] < 0 and adv[4] == 0
