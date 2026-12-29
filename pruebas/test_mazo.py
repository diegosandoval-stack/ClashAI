"""Saber qué cartas tiene en la mano, sea cual sea el mazo."""
from types import SimpleNamespace

import numpy as np
from clashroyalebuildabot.game.cards import Cards

import juego.mazo as M

ESCRITO = ["knight", "archers_ev1", "minions", "musketeer_hero", "giant", "minipekka", "fireball", "arrows"]


def mano_libre(avisos):
    hora = iter(range(10**6))                              # un segundo por mirada
    m = M.ManoLibre(avisos.append, lambda: float(next(hora)))
    m._is_coloured = lambda foto: True
    huellas = M.art_embeddings()
    m.embed = lambda fotos: np.stack([huellas.get(f, np.zeros(len(huellas["knight"]))) for f in m.cartas])
    return m


def mira(m, *cartas):
    m.cartas = cartas
    leidas, listas = m.run(np.zeros((652, 368, 3), np.uint8))
    return [c and c.name for c in leidas], listas


def test_aprende_las_cartas_segun_pasan_y_una_rara_no_se_confunde():
    avisos = []
    m = mano_libre(avisos)
    mira(m, "zap", "sparky", "goblin_gang", "carta_rara", "tesla")
    leidas, listas = mira(m, "zap", "sparky", "goblin_gang", "carta_rara", "tesla")
    assert leidas == ["zap", "sparky", "goblin_gang", None, "tesla"] and listas == [0, 1, 3]
    assert [c.name for c in avisos[-1]] == ["sparky", "goblin_gang", "tesla"]


def test_lee_los_heroes_que_el_framework_no_conoce(monkeypatch):
    """292 de 400 mazos de liga alta llevan alguno; antes ese hueco se quedaba sin leer y la carta no salía nunca."""
    m = mano_libre([])
    with np.load(M.EXTRA) as d:
        heroes = {n: v for n, v in zip(d["names"].tolist(), d["vectors"]) if n.endswith("_hero") or n == "giant_ev1"}
    huellas = M.art_embeddings()
    monkeypatch.setattr(M, "art_embeddings", lambda: {**huellas, **heroes})
    m.embed = lambda fotos: np.stack([{**huellas, **heroes}[f] for f in m.cartas])
    for nombre in heroes:
        m.reset()
        for _ in range(2):
            leidas, listas = mira(m, "zap", nombre, "cannon_ev1", "tesla", "bats")
        assert leidas == ["zap", nombre.rsplit("_", 1)[0], "cannon", "tesla", "bats"] and listas == [0, 1, 2, 3]
    assert len(heroes) >= 19


def test_otra_partida_con_otro_mazo_empieza_de_cero():
    avisos = []
    m = mano_libre(avisos)
    for mano in (["sparky", "goblin_gang", "tesla", "zap"], ["knight", "arrows", "giant", "witch"], ["golem", "bats", "miner", "poison"]):
        for _ in range(2):
            leidas, _ = mira(m, "blank", *mano)
        assert leidas[1:] == mano
    assert [c.name for c in avisos[-1]] == ["golem", "bats", "miner", "poison"]
    m.reset()
    assert avisos[-1] == []


def test_una_carta_que_solo_asoma_al_moverse_no_entra_en_el_mazo():
    """28-12-2026: un Gólem de hielo leído un instante ocupó el sitio de las Arqueras y no volvieron a salir."""
    avisos, hora = [], [0.0]
    m = mano_libre(avisos)
    m.reloj = lambda: hora[0]

    def durante(segundos, *mano):
        for _ in range(round(segundos * 10)):
            hora[0] += 0.1
            leidas, _ = mira(m, "blank", *mano)
        return leidas[1:]
    assert durante(0.3, "musketeer", "arrows", "giant", "knight") == ["musketeer", "arrows", "giant", "knight"]
    assert durante(0.7, "ice_golem", "arrows", "giant", "knight")[0] is None
    assert durante(0.7, "archers", "arrows", "giant", "knight")[0] is None
    assert durante(0.6, "archers", "arrows", "giant", "knight")[0] == "archers"
    assert [c.name for c in avisos[-1]] == ["musketeer", "arrows", "giant", "knight", "archers"]


def test_se_guarda_en_el_pc_y_manda_sobre_los_ajustes(tmp_path):
    f = tmp_path / "mazo_visto.json"
    assert M.guardado(ESCRITO, f) == ESCRITO
    nuevo = ["cannon" if c == "giant" else c for c in ESCRITO]
    M.guardar(nuevo, f)
    assert M.guardado(ESCRITO, f) == nuevo
    for roto in ('["knight"]', "{", '{"a": 1}', '["no_existe", 1, 2, 3, 4, 5, 6, 7]'):
        f.write_text(roto)
        assert M.guardado(ESCRITO, f) == ESCRITO


def test_el_motor_apunta_el_mazo_nuevo_y_no_pierde_las_evoluciones(monkeypatch):
    from juego.motor import Motor
    guardados = []
    monkeypatch.setattr(M, "guardar", guardados.append)
    motor = Motor(ESCRITO, "x")
    cartas = [Cards.CANNON if c is Cards.GIANT else c for c in (getattr(Cards, n.upper()) for n in motor.mazo)]
    motor._sabe(cartas[:5])
    assert guardados == [] and "cannon" in motor.resumen()
    motor._sabe(cartas)
    assert set(guardados[0]) == {*ESCRITO, "cannon"} - {"giant"}


def test_un_toque_no_se_da_por_bueno_por_leer_mal_un_elixir():
    """Tocar otra vez antes de tiempo tira la carta que ha ocupado el hueco."""
    from juego.motor import clase_tirada
    t = clase_tirada()(Cards.GIANT, 1, 3, 3, 9, 0.0, 2.5)
    estado = lambda elixir, carta: SimpleNamespace(elixir=elixir, cards=[None, None, carta, None, None])  # noqa: E731
    assert not t.landed(estado(8, Cards.GIANT)) and not t.landed(estado(8, None))
    assert t.landed(estado(5, Cards.GIANT)) and t.landed(estado(9, Cards.ZAP))


def test_la_siguiente_solo_puede_ser_una_de_mis_ocho():
    """En una amistosa real leyó Valquiria y Mago eléctrico como carta siguiente, que no estaban en el mazo."""
    import numpy as np

    from juego.mazo import ManoLibre
    libre = ManoLibre()
    todas = [c for c in libre.cards if c]
    libre.embed = lambda fotos: fotos                      # en vez de fotos, el dibujo exacto de una carta en los cinco huecos
    otra = np.repeat(libre.art_vectors[:1], 5, axis=0)
    duena = libre.cards[libre.art_owners[0]]
    n = libre.cards.index(duena)
    assert libre._match_costs(otra)[0, n] < 0.1
    libre.conocidas = [c for c in todas if c is not duena][:8]
    costes = libre._match_costs(otra)
    assert costes[0, n] == 9.0 and costes[1, n] < 0.1      # en la mano sí: puede ser otra partida con otro mazo


def test_reconoce_la_carta_elegida_aunque_este_levantada():
    """En el TCL sube 10 píxeles, se leía como hueco vacío y el bot no podía tirarla."""
    m, huellas, cartas = mano_libre([]), M.art_embeddings(), ["zap", "fireball", "goblin_gang", "sparky", "tesla"]
    def huella(foto):                                      # un recorte de un solo color es su carta; mezclado, ninguna
        v = np.unique(foto)
        return huellas[cartas[v[0] - 1]] if len(v) == 1 and v[0] else np.zeros(len(huellas["knight"]))
    m.embed = lambda fotos: np.stack([huella(f) for f in fotos])
    foto = np.zeros((652, 368, 3), np.uint8)
    for i, (x0, y0, x1, y1) in enumerate(M.CARD_BOXES):
        sube = M.SUBE if i == 1 else 0
        foto[y0 - sube:y1 - sube, x0:x1] = i + 1
    def lee(elegida):
        m.elegida = elegida
        return [c and c.name for c in [m.run(foto) for _ in range(3)][-1][0]][1:]
    assert lee(None) == [None, "goblin_gang", "sparky", "tesla"]
    assert lee(0) == ["fireball", "goblin_gang", "sparky", "tesla"]
    assert lee(2) == [None, "goblin_gang", "sparky", "tesla"]          # si no llegó a levantarse, se lee donde está
