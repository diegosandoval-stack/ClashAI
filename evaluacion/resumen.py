"""Una partida grabada en pocas líneas, para analizarla sin gastar: jugadas, daño a las torres y fallos. No carga ningún modelo.

    python -m evaluacion.resumen C:\\ClashAI\\partidas            # la última
    python -m evaluacion.resumen C:\\ClashAI\\partidas --lista    # todas, una línea por partida
    python -m evaluacion.resumen CARPETA_DE_UNA_PARTIDA --desde 2:10 --hasta 1:50     # solo ese rato, con las tropas del campo
    python -m evaluacion.resumen CARPETA_DE_UNA_PARTIDA --fotos fotos.jpg --desde 2:10 --hasta 1:50   # hasta 6 fotos en una sola imagen
    python -m evaluacion.resumen C:\\ClashAI\\partidas --espera  # se queda callado hasta que termine una partida nueva, y la resume
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

VISTAS = Path(__file__).parents[1] / "runs" / "partidas_vistas.json"      # las que ya se avisaron; fuera de git
TORRES = ("rival izq", "rival der", "bot izq", "bot der", "rival rey", "bot rey")


def leer(carpeta: Path) -> list[dict]:
    miradas = []
    for x in (carpeta / "miradas.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            miradas.append(json.loads(x))
        except ValueError:                                 # la última línea puede quedar a medias si se cerró el bot
            pass
    # Al empezar la siguiente, el bot apunta aquí su primera mirada: no es de esta partida.
    for i, (a, b) in enumerate(zip(miradas, miradas[1:])):
        if 150 < b["queda"] <= 180 and not b["extra"] and a["queda"] <= 180 and segundo(a) > 60:
            return miradas[:i + 1]
    return miradas


def segundo(m) -> float:
    """Segundos desde el principio; la prórroga sigue contando."""
    return (300 if m["extra"] else 180) - m["queda"]


def reloj(m) -> str:
    q = int(m["queda"]) if m["queda"] < 1000 else 0
    return f"{'+' if m['extra'] else ''}{q // 60}:{q % 60:02d}"


def momento(texto: str) -> float:
    minutos, segundos = texto.lstrip("+").split(":")
    return (300 if texto.startswith("+") else 180) - int(minutos) * 60 - int(segundos)


def golpes(miradas):
    """Rachas de daño a cada torre: [mirada en que empieza, torre, vida antes, vida después]. Cuatro segundos sin daño la cierran."""
    salida, abierta, antes = [], {}, [None] * 6
    for m in miradas:
        for i, (vida, _) in enumerate(m["torres"]):
            if vida is None or vida > 1e6:
                continue
            if antes[i] is not None and vida < antes[i]:
                g = abierta.get(i)
                if g is None or m["t"] - g[4] > 4:
                    g = abierta[i] = [m, TORRES[i], antes[i], vida, m["t"]]
                    salida.append(g)
                g[3], g[4] = vida, m["t"]
            antes[i] = vida
    return [g[:4] for g in salida]


def tropas(lista) -> str:
    return ", ".join(f"{n}{f' x{c}' if c > 1 else ''} ({x},{y})" for (n, x, y), c in Counter((u[0], u[1], u[2]) for u in lista).items()) or "nada"


def contar(miradas, campo=False) -> list[str]:
    lineas = [(m["t"], f"{reloj(m):>6}  elixir {m['elixir']:>2}  TIRA {m['cartas'][1 + m['jugada'][0]]} en ({m['jugada'][1]},{m['jugada'][2]})"
               + f"  | rival: {tropas(m['suyas'])}" + (f"  | bot: {tropas(m['mias'])}" if campo else "")) for m in miradas if m["jugada"]]
    lineas += [(m["t"], f"{reloj(m):>6}      torre {torre}: {a:.0f} -> {b:.0f}") for m, torre, a, b in golpes(miradas) if a - b > 20]
    return [x for _, x in sorted(lineas, key=lambda x: x[0])]


def cabecera(carpeta, miradas) -> str:
    a, b = miradas[0], miradas[-1]
    vidas = [0 if v is None else v for v, _ in b["torres"]]
    return (f"{carpeta.name}: de {reloj(a)} a {reloj(b)}, {sum(bool(m['jugada']) for m in miradas)} cartas tiradas, fallos {b['fallos']}, "
            f"torres al final {dict((n, round(v)) for n, v in zip(TORRES, vidas) if v < 1e6)}")


def resumen(carpeta, miradas) -> str:
    seguidas = list(zip(miradas, miradas[1:]))
    lleno = sum(min(1, b["t"] - a["t"]) for a, b in seguidas if a["elixir"] >= 10)
    mano = Counter()
    for a, b in seguidas:
        for c in a["cartas"][1:]:
            mano[c] += min(1, b["t"] - a["t"])
    pausas = [round(b["t"] - a["t"], 1) for a, b in seguidas if b["t"] - a["t"] > 1]
    vistas = Counter(u[0] for m in miradas for u in m["suyas"])
    return "\n".join([cabecera(carpeta, miradas), f"elixir lleno {lleno:.0f} s; pausas de más de 1 s: {pausas[:8]}; error: "
                      + str(next((m["error"] for m in miradas if m.get("error")), None)),
                      "segundos en la mano: " + ", ".join(f"{c} {s:.0f}" for c, s in mano.most_common(8)),
                      "tropas del rival (miradas): " + ", ".join(f"{n} {c}" for n, c in vistas.most_common(14)), ""] + contar(miradas))


def fotos(carpeta, miradas, salida, cuantas=6) -> int:
    from PIL import Image

    from juego.grabar import fotos_de
    a, b = miradas[0]["t"] - 0.2, miradas[-1]["t"] + 0.2
    lista = [f for f in fotos_de(carpeta) if a <= float(f.stem) <= b]
    lista = [lista[round(i * (len(lista) - 1) / (cuantas - 1))] for i in range(cuantas)] if len(lista) > cuantas else lista
    if lista:
        imagenes = [Image.open(f) for f in lista]
        tira = Image.new("RGB", (sum(i.width for i in imagenes), max(i.height for i in imagenes)))
        x = 0
        for i in imagenes:
            tira.paste(i, (x, 0))
            x += i.width
        tira.save(salida, quality=80)
    return len(lista)


def espera(raiz: Path, callada=60.0, cada=5.0, vistas: Path = VISTAS, minimo=20_000) -> Path:
    """La próxima partida sin avisar, cuando lleve ``callada`` segundos sin apuntar nada: ya terminó. Las avisadas quedan escritas, así que
    lo que se juegue sin nadie vigilando sale en cuanto se vuelve a poner. La primera vez, las que ya hay no cuentan.
    Lo que ocupa menos de ``minimo`` son restos: un par de miradas sueltas entre dos partidas."""
    def horas():
        return {f.parent.name: f.stat().st_mtime for f in raiz.glob("*/miradas.jsonl") if f.stat().st_size >= minimo}
    try:
        hechas = set(json.loads(vistas.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        hechas = {d for d, hora in horas().items() if time.time() - hora >= callada}
    while True:
        for d, hora in sorted(horas().items()):
            if d not in hechas and time.time() - hora >= callada:
                vistas.parent.mkdir(parents=True, exist_ok=True)
                vistas.write_text(json.dumps(sorted({*hechas, d})), encoding="utf-8")
                return raiz / d
        time.sleep(cada)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--lista", action="store_true")
    p.add_argument("--desde", type=momento)
    p.add_argument("--hasta", type=momento)
    p.add_argument("--fotos", type=Path)
    p.add_argument("--espera", action="store_true")
    a = p.parse_args()
    if a.espera:
        a.carpeta = espera(a.carpeta)
        print("Partida nueva en", a.carpeta)
    partidas = [a.carpeta] if (a.carpeta / "miradas.jsonl").exists() else sorted(d.parent for d in a.carpeta.glob("*/miradas.jsonl"))
    if not partidas:
        raise SystemExit(f"No hay partidas grabadas en {a.carpeta}")
    if a.lista:
        for d in partidas:
            if m := leer(d):
                print(cabecera(d, m))
        return
    miradas = leer(partidas[-1])
    rato = [m for m in miradas if (a.desde is None or segundo(m) >= a.desde) and (a.hasta is None or segundo(m) <= a.hasta)]
    if not rato:
        raise SystemExit("No hay nada grabado en ese rato")
    if a.fotos:
        print(fotos(partidas[-1], rato, a.fotos), "fotos en", a.fotos)
    elif len(rato) < len(miradas):
        print("\n".join([cabecera(partidas[-1], miradas), *contar(rato, campo=True)]))
    else:
        print(resumen(partidas[-1], miradas))


if __name__ == "__main__":
    main()
