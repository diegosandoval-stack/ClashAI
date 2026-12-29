"""Rematar con un hechizo una torre casi caída."""
from types import SimpleNamespace as N

from clashroyalebuildabot.game.cards import Cards

from juego.remate import Remate, quita

MANO = [None, Cards.GIANT, Cards.FIREBALL, Cards.ARROWS, Cards.KNIGHT]


def estado(rey=3000, izq=2000, der=2000, nivel=4, elixir=5, listas=(0, 1, 2, 3), enemigos=(), extra=False, mano=MANO):
    return N(towers=N(enemy_king=N(hp=rey), left_enemy_princess=N(hp=izq), right_enemy_princess=N(hp=der), ally_king=N(level=nivel)),
             cards=mano, ready=list(listas), elixir=elixir, timer=N(overtime=extra), enemies=[N(position=N(tile_x=14, tile_y=y)) for y in enemigos])


def test_lo_que_quita_coincide_con_lo_visto():
    assert quita("fireball", 5) == 90 and abs(quita("fireball", 11) - 162) < 8       # vistos en el celular: 91 y 162
    assert quita("knight", 5) == 0 and quita("earthquake", 11) == 0


def test_remata_al_rey_aunque_lo_ataquen():
    """0:21 del 29-12-2026: rey a 76, torres de nivel 4 y la Bola de fuego en la mano."""
    assert Remate().elegir(estado(rey=76, enemigos=[8]), 0) == (1, 9, 28)
    assert Remate().elegir(estado(rey=40), 0)[0] == 2                                # con las Flechas basta
    assert Remate().elegir(estado(rey=400), 0) is None
    assert Remate().elegir(estado(rey=float("inf")), 0) is None


def test_sin_elixir_o_sin_hechizo_no_hace_nada():
    assert Remate().elegir(estado(rey=76, elixir=3, listas=(2, 3)), 0) is None
    assert Remate().elegir(estado(rey=76, mano=[None, Cards.GIANT, None, Cards.KNIGHT, Cards.EARTHQUAKE]), 0) is None


def test_la_torre_lateral_espera_a_que_haya_calma():
    r = Remate()
    assert r.elegir(estado(izq=80), 0) is None and r.elegir(estado(izq=80, enemigos=[10]), 2) is None
    assert r.elegir(estado(izq=80), 2.4) is None and r.elegir(estado(izq=80), 2.6) == (1, 3, 25)      # quizá la acabe una tropa
    assert Remate().elegir(estado(der=80, extra=True), 0) == (1, 14, 25)             # en la prórroga gana la partida


def test_no_insiste_si_no_cae():
    r = Remate()
    tiros = [t for t in range(60) if r.elegir(estado(rey=76), t)]
    assert tiros == [0, 4]


def test_el_simulador_dice_mi_nivel():
    """Sin él la regla no actúa, y al medirla se compararían dos bots iguales."""
    import pytest
    pytest.importorskip("royalesim")
    from evaluacion.bots import crear
    from evaluacion.comparar import MAZOS
    from simulador.partida import Motor, jugar
    niveles = set()

    def nuevo(mazo, reloj):
        p = crear("azar")(mazo, reloj)
        decide = p.choose

        def choose(s):
            niveles.add(s.towers.ally_king.level)
            return decide(s)
        p.choose = choose
        return p
    jugar(Motor(), [nuevo, crear("azar")], [MAZOS["hog_26"]] * 2, 5)
    assert niveles == {11}


def test_un_hechizo_barato_remata_aunque_ataquen():
    """1:08 del 29-12-2026: torre a 32, la Descarga en la mano, y la gastó en defender."""
    mano = [None, Cards.BANDIT, Cards.ELECTRO_WIZARD, Cards.PEKKA, Cards.ZAP]
    r = Remate()
    assert r.elegir(estado(der=32, nivel=11, mano=mano, enemigos=[9]), 0) is None                       # espera la calma: puede caer sola
    assert r.elegir(estado(der=32, nivel=11, mano=mano, enemigos=[9]), 2) == (3, 14, 25)


def test_en_la_prorroga_saca_y_tira_el_veneno():
    """1:08 del 29-12-2026: torre a 12, el Veneno como carta siguiente y hasta 9 de elixir; perdió."""
    mano = [Cards.POISON, Cards.MINIONS, Cards.PEKKA, Cards.ELECTRO_WIZARD, Cards.BATTLE_RAM]
    r = Remate()
    assert r.elegir(estado(izq=12, nivel=11, elixir=6, mano=mano, enemigos=[17], extra=True), 0) == (0, 13, 8)      # la más barata, donde vienen
    mano = [Cards.BANDIT, Cards.POISON, *mano[2:]]
    assert r.elegir(estado(izq=12, nivel=11, elixir=3, listas=(), mano=mano, extra=True), 1) is None and r.guarda   # espera el elixir
    assert r.elegir(estado(izq=12, nivel=11, elixir=4, listas=(0,), mano=mano, extra=True), 2) == (0, 3, 25) and not r.guarda
    assert Remate().elegir(estado(izq=12, nivel=11, elixir=6, mano=[Cards.POISON, *mano[2:], Cards.GIANT]), 0) is None   # sin prórroga no decide


def test_sabe_que_carta_viene_sin_ver_la_foto():
    mazo = [Cards.MINIONS, Cards.PEKKA, Cards.ELECTRO_WIZARD, Cards.BATTLE_RAM, Cards.POISON, Cards.ZAP, Cards.BANDIT, Cards.DARK_PRINCE]
    r, mano, cola, t = Remate(), mazo[:4], mazo[4:], 0
    for _ in range(8):
        for _ in range(4):
            viene = r.siguiente(estado(mano=[None, *mano]), t)
            t += 0.5
        cola.append(mano.pop(0))
        mano.append(cola.pop(0))
    assert viene.name == mano[-1].name
