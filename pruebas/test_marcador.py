import pytest

from juego import marcador as M


def test_lleva_la_cuenta_y_dice_si_se_cumple_la_meta(tmp_path):
    f = tmp_path / "m.jsonl"
    assert "Aún no hay" in M.texto(f)
    M.anotar("bot", ["knight"], f)
    M.anotar("empate", ["knight"], f)
    assert M.anotar("dueño", ["knight"], f) == "Amistosas: bot 1, tú 1, empates 1. Van 3."
    assert M.borrar_ultimo(f) == "Amistosas: bot 1, tú 0, empates 1. Van 2."
    assert len(M._leer(f)[0]["version"]) == 8
    with pytest.raises(ValueError):
        M.anotar("nadie", [], f)
    for i in range(M.META):
        M.anotar("bot" if i % 2 else "dueño", [], f)
    assert "el bot ganó 20: meta cumplida." in M.texto(f)
    M.anotar("dueño", [], f)
    M.anotar("dueño", [], f)
    assert "le faltan 1." in M.texto(f)
