"""El resumen corto de una partida grabada (evaluacion/resumen.py)."""
import json
import os

from evaluacion import resumen as R


def mirada(t, queda, extra=False, jugada=None, vida=3052.0, elixir=5):
    return dict(t=t, queda=queda, extra=extra, elixir=elixir, cartas=["zap", "knight", "giant", "arrows", "fireball"], jugada=jugada, fallos={},
                torres=[[3052.0, 11], [3052.0, 11], [3052.0, 11], [vida, 11], [4824.0, 11], [4824.0, 11]], mias=[], suyas=[["x_bow", 9, 18, 0.9]])


def test_cuenta_jugadas_y_junta_los_golpes(tmp_path):
    ms = [mirada(0, 130), mirada(1, 129, jugada=[1, 13, 14]), mirada(2, 128, vida=2991.0), mirada(3, 127, vida=2500.0), mirada(60, 118, True, vida=2500.0)]
    d = tmp_path / "2026-12-28_225929"
    d.mkdir()
    (d / "miradas.jsonl").write_text("\n".join(map(json.dumps, ms)) + '\n{"a medias', encoding="utf-8")
    m = R.leer(d)
    texto = R.resumen(d, m)
    assert len(m) == 5 and "TIRA giant en (13,14)  | rival: x_bow (9,18)" in texto
    assert "torre bot der: 3052 -> 2500" in texto and texto.count("torre bot der") == 1
    assert "a +1:58" in texto and R.momento("+1:58") == R.segundo(m[-1]) == 182


def test_el_vigilante_no_avisa_de_restos(tmp_path):
    """El 29-12-2026 avisaba de grabaciones de dos miradas mientras se jugaba otra partida."""
    import json
    for nombre, n in (("2026-12-29_135034", 2), ("2026-12-29_135035", 30_000)):
        (tmp_path / nombre).mkdir()
        (tmp_path / nombre / "miradas.jsonl").write_text("x" * n)
        os.utime(tmp_path / nombre / "miradas.jsonl", (0, 0))
    vistas = tmp_path / "vistas.json"
    vistas.write_text(json.dumps([]))
    assert R.espera(tmp_path, cada=0.05, vistas=vistas).name == "2026-12-29_135035"


def test_espera_a_que_termine_una_partida_nueva(tmp_path):
    import threading
    import time
    vieja, nueva = tmp_path / "2026-12-28_220000", tmp_path / "2026-12-28_230000"
    vieja.mkdir()
    (vieja / "miradas.jsonl").write_text("{}")
    os.utime(vieja / "miradas.jsonl", (0, 0))
    vistas = tmp_path / "runs" / "vistas.json"

    def jugar():
        time.sleep(0.3)
        nueva.mkdir()
        for _ in range(5):
            with open(nueva / "miradas.jsonl", "a") as f:
                f.write("{}\n")
            time.sleep(0.1)
    hilo = threading.Thread(target=jugar)
    hilo.start()
    assert R.espera(tmp_path, callada=0.6, cada=0.05, vistas=vistas, minimo=0) == nueva
    assert not hilo.is_alive()                             # no la dio por terminada a medias
    hilo.join()
    otra = tmp_path / "2026-12-28_231000"                  # se jugó sin nadie vigilando
    otra.mkdir()
    (otra / "miradas.jsonl").write_text("{}")
    assert R.espera(tmp_path, callada=0.1, cada=0.05, vistas=vistas, minimo=0) == otra


def test_la_primera_mirada_de_la_siguiente_no_cuenta(tmp_path):
    ms = [mirada(0, 170), mirada(150, 20), mirada(170, 0), mirada(171, 120), mirada(200, 95, True), mirada(230, 176)]
    (tmp_path / "miradas.jsonl").write_text("\n".join(map(json.dumps, ms)), encoding="utf-8")
    assert R.leer(tmp_path) == ms[:5]                      # la prórroga (2:00), sí
