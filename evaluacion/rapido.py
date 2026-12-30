"""Simular más deprisa en la nube: las cuentas grandes de las redes, en bfloat16 con las instrucciones AMX. Solo para medir, nunca en el PC.

Se enciende con ``RAPIDO=1``. Las probabilidades cambian en torno a una centésima, igual para los dos bots.
"""
from __future__ import annotations

import os

GRANDE = 30000        # pesos: con menos no compensa pasar de un formato a otro


def hay() -> bool:
    return bool(os.environ.get("RAPIDO"))


def activar() -> None:
    import torch
    import torch.nn.functional as F
    if getattr(F.linear, "rapida", False):
        return
    normal, guardados = F.linear, {}

    def linear(x, peso, suma=None):
        if peso.numel() < GRANDE or peso.dtype != torch.float32 or x.dtype != torch.float32:
            return normal(x, peso, suma)
        clave = id(peso)
        if clave not in guardados:
            guardados[clave] = peso, peso.to(torch.bfloat16)
        r = normal(x.to(torch.bfloat16), guardados[clave][1]).float()
        return r if suma is None else r + suma
    linear.rapida = True
    F.linear = torch.nn.functional.linear = linear

