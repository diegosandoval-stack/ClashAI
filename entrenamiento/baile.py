"""Con qué nombres confunde el celular a cada tropa, sacado de las partidas grabadas: ``simulador/baile.json``, para que el simulador se equivoque igual.

    python -m entrenamiento.baile resultados/grabadas

Sigue a cada tropa por cercanía. El nombre que más sale se toma por el bueno y los demás por fallos: no hay nadie que lo haya puesto a mano.
"""
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SALIDA = Path(__file__).parents[1] / "simulador" / "baile.json"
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


def main(carpeta):
    malas, partes = defaultdict(Counter), []
    for f in sorted(Path(carpeta).glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            miradas = [json.loads(x) for x in z.read("miradas.jsonl").decode("utf-8").splitlines()]
        for campo in ("mias", "suyas"):
            for nombres in tropas(miradas, campo):
                buena, n = Counter(nombres).most_common(1)[0]
                if len(nombres) < MIRADAS or n < CLARO * len(nombres):
                    continue
                partes.append(1 - n / len(nombres))
                malas[buena].update(x for x in nombres if x != buena)
    todas = sum(malas.values(), Counter())
    SALIDA.write_text(json.dumps({"de": "entrenamiento/baile.py", "partidas": len(list(Path(carpeta).glob("*.zip"))), "tropas": len(partes),
                                  "falla": [round(x, 3) for x in sorted(partes)[::max(1, len(partes) // 100)]], "todas": dict(todas.most_common(40)),
                                  "malas": {k: dict(v.most_common(8)) for k, v in sorted(malas.items()) if v}}, separators=(",", ":")), encoding="utf-8")
    print(len(partes), "tropas; falla de media", round(sum(partes) / len(partes), 3), "de las miradas; las que más salen por error:", todas.most_common(12))


if __name__ == "__main__":
    main(sys.argv[1])
