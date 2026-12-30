"""CRYPtonite jugando sobre nuestro espejo. Se salta si no está bajada su red."""
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from evaluacion.bots import crear  # noqa: E402
from evaluacion.comparar import MAZOS  # noqa: E402
from juego import cryptonite  # noqa: E402
from simulador.partida import Motor, jugar  # noqa: E402

pytestmark = pytest.mark.skipif(not (cryptonite.CARPETA / "CRYPtonite-v0.6.onnx").exists(), reason="falta CRYPtonite")


def test_juega_una_partida_y_recuerda():
    ellos = []

    def nuevo(mazo, reloj):
        ellos.append(crear("cryptonite")(mazo, reloj))
        return ellos[0]
    r = jugar(Motor(), [nuevo, crear("azar")], [MAZOS["hog_26"]] * 2, 5)
    p = ellos[0]
    assert r.ganador == 0 and r.jugadas[0] > 8 and not p.ultimo_error and not p.fallos.get("ciego")
    assert p.memoria.any()
    p._nueva_partida()
    assert not p.memoria.any() and p.anterior == 0
