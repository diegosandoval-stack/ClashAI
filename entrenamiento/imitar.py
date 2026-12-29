"""Entrena la red que ve el tablero imitando a humanos (fase 3). Guarda a menudo y continúa donde quedó.

    python -m entrenamiento.imitar --salida modelo/vidente.pt --horas 6
    python -m entrenamiento.imitar --desde modelo/vidente.pt --mazo hog_26 --salida modelo/vidente_hog.pt --horas 1
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as Fn

from cerebro import features as F
from cerebro.vidente import Vidente, cargar, guardar
from entrenamiento import calidad

VENTANA = 1.0                 # "¿juega en el próximo segundo?"
CAMPOS = ("tropas", "h_ids", "h_feat", "esc", "mazo", "mano", "sigue", "y_carta", "y_casilla", "falta", "gana", "bueno")
HECHIZO = torch.tensor([False] + [F.CARTAS[n]["tipo"] == "spell" for n in F.NOMBRES])


def importancia(d, parecido) -> np.ndarray:
    """Lo que cuenta cada ejemplo de un buen jugador: más si su mazo comparte 3 cartas o más con ``parecido`` y si tiene tropas del rival en su lado."""
    comunes = np.isin(d["mazo"], [F.carta_id(c) for c in parecido]).sum(1)
    t = d["tropas"]
    defiende = ((t[..., 0] > 0) & (t[..., 1] == 0) & (t[..., 3] < 16)).any(1)
    return (np.where(comunes >= 4, 10.0, np.where(comunes == 3, 5.0, 1.0)) * np.where(defiende, 1.5, 1.0)).astype(np.float32)


def leer(archivos, mazo=None, tope=None, solo_buenos=False, parecido=None):
    """Junta partes en memoria. ``mazo``: solo quien juega esas 8 cartas. ``bueno``: ver ``calidad.py``."""
    partes = []
    for a in archivos:
        z = np.load(a)
        d = {k: z[k] for k in CAMPOS if k != "bueno"}
        d["bueno"] = calidad.de(int(Path(a).stem), z["partida"], d["mazo"], d["gana"])
        if solo_buenos:
            d = {k: v[d["bueno"]] for k, v in d.items()}
        if mazo is not None:
            si = (d["mazo"] == np.array(sorted(F.carta_id(c) for c in mazo))).all(1)
            d = {k: v[si] for k, v in d.items()}
        if parecido:
            d["bueno"] = importancia(d, parecido)
        partes.append(d)
    d = {k: torch.from_numpy(np.concatenate([p[k] for p in partes])[:tope]) for k in CAMPOS}
    return d


def lote(d, i, g=None, pierde=0.1):
    """Con ``g`` se ensucia el ejemplo como en la vida real: espejo, tropas que no se ven, hechizos no vistos."""
    b = {k: v[i] for k, v in d.items()}
    tropas, h_ids, h_feat = b["tropas"].long(), b["h_ids"].long(), b["h_feat"].float()
    esc, casilla = b["esc"].float(), b["y_casilla"].long()
    if g is not None:
        n = len(i)
        v = torch.rand(n, generator=g) < 0.5
        hay = tropas[..., 0] > 0
        tropas[..., 2] = torch.where(v[:, None] & hay, F.W - 1 - tropas[..., 2], tropas[..., 2])
        h_feat[..., 1] = torch.where(v[:, None] & (h_feat[..., 4] > 0), 1 - h_feat[..., 1], h_feat[..., 1])
        casilla = torch.where(v, casilla // F.W * F.W + F.W - 1 - casilla % F.W, casilla)
        esc[:, 6:10] = torch.where(v[:, None], esc[:, [7, 6, 9, 8]], esc[:, 6:10])       # torres izquierda y derecha
        cuanto = torch.rand(n, 1, generator=g) * 2 * pierde
        tropas[(torch.rand(hay.shape, generator=g) < cuanto) & hay] = 0
        suya = (h_feat[..., 0] == 0) & (h_feat[..., 4] > 0)
        borra = suya & ((HECHIZO[h_ids] & (torch.rand(h_ids.shape, generator=g) < 0.7))
                        | (torch.rand(h_ids.shape, generator=g) < cuanto))
        h_ids = torch.where(borra, 0, h_ids)
        h_feat = h_feat * (~borra)[..., None]
    x = (tropas, h_ids, h_feat, esc, b["mazo"].long(), b["mano"], b["sigue"].long())
    return x, b["y_carta"].long(), casilla, b["falta"].float(), b["gana"].float(), b["bueno"]


def perdida(m, x, y_carta, casilla, falta, gana, bueno, peso_bueno=3.0):
    r, fc, plano = m(*x)
    j = y_carta >= 0
    peso = bueno if bueno.is_floating_point() else torch.where(bueno, peso_bueno, torch.where(gana > 0, 1.5, 1.0))
    pj = peso[j] / peso[j].mean()
    l_carta = (Fn.cross_entropy(m.cartas(fc[j], x[5][j]), y_carta[j], reduction="none") * pj).mean()
    l_casilla = (Fn.cross_entropy(m.casillas(r[j], fc[j], plano[j], y_carta[j]), casilla[j], reduction="none") * pj).mean()
    a = ~j
    pa = peso[a] / peso[a].mean()
    l_cuando = Fn.binary_cross_entropy_with_logits(m.cuando(r[a]).squeeze(-1), (falta[a] < VENTANA).float(), pa)
    l_valor = Fn.binary_cross_entropy_with_logits(m.valor(r[a]).squeeze(-1), (gana[a] + 1) / 2)
    return l_carta, l_casilla, l_cuando, l_valor


def auc(p, y):
    o = torch.argsort(p)
    rango = torch.empty_like(p)
    rango[o] = torch.arange(1, len(p) + 1, dtype=p.dtype)
    s = y.sum()
    return float((rango[y].sum() - s * (s + 1) / 2) / (s * (len(y) - s)))


@torch.no_grad()
def evaluar(m, d, n=30_000):
    m.eval()
    c1 = cas = cerca = nj = 0
    pc, yc, pv, yv = [], [], [], []
    for i in torch.randperm(len(d["gana"]), generator=torch.Generator().manual_seed(0))[:n].split(2048):
        x, y_carta, casilla, falta, gana, _ = lote(d, i)
        r, fc, plano = m(*x)
        j = y_carta >= 0
        c1 += int((m.cartas(fc[j], x[5][j]).argmax(1) == y_carta[j]).sum())
        p = m.casillas(r[j], fc[j], plano[j], y_carta[j]).argmax(1)
        y = casilla[j]
        cas += int((p == y).sum())
        cerca += int((torch.maximum((p % F.W - y % F.W).abs(), (p // F.W - y // F.W).abs()) <= 2).sum())
        nj += int(j.sum())
        a = ~j
        pc.append(m.cuando(r[a]).squeeze(-1))
        yc.append(falta[a] < VENTANA)
        s = a & (gana != 0)
        pv.append(m.valor(r[s]).squeeze(-1))
        yv.append(gana[s] > 0)
    m.train()
    return {"carta1": round(100 * c1 / nj, 1), "casilla1": round(100 * cas / nj, 1), "cerca": round(100 * cerca / nj, 1),
            "auc_cuando": round(auc(torch.cat(pc), torch.cat(yc)), 3),
            "auc_valor": round(auc(torch.cat(pv), torch.cat(yv)), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="datos/tablero")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--desde", help="red de la que partir")
    ap.add_argument("--mazo", help="afinar solo con este mazo de simulador/mazos.json")
    ap.add_argument("--solo-buenos", action="store_true", help="solo jugadas de quien jugó bien y ganó")
    ap.add_argument("--parecido", help="con --solo-buenos: ocho cartas; cuentan más los mazos que se les parecen y las defensas")
    ap.add_argument("--horas", type=float, default=1.0)
    ap.add_argument("--lote", type=int, default=1024)
    ap.add_argument("--lr", type=float, default=1.5e-3)
    ap.add_argument("--d", type=int, default=96)
    ap.add_argument("--capas", type=int, default=3)
    ap.add_argument("--prueba", default="051", help="partes reservadas para medir, separadas por comas")
    ap.add_argument("--a-la-vez", type=int, default=12, help="partes en memoria; se van rotando")
    ap.add_argument("--hilos", type=int, default=4)
    a = ap.parse_args()
    torch.set_num_threads(a.hilos)
    torch.manual_seed(1)
    g, rng = torch.Generator().manual_seed(int(time.time())), np.random.default_rng()
    reserva = set(a.prueba.split(","))
    todas = sorted(p for p in Path(a.datos).glob("???.npz") if p.stem not in reserva)
    mazo = json.loads(Path("simulador/mazos.json").read_text())[a.mazo] if a.mazo else None
    parecido = a.parecido.split(",") if a.parecido else None
    test = leer([Path(a.datos) / f"{r}.npz" for r in sorted(reserva)], mazo, solo_buenos=bool(parecido))
    m = cargar(a.desde) if a.desde else Vidente(a.d, a.capas)
    m.train()
    opt = torch.optim.AdamW(m.parameters(), lr=a.lr, weight_decay=0.02, betas=(0.9, 0.98))
    media = {k: v.clone() for k, v in m.state_dict().items()}       # promedio de pesos: juega mejor que el último
    print(f"parámetros {sum(p.numel() for p in m.parameters()):,}  partes {len(todas)}  prueba {len(test['gana']):,}",
          flush=True)
    t0, dur, paso, vistos, proximo = time.time(), a.horas * 3600, 0, 0, 300.0
    salida, quedan, d, acum, marca = Path(a.salida), [], None, np.zeros(4), 0
    while time.time() - t0 < dur:
        if d is None or (mazo is None and len(todas) > a.a_la_vez):
            if len(quedan) < a.a_la_vez:
                quedan = list(rng.permutation(todas))
            usar, quedan = quedan[:a.a_la_vez], quedan[a.a_la_vez:]
            d = None
            d = leer(usar if mazo is None else todas, mazo, solo_buenos=a.solo_buenos, parecido=parecido)
        n = len(d["gana"])
        orden = torch.randperm(n, generator=g)
        for k in range(0, n - a.lote + 1, a.lote):
            t = time.time() - t0
            if t >= dur:
                break
            for grupo in opt.param_groups:
                grupo["lr"] = a.lr * min(1.0, (paso + 1) / 500) * (0.03 + 0.485 * (1 + math.cos(math.pi * t / dur)))
            ls = perdida(m, *lote(d, orden[k:k + a.lote], g))
            opt.zero_grad(set_to_none=True)
            (ls[0] + 0.5 * ls[1] + ls[2] + 0.3 * ls[3]).backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step()
            paso, vistos = paso + 1, vistos + a.lote
            acum += [float(x.detach()) for x in ls]
            f = min(0.999, paso / (paso + 100))
            for nom, v in m.state_dict().items():
                media[nom].lerp_(v, 1 - f) if v.is_floating_point() else media[nom].copy_(v)
            if t >= proximo:
                proximo += 300
                q = Vidente(**m.medidas)
                q.load_state_dict(media)
                r = evaluar(q, test)
                guardar(q, salida)
                print(f"{t / 60:6.1f} min {vistos / 1e6:6.2f} M  pérdidas {np.round(acum / max(1, paso - marca), 3)} {r}", flush=True)
                acum[:], marca = 0, paso
    q = Vidente(**m.medidas)
    q.load_state_dict(media)
    r = evaluar(q, test, 200_000)
    guardar(q, salida)
    salida.with_suffix(".json").write_text(json.dumps(
        {"acierto": r, "ejemplos_vistos": vistos, "horas": a.horas, "partes": len(todas), "mazo": a.mazo}, indent=2))
    print("FINAL", r, flush=True)


if __name__ == "__main__":
    main()
