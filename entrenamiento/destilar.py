"""Entrena a Mastermind para que juegue bien viendo mal: que opine, viendo como el celular, lo que opinaría su maestro viendo limpio.

    python -m entrenamiento.destilar --datos datos/destilar --salida runs/destilar            # con dos GPU: torchrun --nproc_per_node 2 -m ...

Parte de los pesos de su autor (AGPL-3.0). Guarda cada 10 minutos en ``salida/punto.pt`` y, si ya hay uno, sigue desde ahí: se puede cortar cuando
sea. ``salida/alumno.pt`` es la red para jugar, en el formato del original. Solo necesita PyTorch, NumPy y el código de Mastermind.
"""
from __future__ import annotations

import argparse
import math
import os
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from entrenamiento import secuencia
from entrenamiento.secuencia import APARTE

LARGO, NUEVO = 192, 128       # pasos de cada trozo, y cuántos del final cuentan (los de antes le dan memoria)
T_CARTA = T_CASILLA = 0.5     # el bot juega con temperatura 0,25: así las diferencias pequeñas pesan
PESO_CARTA, PESO_CASILLA = 1.0, 0.5
ENTRADA = ("role", "identity", "buff_ids", "nums", "prev", "ability_card", "ability_unit_slot", "legal_cand")


class Partida:
    """Un archivo de ``fabricar.py``."""

    def __init__(self, archivo):
        with np.load(archivo) as z:
            self.t = {k: z[k] for k in z.files}
        self.ini = np.concatenate([[0], np.cumsum(self.t["n"], dtype=np.int64)])

    def __len__(self):
        return len(self.t["n"])


def trozos(archivos, largo=LARGO, nuevo=NUEVO):
    """[(archivo, primer paso, desde qué paso del trozo cuenta, cuántos pasos)]."""
    lista = []
    for f in archivos:
        with np.load(f) as z:
            n = len(z["n"])
        cuenta = 0
        while cuenta < n:
            fin = min(n, largo if cuenta == 0 else cuenta + nuevo)
            ini = max(0, fin - largo)
            lista.append((str(f), ini, cuenta - ini, fin - ini))
            cuenta = fin
    return lista


def junta(piezas, largo, abre=Partida):
    """Varios trozos en tensores, rellenando fichas y pasos hasta igualarlos."""
    partidas = [abre(p[0]) for p in piezas]
    B = len(piezas)
    N = max(int(q.t["n"][i:i + m].max()) for q, (_, i, _, m) in zip(partidas, piezas))
    N = (N + 7) // 8 * 8
    x = {"role": np.zeros((B, largo, N), np.uint8), "identity": np.zeros((B, largo, N), np.int16),
         "buff_ids": np.zeros((B, largo, N, partidas[0].t["buff_ids"].shape[1]), np.int16),
         "nums": np.zeros((B, largo, N, partidas[0].t["nums"].shape[1]), np.float32), "prev": np.zeros((B, largo, 16), np.float32),
         "ability_card": np.zeros((B, largo, 2), np.int16), "ability_unit_slot": np.full((B, largo, 2), -1, np.int16),
         "legal_cand": np.zeros((B, largo, 6), bool)}
    y = {"puerta": np.zeros((B, largo, 2), np.float32), "falta": np.zeros((B, largo), np.float32), "cartas": np.full((B, largo, 4), -1e4, np.float32),
         "se_puede": np.zeros((B, largo, 4, 576), bool), "cuenta": np.zeros((B, largo), bool), "alumno_puerta": np.zeros((B, largo, 2), np.float32),
         "alumno_cartas": np.full((B, largo, 4), -1e4, np.float32), "encima": np.zeros((B, largo), bool)}
    donde, casillas, antes = [], [], []
    for b, (q, (_, ini, desde, m)) in enumerate(zip(partidas, piezas)):
        t = q.t
        for s in range(m):
            a, z = q.ini[ini + s], q.ini[ini + s + 1]
            for k in ("role", "identity", "buff_ids", "nums"):
                x[k][b, s, :z - a] = t[k][a:z]
        for k in ("prev", "ability_card", "ability_unit_slot", "legal_cand"):
            x[k][b, :m] = t[k][ini:ini + m]
        for k in ("puerta", "falta", "cartas", "alumno_puerta", "alumno_cartas", "encima"):
            y[k][b, :m] = t[k][ini:ini + m]
        y["se_puede"][b, :m] = np.unpackbits(t["se_puede"][ini:ini + m], axis=2).astype(bool)
        y["cuenta"][b, desde:m] = True
        dentro = np.flatnonzero((t["donde"][:, 0] >= ini + desde) & (t["donde"][:, 0] < ini + m))
        for k in dentro:
            paso, hueco = t["donde"][k]
            donde.append((b * largo + paso - ini, hueco))
            casillas.append(t["casillas"][k])
            antes.append(t["alumno_casillas"][k])
    x = {k: torch.from_numpy(v) for k, v in x.items()}
    for k in ("identity", "buff_ids", "ability_card", "ability_unit_slot"):
        x[k] = x[k].long()
    y = {k: torch.from_numpy(v) for k, v in y.items()}
    y["donde"] = torch.tensor(np.array(donde, np.int64).reshape(-1, 2))
    y["casillas"] = torch.from_numpy(np.array(casillas, np.float32).reshape(-1, 576))
    y["alumno_casillas"] = torch.from_numpy(np.array(antes, np.float32).reshape(-1, 576))
    return x, y


def _kl(objetivo, logits, vale, temperatura):
    """KL(maestro || alumno) fila a fila, solo sobre lo que vale."""
    a = torch.where(vale, objetivo / temperatura, torch.full_like(objetivo, -1e4)).log_softmax(-1)
    b = torch.where(vale, logits / temperatura, torch.full_like(logits, -1e4)).log_softmax(-1)
    return torch.where(vale, a.exp() * (a - b), torch.zeros_like(a)).sum(-1)


def perdida(red, x, y, maximo=384, azar=None):
    """(pérdida, sus tres partes)."""
    s = secuencia.pasos(red, x)
    cuenta = y["cuenta"].flatten()
    filas = torch.nonzero(cuenta)[:, 0]
    y = {k: (v.flatten(0, 1) if k not in ("donde", "casillas", "alumno_casillas") else v) for k, v in y.items()}
    quiere = y["puerta"][filas].softmax(-1)[:, 1] * (1 - y["falta"][filas])
    logp = s["puerta"][filas].float().log_softmax(-1)
    ent = -(torch.xlogy(quiere, quiere) + torch.xlogy(1 - quiere, 1 - quiere))
    puerta = (-(quiere * logp[:, 1] + (1 - quiere) * logp[:, 0]) - ent)
    puede = y["se_puede"].any(-1)
    puerta = torch.where(puede[filas].any(-1), puerta, torch.zeros_like(puerta)).mean()

    vale = puede[filas] & (y["cartas"][filas] > -1e3)
    peso = (0.1 + quiere) * (vale.sum(-1) >= 2)
    cartas = (_kl(y["cartas"][filas], s["cartas"][filas, :4].float(), vale, T_CARTA) * peso).sum() / peso.sum().clamp_min(1e-6)

    casillas = puerta.new_zeros(())
    donde, objetivo = y["donde"], y["casillas"]
    if len(donde):
        mascara = y["se_puede"][donde[:, 0], donde[:, 1]]
        sirven = torch.nonzero(mascara.any(-1))[:, 0]
        if len(sirven) > maximo:
            sirven = sirven[torch.randperm(len(sirven), generator=azar, device="cpu")[:maximo].to(sirven.device)]
        if len(sirven):
            f, h = donde[sirven, 0], donde[sirven, 1]
            suyas = secuencia.casillas(red, s, f, h).float()
            todos = y["cartas"][f]
            q = torch.where(puede[f] & (todos > -1e3), todos / T_CARTA, torch.full_like(todos, -1e4)).softmax(-1)
            peso = 0.05 + y["puerta"][f].softmax(-1)[:, 1] * q.gather(1, h[:, None])[:, 0]
            casillas = (_kl(objetivo[sirven], suyas, mascara[sirven], T_CASILLA) * peso).sum() / peso.sum()
    return puerta + PESO_CARTA * cartas + PESO_CASILLA * casillas, (puerta.detach(), cartas.detach(), casillas.detach())


@torch.no_grad()
def acuerdo(red, lista, device, largo=LARGO, lote=2):
    """En los momentos importantes del criterio de ``evaluacion/cuanto_cambia.py``, cuánto difiere del maestro la red de antes y la de ahora."""
    from evaluacion.cuanto_cambia import compara
    cuenta = {"antes": [0, 0], "ahora": [0, 0]}
    red.eval()
    for i in range(0, len(lista), lote):
        x, y = junta(lista[i:i + lote], largo)
        with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
            s = secuencia.pasos(red, {k: v.to(device) for k, v in x.items()})
            donde = y["donde"]
            suyas = (secuencia.casillas(red, s, donde[:, 0].to(device), donde[:, 1].to(device)).float().cpu().numpy() if len(donde)
                     else np.zeros((0, 576)))
        puerta, cartas = s["puerta"].float().cpu().numpy(), s["cartas"][:, :4].float().cpu().numpy()
        plano = {k: v.flatten(0, 1).numpy() for k, v in y.items() if k not in ("donde", "casillas", "alumno_casillas")}
        for quien, sus_puerta, sus_cartas, sus_casillas in (("antes", plano["alumno_puerta"], plano["alumno_cartas"], y["alumno_casillas"].numpy()),
                                                            ("ahora", puerta, cartas, suyas)):
            maestro, alumno = np.zeros((len(plano["puerta"]), 4, 576), np.float32), np.zeros((len(plano["puerta"]), 4, 576), np.float32)
            for k, (f, h) in enumerate(donde.tolist()):
                maestro[f, h], alumno[f, h] = y["casillas"][k].numpy(), sus_casillas[k]
            for f in np.flatnonzero(plano["cuenta"]):
                r = compara({"puerta": plano["puerta"][f], "falta": plano["falta"][f], "cartas": plano["cartas"][f], "casillas": maestro[f],
                             "se_puede": plano["se_puede"][f], "alumno_puerta": sus_puerta[f], "alumno_cartas": sus_cartas[f],
                             "alumno_casillas": alumno[f], "encima": plano["encima"][f]})
                if r["importa"]:
                    cuenta[quien][0] += r["ganas"] or r["carta"] or r["sitio"]
                    cuenta[quien][1] += 1
    red.train()
    return {k: 100 * a / max(1, b) for k, (a, b) in cuenta.items()}


def aprende(red, x, y, scaler, device, azar=None, maximo=384):
    """Calcula los gradientes de un lote, un trozo cada vez (como si fueran todos juntos, casi). Si no cabe en la tarjeta, achica la tanda y
    repite el lote entero. Devuelve las tres partes del error."""
    n = x["role"].shape[0]
    while True:
        try:
            azar_antes = azar.get_state() if azar is not None else None
            partes = []
            for b in range(n):
                xb = {k: v[b:b + 1].to(device, non_blocking=True) for k, v in x.items()}
                yb = {k: v[b:b + 1].to(device, non_blocking=True) for k, v in y.items() if k not in ("donde", "casillas", "alumno_casillas")}
                largo = x["role"].shape[1]
                suyos = (y["donde"][:, 0] >= b * largo) & (y["donde"][:, 0] < (b + 1) * largo)
                yb["donde"] = (y["donde"][suyos] - torch.tensor([b * largo, 0])).to(device)
                yb["casillas"] = y["casillas"][suyos].to(device)
                with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                    error, tres = perdida(red, xb, yb, maximo=max(1, maximo // n), azar=azar)
                scaler.scale(error / n).backward()
                partes.append([float(p) for p in tres])
            return np.mean(partes, axis=0)
        except torch.cuda.OutOfMemoryError:
            if secuencia.TANDA <= 4:
                raise
        # fuera del ``except``, que si no la memoria del intento sigue ocupada
        secuencia.TANDA //= 2
        print(f"No cabe en la tarjeta: sigo con tandas de {secuencia.TANDA}.", flush=True)
        for p in red.parameters():
            p.grad = None
        if azar is not None:
            azar.set_state(azar_antes)
        torch.cuda.empty_cache()


ESCALA = 1024.0          # con la de fábrica (65536) los primeros pasos en float16 se desbordan
MALOS_SEGUIDOS = 20      # pasos seguidos sin un error que sea un número, y se para; al principio, a la primera


def junta_gradientes(red, mundo: int) -> None:
    """La media de los gradientes de todas las GPU, para que todas apliquen lo mismo. Va **antes** de ``scaler.unscale_``: así, si a una se le
    desbordan, todas lo ven y todas se saltan el paso. Al revés, las otras aplicaban el infinito y la red quedaba en ``nan`` (31-12-2026)."""
    planos = torch.cat([(p.grad if p.grad is not None else torch.zeros_like(p)).flatten() for p in red.parameters()])
    torch.distributed.all_reduce(planos)
    planos /= mundo
    ini = 0
    for p in red.parameters():
        p.grad = planos[ini:ini + p.numel()].view_as(p).clone()
        ini += p.numel()


def aplica(red, opt, scaler, mundo: int) -> None:
    """Con los gradientes ya calculados: juntarlos, quitarles la escala, recortarlos y mover la red (o saltarse el paso si se desbordaron)."""
    if mundo > 1:
        junta_gradientes(red, mundo)
    scaler.unscale_(opt)
    torch.nn.utils.clip_grad_norm_(red.parameters(), 1.0)
    scaler.step(opt)
    scaler.update()
    opt.zero_grad(set_to_none=True)


def vigila(partes, paso: int, seguidos: int) -> int:
    """Para el entrenamiento si el error deja de ser un número: seguir solo gastaría GPU. Devuelve cuántos van seguidos."""
    if np.isfinite(partes).all():
        return 0
    seguidos += 1
    if paso <= 5 or seguidos >= MALOS_SEGUIDOS:
        raise SystemExit(f"PARADO para no gastar GPU: en el paso {paso} el error no es un número (puerta, cartas, casillas: {list(partes)}).")
    return seguidos


def _sana(red) -> bool:
    return all(bool(torch.isfinite(p).all()) for p in red.parameters())


def _guarda_punto(archivo, estado):
    parte = Path(f"{archivo}.parte")
    torch.save(estado, parte)
    os.replace(parte, archivo)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, nargs="+", required=True, help="carpetas con los p*.npz de fabricar.py (busca dentro)")
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--vueltas", type=float, default=3.0, help="veces que repasa los datos")
    ap.add_argument("--horas", type=float, default=0.0, help="para antes de este tiempo (0: sin límite); al repetirlo sigue")
    ap.add_argument("--lote", type=int, default=4, help="trozos de 192 pasos a la vez en cada GPU")
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--cada", type=float, default=600.0, help="segundos entre guardados")
    ap.add_argument("--corta-en", type=int, default=0, help="se sale tras guardar en este paso (para comprobar que sigue)")
    ap.add_argument("--largo", type=int, default=LARGO)
    ap.add_argument("--nuevo", type=int, default=NUEVO)
    ap.add_argument("--hilos", type=int, default=2, help="que leen los datos")
    o = ap.parse_args(argv)

    mundo, yo = int(os.environ.get("WORLD_SIZE", 1)), int(os.environ.get("RANK", 0))
    device = torch.device(f"cuda:{int(os.environ.get('LOCAL_RANK', 0))}" if torch.cuda.is_available() else "cpu")
    if mundo > 1:
        torch.distributed.init_process_group("nccl" if device.type == "cuda" else "gloo")
    if device.type == "cuda":
        torch.cuda.set_device(device)
    di = print if yo == 0 else (lambda *a, **k: None)
    archivos = sorted(f for d in o.datos for f in d.rglob("p*.npz"))
    # Una partida de cada 20 no se entrena: con ella se mira si mejora (los dos lados de una partida van juntos).
    aparte = [f for f in archivos if int(f.stem[1:].split("_")[0]) % 20 == APARTE]
    lista = trozos([f for f in archivos if f not in set(aparte)], o.largo, o.nuevo)
    examen = trozos(aparte, o.largo, o.nuevo)[:24]
    if not lista:
        raise SystemExit(f"No hay datos en {o.datos}")
    por_paso = o.lote * mundo
    por_vuelta = len(lista) // por_paso or 1
    total = max(1, round(o.vueltas * por_vuelta))
    donde = f"{mundo} GPU, cada proceso en la suya" if device.type == "cuda" else f"{mundo} x {device}"
    di(f"{len(archivos)} archivos, {len(lista)} trozos, {total} pasos de {por_paso} trozos, en {donde}", flush=True)

    torch.manual_seed(0)
    red, guardado = secuencia.abrir()
    red.to(device).train()                                # no tiene capas que cambien entre entrenar y jugar
    opt = torch.optim.AdamW(red.parameters(), lr=o.lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler(init_scale=ESCALA, enabled=device.type == "cuda")
    azar = torch.Generator().manual_seed(yo)
    o.salida.mkdir(parents=True, exist_ok=True)
    punto, paso = o.salida / "punto.pt", 0
    if punto.exists():
        antes = torch.load(punto, map_location="cpu", weights_only=True)
        red.load_state_dict(antes["red"])
        if not _sana(red):
            raise SystemExit(f"PARADO: {punto} es de un entrenamiento estropeado (valores que no son números). Lanzar sin esa entrada.")
        opt.load_state_dict(antes["opt"])
        scaler.load_state_dict(antes["scaler"])
        paso = antes["paso"]
        azar.set_state(antes["azar"][yo] if yo < len(antes["azar"]) else azar.get_state())
        di(f"Sigo desde el paso {paso}.", flush=True)

    def orden(vuelta):                                    # el mismo en todas las GPU y al reanudar
        return np.random.default_rng(1000 + vuelta).permutation(len(lista))

    inicio = paso                                          # ``paso`` avanza mientras se leen los datos: no sirve para numerarlos

    class Lotes(torch.utils.data.Dataset):
        def __len__(self):
            return total - inicio

        def __getitem__(self, i):
            vuelta, dentro = divmod(inicio + i, por_vuelta)
            elegidos = orden(vuelta)[dentro * por_paso + yo * o.lote:][:o.lote]
            if not len(elegidos):                          # menos trozos que un lote: se repiten
                elegidos = orden(vuelta)[:o.lote]
            return junta([lista[k] for k in elegidos], o.largo)

    cargador = torch.utils.data.DataLoader(Lotes(), batch_size=None, num_workers=o.hilos, prefetch_factor=2 if o.hilos else None)
    empezado = guardado_en = time.time()
    suma, veces, modelo, seguidos = np.zeros(3), 0, red, 0

    def guarda_todo():
        if not _sana(red):                                 # no pisar lo último bueno
            raise SystemExit(f"PARADO: en el paso {paso} la red tiene valores que no son números; no se guarda.")
        estados = [azar.get_state()]
        if mundo > 1:
            estados = [None] * mundo
            torch.distributed.all_gather_object(estados, azar.get_state())
        if yo == 0:
            _guarda_punto(punto, {"red": red.state_dict(), "opt": opt.state_dict(), "scaler": scaler.state_dict(), "paso": paso, "azar": estados})
            secuencia.guardar(red, guardado, o.salida / "alumno.pt")

    for x, y in cargador:
        calienta = min(1.0, (paso + 1) / min(200, max(1, total // 10)))
        for g in opt.param_groups:
            g["lr"] = o.lr * calienta * (0.1 + 0.45 * (1 + math.cos(math.pi * paso / total)))
        partes = aprende(modelo, x, y, scaler, device, azar=azar)
        aplica(red, opt, scaler, mundo)
        paso += 1
        seguidos = vigila(partes, paso, seguidos)
        suma, veces = suma + partes, veces + 1
        # Que las GPU decidan lo mismo: manda la primera.
        ahora = time.time()
        avisa = [ahora - guardado_en >= o.cada, bool(o.horas) and ahora - empezado >= o.horas * 3600]
        if mundo > 1:
            caja = torch.tensor(avisa, dtype=torch.int, device=device)
            torch.distributed.broadcast(caja, 0)
            avisa = [bool(v) for v in caja.tolist()]
        if paso % 20 == 0 or paso == total:
            a, b, c = suma / veces
            di(f"paso {paso}/{total}  puerta {a:.4f}  cartas {b:.4f}  casillas {c:.4f}  ({(ahora - empezado) / 60:.0f} min)", flush=True)
            suma, veces = np.zeros(3), 0
        fin = paso >= total or avisa[1] or paso == o.corta_en
        if avisa[0] or fin:
            guarda_todo()
            guardado_en = time.time()
            if yo == 0 and examen and not o.corta_en:
                a = acuerdo(red, examen, device, o.largo)
                di(f"partidas aparte, difiere del maestro en momentos importantes: antes {a['antes']:.1f} %, ahora {a['ahora']:.1f} %", flush=True)
        if fin:
            break
    if paso >= total:
        di("Entrenamiento terminado.")
        if yo == 0:
            (o.salida / "terminado").write_text(str(paso))
    else:
        di(f"Parado en el paso {paso} de {total}. Repetir la orden sigue desde ahí.")
    if mundo > 1:
        torch.distributed.destroy_process_group()


if __name__ == "__main__":
    main()
