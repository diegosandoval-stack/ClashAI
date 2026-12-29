"""Con una tropa elegida, el juego tiñe de rojo el suelo del rival: se quita, y las tropas se quedan como están."""
import numpy as np

from juego.suelo import FOTOS, Suelo, ZONA


def campo():
    f = np.zeros((652, 368, 3), np.uint8)
    f[:] = 160, 185, 80
    f[(np.add.outer(np.arange(652) // 13, np.arange(368) // 17) % 2) == 1] = 135, 160, 60
    f[100:140, 60:110] = 90, 90, 95                        # una torre
    return f


def con_rojo(f, tropa=None):
    """Los números del TCL (29-12-2026). La torre y las tropas no se tiñen."""
    r = f.copy()
    z = r[ZONA]
    z[:] = np.clip(z * [0.96, 0.687, 0.555] + [36, 2, 10], 0, 255)
    r[100:140, 60:110] = f[100:140, 60:110]
    if tropa:
        r[tropa] = 70, 90, 170
    return r


def preparado():
    reloj = [0.0]
    s = Suelo(lambda: reloj[0])
    for _ in range(FOTOS):
        s.recuerda(campo())
        reloj[0] += 1.1
    return s, reloj


def test_quita_el_rojo_y_deja_la_tropa():
    s, _ = preparado()
    tropa = slice(200, 220), slice(150, 170)
    sucia = con_rojo(campo(), tropa)
    copia, bien = sucia.copy(), campo()
    bien[tropa] = 70, 90, 170
    limpia = s.limpia(sucia, True)
    assert np.abs(limpia.astype(int) - bien).max() < 30 and np.array_equal(sucia, copia)
    assert (np.abs(limpia.astype(int) - bien).max(2) > 3).mean() < 0.01


def test_sin_rojo_no_toca_nada():
    s, reloj = preparado()
    f = campo()
    assert s.limpia(f, False) is f and s.limpia(f, True) is f       # un hechizo elegido no tiñe
    reloj[0] += 5
    assert s.limpia(con_rojo(f), False)[250, 200, 1] < 130          # nadie eligió nada: no se inventa


def test_tras_tirar_la_carta_el_rojo_tarda_en_irse_y_no_se_aprende():
    s, reloj = preparado()
    s.limpia(con_rojo(campo()), True)
    reloj[0] += 0.4
    assert np.abs(s.limpia(con_rojo(campo()), False).astype(int) - campo()).max() < 30
    fotos = len(s.fotos)
    s.recuerda(con_rojo(campo()))
    assert len(s.fotos) == fotos and s.fotos[-1][100, 100, 1] > 150


def test_en_otra_partida_olvida_el_campo():
    s, reloj = preparado()
    reloj[0] += 30
    s.recuerda(campo())
    assert len(s.fotos) == 1
