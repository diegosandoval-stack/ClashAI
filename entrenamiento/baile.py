"""Con qué nombres confunde el celular a cada tropa, sacado de las partidas grabadas: ``simulador/baile.json``, para que el simulador se equivoque igual.
También cuánto tarda en leerse una carta nueva de la mano.

    python -m entrenamiento.baile resultados/grabadas
    python -m entrenamiento.baile resultados/grabadas --sin-examen      # -> simulador/baile_entreno.json, para fabricar datos de entrenar

Sigue a cada tropa por cercanía. El nombre que más sale se toma por el bueno y los demás por fallos: no hay nadie que lo haya puesto a mano.
"""
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SALIDA = Path(__file__).parents[1] / "simulador" / "baile.json"
ENTRENO = SALIDA.with_name("baile_entreno.json")
EXAMEN = Path(__file__).parents[1] / "resultados" / "examen.json"   # las grabadas apartadas: no pueden enseñar nada
MIRADAS, CLARO, PIERDE = 6, 0.45, 1.5                      # miradas y parte del nombre bueno para fiarse de una tropa; segundos sin verla


def tropas(miradas, campo):
    vivas, listas = [], []
    for m in miradas:
        t, usadas = m["t"], set()
        for v in vivas:
            cerca = [(max(abs(d[1] - v["x"]), abs(d[2] - v["y"])), i) for i, d in enumerate(m[campo]) if i not in usadas]
            if cerca and min(cerca)[0] <= 2:
                i = min(cerca)[1]
                usadas.add(i)
                v.update(x=m[campo][i][1], y=m[campo][i][2], t=t)
                v["n"].append(m[campo][i][0])
        vivas += [dict(x=d[1], y=d[2], t=t, n=[d[0]]) for i, d in enumerate(m[campo]) if i not in usadas]
        listas += [v["n"] for v in vivas if t - v["t"] > PIERDE]
        vivas = [v for v in vivas if t - v["t"] <= PIERDE]
    return listas + [v["n"] for v in vivas]


def huecos(miradas):
    """Segundos que cada carta de la mano (y la siguiente) pasa sin leerse: las que cambian al volver y las que siguen siendo la misma."""
    nueva, misma = [], []
    for h in range(5):
        antes = desde = None
        for m in miradas:
            carta = m["cartas"][h]
            if carta is None:
                desde = m["t"] if desde is None else desde
            else:
                if desde is not None and antes:
                    (misma if carta == antes else nueva).append(m["t"] - desde)
                antes, desde = carta, None
    return nueva, misma


def main(carpeta, sin_examen=False):
    malas, partes, nueva, misma, segundos = defaultdict(Counter), [], [], [], 0.0
    fuera = set(json.loads(EXAMEN.read_text(encoding="utf-8"))["partidas"]) if sin_examen else set()
    archivos = [f for f in sorted(Path(carpeta).glob("*.zip")) if f.name not in fuera]
    for f in archivos:
        with zipfile.ZipFile(f) as z:
            miradas = [json.loads(x) for x in z.read("miradas.jsonl").decode("utf-8").splitlines()]
        miradas = miradas[:-2]                             # las dos últimas pueden ser ya de otra partida
        n, m = huecos(miradas)
        nueva, misma, segundos = nueva + n, misma + m, segundos + miradas[-1]["t"] - miradas[0]["t"]
        for campo in ("mias", "suyas"):
            for nombres in tropas(miradas, campo):
                buena, n = Counter(nombres).most_common(1)[0]
                if len(nombres) < MIRADAS or n < CLARO * len(nombres):
                    continue
                partes.append(1 - n / len(nombres))
                malas[buena].update(x for x in nombres if x != buena)
    todas = sum(malas.values(), Counter())
    cien = lambda v: [round(x, 2) for x in sorted(v)[::max(1, len(v) // 100)]]      # noqa: E731
    (ENTRENO if sin_examen else SALIDA).write_text(json.dumps({"de": "entrenamiento/baile.py", "partidas": len(archivos), "tropas": len(partes),
                                  "falla": [round(x, 3) for x in sorted(partes)[::max(1, len(partes) // 100)]], "todas": dict(todas.most_common(40)),
                                  "carta_nueva": cien(nueva), "carta_misma": cien(misma), "misma_por_segundo": round(len(misma) / segundos / 5, 5),
                                  "malas": {k: dict(v.most_common(8)) for k, v in sorted(malas.items()) if v}}, separators=(",", ":")), encoding="utf-8")
    print(len(nueva), "cartas nuevas y", len(misma), "ratos sin leer una que ya estaba, en", round(segundos), "segundos")
    print(len(partes), "tropas; falla de media", round(sum(partes) / len(partes), 3), "de las miradas; las que más salen por error:", todas.most_common(12))


if __name__ == "__main__":
    main(sys.argv[1], "--sin-examen" in sys.argv)
