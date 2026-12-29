import numpy as np

from cerebro import features as F
from entrenamiento.imitar import importancia


def test_cuentan_mas_los_mazos_parecidos_y_defender():
    mio = ["mega_knight", "royal_hogs", "zappies", "fireball", "skeletons"]
    mazo = np.array([[F.carta_id(c) for c in mio + ["the_log", "zap", "knight"]], [F.carta_id("the_log")] * 8, [F.carta_id("the_log")] * 8])
    tropas = np.zeros((3, 32, 4), np.uint8)
    tropas[1, 0], tropas[2, 0] = (5, 0, 4, 10), (5, 1, 4, 10)      # del rival en mi lado, y una mía
    assert importancia({"mazo": mazo, "tropas": tropas}, mio).tolist() == [10.0, 1.5, 1.0]
