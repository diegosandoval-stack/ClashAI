"""Quién cuenta como buen jugador."""
from entrenamiento.calidad import buenos


def partida(tipo="pathOfLegend", nivel=16, fugas=(1.0, 1.0)):
    def lado(coronas, fuga):
        return {"crowns": coronas, "players": [{"elixir_leaked": fuga, "deck": [
            {"card_key": c, "level": nivel} for c in ("hog-rider", "musketeer-hero", "ice-golem", "ice-spirit",
                                                      "skeletons-ev1", "cannon", "fireball", "the-log")]}]}
    return {"battle": {"battle_type": tipo, "team": lado(1, fugas[0]), "opponent": lado(0, fugas[1])},
            "replay": {"duration": {"timeline_seconds": 180}}}


def test_solo_el_que_gana_y_no_desperdicia():
    bien = lambda **k: [b for _, b in buenos(partida(**k))]
    assert bien() == [True, False]
    assert bien(fugas=(9.0, 0.0)) == [False, False]
    assert bien(tipo="friendly") == [False, False]
    assert bien(nivel=11) == [False, False]
    assert 0 not in buenos(partida())[0][0]          # las formas evolucionadas son la misma carta
