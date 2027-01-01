import json

from entrenamiento import visor as E


def test_cada_clase_llega_al_bot_con_un_nombre_que_conoce():
    assert E.para_el_bot("musketeer-hero") == ("musketeer", False)
    assert E.para_el_bot("bat-evolution") == ("bat", True)
    assert E.para_el_bot("bomb-tower") == ("bomb_tower", False)
    assert E.para_el_bot("princess-tower")[0] is None and E.para_el_bot("fireball")[0] is None
    assert E.para_el_bot("minion-giant") == ("balloon", True) and E.para_el_bot("ronin") == ("minipekka", False)


def test_las_marcas_de_las_fotos_llevan_medida():
    m = json.loads(E.MARCAS.read_text(encoding="utf-8"))
    marcadas = [n for f in m["fotos"].values() for n, (x, y) in f["marcas"] if 0 < x < 368 and 0 < y < 652]
    assert len(marcadas) == 355 and set(marcadas) <= set(m["medidas"])
