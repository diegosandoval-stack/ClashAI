"""La revisión automática de una partida grabada (evaluacion/revisa.py)."""
import json
import zipfile

from evaluacion import revisa as V

MAZO = ["zap", "knight", "giant", "arrows", "fireball", "archers", "minions", "musketeer"]


def miradas(segundos=100, **cambia):
    """Una partida tranquila: tira una carta cada 5 s. ``cambia``: campo -> función del segundo."""
    ms = []
    for i in range(segundos * 8):
        t = i / 8
        m = dict(t=t, queda=180 - int(t), extra=False, elixir=5, cartas=[MAZO[(k + int(t) // 10) % 8] for k in range(5)], fallos={}, cerebros=3,
                 jugada=[i % 4, 9, 9] if i % 40 == 0 else None, torres=[[3052.0, 11]] * 6, mias=[], suyas=[["knight", 9, 20, 0.6]],
                 espejo=[[1, 0, 9000, 20000, 100]])
        ms.append({**m, **{k: f(t) for k, f in cambia.items()}})
    return ms


def mal(ms):
    return [t for bien, t in V.revisa(ms) if not bien]


def test_una_partida_sana_no_da_avisos():
    assert mal(miradas()) == []


def test_ve_las_tropas_que_no_existen_y_el_paron():
    """Los dos fallos de la partida del 29-12-2026 a las 14:01."""
    fantasmas = miradas(espejo=lambda t: [[1, 0, 9000, 20000, 100]] * (9 if t > 60 else 1))
    assert len(mal(fantasmas)) == 1 and "no existen" in mal(fantasmas)[0] and "2:00" in mal(fantasmas)[0]
    parado = miradas(elixir=lambda t: 10 if t > 50 else 5, jugada=lambda t: None if t > 50 or t % 5 else [int(t) % 4, 9, 9],
                     suyas=lambda t: [["knight", 9, 10 if t > 50 else 20, 0.6]])
    avisos = " ".join(mal(parado))
    assert "parado con el elixir lleno" in avisos and "no responde" in avisos and len(mal(parado)) == 2


def test_dice_si_falta_un_cerebro_o_va_lento():
    assert "solo decide un cerebro" in mal(miradas(cerebros=lambda t: 1))[0]
    assert not mal(miradas(cerebros=lambda t: 2))
    assert not [t for bien, t in V.revisa(miradas(cerebros=lambda t: 1), "especialista") if not bien]
    assert "va lento" in mal(miradas()[::3])[0]


def test_guarda_sin_fotos(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "GRABADAS", tmp_path / "grabadas")
    d = tmp_path / "2026-12-30_120000"
    d.mkdir()
    (d / "mazo.json").write_text("{}")
    (d / "miradas.jsonl").write_text("\n".join(map(json.dumps, miradas(20))))
    (d / "1.0.png").write_bytes(b"foto")
    ruta = V.guarda(d)
    assert sorted(zipfile.ZipFile(ruta).namelist()) == ["mazo.json", "miradas.jsonl"] and len(V.abre(ruta)) == 160
