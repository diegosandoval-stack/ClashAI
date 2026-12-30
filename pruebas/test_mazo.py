"""Saber qué cartas tiene en la mano, sea cual sea el mazo."""
from pathlib import Path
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
    m.embed = lambda fotos: np.stack([huellas.get(f, np.zeros(len(huellas["knight"]))) for f in m.cartas[-len(fotos):]])      # cinco huecos, o los cuatro de la mano en grande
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
    m.embed = lambda fotos: np.stack([{**huellas, **heroes}[f] for f in m.cartas[-len(fotos):]])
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


def test_lee_las_cartas_que_se_dibujan_mas_grandes():
    """29-12-2026: los héroes y las evoluciones listas para salir no se leían con el recorte de una carta normal."""
    m, huellas = mano_libre([]), M.art_embeddings()
    grandes, normales = ["mega_knight_ev1", "fireball", "sparky", "tesla"], ["zap", "nada", "fireball", "sparky", "tesla"]
    m.embed = lambda fotos: np.stack([huellas.get(f, np.zeros(len(huellas["knight"]))) for f in (grandes if len(fotos) == 4 else normales)])
    for _ in range(2):
        leidas, listas = m.run(np.zeros((652, 368, 3), np.uint8))
    assert [c.name for c in leidas] == ["zap", "mega_knight", "fireball", "sparky", "tesla"] and listas == [0, 1, 2, 3]


def test_la_carta_dudosa_solo_puede_ser_una_de_las_mias_que_falten():
    """El Megacaballero evolucionado en gris se parece a medias a su dibujo: con las ocho sabidas basta, y así no se queda 40 s sin poder tirarlo."""
    m, huellas = mano_libre([]), M.art_embeddings()
    a = huellas["mega_knight_ev1"]
    otra = np.random.default_rng(0).normal(size=len(a))
    otra -= a * (otra @ a)
    rara = 0.5 * a + 0.75 ** 0.5 * otra / np.linalg.norm(otra)      # a 0,5 de su dibujo
    huellas = {**huellas, "rara": rara}
    m.embed = lambda fotos: np.stack([huellas[f] for f in m.cartas[-len(fotos):]])
    mano = ["zap", "rara", "fireball", "sparky", "tesla"]
    assert mira(m, *mano)[0][1] is None                    # sin saber el mazo no se adivina
    mazo = ["mega_knight", "zap", "fireball", "sparky", "tesla", "knight", "bats", "miner"]
    m.conocidas = [getattr(Cards, n.upper()) for n in mazo]
    assert mira(m, *mano)[0][1] == "mega_knight"
    m.reset()
    m.conocidas = [getattr(Cards, n.upper()) for n in mazo]
    assert mira(m, "zap", "rara", "mega_knight", "sparky", "tesla")[0][1] is None      # ya está en otro hueco


def test_sabidas_las_ocho_una_carta_mal_leida_no_borra_el_mazo():
    """29-12-2026: unos Rompemuros leídos segundo y medio le hicieron olvidar las ocho cartas a un minuto del final."""
    avisos, hora = [], [0.0]
    m = mano_libre(avisos)
    m.reloj = lambda: hora[0]

    def durante(segundos, *mano):
        for _ in range(round(segundos * 10)):
            hora[0] += 0.1
            leidas, _ = mira(m, "blank", *mano)
        return leidas[1:]
    durante(0.3, "royal_hogs", "the_log", "skeleton_barrel", "dart_goblin")
    durante(1.5, "goblin_barrel", "royal_ghost", "cannon", "goblin_gang")
    assert len(avisos[-1]) == 8
    antes = avisos[-1]
    assert durante(2.0, "wall_breakers", "royal_ghost", "cannon", "goblin_gang") == [None, "royal_ghost", "cannon", "goblin_gang"]
    assert avisos[-1] == antes and durante(0.3, "goblin_barrel", "royal_ghost", "cannon", "goblin_gang")[0] == "goblin_barrel"
    assert durante(5.0, "wall_breakers", "royal_ghost", "cannon", "goblin_gang")[0] == "wall_breakers"      # si no se va, el mazo es otro


def test_el_brillo_de_la_evolucion_no_le_quita_la_carta_de_la_mano():
    """29-12-2026: el Megacaballero parpadeaba y se leía como Príncipe oscuro; el bot acabó dos partidas sin poder tirarlo."""
    m, huellas, hora = mano_libre([]), M.art_embeddings(), [0.0]
    m.reloj = lambda: hora[0]
    a = huellas["mega_knight_ev1"]
    otra = np.random.default_rng(0).normal(size=len(a))
    otra -= a * (otra @ a)
    huellas = {**huellas, "brillo": 0.36 * a + (1 - 0.36 ** 2) ** 0.5 * otra / np.linalg.norm(otra)}      # a 0,64 de su dibujo
    m.embed = lambda fotos: np.stack([huellas[f] for f in m.cartas[-len(fotos):]])
    m.conocidas = [getattr(Cards, n.upper()) for n in ("mega_knight", "zap", "fireball", "sparky", "tesla", "knight", "bats", "miner")]

    def lee(carta, segundos=0.1):
        hora[0] += segundos
        return mira(m, "zap", carta, "fireball", "sparky", "tesla")[0][1]
    assert lee("brillo") is None                           # sin haberla visto ahí, no se adivina
    ajena = huellas["dark_prince"]
    ajena = ajena - a * (ajena @ a)
    mezcla = 0.55 * a + 0.45 * ajena / np.linalg.norm(ajena) + 0.7 * otra / np.linalg.norm(otra)
    huellas["principe"] = mezcla / np.linalg.norm(mezcla)      # entra ya brillando: se parece más al Príncipe
    d = 1 - huellas["principe"] @ huellas["dark_prince"]
    assert M.CLARA < d < 1 - 0.55 and lee("principe") == "mega_knight" and lee("dark_prince") is None and lee("blank") is None
    assert lee("mega_knight_ev1") == "mega_knight" and lee("brillo") == "mega_knight" and lee("brillo", 5.0) == "mega_knight"
    assert lee("blank") is None and lee("brillo") is None      # se tiró: ya no es ella
    assert lee("mega_knight_ev1") == "mega_knight" and lee("knight") == "knight" and lee("brillo") is None


def test_lee_el_caballero_heroe_con_su_marco_dorado():
    """30-12-2026: con su dibujo oficial se parecía tanto al Golem de elixir que no se leía y el hueco quedó parado toda la partida."""
    from PIL import Image
    carta = np.array(Image.open(Path(__file__).parent / "fotos" / "caballero_heroe.png").convert("RGB"))
    m, foto = M.ManoLibre(), np.zeros((652, 368, 3), np.uint8)
    x0, y0, x1, y1 = M.CARD_BOXES[4]
    foto[y0:y1, x0:x1] = carta
    for _ in range(2):
        leidas, listas = m.run(foto)
    assert leidas[4] is Cards.KNIGHT and 3 in listas
