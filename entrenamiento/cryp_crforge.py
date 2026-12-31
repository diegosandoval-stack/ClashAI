"""Repite partidas de cryp en crforge, con las tablas del juego, y dice cuántas salen como en la realidad (nube).

crforge (Apache 2.0) y las tablas de Supercell van en ``datos/``, fuera de git: el dueño aprobó bajarlas el 30-12-2026 solo
a esta máquina; no subirlas a git ni a Kaggle. Preparar (una vez, unos 3 min):

    git clone https://github.com/voonhous/crforge datos/crforge && git -C datos/crforge checkout 00739ac
    cd datos/crforge && ./gradlew :env:installDist -Pcrforge.assetSource=cdn -Pcrforge.cache=$PWD/../crforge-cache
    uv pip install -p .venv/bin/python "jpype1>=1.5,<2"

Usar:  python -m entrenamiento.cryp_crforge --partidas 200 --procesos 2
"""
from __future__ import annotations

import argparse
import collections
import functools
import glob
import json
import re
from multiprocessing import get_context
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VERSION = "17.456.261213"
TABLAS = RAIZ / "datos/crforge-cache/tables" / VERSION
CRFORGE = RAIZ / "datos/crforge"
# nombres de cryp que no coinciden con el texto del juego
ALIAS = {
    "elite-barbarians": "ANGRY_BARBARIANS", "sparky": "ZAPMACHINE", "zappies": "MINI_ZAPMACHINE", "skeleton-army": "SKELETON_HORDE",
    "guards": "SKELETON_WARRIORS", "the-log": "LOG", "lumberjack": "RAGE_BARBARIAN", "dart-goblin": "BLOWDART_GOBLIN",
    "executioner": "AXEMAN", "bandit": "ASSASSIN", "royal-ghost": "GHOST", "night-witch": "DARK_WITCH", "mother-witch": "WITCHMOTHER",
    "magic-archer": "ELITE_ARCHER", "rascals": "HOODED_GANG", "cannon-cart": "MOVING_CANNON", "flying-machine": "DART_BARRELL",
    "skeleton-barrel": "SKELETON_BALLOON", "inferno-tower": "INFERNO", "x-bow": "XBOW", "giant-snowball": "SNOWBALL",
    "barbarian-barrel": "BARBARIAN_LOG", "ice-golem": "ICEGOLEMITE", "furnace": "FIRE_SPIRIT_HUT", "void": "DARK_MAGIC",
    "royal-recruits": "GUARD_BATTALION", "ice-spirit": "ICE_SPIRITS", "fire-spirit": "FIRE_SPIRITS"}
TORRES = {"tower-princess": "King_PrincessTowers", "cannoneer": "King_CannonTowers", "dagger-duchess": "King_KnifeTowers",
          "royal-chef": "King_ChefTowers"}
LADOS = ("team", "opponent")


def base(clave: str) -> str:
    return re.sub("-(ev1|hero)$", "", clave)


def _plano(s: str) -> str:
    return re.sub("[^A-Z]", "", s.upper())


@functools.cache
def _tabla(nombre: str) -> dict:
    return json.loads((TABLAS / f"{nombre}.json").read_text())


def _id(tabla: str, fila: str) -> int:
    return int(_tabla(tabla)["id"]) * 1_000_000 + _tabla(tabla)["rows"][fila]["index"]


@functools.cache
def _cartas() -> dict:
    cartas = {}
    for tabla in ("spells_characters", "spells_buildings", "spells_other"):
        for nombre, fila in _tabla(tabla)["rows"].items():
            c = fila["columns"]
            if not c.get("NotInUse"):
                cartas.setdefault(_plano(c.get("TID", "").replace("TID_SPELL_", "")),
                                  {"id": _id(tabla, nombre), "nombre": nombre, "rareza": c["Rarity"], "coste": c.get("ManaCost", 0)})
    return cartas


def carta(clave: str) -> dict | None:
    """La carta del juego que corresponde a un nombre de cryp (``mega-minion-hero``), o ``None``."""
    return _cartas().get(_plano(ALIAS.get(base(clave), base(clave))))


def _nivel(tabla: str, rareza: str, nivel: int) -> int:
    return nivel - 1 - _tabla(tabla)["rows"][rareza]["columns"].get("RelativeLevel", 0)


def escenario(p: dict, mazos: list[list[str]]) -> tuple[dict, list]:
    """La partida de cryp como repetición del juego, con los mazos en el orden dado.

    Devuelve también las habilidades de héroe ``(tick, lado, cartas posibles)``, que crforge pide con el número de la
    unidad y hay que dárselas mientras se juega.
    """
    plantilla = CRFORGE / "examples" / VERSION / "battles/real_ladder/scenario.json"
    ej = json.loads(plantilla.read_text())
    bat = ej["battle"]
    # los valores de una clasificatoria, en la arena nueva
    bat.update(gmt=13, lvlcap=16, trail=-1, te=-1, gamemode=_id("game_modes", "Ranked1v1_NewArena2"), hbd=[])
    bat.pop("event", None)
    plazas = []
    for i, lado in enumerate(LADOS):
        j = p["battle"][lado]["players"][0]
        niveles = {c["card_key"]: c["level"] for c in j["deck"]}
        sp, pl = [], {}
        for k, clave in enumerate(mazos[i]):
            c = carta(clave)
            hueco = 1 if clave.endswith("-ev1") else 2 if clave.endswith("-hero") or c["rareza"] == "Champion" else 0
            sp.append({"d": c["id"], "l": _nivel("rarities", c["rareza"], niveles[clave]), **({"el": hueco} if hueco else {})})
            pl[base(clave)] = (k, hueco, c, niveles[clave])
        torre = j["tower_card"]
        soporte = TORRES[torre["card_key"]]
        rareza = _tabla("support_cards")["rows"][soporte]["columns"]["Rarity"]
        bat[f"deck{i}"] = {"sp": sp, "sc": [{"d": _id("support_cards", soporte),
                                            "l": _nivel("support_rarities", rareza, torre["level"]), "t": 0, "c": 0}]}
        bat[f"avatar{i}"] = {"accountID.hi": 1, "accountID.lo": i + 1, "name": f"Side {i}", "npc": False, "arena": 54000144}
        bat["hbd"].append({"kt": torre["level"], "em": {"oe": [], "de": []}})
        plazas.append(pl)
    ordenes, habilidades, veces = [], [], collections.Counter()
    for e in sorted(p["events"], key=lambda e: (e["replay_tick_20hz"], e["source_index"])):
        i = LADOS.index(e["side"])
        t = max(e["replay_tick_20hz"], 1)
        if e["kind"] != "play_card":
            habilidades.append((t, i, [base(c) for c in e.get("ability_source_candidates", [])]))
            continue
        k, hueco, c, nivel = plazas[i][base(e["card_key"])]
        if c["nombre"] == "Mirror":
            raise ValueError("lleva Espejo, sin convertir")
        forma, cuenta = 2 if hueco & 2 else 0, 0
        if hueco & 1:                                   # la evolución sale cada tantas jugadas
            fila = _tabla("spells_evolved")["rows"].get(c["nombre"] + "_EV1")
            hacen_falta = fila["columns"].get("DarkElixirCost", 0) if fila else 0
            cuenta = veces[i, k] + 1
            if hacen_falta and veces[i, k] >= hacen_falta:
                forma, veces[i, k] = 1, 0
            else:
                veces[i, k] = min(cuenta, hacen_falta)
        pd = forma | cuenta << 7 | (nivel - 1) << 10 | hueco << 19 | (k + 1) << 22 | c["coste"] << 28
        pos = e["coordinates"]["native_world_units"]
        ordenes.append({"ct": 153, "c": {"t": t, "t2": t + 20, "idHi": 1, "idLo": i + 1, "px": pos["x"], "py": pos["y"], "sid": -1,
                                         "sel": {"os": c["id"], "pd": pd - (1 << 32) if pd >= 1 << 31 else pd}}})
    ej.update(rndSeed=p["battle"]["seed"], cmd=ordenes, evt=[], srq=[], srs=[], endTick=p["replay"]["duration"]["simulated_end_tick"])
    ej.pop("capture", None)
    return ej, habilidades


J: dict = {}


def arrancar() -> None:
    import jpype

    jars = sorted(map(str, (CRFORGE / "env/build/install/env/lib").glob("*.jar")))
    jpype.startJVM("-Xmx1g", classpath=jars)
    paquete = "org.crforge.core.battle."
    J.update(tablas=jpype.JClass(paquete + "data.GameTables").load(jpype.JClass("java.nio.file.Paths").get(str(TABLAS))),
             escenario=jpype.JClass(paquete + "replay.ReplayScenario"), batalla=jpype.JClass(paquete + "replay.ReplayBattle"),
             baraja=jpype.JClass(paquete + "match.DeckShuffle"), om=jpype.JClass("com.fasterxml.jackson.databind.ObjectMapper")())


def _montar(ej: dict):
    plan = J["escenario"](J["tablas"]).translate(J["om"].readTree(json.dumps(ej)))
    return J["batalla"].build(J["tablas"], plan)


def _jugar(partida, fin: int, habilidades: list, ordenes: list) -> tuple[int, list[dict]]:
    """Avanza hasta el final, pulsando las habilidades a su hora.

    Devuelve cuántas no encontraron a su héroe y las órdenes de las que sí, ya con el número de la unidad, para la repetición."""
    motor, pendientes, sin_heroe, pulsadas = partida.getBattle(), list(habilidades), 0, []
    jugadas_de = collections.defaultdict(list)
    for n, o in enumerate(ordenes):
        jugadas_de[o["c"]["idLo"] - 1, o["c"]["sel"]["os"]].append((o["c"]["t"], f"cmd{n}"))
    for paso in range(fin + 2):
        while pendientes and pendientes[0][0] <= paso + 1:
            t, lado, posibles = pendientes.pop(0)
            hechas = {str(x.name()): x for x in partida.getPlays()}
            anteriores = sorted(((tt, n) for c in posibles for tt, n in jugadas_de[lado, carta(c)["id"]] if tt < t), reverse=True)
            unidad = next((u for _, n in anteriores if n in hechas for u in hechas[n].units() if u.getData().ability() is not None), None)
            if unidad:
                partida.useAbility(int(paso + 21), lado, str(unidad.name()), f"habilidad{paso}-{lado}-{len(pendientes)}")
                pulsadas.append(orden_de_habilidad(paso + 1, lado, int(unidad.getId())))
            else:
                sin_heroe += 1
        motor.step()
    return sin_heroe, pulsadas


def orden_de_habilidad(t: int, lado: int, unidad: int) -> dict:
    return {"ct": 189, "c": {"t": t, "t2": t + 20, "idHi": 1, "idLo": lado + 1, "cgid": unidad}}


def con_habilidades(ej: dict, pulsadas: list[dict]) -> dict:
    """La repetición entera: las cartas y las habilidades, por orden de hora."""
    return {**ej, "cmd": sorted([*ej["cmd"], *pulsadas], key=lambda o: o["c"]["t"])}


def _torres(partida) -> list[list[int]]:
    vidas = [[], []]
    for e in partida.getWorld().getHolder().entities():
        if str(e.getClass().getSimpleName()) == "TowerEntity" and int(e.side()) < 2:
            hp = e.getHitPoints()
            vidas[int(e.side())].append(int(hp.getHitPoints()) if hp is not None else 0)
    return vidas


def repetir(fila: dict, carpeta: str | None = None) -> dict:
    try:
        p = json.loads(fila["payload_json"])
        claves = [[c["card_key"] for c in p["battle"][s]["players"][0]["deck"]] for s in LADOS]
        sin_nombre = [c for m in claves for c in m if carta(c) is None]
        if sin_nombre:
            return {"error": f"carta sin nombre: {sin_nombre[:2]}"}
        reales = [[next(c for c in claves[i] if base(c) == base(o)) for o in fila[f"{lado}_card_order"]]
                  for i, lado in enumerate(LADOS)]
        # se monta una vez para ver cómo baraja esta semilla y se coloca el mazo para que salga el orden de verdad
        ej, _ = escenario(p, reales)
        ej["cmd"] = []
        m = _montar(ej).getMatch()
        mazos = []
        for i in (0, 1):
            mazo = [None] * 8
            for k, donde in enumerate(J["baraja"].order(m.side(i).deck(), m.shuffleDraw(i) + i + 1)):
                mazo[int(donde)] = reales[i][k]
            mazos.append(mazo)
        ej, habilidades = escenario(p, mazos)
        partida = _montar(ej)
        sin_heroe, pulsadas = _jugar(partida, ej["endTick"], habilidades, ej["cmd"])
        if carpeta:
            Path(carpeta, f"{fila['replay_tag']}.json").write_text(json.dumps(con_habilidades(ej, pulsadas)))
        m = partida.getMatch()
        real = [p["battle"][s]["players"][0]["source_final_tower_hp"] for s in LADOS]
        return {"error": None, "rechazadas": [int(x.matchCode()) for x in partida.getPlays() if x.matchCode() != 0],
                "coronas": [int(m.crowns(0)), int(m.crowns(1))], "coronas_de_verdad": [p["battle"][s]["crowns"] for s in LADOS],
                "torres": _torres(partida), "torres_de_verdad": [[r["king"], r["princess0"], r["princess1"]] for r in real],
                "sin_heroe": sin_heroe}
    except Exception as e:                              # una partida rara no para las demás
        return {"error": str(e)[:200]}


def parecida(x: dict, margen: int = 0) -> bool:
    """Mismas coronas y mismas torres en pie, con la vida de cada una a ``margen`` como mucho."""
    vivas = lambda t: sorted(v for v in t if v > 0)
    return x["coronas"] == x["coronas_de_verdad"] and all(
        len(vivas(a)) == len(vivas(b)) and all(abs(p - q) <= margen for p, q in zip(vivas(a), vivas(b)))
        for a, b in zip(x["torres"], x["torres_de_verdad"]))


def main() -> None:
    import pyarrow.parquet as pq

    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--partidas", type=int, default=200)
    a.add_argument("--procesos", type=int, default=2)
    a.add_argument("--salida")
    a.add_argument("--escenarios", help="carpeta donde dejar cada partida como repetición, para sacar de ella las decisiones")
    o = a.parse_args()
    filas = []
    for f in sorted(glob.glob(str(RAIZ / "datos/cryp/test-*.parquet"))):
        filas += [x for x in pq.read_table(f).to_pylist() if x["source"] == "top_1000"]
    if o.escenarios:
        Path(o.escenarios).mkdir(parents=True, exist_ok=True)
    with get_context("spawn").Pool(o.procesos, initializer=arrancar) as pool:
        r = pool.map(functools.partial(repetir, carpeta=o.escenarios), filas[:o.partidas], chunksize=2)
    if o.salida:
        Path(o.salida).write_text(json.dumps(r))
    v = [x for x in r if not x["error"]]
    print(len(r), "partidas; montadas", len(v))
    for error, n in collections.Counter(x["error"] for x in r if x["error"]).most_common(8):
        print(f"  {n}  {error}")
    print("sin ninguna jugada rechazada:", sum(not x["rechazadas"] for x in v))
    print("mismas coronas:", sum(x["coronas"] == x["coronas_de_verdad"] for x in v))
    print("vida de torres exacta:", sum(map(parecida, v)), " a menos de 100:", sum(parecida(x, 100) for x in v))


if __name__ == "__main__":
    main()
