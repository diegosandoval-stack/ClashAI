"""Mastermind y Ss-babaaini jugando sobre nuestro espejo. Se saltan si no está bajada su carpeta."""
import numpy as np
import pytest

K = pytest.importorskip("juego.kata")
if not (K.BIBLIOTECA.exists() and (K.KATA / "weights" / "decision.json").exists()):
    pytest.skip("falta CR-Kata o compilar espejo/", allow_module_level=True)

from cerebro import features as F  # noqa: E402
from evaluacion.bots import crear  # noqa: E402
from evaluacion.comparar import MAZOS  # noqa: E402
from juego import babaaini, mastermind  # noqa: E402
from simulador.partida import Motor, jugar  # noqa: E402

hay_mastermind = pytest.mark.skipif(not (mastermind.CARPETA / "bot.py").exists(), reason="falta Mastermind")
hay_los_dos = pytest.mark.skipif(not ((mastermind.CARPETA / "bot.py").exists() and babaaini.archivo().exists()),
                                 reason="falta Mastermind o Ss-babaaini")
hay_babaaini = pytest.mark.skipif(not babaaini.archivo().exists(), reason="falta Ss-babaaini")


@pytest.mark.parametrize("cual", [pytest.param("mastermind", marks=hay_mastermind), pytest.param("babaaini", marks=hay_babaaini),
                                  pytest.param("consejo", marks=hay_los_dos)])
def test_juega_una_partida_sin_saber_su_mazo(cual):
    ellos = []

    def nuevo(mazo, reloj):
        ellos.append(crear(cual)(MAZOS["inicial"], reloj))
        return ellos[0]
    r = jugar(Motor(), [nuevo, crear("azar")], [MAZOS["hog_26"]] * 2, 5)
    assert r.ganador == 0 and r.jugadas[0] > 8 and not ellos[0].ultimo_error and not ellos[0].fallos.get("ciego")
    assert set(ellos[0].mazo) == {K.F.carta_id(c) for c in MAZOS["hog_26"]}


@hay_mastermind
def test_mastermind_sabe_la_velocidad_a_cualquier_ritmo():
    p = crear("mastermind")(MAZOS["hog_26"], lambda: 0.0)
    enc, o = p.bot.enc, np.zeros(7024, np.int32)
    o[0], o[48] = 108, 1
    o[224:224 + 14] = [7, 1, 1, 3, 9000, 20000, 0, 0, 0, 1, 1, 11, 50, -300]
    enc.prev_tick[0], enc.prev_ent_pos[0] = 100, {7: (8.9, 20.5)}
    p._velocidades(o)
    assert enc.prev_tick[0] == 103 and enc.prev_ent_pos[0] == {7: (8.95, 20.3)}


@hay_mastermind
def test_mastermind_arranca_con_una_torre_ya_caida():
    """Si el bot se enciende a mitad de partida, ya puede faltar una torre: antes fallaba en cada mirada y no tiraba nada."""
    def opina(caida):
        p = crear("mastermind")(MAZOS["hog_26"], lambda: 0.0)
        p.espejo = K.Espejo(p.k.tablas, p.mazo, None, False)
        if caida:
            p.espejo.torres(np.array([1, 0, 1, 1, 1, 1], np.float32))
        p._accion(*p.mirar())
        enc = p.bot.enc
        return [x[0].tolist() for x in (enc.tower_x, enc.tower_y, enc.tower_ent, enc.tower_lvl)]
    assert opina(True) == opina(False)


@pytest.mark.parametrize("cual, modulo, guardado", [("mastermind", mastermind, mastermind.codigo), ("babaaini", babaaini, babaaini.red)])
def test_si_falta_el_cerebro_nuevo_juega_el_de_siempre(cual, modulo, guardado, monkeypatch, tmp_path):
    monkeypatch.setattr(modulo, "CARPETA", tmp_path)
    guardado.cache_clear()
    p = K.abrir(cual, MAZOS["hog_26"])
    guardado.cache_clear()
    assert type(p) is K.PoliticaKata


@hay_los_dos
@pytest.mark.parametrize("peso, manda", [(1.0, "mastermind"), (0.0, "babaaini")])
def test_el_consejo_con_todo_el_peso_en_uno_opina_como_el(peso, manda):
    """Con peso 1 juega la partida idéntica a la de Mastermind; con peso 0 no le hace ningún caso."""
    def partida(cual):
        hechas = []
        r = jugar(Motor(), [crear(cual), crear("azar")], [MAZOS["hog_26"]] * 2, 5,
                  al_mirar=lambda s: hechas.append(s["players"][0]["elixir_milli"]) if s["tick"] < 1200 else None)
        return hechas, r
    igual = partida(f"consejo:peso={peso}")[0] == partida("mastermind")[0]
    assert igual == (manda == "mastermind")


def test_solo_apunta_mejor_los_hechizos():
    from cerebro import features as F
    from juego.consejo import es_hechizo
    assert all(es_hechizo(F.carta_id(c)) for c in ("the_log", "fireball", "arrows", "zap"))
    assert not any(es_hechizo(c) for c in (0, F.carta_id("hog_rider"), F.carta_id("cannon")))


@hay_los_dos
def test_preguntar_la_proxima_carta_no_cambia_como_juega():
    """Se deja elegida antes de tirarla: preguntarlo no puede mover ni una jugada. La primera versión sí las movía."""
    from juego.babaaini import PoliticaBabaaini
    from juego.consejo import al_nivel_de_babaaini
    dichas, iguales = [], []

    def partida(pregunta):
        hechas = []

        def nuevo(mazo, reloj):
            p = crear("consejo:futuro=-1")(mazo, reloj)
            decide, otro = p.choose, p._mirar_otro

            def choose(s):
                j = decide(s)
                if pregunta and j is None:
                    dichas.append(p.proxima(s))
                if j:
                    hechas.append((round(reloj(), 2), j))
                return j

            def mirar_otro():
                o, m = otro()
                mia = al_nivel_de_babaaini(p.ultima[0])
                mia[54] = o[54]                            # solo cuenta las veces que se mira
                iguales.append(bool((o == mia).all()))
                return o, m
            p.choose, p._mirar_otro = choose, mirar_otro
            return p
        jugar(Motor(), [nuevo, crear("azar")], [MAZOS["hog_26"]] * 2, 5)
        return hechas
    con, sin = partida(True), partida(False)
    assert con == sin and len(sin) > 8
    assert {0, 1, 2, 3} >= set(dichas) - {None} and sum(h is not None for h in dichas) > 20
    assert iguales and all(iguales) and PoliticaBabaaini.nivel == 16


def test_cuenta_los_niveles_que_lleva_el_rival():
    def partida():
        o = np.zeros(7024, np.int32)
        o[36:48], o[48], o[192:200] = 1000, 3, 11
        filas = o[224:224 + 34 * 3].reshape(-1, 34)
        filas[:, 2], filas[:, 6], filas[:, 7], filas[:, 11] = (0, 1, 1), (500, 500, -1), (500, 500, 0), (11, 11, -1)
        return o, filas
    o, filas = partida()
    babaaini.con_niveles(o, 11, 3)                          # él, tres niveles más
    assert filas[:, 11].tolist() == [11, 14, -1] and filas[:, 6].tolist() == [500, 666, -1] and filas[2, 7] == 0
    assert set(o[36:42]) == {1000} and set(o[42:48]) == {1331} and set(o[192:200]) == {11}
    o, filas = partida()
    babaaini.con_niveles(o, 16, 3)                          # no hay nivel 19: se me baja a mí
    assert filas[:2, 11].tolist() == [13, 16] and filas[1, 6] == 500 and set(o[192:200]) == {13}
    o, filas = partida()
    babaaini.con_niveles(o, 11, -3)
    assert filas[:2, 11].tolist() == [14, 11] and set(o[192:200]) == {14}


def _campo(elixir=5, rival=(), mias=(), tropa="knight"):
    from types import SimpleNamespace as N
    return N(elixir=elixir, enemies=[N(position=N(tile_y=y), unit=N(name=tropa)) for y in rival], allies=[N(position=N(tile_y=y)) for y in mias])


def _paciente():
    import random

    from juego.consejo import PoliticaConsejo
    p = object.__new__(PoliticaConsejo)
    p.t, p.mias, p.suerte = 0.0, [11, 12, 13, 14], random.Random(1)
    p.reloj = lambda: p.t
    p._suelta()
    return p


def test_con_prisa_tira_ya_y_con_calma_aguanta_la_carta():
    from juego import consejo as C
    p, vistos = _paciente(), set()
    for _ in range(50):
        p._suelta()
        calma, pelea = p._espera(_campo()), p._espera(_campo(rival=[20]))
        assert C.CON_CALMA[0] <= calma <= C.CON_CALMA[1] and C.EN_BATALLA[0] <= pelea <= C.EN_BATALLA[1]
        vistos.add(round(calma, 1))
    assert len(vistos) > 10                                # no siempre el mismo tiempo
    assert p._espera(_campo(mias=[20])) <= C.EN_BATALLA[1] < p._espera(_campo(rival=[30]))
    assert p._espera(_campo(rival=[12])) == p._espera(_campo(elixir=9)) == 0
    assert p._espera(_campo(rival=[18], tropa="x_bow")) == 0 < p._espera(_campo(rival=[18]))      # la Ballesta ya pega desde el otro lado


def test_aguanta_solo_la_elegida_y_nunca_se_queda_parado():
    p = _paciente()
    p.ver = _campo()

    def puede(t, **k):
        p.t, m = t, np.ones(2307, np.uint8)
        p.ver = _campo(**k)
        p._aguanta(m)
        return [bool(c.any()) for c in m[1:2305].reshape(4, 576)]
    p.azar_espera = 1.0                                    # 5 segundos
    assert puede(0) == [False] * 4
    p.sujeta = 12, 1.0
    assert puede(4) == [False] * 4 and puede(4, rival=[10]) == [True] * 4      # en cuanto hay peligro, lo que haga falta
    assert puede(6.1) == [False, True, False, False]
    p.sujeta = None
    assert puede(7.1) == [True] * 4                        # no se pudo elegir ninguna: no espera más


def test_si_el_reloj_retrocede_mastermind_no_olvida_la_partida():
    """29-12-2026, en el último segundo de cada partida: «missing initial tower levels»."""
    from types import SimpleNamespace as N

    from juego.mastermind import PoliticaMastermind
    p = object.__new__(PoliticaMastermind)
    enc = N(prev_tick=np.array([3580]), prev_ent_pos=[{7: (1.0, 2.0)}])
    p.bot, o = N(enc=enc), np.zeros(7024, np.int32)
    o[0] = 3560
    p._velocidades(o)
    assert enc.prev_tick[0] <= 3560                        # su código solo empieza de cero si la mirada es anterior a esta


@hay_los_dos
def test_se_pueden_apagar_nuestras_reglas_para_medirlas():
    con, sin = (crear("consejo:futuro=-1" + r)(MAZOS["hog_26"], lambda: 0.0) for r in ("", ",sin_suelo,sin_remate,sin_prorroga"))
    assert not con.suelo.sirve("the_log", 5, 10) and sin.suelo.sirve("the_log", 5, 10)
    assert con.prorroga and not sin.prorroga and con.futuro == sin.futuro == -1
    sin._nueva_partida()                                   # siguen apagadas en la siguiente partida
    assert sin.suelo.sirve("the_log", 5, 10) and sin.remate.elegir(None, 0.0) is None


@hay_los_dos
def test_prisa_anima_a_tirar_solo_si_hay_que_defender(monkeypatch):
    from types import SimpleNamespace as N

    from juego import consejo
    p = crear("consejo:futuro=-1,prisa=2,calma=0.3")(MAZOS["hog_26"], lambda: 0.0)
    assert (p.prisa, p.calma) == (2.0, 0.3)
    vistos = []
    falso = N(_draw_masked=lambda z, *a: vistos.append(np.array(z)) or 0)
    monkeypatch.setattr(consejo, "codigo", lambda: falso)
    monkeypatch.setattr(consejo.PoliticaMastermind, "_accion", lambda *a: falso._draw_masked(np.zeros(2), None, 1.0, 1.0, None))
    monkeypatch.setattr(p, "_mirar_otro", lambda: (None, None))
    p.mias = [1, 2, 3, 4]
    p.otra = lambda o, m: (np.log([0.5, 0.125, 0.125, 0.125, 0.125]), np.zeros((4, 576)))
    for y in (20, 10):
        p.ver = N(enemies=[N(position=N(tile_y=y))])
        p._decide(np.zeros(7024, np.int32), np.ones(2307, np.uint8))
    assert vistos[1][1] - vistos[0][1] == 2.0 and vistos[1][0] == vistos[0][0]


@hay_los_dos
def test_con_el_elixir_lleno_no_se_queda_mirando(monkeypatch):
    """29-12-2026: 48 segundos con 10 de elixir y las cuatro cartas listas, y sin tirar nada."""
    from types import SimpleNamespace as N

    from juego import consejo
    p = crear("consejo:futuro=-1")(MAZOS["hog_26"], lambda: 0.0)
    vistos = []
    falso = N(_draw_masked=lambda z, *a: vistos.append(np.array(z)) or 0)
    monkeypatch.setattr(consejo, "codigo", lambda: falso)
    monkeypatch.setattr(consejo.PoliticaMastermind, "_accion", lambda *a: falso._draw_masked(np.zeros(2), None, 1.0, 1.0, None))
    monkeypatch.setattr(consejo.PoliticaMastermind, "_elegir", lambda self, *a: self._decide(np.zeros(7024, np.int32), np.ones(2307, np.uint8)))
    monkeypatch.setattr(p, "_mirar_otro", lambda: (None, None))
    p.mias = [1, 2, 3, 4]
    p.otra = lambda o, m: (np.log([0.9996, 1e-4, 1e-4, 1e-4, 1e-4]), np.zeros((4, 576)))      # no quiere tirar nada

    def quiere(tick, elixir):
        p._elegir(N(elixir=elixir, enemies=[]), None, tick)
        return vistos[-1][1] > vistos[-1][0]
    T = consejo.ATASCO
    assert not quiere(100, 10) and not quiere(100 + T - 5, 10) and quiere(100 + T, 10)
    assert not quiere(110 + T, 9) and not quiere(120 + T, 10)      # tiró algo: vuelve a contar
    assert not quiere(5, 10)                               # otra partida


@hay_los_dos
def test_el_consejo_prueba_las_jugadas_antes_de_tirar(monkeypatch):
    """Apagado en el PC (``PIENSA_CONSEJO``): no gana más. Pero si se enciende, tiene que funcionar."""
    assert not K.abrir("consejo", MAZOS["hog_26"], piensa=4).piensa
    monkeypatch.setattr(K, "PIENSA_CONSEJO", True)
    if not K.VALORADOR.exists():
        pytest.skip("falta la red que valora la partida")
    ellos = []

    def nuevo(mazo, reloj):
        ellos.append(K.abrir("consejo", mazo, piensa=4, reloj=reloj, futuro=-1))
        return ellos[0]
    r = jugar(Motor(), [nuevo, crear("azar")], [MAZOS["hog_26"]] * 2, 5)
    p = ellos[0]
    assert type(p).__name__ == "PoliticaConsejo" and p.pensadas > 5 and p.cambiadas and not p.fallos.get("pensar")
    assert r.ganador == 0


def test_la_media_de_dos_redes_iguales_es_la_misma():
    from juego.consejo import PoliticaConsejo
    p, c = np.log([0.3, 0.4, 0.2, 0.05, 0.05]), np.log(np.random.default_rng(1).dirichlet(np.ones(576), 4))
    primero, casillas = PoliticaConsejo._media([(p, c), (p, c)])
    assert np.isclose(primero[0], p[0]) and np.allclose(np.diff(primero[1:]), np.diff(p[1:]))
    assert np.allclose(casillas, c - c.max(1, keepdims=True))


def test_probar_una_jugada_no_toca_el_espejo_y_cuenta_lo_mismo_que_cr_kata():
    from juego.babaaini import idioma
    from juego.kata import Espejo
    if not K.BIBLIOTECA.exists():
        pytest.skip("falta compilar el espejo")
    e = Espejo(K.kata().tablas, [27, 7, 3, 1, 9, 11, 14, 24], None, False)
    e.avanza_hasta(200)
    antes = [x.copy() for x in e.ver()]
    jugadas = np.array([[1, 18 * 10 + 5, 90], [2, 18 * 8 + 12, 90], [0, 0, 90]], np.int32)
    viejo, estado = e.expand(jugadas)
    w, o, m, sigue = e.prueba(jugadas, idioma().punteros, 16, 1.6)
    assert (estado == sigue).all() and (viejo == w).all()
    assert len({x.tobytes() for x in o}) == 3 and m.any()
    assert all((x == y).all() for x, y in zip(antes, e.ver()))


@pytest.mark.parametrize("roto, queda", [(("juego.consejo",), "PoliticaMastermind"), (("juego.consejo", "juego.mastermind"), "PoliticaKata")])
def test_si_un_cerebro_no_abre_juega_el_siguiente(monkeypatch, roto, queda):
    import importlib
    import types
    de_verdad = importlib.import_module
    monkeypatch.setattr(K, "PoliticaKata", type("PoliticaKata", (), {"__init__": lambda self, *a, **k: None}))
    falso = types.SimpleNamespace(PoliticaMastermind=type("PoliticaMastermind", (), {"__init__": lambda self, *a, **k: None}))

    def importa(nombre, *a):
        if nombre in roto:
            raise RuntimeError("no se pudo bajar")
        return falso if nombre == "juego.mastermind" else de_verdad(nombre, *a)
    monkeypatch.setattr(K.importlib, "import_module", importa)
    assert type(K.abrir("consejo", MAZOS["hog_26"], piensa=8, limite=0.35, futuro=-1)).__name__ == queda


def test_no_ataca_por_un_lado_si_le_entran_por_el_otro():
    """29-12-2026, 142010 a 2:04: cinco duendes por la izquierda y los Puercos a la derecha; 1.760 de torre perdidos."""
    from types import SimpleNamespace as N

    from clashroyalebuildabot.game.units import Position, UnitDetection, Units
    from juego.consejo import PoliticaConsejo
    p = object.__new__(PoliticaConsejo)
    p.foco, p.apartadas = 4.0, 0
    p.mias = [F.carta_id(n) for n in ("royal_hogs", "skeletons", "fireball", "minipekka")]

    def celdas(elixir, *rivales):
        p.ver = N(enemies=[UnitDetection(u, Position(0.9, x, y)) for u, x, y in rivales])
        o, m = np.zeros(7024, np.int32), np.ones(2307, np.uint8)
        o[2], o[11:15] = elixir * 10000, (5, 1, 4, 4)
        p._enfoca(o, m)
        return m[1:2305].reshape(4, 32, 18)
    c = celdas(8, (Units.KNIGHT, 3, 10))
    assert not c[0, 11:, 10:].any() and c[0, :11].all() and c[0, 11:, :10].all()      # los Puercos: solo atrás o por donde entra
    assert c[1].all() and c[2].all()                                                 # los Esqueletos dejan elixir; los hechizos, siempre
    assert celdas(10, (Units.KNIGHT, 3, 10))[0].all()                                  # le queda para defender
    assert celdas(8, (Units.KNIGHT, 3, 22))[0].all() and celdas(8, (Units.SKELETON, 3, 10))[0].all()


def test_adelantar_el_espejo_para_pensar_no_deja_huella():
    from juego.babaaini import idioma
    from juego.kata import Espejo, _p, _PI
    if not K.BIBLIOTECA.exists():
        pytest.skip("falta compilar el espejo")
    a, b = (Espejo(K.kata().tablas, [27, 7, 3, 1, 9, 11, 14, 24], None, False) for _ in range(2))

    def mirada(e):
        o, m, h = np.zeros(7024, np.int32), np.zeros(2307, np.uint8), np.zeros(4, np.int32)
        e.lib.espejo_v4(e.ptr, idioma().punteros, 11, 1.0, 4, _p(o, _PI), m.ctypes.data, _p(h, _PI))
        return o.tobytes() + m.tobytes() + h.tobytes()
    jugada = np.array([[1, 18 * 10 + 5, 35], [2, 18 * 8 + 12, 35]], np.int32)
    for paso in range(40):
        for e in (a, b):
            e.avanza_hasta(120 + 5 * paso)
            if paso % 8 == 3:
                e.sale([5, 8, 12][paso // 8 % 3], 4 + paso % 9, 20, 0, False, 3)
        antes = b.tick
        with b.dentro(6):
            assert b.tick == antes + 6 and (b.expand(jugada)[1] == 0).all()
        assert b.tick == antes and mirada(a) == mirada(b)


def test_el_tercer_cerebro_es_opcional(monkeypatch, tmp_path):
    from juego import consejo, cryptonite
    monkeypatch.setattr(cryptonite, "CARPETA", tmp_path)
    assert consejo.PoliticaConsejo._otras(None) == ()
    (tmp_path / "CRYPtonite-v0.6.onnx").write_bytes(b"roto")
    cryptonite.red.cache_clear()                           # otra prueba pudo abrir ya la buena
    assert consejo.PoliticaConsejo._otras(None) == ()


def test_si_el_tercero_falla_o_va_lento_siguen_los_otros(monkeypatch):
    import concurrent.futures
    import time

    from juego import consejo
    p = consejo.PoliticaConsejo.__new__(consejo.PoliticaConsejo)
    p.otra, p.hilo, p.vigila = (lambda o, m: "dos"), concurrent.futures.ThreadPoolExecutor(1), True
    p.mas = (lambda o, m: "tres",)
    assert p._voces(0, 0) == ["dos", "tres"] and p.mas
    monkeypatch.setattr(consejo, "LENTO", 0.001)
    p.mas = (lambda o, m: time.sleep(0.003) or "tres",)
    assert [len(p._voces(0, 0)) for _ in range(14)] == [2] * 12 + [1] * 2
    p.mas = (lambda o, m: 1 / 0,)
    assert p._voces(0, 0) == ["dos"] and not p.mas
    monkeypatch.setattr(consejo, "ATASCADA", 0.01)
    p.mas = (lambda o, m: time.sleep(0.2),)
    assert p._voces(0, 0) == ["dos"] and not p.mas


def test_las_redes_del_consejo_no_piensan_a_la_vez():
    """El 31-12-2026, a la vez, a veces se quedaban las dos paradas y el bot con ellas."""
    import concurrent.futures
    import time

    from juego import consejo
    dentro, juntas = [], []

    def red(nombre):
        def voz(o, m):
            dentro.append(nombre)
            time.sleep(0.01)
            juntas.append(len(dentro))
            dentro.remove(nombre)
            return nombre
        return voz

    p = consejo.PoliticaConsejo.__new__(consejo.PoliticaConsejo)
    p.otra, p.hilo, p.vigila, p.mas = red("dos"), concurrent.futures.ThreadPoolExecutor(1), True, (red("tres"),)
    assert p._voces(0, 0) == ["dos", "tres"] and juntas == [1, 1]


def test_bajar_el_tercero_no_para_al_bot(monkeypatch, tmp_path):
    from juego import comprobar, cryptonite
    monkeypatch.setattr(cryptonite, "CARPETA", tmp_path / "cryptonite")
    assert not comprobar.baja_tercero("file:///no/existe", "0", 0.1)
    buena = tmp_path / "red"
    buena.write_bytes(b"una red")
    assert comprobar.baja_tercero(buena.as_uri(), comprobar.huella(buena), 0.1) and cryptonite.archivo().read_bytes() == b"una red"
