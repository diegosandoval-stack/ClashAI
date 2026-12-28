"""Fase 4: la red mejora jugando contra sí misma, contra sus versiones viejas y contra el bot de reglas (PPO).

    python -m entrenamiento.autojuego --desde modelo/vidente.pt --salida modelo/autojuego.pt --horas 12

Alterna jugar (4 procesos, el mismo código que en el PC) y aprender. Guarda cada pocas rondas y con ``--desde`` se sigue.
Para que no olvide cómo juegan los humanos, en cada paso repasa también jugadas humanas.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as Fn

from cerebro import features as F
from cerebro.vidente import Vidente, cargar, guardar

MAZOS = json.loads(Path("simulador/mazos.json").read_text(encoding="utf-8"))
PROPIOS = [("hog_26", 0.7), ("inicial", 0.15), (None, 0.15)]       # None: cualquiera
OLVIDO = 0.995            # lo que vale una recompensa por cada segundo que tarda
LAMBDA = 0.95
_g = {}


def _mano(pierde):
    from loguru import logger

    from simulador.partida import Motor
    torch.set_num_threads(1)
    logger.remove()
    _g.update(motor=Motor(pierde), redes={})


def _red(ruta):
    if ruta not in _g["redes"]:
        if len(_g["redes"]) > 12:
            _g["redes"].clear()
        _g["redes"][ruta] = cargar(ruta)
    return _g["redes"][ruta]


def _lecciones(diario, gana, fin):
    """Las decisiones de un jugador con su ventaja: cuánto mejor salió de lo que él mismo esperaba."""
    # Recompensa: ganar o perder, más una ayuda por la vida de las torres.
    t = np.array([d["t"] for d in diario] + [fin])
    torres = np.array([d["torres"] for d in diario] + [diario[-1]["torres"]])
    v = np.array([d["valor"] for d in diario] + [0.0])
    premio = 0.5 * np.diff(torres)
    premio[-1] += gana
    gamma = OLVIDO ** np.diff(t)
    adv, suma = np.zeros(len(diario), np.float32), 0.0
    for i in range(len(diario) - 1, -1, -1):
        suma = premio[i] + gamma[i] * v[i + 1] - v[i] + gamma[i] * LAMBDA * suma
        adv[i] = suma
    x = [torch.cat([d["x"][k] for d in diario]) for k in range(7)]
    x = [a.to(torch.uint8) if k in (0, 1, 4, 6) else a for k, a in enumerate(x)]
    return (*x, torch.tensor([d["accion"] for d in diario], dtype=torch.int32),
            torch.tensor([d["logp"] for d in diario]), torch.from_numpy(adv),
            torch.from_numpy(adv + v[:-1].astype(np.float32)),
            torch.cat([d["puede"] for d in diario]), torch.cat([d["legales"] for d in diario]))


def _partidas(tarea):
    """Juega unas partidas y devuelve las decisiones de la red actual (de los dos lados si juega contra sí misma)."""
    from evaluacion.bots import crear
    from juego.vidente import PoliticaVidente
    from simulador.partida import jugar
    actual, rivales, semillas = tarea
    lotes, cuenta = [], []
    for semilla in semillas:
        r = random.Random(semilla)
        torch.manual_seed(semilla)
        propio = r.choices([m for m, _ in PROPIOS], [p for _, p in PROPIOS])[0] or r.choice(list(MAZOS))
        rival, mazo_rival = r.choice(rivales), r.choice(list(MAZOS))
        diario, diario_rival = [], []

        def aprendiz(mazo, reloj):
            return PoliticaVidente(mazo, red=_red(actual), reloj=reloj, diario=diario)

        def otro(mazo, reloj):
            if rival.endswith(".pt"):
                return PoliticaVidente(mazo, red=_red(rival), reloj=reloj, diario=diario_rival)
            return crear(rival)(mazo, reloj)

        lado = semilla % 2
        bots, mazos = [aprendiz, otro], [MAZOS[propio], MAZOS[mazo_rival]]
        if lado:
            bots.reverse()
            mazos.reverse()
        res = jugar(_g["motor"], bots, mazos, semilla)
        gana = 0 if res.ganador < 0 else 1 if res.ganador == lado else -1
        cuenta.append((rival if not rival.endswith(".pt") else "yo" if rival == actual else "viejo", gana))
        if len(diario) >= 5:
            lotes.append(_lecciones(diario, gana, res.segundos))
        if rival == actual and len(diario_rival) >= 5:
            lotes.append(_lecciones(diario_rival, -gana, res.segundos))
    return [torch.cat(c).numpy() for c in zip(*lotes)] if lotes else None, cuenta


def probabilidades(m: Vidente, x, puede, legales, accion):
    """Logaritmo de la probabilidad de lo que hizo, desorden (entropía) y valor."""
    r, fc, plano = m(*x)
    cuando = m.decide(r)
    jugo = accion[:, 0] >= 0
    logp = torch.where(jugo, Fn.logsigmoid(cuando), Fn.logsigmoid(-cuando))
    p = torch.sigmoid(cuando)
    desorden = -(p * Fn.logsigmoid(cuando) + (1 - p) * Fn.logsigmoid(-cuando))
    if jugo.any():
        i = accion[jugo, 0]
        lc = Fn.log_softmax(m.cartas(fc[jugo], puede[jugo]), -1)
        lp = Fn.log_softmax(m.casillas(r[jugo], fc[jugo], plano[jugo], i).masked_fill(~legales[jugo], -1e9), -1)
        logp = logp.index_add(0, jugo.nonzero().squeeze(1),
                              lc.gather(1, i[:, None]).squeeze(1) + lp.gather(1, accion[jugo, 1:2]).squeeze(1))
        extra = -(lc.exp() * lc).sum(-1) - 0.3 * (lp.exp() * lp).sum(-1)
        desorden = desorden.index_add(0, jugo.nonzero().squeeze(1), extra)
    return logp, desorden, torch.tanh(m.valor(r).squeeze(-1) / 2)


def aprender(m, opt, d, humanos, g, a):
    n, datos = len(d[8]), [torch.from_numpy(c) for c in d]
    adv = (datos[9] - datos[9].mean()) / (datos[9].std() + 1e-6)
    suma, pasos = np.zeros(5), 0
    for _ in range(a.vueltas):
        for i in torch.randperm(n, generator=g).split(a.lote):
            x = [c[i].long() if k in (0, 1, 4, 6) else c[i] for k, c in enumerate(datos[:7])]
            logp, desorden, v = probabilidades(m, x, datos[11][i], datos[12][i], datos[7][i].long())
            dif = logp - datos[8][i]
            razon = dif.exp()
            l_pi = -torch.minimum(razon * adv[i], razon.clamp(1 - a.recorte, 1 + a.recorte) * adv[i]).mean()
            l_v = (v - datos[10][i]).square().mean()
            perdida = l_pi + 0.5 * l_v - a.curiosidad * desorden.mean()
            if humanos is not None:
                from entrenamiento.imitar import lote
                k = torch.randint(0, len(humanos["gana"]), (a.lote // 4,), generator=g)
                hx, y, casilla, *_ = lote(humanos, k, g)
                r, fc, plano = m(*hx)
                repaso = (Fn.cross_entropy(m.cartas(fc, hx[5]), y)
                          + 0.5 * Fn.cross_entropy(m.casillas(r, fc, plano, y), casilla))
                perdida = perdida + a.repaso * repaso
            opt.zero_grad(set_to_none=True)
            perdida.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 0.5)
            opt.step()
            kl = float((razon - 1 - dif).mean().detach())
            suma += [float(l_pi.detach()), float(l_v.detach()), float(desorden.mean().detach()), kl,
                     float(((razon - 1).abs() > a.recorte).float().mean())]
            pasos += 1
            if kl > 0.04:                    # se está alejando demasiado de una vez
                return suma / pasos
    return suma / pasos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--horas", type=float, default=1.0)
    ap.add_argument("--partidas", type=int, default=160, help="por ronda")
    ap.add_argument("--vueltas", type=int, default=2)
    ap.add_argument("--lote", type=int, default=2048)
    ap.add_argument("--lr", type=float, default=1.5e-4)
    ap.add_argument("--recorte", type=float, default=0.15)
    ap.add_argument("--curiosidad", type=float, default=0.003)
    ap.add_argument("--repaso", type=float, default=0.05)
    ap.add_argument("--humanos", help="partes de datos/tablero para repasar, separadas por comas")
    ap.add_argument("--pierde", type=float, default=0.1)
    ap.add_argument("--procesos", type=int, default=4)
    a = ap.parse_args()
    torch.set_num_threads(4)
    g, semilla = torch.Generator().manual_seed(int(time.time())), int(time.time()) % 10**8 * 10
    m = cargar(a.desde).train()
    opt = torch.optim.AdamW(m.parameters(), lr=a.lr, weight_decay=0.0, eps=1e-5)
    humanos = None
    if a.humanos:
        from entrenamiento.imitar import leer
        humanos = leer([Path("datos/tablero") / f"{p}.npz" for p in a.humanos.split(",")], solo_buenos=True)
        j = humanos["y_carta"] >= 0
        humanos = {k: v[j] for k, v in humanos.items()}
    carpeta = Path("runs") / Path(a.salida).stem
    carpeta.mkdir(parents=True, exist_ok=True)
    viejas, t0, ronda = [str(a.desde)], time.time(), 0
    with get_context("spawn").Pool(a.procesos, _mano, (a.pierde,)) as pool:
        while time.time() - t0 < a.horas * 3600:
            actual = str(carpeta / f"r{ronda % 3}-{ronda}.pt")
            guardar(m, actual)
            Path(carpeta / f"r{ronda % 3}-{ronda - 3}.pt").unlink(missing_ok=True)
            recientes = random.sample(viejas[-12:], min(3, len(viejas)))
            rivales = [actual] * 5 + recientes + ["fase2"] * 2
            tareas = [(actual, rivales, range(semilla + k, semilla + k + 4)) for k in range(0, a.partidas, 4)]
            semilla += a.partidas
            t1, trozos, cuenta = time.time(), [], {}
            for d, c in pool.imap_unordered(_partidas, tareas):
                if d is not None:
                    trozos.append(d)
                for quien, gana in c:
                    w = cuenta.setdefault(quien, [0, 0])
                    w[0] += gana > 0
                    w[1] += 1
            d = [np.concatenate(c) for c in zip(*trozos)]
            t2 = time.time()
            s = aprender(m, opt, d, humanos, g, a)
            ronda += 1
            if ronda % 15 == 0:
                viejas.append(str(carpeta / f"v{ronda}.pt"))
                guardar(m, viejas[-1])
            if ronda % 5 == 0:
                guardar(m, a.salida)
            marcador = " ".join(f"{q} {w}/{n}" for q, (w, n) in sorted(cuenta.items()))
            print(f"{(time.time() - t0) / 60:6.1f} min ronda {ronda} {len(d[8])} decisiones "
                  f"({100 * (d[7][:, 0] >= 0).mean():.0f} % juega) {t2 - t1:.0f}+{time.time() - t2:.0f} s | {marcador} | "
                  f"pi {s[0]:.4f} v {s[1]:.3f} desorden {s[2]:.2f} kl {s[3]:.4f} recorte {s[4]:.2f}", flush=True)
    guardar(m, a.salida)


if __name__ == "__main__":
    main()
