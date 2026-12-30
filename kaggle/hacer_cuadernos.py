"""Escribe los tres cuadernos de Kaggle (.ipynb). Se editan aquí y se vuelve a ejecutar:  python kaggle/hacer_cuadernos.py"""
import json
from pathlib import Path

AQUI = Path(__file__).parent

BAJAR = '''import glob, os, shutil, subprocess, sys, tarfile, time
RAMA = "claude/clever-fermat-edytxr"
os.chdir("/kaggle")
if not os.path.isdir("ClashAI"):
    subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", RAMA, "https://github.com/diegosandoval-stack/ClashAI"], check=True)
os.chdir("/kaggle/ClashAI")
os.environ["PYTHONPATH"] = "/kaggle/ClashAI"
def corre(*orden):
    print("$", " ".join(orden), flush=True)
    p = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for linea in p.stdout:
        print(linea, end="", flush=True)
    if p.wait():
        raise RuntimeError(f"Falló: {' '.join(orden)}")
def de_entradas(patron):
    """Archivos de los cuadernos que se hayan añadido como entrada."""
    return sorted(glob.glob(f"/kaggle/input/**/{patron}", recursive=True))'''

SIMULADOR = '''# Lo necesario para jugar partidas (unos 5 minutos). No usa la GPU.
os.environ["SIN_COMPILAR"] = "1"
corre(sys.executable, "-m", "pip", "install", "-q", "uv")
corre("sh", "evaluacion/nube.sh")
for linea in open("datos/entorno.sh"):
    for par in linea.removeprefix("export ").split():
        clave, valor = par.split("=", 1)
        os.environ[clave] = valor
PY = "/kaggle/ClashAI/.venv/bin/python"
corre(PY, "-m", "evaluacion.huella")          # el bot congelado juega aquí igual que en la nube'''

FABRICAR = [
    "# 1. Fabricar datos\n**Sin GPU** (Accelerator: None). **Internet: On.** Pulsar *Save Version → Save & Run All*. Tarda hasta 11 h y se puede "
    "cerrar el navegador. Para seguir después: añadir como entrada la salida de la vez anterior (*Add Input → Your Work*) y repetir.",
    "# Lo único que se toca:\nDECISIONES = 600_000     # piloto: 600_000; completo: 2_500_000\nHORAS = 11.0\n"
    "SEMILLA = 2_000_000      # si se lanzan dos cuadernos a la vez, poner 3_000_000 en el segundo",
    BAJAR, SIMULADOR,
    '''corre(PY, "-m", "entrenamiento.mazos_cryp")
os.makedirs("/kaggle/tmp/datos", exist_ok=True)
# Lo que ya se fabricó antes (entradas): se recupera y se copia a la salida de esta vez.
for t in de_entradas("datos_*.tar"):
    shutil.copy(t, "/kaggle/working/")
    with tarfile.open(t) as f:
        f.extractall("/kaggle/tmp/datos")
guardados = set(os.listdir("/kaggle/tmp/datos"))
def hay():
    import numpy as np
    return sum(len(np.load(f)["n"]) for f in glob.glob("/kaggle/tmp/datos/p*.npz"))''',
    '''# En tandas de media hora, y cada tanda a la salida en un solo paquete (Kaggle no deja sacar miles de archivos sueltos).
empezado = time.time()
while (queda := HORAS - (time.time() - empezado) / 3600) > 0.1 and hay() < DECISIONES:
    corre(PY, "-m", "entrenamiento.fabricar", "--salida", "/kaggle/tmp/datos", "--decisiones", str(DECISIONES),
          "--horas", str(min(0.5, queda)), "--semilla", str(SEMILLA))
    nuevos = sorted(set(os.listdir("/kaggle/tmp/datos")) - guardados)
    nuevos = [n for n in nuevos if n.endswith(".npz")]
    if nuevos:
        with tarfile.open(f"/kaggle/working/datos_{SEMILLA}_{int(time.time())}.tar", "w") as f:
            for n in nuevos:
                f.add(f"/kaggle/tmp/datos/{n}", arcname=n)
        guardados.update(nuevos)
print("TOTAL:", hay(), "decisiones")''',
]

ENTRENAR = [
    "# 2. Entrenar (gasta GPU: solo con el visto bueno del dueño)\n**Accelerator: GPU T4 x2. Internet: On.** *Add Input → Your Work*: la salida del "
    "cuaderno 1 (y, para seguir un entrenamiento, también la salida anterior de este). *Save Version → Save & Run All*. Guarda cada 10 minutos.",
    "# Lo único que se toca:\nHORAS = 0.3     # primera vez: 0.3 (comprobar y medir la velocidad). Después: piloto 4, completo 11",
    BAJAR,
    '''import torch
assert torch.cuda.device_count() == 2, "Elegir Accelerator: GPU T4 x2"
os.environ["MASTERMIND"] = "/kaggle/tmp/mastermind"
corre(sys.executable, "-m", "entrenamiento.bajar_mastermind")
os.makedirs("/kaggle/tmp/datos", exist_ok=True)
paquetes = de_entradas("datos_*.tar")
assert paquetes, "Falta añadir como entrada la salida del cuaderno 1"
for t in paquetes:
    with tarfile.open(t) as f:
        f.extractall("/kaggle/tmp/datos")
os.makedirs("/kaggle/working/destilar", exist_ok=True)
antes = de_entradas("punto.pt")
if antes and not os.path.exists("/kaggle/working/destilar/punto.pt"):
    shutil.copy(antes[-1], "/kaggle/working/destilar/punto.pt")
    print("Sigue desde", antes[-1])
print(len(glob.glob("/kaggle/tmp/datos/p*.npz")), "archivos de datos")''',
    '''# Antes de gastar: las comprobaciones (un par de minutos). Si alguna sale MAL, se para aquí.
for que in ("igual", "reanuda"):
    corre(sys.executable, "-m", "entrenamiento.comprobar_entrenador", "--datos", "/kaggle/tmp/datos", "--solo", que)''',
    '''corre(sys.executable, "-m", "torch.distributed.run", "--nproc_per_node", "2", "-m", "entrenamiento.destilar",
      "--datos", "/kaggle/tmp/datos", "--salida", "/kaggle/working/destilar", "--horas", str(HORAS))''',
]

EXAMEN = [
    "# 3. Examen: el recién entrenado contra el bot congelado\n**Sin GPU. Internet: On.** *Add Input → Your Work*: la salida del cuaderno 2. "
    "*Save Version → Save & Run All*.",
    "# Lo único que se toca:\nPARTIDAS = 200      # examen corto: 200 (seguir solo con 50 % o más). Final: 1000 (aceptar con 54 % o más)\n"
    "SEMILLA = 650_000   # examen corto 650_000; final 660_000 (partidas nuevas)",
    BAJAR, SIMULADOR,
    '''redes = de_entradas("alumno.pt")
assert redes, "Falta añadir como entrada la salida del cuaderno 2"
os.environ["ALUMNO"] = redes[-1]
shutil.copy(redes[-1], "/kaggle/working/alumno.pt")''',
    '''for t in de_entradas("examen_*.jsonl"):            # si se cortó, sigue
    shutil.copy(t, "/kaggle/working/")
corre(PY, "-m", "evaluacion.variado", "alumno", "hoy", "--partidas", str(PARTIDAS), "--semilla", str(SEMILLA), "--parpadea", "1",
      "--salida", f"/kaggle/working/examen_{SEMILLA}.jsonl")''',
]


def cuaderno(celdas, gpu):
    def celda(i, texto):
        base = {"id": f"c{i}", "metadata": {}, "source": texto.splitlines(keepends=True)}
        return ({**base, "cell_type": "markdown"} if i == 0 else {**base, "cell_type": "code", "execution_count": None, "outputs": []})
    return {"nbformat": 4, "nbformat_minor": 5, "cells": [celda(i, t) for i, t in enumerate(celdas)],
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                         "kaggle": {"accelerator": "nvidiaTeslaT4" if gpu else "none", "isInternetEnabled": True, "isGpuEnabled": gpu}}}


for nombre, celdas, gpu in (("1_fabricar", FABRICAR, False), ("2_entrenar", ENTRENAR, True), ("3_examen", EXAMEN, False)):
    for t in celdas[1:]:
        compile(t, nombre, "exec")
    (AQUI / f"{nombre}.ipynb").write_text(json.dumps(cuaderno(celdas, gpu), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(nombre)
