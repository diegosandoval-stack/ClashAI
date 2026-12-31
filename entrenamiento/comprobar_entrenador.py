"""Antes de gastar GPU: ¿el entrenador hace lo que dice?

    python -m entrenamiento.comprobar_entrenador --datos datos/destilar              # las tres cosas
    python -m entrenamiento.comprobar_entrenador --datos datos/destilar --solo igual

1. ``igual``: calculando la partida de una vez sale lo mismo que con el código de su autor, mirada a mirada.
2. ``memoriza``: con 500 ejemplos, a base de repetirlos, acaba opinando como el maestro.
3. ``reanuda``: cortado a la fuerza a la mitad y vuelto a lanzar, acaba con la misma red que de un tirón (en procesador, al pie de la letra).
"""
from __future__ import annotations

import argparse
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import torch

from entrenamiento import destilar, secuencia

TOLERANCIA = 2e-3


def primer_trozo(datos, largo):
    f = sorted(datos.rglob("p*.npz"))[0]
    return destilar.junta(destilar.trozos([f], largo, largo)[:1], largo)


def igual(datos, device, largo=192) -> bool:
    """El original (``StreamingHistory``) paso a paso contra ``secuencia.pasos``, con las mismas entradas."""
    red, _ = secuencia.abrir()
    red.to(device)
    from mastermind.history import StreamingHistory
    x, y = primer_trozo(datos, largo)
    n = int(y["cuenta"].sum())
    historia = StreamingHistory(red, 1, device)
    x = {k: v.to(device) for k, v in x.items()}
    donde = y["donde"]
    with torch.inference_mode():
        s = secuencia.pasos(red, x)
        todas = secuencia.casillas(red, s, donde[:, 0].to(device), donde[:, 1].to(device))
        peor = {"puerta": 0.0, "cartas": 0.0, "casillas": 0.0}
        for i in range(n):
            c = historia.step({k: v[:, i].cpu().numpy() for k, v in x.items()}, np.array([0]))
            for nombre, suyo, mio in (("puerta", c["gate_logits"], s["puerta"][i:i + 1]), ("cartas", c["cand_logits"], s["cartas"][i:i + 1])):
                vale = suyo > -1e3
                if vale.any():
                    peor[nombre] = max(peor[nombre], float((suyo - mio).abs()[vale].max()))
            for k in torch.nonzero(donde[:, 0] == i)[:, 0].tolist():
                h = int(donde[k, 1])
                suyo = historia.tile_logits(c["d"], c["cands"][:, h], c["board"], c["h_short"], c["sp_xy"], c["sp_radius"], c["key_mask"])
                peor["casillas"] = max(peor["casillas"], float((suyo[0] - todas[k]).abs().max()))
    bien = max(peor.values()) < TOLERANCIA
    print(f"igual: {n} miradas, mayor diferencia en puerta {peor['puerta']:.1e}, cartas {peor['cartas']:.1e}, casillas {peor['casillas']:.1e}: "
          f"{'BIEN' if bien else 'MAL'}", flush=True)
    return bien


def media_precision(datos, device, pasos=12, largo=192) -> bool:
    """Unos pasos de entrenamiento de verdad, como los hará la tarjeta (float16): el error y la red tienen que seguir siendo números."""
    if device.type != "cuda":
        print("float16: sin tarjeta gráfica, no se mira.", flush=True)
        return True
    torch.manual_seed(0)
    red, _ = secuencia.abrir()
    red.to(device).train()
    x, y = primer_trozo(datos, largo)
    opt = torch.optim.AdamW(red.parameters(), lr=3e-5)
    scaler = torch.amp.GradScaler(init_scale=destilar.ESCALA, enabled=True)
    azar = torch.Generator().manual_seed(0)
    antes = [p.detach().clone() for p in red.parameters()]
    errores = []
    for _ in range(pasos):
        errores.append(float(destilar.aprende(red, x, y, scaler, device, azar=azar).sum()))
        destilar.aplica(red, opt, scaler, 1)
    movida = any(bool((p != q).any()) for p, q in zip(red.parameters(), antes))
    bien = bool(np.isfinite(errores).all()) and destilar._sana(red) and movida
    print(f"float16: {pasos} pasos en la tarjeta, error de {errores[0]:.3f} a {errores[-1]:.3f}, escala {scaler.get_scale():.0f}, "
          f"red {'movida' if movida else 'SIN MOVER'}: {'BIEN' if bien else 'MAL'}", flush=True)
    return bien


def memoriza(datos, device, ejemplos=500, vueltas=60, largo=64) -> bool:
    """Los primeros 500 pasos, a repetir. Cada trozo es de 64 (en procesador, más no cabe en un rato razonable)."""
    lista = []
    for f in sorted(datos.rglob("p*.npz")):
        lista += destilar.trozos([f], largo, largo)
        if sum(m - desde for _, _, desde, m in lista) >= ejemplos:
            break
    lotes, van = [], 0
    for t in lista:
        x, y = destilar.junta([t], largo)
        sobra = van + int(y["cuenta"].sum()) - ejemplos
        if sobra > 0:
            y["cuenta"][0, int(y["cuenta"].sum()) - sobra:] = False
        van += int(y["cuenta"].sum())
        lotes.append(({k: v.to(device) for k, v in x.items()}, {k: v.to(device) for k, v in y.items()}))
        if van >= ejemplos:
            break
    torch.manual_seed(0)
    red, _ = secuencia.abrir()
    red.to(device).train()
    opt = torch.optim.AdamW(red.parameters(), lr=1e-4)
    primero = None
    azar = torch.Generator().manual_seed(0)
    empezado = time.time()
    for v in range(vueltas):
        suma = np.zeros(3)
        for x, y in lotes:
            error, partes = destilar.perdida(red, x, y, maximo=10 ** 6, azar=azar)
            error.backward()
            torch.nn.utils.clip_grad_norm_(red.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            suma += [float(p) for p in partes]
        suma /= len(lotes)
        primero = suma if primero is None else primero
        if v % 10 == 0 or v == vueltas - 1:
            print(f"  vuelta {v}: puerta {suma[0]:.4f}  cartas {suma[1]:.4f}  casillas {suma[2]:.4f}  ({time.time() - empezado:.0f} s)", flush=True)
        if suma.sum() < 0.1 * primero.sum() and suma.sum() < 0.05:
            break
    bien = bool(suma.sum() < 0.15 * primero.sum() and suma.sum() < 0.1)
    print(f"memoriza: {van} ejemplos, el error baja de {primero.sum():.3f} a {suma.sum():.3f} en {v + 1} vueltas: {'BIEN' if bien else 'MAL'}", flush=True)
    return bien


def reanuda(datos) -> bool:
    """Tres lanzamientos en procesador con datos pequeños: de un tirón; y uno matado a la fuerza y vuelto a lanzar."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "datos").mkdir()
        shutil.copy(sorted(datos.rglob("p*.npz"))[0], tmp / "datos" / "p1_0.npz")

        def orden(salida):
            return [sys.executable, "-m", "entrenamiento.destilar", "--datos", str(tmp / "datos"), "--salida", str(tmp / salida), "--largo", "16",
                    "--nuevo", "8", "--lote", "1", "--vueltas", "0.15", "--hilos", "0", "--cada", "0"]
        import os
        entorno = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2"}
        entero = subprocess.run(orden("entero"), env=entorno, capture_output=True, text=True)
        if entero.returncode:
            print(entero.stdout[-2000:], entero.stderr[-2000:])
            return False
        corto = subprocess.Popen(orden("cortado"), env=entorno, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        punto = tmp / "cortado" / "punto.pt"
        paso = 0
        while corto.poll() is None and paso < 3:
            time.sleep(0.2)
            if punto.exists():
                paso = torch.load(punto, map_location="cpu", weights_only=True)["paso"]
        corto.send_signal(getattr(signal, "SIGKILL", signal.SIGTERM))
        corto.wait()
        cortado_en = torch.load(punto, map_location="cpu", weights_only=True)["paso"]
        sigue = subprocess.run(orden("cortado"), env=entorno, capture_output=True, text=True)
        if sigue.returncode:
            print(sigue.stdout[-2000:], sigue.stderr[-2000:])
            return False
        a, b = (torch.load(tmp / s / "alumno.pt", map_location="cpu", weights_only=True)["state_dict"] for s in ("entero", "cortado"))
        total = int((tmp / "entero" / "terminado").read_text())
        dif = max(float((a[k] - b[k]).abs().max()) for k in a)
    bien = 0 < cortado_en < total and dif == 0.0
    print(f"reanuda: matado en el paso {cortado_en} de {total}; la red final difiere en {dif:.1e} de la hecha de un tirón: {'BIEN' if bien else 'MAL'}")
    return bien


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, required=True)
    ap.add_argument("--solo", choices=["igual", "memoriza", "reanuda"])
    o = ap.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # ``igual`` mira también la media precisión: así el cuaderno 2 la comprueba sin cambiarlo
    pruebas = {"igual": lambda: igual(o.datos, device) and media_precision(o.datos, device), "memoriza": lambda: memoriza(o.datos, device), "reanuda": lambda: reanuda(o.datos)}
    bien = [pruebas[n]() for n in ([o.solo] if o.solo else pruebas)]
    sys.exit(0 if all(bien) else 1)


if __name__ == "__main__":
    main()
