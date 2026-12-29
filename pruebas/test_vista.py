"""La partida dibujada en PowerShell, y los adornos del campo que no son tropas."""
import io
import re
import time
from types import SimpleNamespace as N

from clashroyalebuildabot.game.units import Units

from juego.adornos import Adornos, Dobles
from juego.vista import Vista


def tropa(u, x, y):
    return N(unit=u, position=N(tile_x=x, tile_y=y, conf=0.9))


def estado(mias=(), suyas=()):
    torre = N(hp=3052.0, level=11)
    return N(allies=list(mias), enemies=list(suyas), elixir=7, timer=N(time_left=125, overtime=False),
             cards=[N(name=n) for n in ("the_log", "knight", "fireball", "musketeer", "giant")],
             towers=N(**{f"{lado}{e}": torre for e in ("enemy_princess", "ally_princess") for lado in ("left_", "right_")},
                      enemy_king=torre, ally_king=torre))


def test_dibuja_tropas_jugada_y_lo_que_piensa():
    sale = io.StringIO()
    v = Vista(sale, reloj=lambda: 0.0)
    piensa = N(espejo=N(del_rival=lambda: (4.2, [1, 2], [3])), idea=(0.8, [(1, 0.7), (2, 0.3)]))
    v.mirar(estado([tropa(Units.KNIGHT, 3, 10)], [tropa(Units.MUSKETEER, 14, 24)]), N(hand_index=1, tile_x=9, tile_y=20), piensa)
    for _ in range(100):
        if "Bola de fuego en (9, 20)" in sale.getvalue():
            break
        time.sleep(0.02)
    texto = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", sale.getvalue())
    campo = [r[:54] for r in texto.splitlines()[:16]]
    assert campo[3][42:45] == "Mos" and campo[10][9:12] == "Cab" and campo[5][27:30] == "(X)"
    assert "Ganas de tirar: 80 %" in texto and "2:05  Bola de fuego en (9, 20)" in texto and not v.rota


def test_una_ventana_congelada_no_frena_al_bot():
    class Congelada:
        def write(self, _):
            time.sleep(60)
    v = Vista(Congelada())
    t = time.monotonic()
    for _ in range(50):
        v.mirar(estado(), N(hand_index=0, tile_x=1, tile_y=1), N())
    assert time.monotonic() - t < 1 and not v.rota


def test_un_regalo_quieto_deja_de_ser_una_tropa():
    a, quedan = Adornos(), []
    for i in range(150):                                   # 30 s: el regalo parpadea; el Caballero camina; la Lápida es un edificio
        s = estado([tropa(Units.MEGA_MINION, 0, 16)] * (i % 10 > 0) + [tropa(Units.KNIGHT, 3, i // 8)], [tropa(Units.TOMBSTONE, 9, 25)])
        a.quitar(s, i * 0.2)
        quedan.append([u.unit.name for u in s.allies + s.enemies])
    assert "mega_minion" in quedan[51] and not any("mega_minion" in q for q in quedan[110:])
    assert all("knight" in q and "tombstone" in q for q in quedan)


def test_mi_tropa_vista_tambien_como_del_rival_es_la_mia():
    d = Dobles()
    s = estado([tropa(Units.BANDIT, 14, 21)], [tropa(Units.BANDIT, 14, 22), tropa(Units.GOLEM, 4, 17)])
    d.quitar(s, 0.0)
    assert [u.unit for u in s.enemies] == [Units.GOLEM] and len(s.allies) == 1
    s = estado([], [tropa(Units.BANDIT, 13, 23)])            # la mía desaparece un instante y solo queda la "suya"
    d.quitar(s, 0.5)
    assert not s.enemies and [u.unit for u in s.allies] == [Units.BANDIT]
    s = estado([], [tropa(Units.BANDIT, 13, 23)])            # ya no hay rastro de la mía: es del rival
    d.quitar(s, 5.0)
    assert len(s.enemies) == 1 and not s.allies


def test_si_el_rival_tambien_lleva_esa_carta_no_se_la_quita():
    d = Dobles()
    for k in range(12):
        d.quitar(estado([tropa(Units.PEKKA, 5, 5)], [tropa(Units.PEKKA, 5, 28)]), k / 10)
    s = estado([tropa(Units.PEKKA, 5, 16)], [tropa(Units.PEKKA, 5, 17)])
    d.quitar(s, 2.0)
    assert len(s.enemies) == len(s.allies) == 1


def test_mi_edificio_visto_como_del_rival_sigue_siendo_mio():
    """29-12-2026: la Ballesta y la Tesla del bot, tapadas 3 s por una explosión, volvieron como del rival."""
    d = Dobles()
    d.quitar(estado([tropa(Units.TESLA, 9, 10)]), 0.0)
    s = estado([], [tropa(Units.TESLA, 9, 11)])
    d.quitar(s, 3.0)
    assert not s.enemies and [u.unit for u in s.allies] == [Units.TESLA]
    s = estado([], [tropa(Units.TESLA, 9, 21)])              # en otro sitio es la suya
    d.quitar(s, 3.2)
    assert len(s.enemies) == 1
