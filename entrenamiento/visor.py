"""Entrena el segundo visor (``juego/visor.py``): cómo y por qué, en ``docs/VISOR.md``. En la nube, con ``ultralytics``, ``onnx`` y ``polars`` aparte.

    python -m entrenamiento.visor bajar --parte 0/4        # y 1/4, 2/4, 3/4 a la vez; 4 GB que se van borrando, minuto y medio
    python -m entrenamiento.visor montar --parte 0/4 --cuantas 1700 --salida datos/visor/tanda1 [--fuera 144011]
    python -m entrenamiento.visor entrenar --desde best_185.pt --datos datos/visor/tanda1 --vueltas 5
    python -m entrenamiento.visor examinar --red carpeta_con_visor.onnx [--solo 144011]
    python -m entrenamiento.visor entregar --desde last.pt --suya best_185.pt --salida visor.npz

Lo que decide es de dónde salen las imágenes. ``bajar``: fotogramas de 75 vídeos reales con sus tropas nombradas (SudhishNeel). ``montar``: a cada uno
se le resta el campo vacío de su partida (la mediana de sus fotos) y lo que queda (tropa, cartel del nivel, barra y sombra) se pega en el campo vacío
del dueño. Con recortes sin cartel ni sombra, las fotos reales no las reconocía. Las tropas del dueño salen de sus fotos (``FOTOS`` y ``MARCAS``).
"""
from __future__ import annotations

import argparse
import collections
import glob
import importlib
import json
import os
import pickle
import re
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

import cv2
import numpy as np

from entrenamiento.nombres import FUENTE, LISTA, MAPA, VUELAN, nuestra

DATOS = Path("datos/visor")
FOTOS = Path("datos/fotos_tcl")                            # la rama fotos-tcl-2026-12-31; no va con el código
MARCAS = Path(__file__).with_name("marcas_tcl.json")       # las tropas del rival que se ven en ellas, puestas a mano, y lo que mide cada tropa
SIN_TROPA = re.compile("tower$|arrows|^axe|clone|earthquake|fireball|freeze|graveyard|lightning|poison|^rage|rocket|tornado|^zap|the-log|goblin-ball|"
                       "barbarian-barrel|goblin-barrel|goblin-curse|void|vines|royal-delivery|snowball|skill|egg|party")
TORRES = re.compile("bomb-tower|inferno-tower")
# Los héroes de los vídeos son casi siempre los del que graba: azules y de espaldas. A la mitad se les pasa la ropa a rojo.
ROPA = re.compile("(musketeer|knight|giant|wizard|mini-pekka|ice-golem|magic-archer|barbarian).*-hero$")
# Las que ni el framework ni los cerebros conocen se cuentan como la más parecida. El Gigante de esbirros vuela, solo va a por edificios y tiene 1.817 de vida:
# un Globo. Ronin cuesta 5 y pega fuerte de cerca a una sola tropa: una Mini P.E.K.K.A. Sin comprobar en partidas.
PARECIDA = {"minion-giant": "balloon", "ronin": "minipekka", "raging-prince": "prince", "baby-goblin": "goblin"}
VACIAS = 0.08                                              # campos sin ninguna tropa: que los regalos, las plantas y las torres no le parezcan una
CAMPO_FOTO = (33, 513, 8, 360)                             # lo que mira el bot de la foto de 368x652


def para_el_bot(clase: str) -> tuple[str | None, bool]:
    """El nombre de nuestra tropa (nada si es un hechizo o una torre) y si vuela."""
    n = PARECIDA.get(clase, nuestra(clase))
    return (n if es_tropa(clase) else None), n in VUELAN


def es_tropa(clase: str) -> bool:
    return not SIN_TROPA.search(clase) or bool(TORRES.search(clase))


def web(url, archivo=None):
    r = subprocess.run(["curl", "-sfL", "--retry", "4", "-m", "300", url] + (["-o", str(archivo)] if archivo else []), capture_output=True)
    return r.stdout if r.returncode == 0 else None


def videos() -> list[str]:
    return sorted(x["path"][8:-4] for x in json.loads(web(LISTA)))


def clases() -> list[str]:
    """Las del conjunto, sin el reloj, el elixir ni el polvo."""
    t = web(FUENTE + "README.md").decode()
    nombres = {}
    for i, c in re.findall(r"'?(\d+)'?: (\S+)", t[t.index("class_label:"):]):
        if int(i) in nombres:
            break
        nombres[int(i)] = c.strip("'")
    return [n for _, n in sorted(nombres.items()) if n != "drop" and not re.search("^clock|elixir$|^dirt", n)]


def bajar(parte: str) -> None:
    cual, de = map(int, parte.split("/"))
    cv2.setNumThreads(1)
    (DATOS / "fotogramas").mkdir(parents=True, exist_ok=True)
    for v in videos()[cual::de]:
        sale = DATOS / "fotogramas" / f"{v}.pkl"
        if sale.exists():
            continue
        nombre, B, pistas, tar = {}, {}, [], DATOS / f"{cual}.tar"
        for k in ("trusted", "auto_user", "names_user"):   # las últimas mandan
            for i, x in json.loads(web(f"{FUENTE}track_labels/{v}/{k}.json") or "{}").items():
                nombre[i] = x.get("label", "drop") if isinstance(x, dict) else x
        if web(f"{FUENTE}bundles/{v}.tar", tar) is None:
            continue
        with tarfile.open(tar) as t:
            for x in t:
                n = x.name.split("/")
                if x.isfile() and (n[-2:-1] == ["ctx"] or n[-1].endswith("_best.jpg")):
                    B["/".join(n[-2:])] = np.frombuffer(t.extractfile(x).read(), np.uint8)
                elif x.isfile() and n[-1] == "tracks.json":
                    pistas = json.loads(t.extractfile(x).read())["tracks"]
        tar.unlink()
        juntas, S, partidas = collections.defaultdict(list), {}, collections.defaultdict(list)
        for t in pistas:
            for b in t["boxes"]:
                juntas[b["path"]].append((t["id"], b["xyxy"]))
        for t in pistas:
            i, b = t["id"], t["boxes"][t["best"]]
            p = b["path"]
            if p in S or f"ctx/{i}.jpg" not in B or f"crops/{i}_best.jpg" not in B:
                continue
            im, recorte = (cv2.imdecode(B[k], 1) for k in (f"ctx/{i}.jpg", f"crops/{i}_best.jpg"))
            c = np.array(b["xyxy"]).reshape(2, 2) / 2
            lado = 1.8 * (c[1] - c[0]).max() + 15
            a, z = np.round(c.mean(0) - lado / 2).astype(int), np.round(c.mean(0) + lado / 2).astype(int)
            if im is None or recorte is None or im.shape != (448, 284, 3) or (a < 0).any() or (z > (284, 448)).any():
                continue                                   # la foto trae un recuadro amarillo pintado: se tapa con el recorte limpio
            im[a[1]:z[1], a[0]:z[0]] = cv2.resize(recorte, tuple(int(n) for n in z - a), interpolation=cv2.INTER_AREA)
            partida = p.split("/")[-2]
            partidas[partida].append(im)
            L = [(None if nombre.get(str(j), "drop") == "drop" else nombre[str(j)], q) for j, q in juntas[p]]
            S[p] = (partida, cv2.imencode(".jpg", im, [1, 95])[1].tobytes(), L)
        vacio = {m: np.median(np.stack(L[::max(1, len(L) // 31)]), 0).astype(np.uint8) for m, L in partidas.items() if len(L) >= 9}
        sale.write_bytes(pickle.dumps((list(S.values()), vacio)))
        print(v, len(S), "fotogramas", flush=True)


def fotos_del_dueño() -> dict:
    """{partida/foto: (foto de 368x652 en las medidas normales, [(clase, (x, y) de los pies)])}"""
    from juego.pantalla import Medidas
    marcas = json.loads(MARCAS.read_text(encoding="utf-8"))["fotos"]
    sale = {}
    for f, m in marcas.items():
        medidas = Medidas()
        medidas.poner(m["forma"])
        im = cv2.imread(str(FOTOS / f))
        sale[f] = (np.asarray(medidas.campo(im)), [(n, tuple(p)) for n, p in m["marcas"]])
    return sale


def campos_del_dueño() -> dict:
    """{partida: su campo vacío, con sus torres y adornos}, de todas sus fotos, marcadas o no."""
    from juego.pantalla import Medidas
    medidas, sale = Medidas(), {}
    medidas.poner("sin_franja")                            # el TCL
    for d in sorted(x for x in FOTOS.iterdir() if x.is_dir()):
        fotos = sorted(d.glob("*.jpg"))
        fotos = fotos[::max(1, len(fotos) // 31)]
        if len(fotos) >= 9:
            sale[d.name] = np.median(np.stack([np.asarray(medidas.campo(cv2.imread(str(f)))) for f in fotos]), 0).astype(np.uint8)
    return sale


def _rojo(z, dado):
    h = cv2.cvtColor(z, cv2.COLOR_BGR2HSV).astype(np.int16)
    azul = (h[..., 0] > 96) & (h[..., 0] < 126) & (h[..., 1] > 75)
    h[azul, 0], h[azul, 1] = int(dado.integers(172, 180)), np.clip(h[azul, 1] * 1.1, 0, 255)
    return cv2.cvtColor(h.astype(np.uint8), cv2.COLOR_HSV2BGR)


def montar(parte: str, cuantas: int, salida: Path, fuera: list[str], semilla: int) -> None:
    """``fuera``: trozos del nombre de las partidas del dueño que se guardan para examinar: ni su campo ni sus tropas entran."""
    cual, de = map(int, parte.split("/"))
    cv2.setNumThreads(1)
    dado, nombres = np.random.default_rng(semilla * 10 + cual), clases()
    del_dueño = {f: r for f, r in fotos_del_dueño().items() if not any(z in f for z in fuera)}
    campo = {p: c for p, c in campos_del_dueño().items() if not any(z in p for z in fuera)}
    T, vacio, C = [], {}, collections.Counter()
    for v in [v for i, v in enumerate(videos()) if i % 8][cual::de]:      # uno de cada ocho se guarda para examinar
        S, m = pickle.loads((DATOS / "fotogramas" / f"{v}.pkl").read_bytes())
        vacio |= {(v, a): b for a, b in m.items()}
        for a, j, L in S:
            if a in m and any(n in nombres for n, _ in L):
                T.append(((v, a), j, [(n, np.array(q) / 2) for n, q in L if n in nombres]))
                C.update(n for n, _ in T[-1][2])
    pesos = np.array([max(1 / (C[n] + 15) ** 0.6 for n, _ in t[2]) for t in T])
    medidas = json.loads(MARCAS.read_text(encoding="utf-8"))["medidas"]      # ancho y alto normales de cada clase, en píxeles de la foto
    suyas, D = [], collections.Counter(n for _, L in del_dueño.values() for n, _ in L)
    for f, (im, L) in del_dueño.items():
        cajas = []
        for n, (x, y) in L:
            (w, h), vuela = medidas[n], 16 * (nuestra(n) in VUELAN)
            cajas.append((n, np.array([x - w / 2, y - h - vuela + 3, x + w / 2, y - vuela + 3])))
        if cajas:
            suyas.append((f.split("/")[0], im, cajas))
    pesos_suyas = np.array([max(1 / (D[n] + 3) ** 0.8 for n, _ in L) for *_, L in suyas])
    for a in ("images", "labels"):
        (salida / a / "train").mkdir(parents=True, exist_ok=True)
    for i in range(cuantas):
        elige = [(False, k) for k in dado.choice(len(T), int(dado.integers(1, 5)), p=pesos / pesos.sum(), replace=False)]
        if suyas:
            elige += [(True, k) for k in dado.choice(len(suyas), int(dado.integers(1, 3)), p=pesos_suyas / pesos_suyas.sum())]
        propio, vacia = dado.random() < 0.25, dado.random() < VACIAS
        lona = (cv2.warpAffine(vacio[T[elige[0][1]][0]], MAPA, (368, 652), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                if propio else campo[sorted(campo)[int(dado.integers(len(campo)))]]).astype(np.float32)
        puestas = []
        for orden, (suya, k) in enumerate([] if vacia else elige):
            if suya:
                partida, im, L = suyas[k]
                im, fondo, M, aire = im.copy(), campo[partida], np.float32([[1, 0, 0], [0, 1, 0]]), (-6, -22, 6, 5)
            else:
                donde, j, L = T[k]
                im, fondo, M, aire = cv2.imdecode(np.frombuffer(j, np.uint8), 1), vacio[donde], MAPA.copy(), (-5, -17, 5, 4)
            cambia = np.abs(im.astype(np.int16) - fondo).max(2)
            s = dado.uniform(0.93, 1.06)
            M[:, :2] *= s
            M[:, 2] = M[:, 2] * s + (1 - s) * np.array([184, 290])
            if suya or orden or not propio:
                M[:, 2] += [dado.uniform(-60, 60), dado.uniform(-70, 70)]
            zona, nuevas = np.zeros(cambia.shape, np.uint8), []
            for n, b in L:
                e = b.reshape(2, 2) @ M[:, :2].T + M[:, 2]
                w = e[1] - e[0]
                if e[0, 0] < 4 or e[1, 0] > 364 or e[0, 1] < 62 or e[1, 1] > 500 or (w < 4).any():
                    continue
                if any(np.clip(np.minimum(e[1], o[1]) - np.maximum(e[0], o[0]), 0, None).prod() > 0.3 * min(w.prod(), (o[1] - o[0]).prod())
                       for _, o in puestas + nuevas):
                    continue
                x0, y0, x1, y1 = b.round().astype(int).clip(0)
                if cambia[y0:y1, x0:x1].size == 0 or (cambia[y0:y1, x0:x1] > 20).mean() > 0.93:
                    continue                               # cambió el campo entero, no solo la tropa
                x0, y0, x1, y1 = (b + aire).round().astype(int).clip(0)
                zona[y0:y1, x0:x1] = 1
                nuevas.append((n, e))
                if ROPA.search(n) and not suya and dado.random() < 0.5 and im[y0 + 12:y1, x0:x1].size:
                    im[y0 + 12:y1, x0:x1] = _rojo(im[y0 + 12:y1, x0:x1], dado)
            if not nuevas:
                continue
            x = cv2.morphologyEx(((cambia > 20) & (zona > 0)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
            _, trozo, datos, _ = cv2.connectedComponentsWithStats(x)
            x[np.isin(trozo, np.flatnonzero(datos[:, 4] < 12))] = 0
            tapa = cv2.warpAffine(np.clip(cv2.GaussianBlur(x.astype(np.float32), (0, 0), 0.7) * 1.3 - 0.15, 0, 1), M, (368, 652))[..., None]
            pega = cv2.warpAffine(im, M, (368, 652), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            pega = (pega - 128) * dado.uniform(0.9, 1.15) + 128 + dado.uniform(-8, 8, 3)
            lona = lona * (1 - tapa) + pega * tapa
            puestas += nuevas
        lona += (lona - cv2.GaussianBlur(lona, (0, 0), 1.2)) * dado.uniform(-0.3, 0.8)
        lona = np.clip((lona - 128) * dado.uniform(0.9, 1.12) + 128 + dado.uniform(-8, 8, 3), 0, 255).astype(np.uint8)
        dx, dy = dado.integers(-3, 4, 2)
        a, b, c, d = CAMPO_FOTO
        lineas = []
        for n, e in puestas:
            e = (e - [c + dx, a + dy]).clip(0, [352, 480]) / [352, 480]
            (w, h), (x, y) = e[1] - e[0], e.mean(0)
            if w > 0.01 and h > 0.008:
                lineas.append(f"{nombres.index(n)} {x:.5f} {y:.5f} {w:.5f} {h:.5f}")
        if lineas or vacia:
            nombre = f"{semilla}_{cual}_{i}"
            cv2.imwrite(str(salida / "images/train" / f"{nombre}.jpg"), lona[a + dy:b + dy, c + dx:d + dx], [1, 92])
            (salida / "labels/train" / f"{nombre}.txt").write_text("\n".join(lineas))


def _abrir_pt(ruta):
    """El archivo de otro, solo como números: si pide algo que no sea una capa normal, no se abre."""
    import torch
    pide = torch.serialization.get_unsafe_globals_in_checkpoint(str(ruta))
    if not all(x.startswith(("torch.nn.modules.", "ultralytics.nn.")) for x in pide):
        raise ValueError(f"{ruta} pide abrir {pide}")
    with torch.serialization.safe_globals([getattr(importlib.import_module(x.rpartition(".")[0]), x.rpartition(".")[2]) for x in pide]):
        v = torch.load(ruta, map_location="cpu", weights_only=True)
    return (v.get("ema") or v["model"]).float()


def entrenar(desde: Path, datos: list[Path], vueltas: int, ritmo: float, nombre: str) -> None:
    os.environ["YOLO_OFFLINE"] = "1"
    import torch
    from ultralytics import YOLO
    from ultralytics.nn.tasks import DetectionModel
    N = clases()
    red = _abrir_pt(desde)
    if list(red.names.values()) != N:                      # la original: se le cambia la última capa, copiando las clases que ya sabía
        m = DetectionModel("yolov8n.yaml", nc=len(N), verbose=False)
        a, b, sabe = red.state_dict(), m.state_dict(), {n: i for i, n in red.names.items()}
        for k in b:
            if k in a and a[k].shape == b[k].shape:
                b[k] = a[k].clone()
            elif ".cv3." in k:
                for i, n in enumerate(N):
                    if (j := sabe.get(n, sabe.get(re.sub("-(hero|evolution)$", "", n)))) is not None:
                        b[k][i] = a[k][j]
        m.load_state_dict(b)
        m.names = dict(enumerate(N))
        desde = DATOS / f"inicio_{nombre}.pt"
        torch.save({"model": m, "epoch": -1, "ema": None, "train_args": {}}, desde)
    lista = DATOS / f"{nombre}.yaml"
    dirs = json.dumps([str((d / "images/train").resolve()) for d in datos])
    lista.write_text(f"train: {dirs}\nval: {dirs}\nnames: {json.dumps(dict(enumerate(N)))}\n")
    YOLO(str(desde)).train(data=str(lista), epochs=vueltas, imgsz=640, batch=16, device="cpu", workers=1, project=str(DATOS / "redes"), name=nombre,
                           exist_ok=True, rect=True, mosaic=0, close_mosaic=0, degrees=0, translate=0.02, scale=0.05, fliplr=0.5, hsv_h=0.008,
                           hsv_s=0.35, hsv_v=0.25, erasing=0, auto_augment=None, optimizer="AdamW", lr0=ritmo, lrf=0.05, warmup_epochs=0.3,
                           amp=False, plots=False, val=False, save_period=1, verbose=False)


def exportar(desde: Path, carpeta: Path) -> None:
    os.environ["YOLO_OFFLINE"] = "1"
    import onnx
    import torch
    from onnx import TensorProto, helper, numpy_helper
    from ultralytics import YOLO
    y = YOLO(str(desde))
    m = y.model.float().eval().fuse(verbose=False)
    m.model[-1].export, m.model[-1].format, m.model[-1].dynamic = True, "onnx", False
    carpeta.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(m, torch.zeros(1, 3, 640, 480), str(carpeta / "entera.onnx"), opset_version=17, input_names=["foto"], output_names=["cajas"],
                      dynamo=False)
    o, vuelve = onnx.load(carpeta / "entera.onnx"), []
    for t in o.graph.initializer:                          # los pesos, con la mitad de cifras
        a = numpy_helper.to_array(t)
        if a.dtype == np.float32 and a.size > 64:
            vuelve.append(helper.make_node("Cast", [t.name + "_16"], [t.name], to=TensorProto.FLOAT))
            t.CopyFrom(numpy_helper.from_array(a.astype(np.float16), t.name + "_16"))
    for k in reversed(vuelve):
        o.graph.node.insert(0, k)
    onnx.save(o, carpeta / "visor.onnx")
    (carpeta / "entera.onnx").unlink()
    (carpeta / "visor.json").write_text(json.dumps([para_el_bot(c) for _, c in sorted(y.names.items())]))


def entregar(desde: Path, suya: Path, salida: Path) -> None:
    """Lo que baja el PC: el molde de la red, con los pesos a cero, y nuestra diferencia con la de JANOWN. ``juego.visor.montar`` las suma."""
    import onnx
    import torch
    from onnx import numpy_helper

    from juego.visor import _base
    carpeta = DATOS / "entrega"
    exportar(desde, carpeta)
    a, z, por = _abrir_pt_crudo(suya), zipfile.ZipFile(suya), {}
    for n in z.namelist():
        if "/data/" in n:
            por.setdefault(z.read(n), n)

    def sitio(k):
        t = a[k].numpy()
        return [por[t.tobytes()], str(t.dtype), list(t.shape)]

    o = onnx.load(carpeta / "visor.onnx")
    plan, S, crudo = [], {}, o.SerializeToString()
    for t in o.graph.initializer:
        w = numpy_helper.to_array(t)
        if w.dtype != np.float16:
            continue
        capa, _, que = t.name[:-3].rpartition(".")
        r, piezas = capa.rpartition(".")[0], None
        if f"{r}.bn.weight" in a and (que == "bias" or a[f"{r}.conv.weight"].shape == torch.Size(w.shape)):
            piezas = [sitio(f"{r}.{q}") for q in (("conv.weight", "bn.weight", "bn.running_var") if que == "weight" else
                                                  ("bn.weight", "bn.bias", "bn.running_mean", "bn.running_var"))]
        elif (n := t.name[:-3]) in a and a[n].shape == torch.Size(w.shape):
            piezas = [sitio(n)]
        d = w.astype(np.float32) - (_base(z, piezas).reshape(w.shape) if piezas else 0)
        i = len(plan)
        if w.ndim == 1 or not piezas:
            S[f"d{i}"], S[f"e{i}"] = d.astype(np.float16), np.zeros(0, np.float16)
        else:                                              # la diferencia es pequeña: con 8 bits por número sobra
            e = np.maximum(np.abs(d).max(tuple(range(1, w.ndim)), keepdims=True) / 127, 1e-9).astype(np.float32)
            S[f"d{i}"], S[f"e{i}"] = np.round(d / e).clip(-127, 127).astype(np.int8), e
        x = t.raw_data
        assert crudo.count(x) == 1
        plan.append([t.name, piezas, list(w.shape), crudo.index(x)])
        crudo = crudo.replace(x, b"\0" * len(x))
    np.savez_compressed(salida, molde=np.frombuffer(crudo, np.uint8), plan=np.array(json.dumps(plan)),
                        clases=np.array((carpeta / "visor.json").read_text()), **S)
    print(f"{salida}: {salida.stat().st_size // 1000} KB")


def _abrir_pt_crudo(ruta):
    """Como ``_abrir_pt``, sin pasar los números a otra precisión: hay que encontrarlos tal cual en el archivo."""
    import torch
    pide = torch.serialization.get_unsafe_globals_in_checkpoint(str(ruta))
    if not all(x.startswith(("torch.nn.modules.", "ultralytics.nn.")) for x in pide):
        raise ValueError(f"{ruta} pide abrir {pide}")
    with torch.serialization.safe_globals([getattr(importlib.import_module(x.rpartition(".")[0]), x.rpartition(".")[2]) for x in pide]):
        v = torch.load(ruta, map_location="cpu", weights_only=True)
    return (v.get("ema") or v["model"]).state_dict()


def examinar(red: Path | None, solo: str) -> None:
    """De la foto a la lista de tropas con el código del bot, con y sin el segundo visor."""
    from clashroyalebuildabot.detectors.unit_detector import UnitDetector
    from clashroyalebuildabot.game.cards import Cards
    from scipy.optimize import linear_sum_assignment

    from juego import visor
    from juego.nombres import Nombres
    d = UnitDetector([Cards.KNIGHT])
    base, tropas = d.model, [u.name for u in d.units]
    con = Nombres(base, tropas, con_visor=False)
    con.visor = visor.Visor(tropas, red / "visor.onnx", red / "visor.json") if red else visor.abrir(tropas)
    R = {f: r for f, r in fotos_del_dueño().items() if solo in f}
    a, b, c, e = CAMPO_FOTO
    for nombre, m in (("hoy", Nombres(base, tropas, con_visor=False)), ("juntos", con)):
        T, avisos, t = collections.defaultdict(lambda: np.zeros(4, int)), [0, 0], 0.0
        for im, marcas in R.values():
            foto, t0 = np.ascontiguousarray(im[a:b, c:e, ::-1][None]), time.perf_counter()
            r = m.run_all(foto)
            t += time.perf_counter() - t0
            D = [(tropas[k // 2], k % 2, visor.X0 + x * visor.ANCHO, visor.Y0 - (31.5 - y) * visor.ALTO)
                 for k, _, _, _, _, y, x in d._feet(r[base.output_name][0], r["foot_offsets"][0])]
            for q in D:
                avisos[q[1]] += 1
            for n, _ in marcas:
                T[n][0] += 1
            if D and marcas:
                K = np.array([[np.hypot(q[2] - x, q[3] - y) - 6 * (q[0] == nuestra(n)) for q in D] for n, (x, y) in marcas])
                for i, j in zip(*linear_sum_assignment(np.minimum(K, 60))):
                    if K[i, j] < 26:
                        n = marcas[i][0]
                        T[n] += [0, 1, D[j][0] == nuestra(n), D[j][1] == 1]
        s = sum(T.values())
        print(f"{nombre}: de {s[0]} tropas del rival, ve {s[1]}, con su nombre {s[2]}, de su lado {s[3]}; avisos por foto, míos "
              f"{avisos[0] / len(R):.1f} y suyos {avisos[1] / len(R):.1f}; {1000 * t / len(R):.0f} ms por foto")
        print("  ", {k: tuple(int(x) for x in v[:3]) for k, v in T.items()})


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("que", choices=("bajar", "montar", "entrenar", "exportar", "examinar", "entregar"))
    p.add_argument("--parte", default="0/1")
    p.add_argument("--cuantas", type=int, default=1700)
    p.add_argument("--salida", type=Path)
    p.add_argument("--fuera", nargs="*", default=[])
    p.add_argument("--semilla", type=int, default=1)
    p.add_argument("--desde", type=Path)
    p.add_argument("--datos", type=Path, nargs="*", default=[])
    p.add_argument("--vueltas", type=int, default=5)
    p.add_argument("--ritmo", type=float, default=1.2e-3)
    p.add_argument("--nombre", default="visor")
    p.add_argument("--suya", type=Path)
    p.add_argument("--red", type=Path)
    p.add_argument("--solo", default="")
    a = p.parse_args()
    {"bajar": lambda: bajar(a.parte), "montar": lambda: montar(a.parte, a.cuantas, a.salida, a.fuera, a.semilla),
     "entrenar": lambda: entrenar(a.desde, a.datos, a.vueltas, a.ritmo, a.nombre), "exportar": lambda: exportar(a.desde, a.salida),
     "examinar": lambda: examinar(a.red, a.solo), "entregar": lambda: entregar(a.desde, a.suya, a.salida)}[a.que]()


if __name__ == "__main__":
    sys.exit(main())
