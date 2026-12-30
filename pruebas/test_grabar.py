"""La grabación de cada partida, que se repite en la nube tal como la vio el bot."""
import functools
import io
import json
from types import SimpleNamespace

import numpy as np
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from evaluacion.comparar import con_formas  # noqa: E402
from evaluacion.repasar import lee, repasa  # noqa: E402
from juego import babaaini  # noqa: E402
from juego.grabar import TORRES, Grabadora, informe  # noqa: E402
from simulador.nombres import separa  # noqa: E402


@pytest.mark.parametrize("cerebro", ["kata", "babaaini"])
def test_lo_grabado_se_repite_igual(cerebro, tmp_path):
    if cerebro == "babaaini" and not babaaini.archivo().exists():
        pytest.skip("falta Ss-babaaini")
    from simulador.partida import Motor
    motor, mazo = Motor(), con_formas("hog_26")
    motor.empezar([mazo] * 2, 5)
    s = motor.foto()
    cartas, formas = separa(mazo)
    p = K.abrir(cerebro, cartas, reloj=lambda: s["tick"] / 20)
    p.formas = formas
    g = Grabadora(p, mazo, tmp_path, reloj=lambda: s["tick"] / 20)
    jugadas = []
    for _ in range(200):
        s = motor.foto()
        e = motor.estado(s, 0)
        g.run(np.zeros((1280, 720, 3), np.uint8), e)
        orden = []
        if j := g.choose(e):
            jugadas.append((s["tick"] / 20, j))
            orden = [(0, j.hand_index, j.tile_x * 18000 + 9000, j.tile_y * 18000 + 9000)]
        motor.b.step(orden, 4)
    assert jugadas and not g.rota
    (tmp_path / "m.jsonl").write_text("{}")
    nombre, datos = informe(tmp_path, tmp_path / "m.jsonl")
    assert nombre.endswith(".zip") and len(datos) < 2_000_000
    guardado, miradas = lee(io.BytesIO(datos))
    _, otra_vez = repasa(guardado, miradas, functools.partial(K.abrir, cerebro))
    assert otra_vez == jugadas


def test_el_informe_trae_varias_partidas_y_no_pesa(tmp_path, monkeypatch):
    """El dueño no pudo subir los de 9 MB."""
    import os

    import juego.grabar as G
    from evaluacion.repasar import carpetas
    for d in [f"2026-12-29_00000{n}" for n in range(4)] + [G.SIN_RECONOCER]:
        (tmp_path / d).mkdir()
        for k in range(30):
            (tmp_path / d / f"{k}.0.jpg").write_bytes(os.urandom(2000))
        if d != G.SIN_RECONOCER:
            (tmp_path / d / "mazo.json").write_text("{}")
            (tmp_path / d / "miradas.jsonl").write_text(json.dumps({"t": int(d[-1])}) + "\n")
    nombre, datos = informe(tmp_path, tmp_path / "no_hay")
    assert nombre == "2026-12-29_000003.zip" and len(carpetas(io.BytesIO(datos))) == 4
    assert [lee(io.BytesIO(datos), c)[1][0]["t"] for c in carpetas(io.BytesIO(datos))] == [3, 0, 1, 2]
    monkeypatch.setattr(G, "TOPE", 45_000)
    _, datos = informe(tmp_path, tmp_path / "no_hay")
    assert len(datos) <= 45_000 and lee(io.BytesIO(datos))[1] == [{"t": 3}]


def test_las_fotos_son_las_que_vio_y_el_informe_las_manda_ligeras(tmp_path):
    import zipfile

    from PIL import Image

    from juego.grabar import fotos_de
    d = tmp_path / "2026-12-29_000000"
    d.mkdir()
    (d / "mazo.json").write_text("{}")
    (d / "miradas.jsonl").write_text("{}")
    vista = np.random.default_rng(0).integers(0, 255, (652, 368, 3), np.uint8)
    p = SimpleNamespace(espejo=SimpleNamespace(lista=lambda: np.zeros((0, 5))), formas=None, fallos={}, retrasos=[])
    g = Grabadora(p, [], tmp_path)
    g.espejo, g.sitio, g.foto = p.espejo, d, vista
    torre = SimpleNamespace(hp=1.0, level=1)
    g._apunta(SimpleNamespace(timer=SimpleNamespace(time_left=9, overtime=False), elixir=5, cards=[], ready=[], allies=[], enemies=[],
                              towers=SimpleNamespace(**{n: torre for n in TORRES})), None, 100.0, 0.0)
    (d / "9.0.jpg").write_bytes(b"de antes")
    assert [f.name for f in fotos_de(d)] == ["9.0.jpg", "100.0.png"]
    assert (np.asarray(Image.open(d / "100.0.png")) == vista).all()
    _, datos = informe(tmp_path, tmp_path / "no_hay")
    z = zipfile.ZipFile(io.BytesIO(datos))
    assert z.read("9.0.jpg") == b"de antes" and Image.open(z.open("100.0.jpg")).format == "JPEG"


def test_si_no_puede_grabar_el_bot_sigue(tmp_path):
    class Falsa:
        espejo, formas, fallos = object(), None, {}
        def choose(self, state):
            return "jugada"
    g = Grabadora(Falsa(), [], tmp_path / "no" / "existe")
    assert g.choose(object()) == "jugada" and g.rota and g.choose(object()) == "jugada"


def test_guarda_fotos_cuando_no_reconoce_la_pantalla(tmp_path, monkeypatch):
    """En el TCL no reconoció la partida y no había quedado ninguna foto para saber por qué."""
    import zipfile
    from types import SimpleNamespace as N

    import juego.grabar as G
    monkeypatch.setattr(G, "DUDAS", 3)
    ahora = [0.0]
    monkeypatch.setattr(G.time, "time_ns", lambda: int(ahora[0] * 1e9))      # si no, dos fotos caen en el mismo milisegundo
    g = Grabadora(None, [], tmp_path, reloj=lambda: ahora[0])
    for pantalla in ["UNKNOWN"] * 30 + ["LOBBY"] * 30:
        g.run(np.zeros((652, 368, 3), np.uint8), N(screen=N(name=pantalla)))
        ahora[0] += 1
    assert len(list((tmp_path / G.SIN_RECONOCER).iterdir())) == 3
    _, datos = informe(tmp_path, tmp_path / "no_hay")
    assert [n.split("/")[0] for n in zipfile.ZipFile(io.BytesIO(datos)).namelist()] == [G.SIN_RECONOCER] * 3


def test_nada_de_lo_que_baja_el_pc_se_queda_fuera_de_git():
    """El PC baja lo que hay en git: un archivo ignorado sin querer dejaría al bot sin arrancar."""
    import subprocess
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    if not (raiz / ".git").exists():
        pytest.skip("no es una copia de git")
    r = subprocess.run(["git", "ls-files", "--others", "--", "bot", "juego", "cerebro", "simulador"], cwd=raiz, capture_output=True, text=True)
    assert [f for f in r.stdout.splitlines() if "__pycache__" not in f] == []


def test_una_foto_por_segundo_para_revisar_la_partida_entera():
    """Provisional (30-12-2026): el dueño pidió poder ver la partida entera."""
    from juego import grabar

    assert grabar.CADA_FOTO <= 1.0 and grabar.ENTRE_FOTOS <= 1.0
