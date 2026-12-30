"""El rival congelado no se mueve. Necesita los cerebros bajados (``sh evaluacion/nube.sh``); sin ellos se salta."""
import json
import subprocess
import sys

import pytest

from evaluacion import huella


def test_el_bot_de_hoy_sigue_jugando_igual():
    from juego.babaaini import archivo
    from juego.mastermind import CARPETA
    pytest.importorskip("royalesim")
    pytest.importorskip("openvino")
    antes = json.loads(huella.ARCHIVO.read_text(encoding="utf-8"))
    if not (CARPETA / "bot.py").exists() or archivo().name not in antes["pesos"] or not archivo().exists():
        pytest.skip("faltan los cerebros con los que se congeló")
    r = subprocess.run([sys.executable, "-m", "evaluacion.huella"], capture_output=True, text=True, cwd=huella.ARCHIVO.parents[1])
    assert r.returncode == 0, r.stdout + r.stderr
