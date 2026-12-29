"""El resumen corto de una partida grabada (evaluacion/resumen.py)."""
import json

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


def test_espera_a_que_termine_una_partida_nueva(tmp_path):
    import threading
    import time
    vieja, nueva = tmp_path / "2026-12-28_220000", tmp_path / "2026-12-28_230000"
    vieja.mkdir()
    (vieja / "miradas.jsonl").write_text("{}")

    def jugar():
        time.sleep(0.3)
        nueva.mkdir()
        for _ in range(5):
            with open(nueva / "miradas.jsonl", "a") as f:
                f.write("{}\n")
            time.sleep(0.1)
    hilo = threading.Thread(target=jugar)
    hilo.start()
    assert R.espera(tmp_path, callada=0.6, cada=0.05) == nueva
    assert not hilo.is_alive()                             # no la dio por terminada a medias
    hilo.join()
