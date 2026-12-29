"""Enseña a nombrar las tropas (``juego/nombres.npz``) con partidas etiquetadas a mano por SudhishNeel y con fotos del celular del dueño.

    python -m entrenamiento.nombres bajar --parte 0/4      # y 1/4, 2/4, 3/4 a la vez; unos 15 minutos y 4 GB que se van borrando
    python -m entrenamiento.nombres entrenar               # 15 s; dice el acierto en vídeos que no vio

huggingface.co/datasets/SudhishNeel/clash-royale-detection trae 75 paquetes de vídeos con cada tropa seguida y nombrada. De cada una se guarda lo
que el detector del framework calcula por dentro (192 números por casilla), y con eso se entrena una red pequeña.
Los .npz de ``datos/nombres/reales`` son de las partidas del dueño, con los nombres puestos mirando las fotos. No se suben a git.
Medido el 29-12-2026 aprendiendo con una de sus partidas y examinando con la otra: tropas del rival bien nombradas, de 28 a 48 de 59.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import tarfile
import zlib
from pathlib import Path

import cv2
import numpy as np

from juego.nombres import CAPA, PESOS, logit
from juego.pantalla import CAMPO

DATOS = Path("datos/nombres")
FUENTE = "https://huggingface.co/datasets/SudhishNeel/clash-royale-detection/resolve/main/"
LISTA = "https://huggingface.co/api/datasets/SudhishNeel/clash-royale-detection/tree/main/bundles?limit=200"
X0, ANCHO, Y0, ALTO = CAMPO["normal"]
# De la foto de 568x896 de sus paquetes (aquí a la mitad) a la de 368x652 del bot.
MAPA = np.float32([[2 * ANCHO / 31.36, 0, X0 + (3.5 - 116 / 31.36) * ANCHO], [0, 2 * ALTO / 25.74, Y0 - (25.5 + 200 / 25.74) * ALTO]])
DISTINTAS = {"elixir_golem_big": "elixir_golem_large", "elixir_golem_mid": "elixir_golem_medium", "mini_pekka": "minipekka",
             "phoenix_big": "phoenix_large", "goblin_brawler": "brawler", "skeleton_army": "skeleton"}
VUELAN = {"bat", "minion", "mega_minion", "baby_dragon", "balloon", "lava_hound", "lava_pup", "inferno_dragon", "electro_dragon", "skeleton_dragon",
          "flying_machine", "phoenix_large", "phoenix_small", "skeleton_barrel", "spirit_empress_mounted", "spirit_empress"}


def nuestra(clase: str) -> str:
    n = re.sub("-(evolution|hero)$", "", clase).replace("-", "_")
    return DISTINTAS.get(n, n)


def tropas():
    from clashroyalebuildabot.detectors.unit_detector import UnitDetector
    from clashroyalebuildabot.game.cards import Cards
    d = UnitDetector([Cards.KNIGHT])
    return [u.name for u in d.units], d.model.path


def bajar(parte: str):
    import openvino as ov
    cual, de = map(int, parte.split("/"))
    cv2.setNumThreads(1)
    nombres, ruta = tropas()
    m = ov.Core().read_model(ruta)
    m.add_outputs([next(o for o in m.get_ordered_ops() if o.get_friendly_name() == CAPA).output(0)])
    red = ov.Core().compile_model(m, "CPU", {"INFERENCE_NUM_THREADS": 1})
    sale = {k: o for o in red.outputs for k in ("tile_probs", "foot_offsets") if k in o.get_names()}
    DATOS.mkdir(parents=True, exist_ok=True)

    def web(url, archivo=None):
        r = subprocess.run(["curl", "-sfL", "--retry", "4", "-m", "300", url] + (["-o", str(archivo)] if archivo else []), capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def video(v):
        etiquetas = {}
        for k in ("trusted", "auto_user", "names_user"):       # las últimas mandan
            for i, x in json.loads(web(f"{FUENTE}track_labels/{v}/{k}.json") or "{}").items():
                etiquetas[i] = nuestra(x.get("label", "drop") if isinstance(x, dict) else x)
        tar, fotos, pistas = DATOS / f"{v}.tar", {}, None
        if web(f"{FUENTE}bundles/{v}.tar", tar) is None:
            return 0
        with tarfile.open(tar) as t:
            for x in t:
                n = x.name.split("/")
                if x.isfile() and (n[-2:-1] == ["ctx"] or n[-1].endswith("_best.jpg")):
                    fotos["/".join(n[-2:])] = np.frombuffer(t.extractfile(x).read(), np.uint8)
                elif x.isfile() and n[-1] == "tracks.json":
                    pistas = json.loads(t.extractfile(x).read())["tracks"]
        tar.unlink()
        juntas, dado, F, P, Y = {}, np.random.default_rng(zlib.crc32(v.encode())), [], [], []
        for t in pistas or []:
            for b in t["boxes"]:
                juntas.setdefault(b["path"], []).append((t["id"], b["xyxy"]))
        for t in pistas or []:
            i, caja = t["id"], t["boxes"][t["best"]]
            if etiquetas.get(str(i)) not in nombres or f"ctx/{i}.jpg" not in fotos or f"crops/{i}_best.jpg" not in fotos:
                continue
            im, recorte = (cv2.imdecode(fotos[k], 1) for k in (f"ctx/{i}.jpg", f"crops/{i}_best.jpg"))
            # la foto trae un recuadro amarillo pintado: se tapa con el recorte limpio
            c = np.array(caja["xyxy"]).reshape(2, 2) / 2
            lado = 1.8 * (c[1] - c[0]).max() + 15
            a, z = np.round(c.mean(0) - lado / 2).astype(int), np.round(c.mean(0) + lado / 2).astype(int)
            if im is None or recorte is None or im.shape != (448, 284, 3) or (a < 0).any() or (z > (284, 448)).any():
                continue
            im[a[1]:z[1], a[0]:z[0]] = cv2.resize(recorte, tuple(int(n) for n in z - a), interpolation=cv2.INTER_AREA)
            mapa = MAPA.copy()
            mapa[:, 2] += dado.uniform(-1.5, 1.5, 2)
            im = cv2.warpAffine(im, mapa, (368, 652), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[33:513, 8:360, ::-1]
            im = np.clip((im.astype(np.float32) - 128) * dado.uniform(0.85, 1.2) + 128 + dado.uniform(-12, 12), 0, 255).astype(np.uint8)
            o = red({0: np.ascontiguousarray(im[None])})
            p, pie, x = o[sale["tile_probs"]][0], o[sale["foot_offsets"]][0], o[red.outputs[-1]][0]
            f, c = np.meshgrid(np.arange(64), np.arange(36), indexing="ij")
            py, px = (f + pie[0]).ravel() / 2, (c + pie[1]).ravel() / 2
            cajas = [(etiquetas.get(str(n)), (np.array(b).reshape(2, 2) / 2) @ MAPA[:, :2].T + MAPA[:, 2]) for n, b in juntas[caja["path"]]]
            d = np.array([_lejos(px, py, n, b) for n, b in cajas])
            orden, cerca = np.sort(d, 0), d.argmin(0)
            sola = orden[1] >= orden[0] + 0.5 if len(d) > 1 else True
            quien = np.array([nombres.index(n) if n in nombres else -1 for n, _ in cajas])[cerca]
            j = np.flatnonzero((p.max(0).ravel() > 0.08) & (orden[0] < 0.8) & sola & (quien >= 0))
            F.append(x[j]), P.append(p.reshape(len(p), -1)[:, j].T), Y.append(quien[j])
        if F:
            _guardar(DATOS / f"{v}.npz", np.concatenate(F), np.concatenate(P), np.concatenate(Y))
        return len(F)

    for v in sorted(x["path"][8:-4] for x in json.loads(web(LISTA)))[cual::de]:
        if not (DATOS / f"{v}.npz").exists():
            print(v, video(v), "fotos", flush=True)


def _lejos(px, py, nombre, caja):
    """Lo lejos que está lo que señala cada casilla de los pies de esa caja, en casillas. Las que vuelan pisan más abajo que su dibujo."""
    x, y, vuela = (caja[0, 0] + caja[1, 0]) / 2, caja[1, 1], nombre in VUELAN
    return np.hypot(px - (x - X0) / ANCHO, (py - (31.5 - (Y0 - y) / ALTO) - 1.2 * vuela) / (1.6 if vuela else 1))


def _guardar(ruta, F, P, Y):
    tmp = ruta.with_suffix(".tmp.npz")
    np.savez(tmp, F=F.astype(np.float16), P=P.astype(np.float16), Y=Y)
    os.replace(tmp, ruta)


def entrenar(vueltas: int, salida: Path):
    import torch
    from torch import nn

    nombres, _ = tropas()

    def lee(rutas):
        z = [np.load(r) for r in rutas]
        F, P, Y = (torch.tensor(np.concatenate([a[k] for a in z]).astype(t)) for k, t in (("F", np.float32), ("P", np.float32), ("Y", np.int64)))
        return F, torch.tensor(logit(P.view(len(P), -1, 2).max(2)[0].numpy())), Y
    todos = [r for r in sorted(glob.glob(str(DATOS / "*.npz"))) if ".tmp." not in r]
    examen = todos[::8]
    partes = [lee([r for r in todos if r not in examen])] + [lee([r]) for r in sorted(glob.glob(str(DATOS / "reales" / "*.npz")))]
    F, P, Y = (torch.cat(x) for x in zip(*partes))
    peso = 1 / (torch.bincount(Y, minlength=len(nombres)).float() + 100) ** 0.5      # que las raras también cuenten
    peso = (peso / peso[Y].mean()).clamp(max=4)

    class Red(nn.Module):
        def __init__(self):
            super().__init__()
            self.a, self.b, self.k = nn.Linear(192, 384), nn.Linear(384, len(nombres)), nn.Parameter(torch.tensor(1.0))
            nn.init.zeros_(self.b.weight), nn.init.zeros_(self.b.bias)               # empieza sin cambiar nada

        def forward(self, x, p):
            h = nn.functional.gelu(self.a(x), approximate="tanh")
            return self.k * p + self.b(nn.functional.dropout(h, 0.3, self.training))
    torch.manual_seed(0)
    red, n = Red(), len(Y) // 512
    opt = torch.optim.AdamW(red.parameters(), 1e-3, weight_decay=0.05)
    ritmo = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=vueltas * n)
    for _ in range(vueltas):
        for i in torch.randperm(len(Y))[:n * 512].view(n, 512):
            z = red(F[i] + 0.15 * torch.randn_like(F[i]), P[i])
            falla = nn.functional.cross_entropy(z, Y[i], weight=peso, label_smoothing=0.05)
            opt.zero_grad(), falla.backward(), opt.step(), ritmo.step()
    red.eval()
    with torch.no_grad():
        Fe, Pe, Ye = lee(examen)
        ve = Pe.max(1)[0] > logit(0.3)
        for t, z in (("antes", Pe), ("ahora", red(Fe, Pe))):
            print(t, f"{(z.argmax(1) == Ye)[ve].float().mean():.3f}", f"en {len(examen)} vídeos que no vio")
        np.savez(salida, w1=red.a.weight.half(), b1=red.a.bias.half(), w2=red.b.weight.half(), b2=red.b.bias.half(),
                 k=np.float32(red.k), tropas=np.array(nombres))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("que", choices=("bajar", "entrenar"))
    a.add_argument("--parte", default="0/1")
    a.add_argument("--vueltas", type=int, default=7)
    a.add_argument("--salida", type=Path, default=PESOS)
    a = a.parse_args()
    bajar(a.parte) if a.que == "bajar" else entrenar(a.vueltas, a.salida)
