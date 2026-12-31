"""Guarda lo que el bot vio y decidió en cada partida, para poder arreglar en la nube lo que falle en el juego real.

Cada partida es una carpeta de ``partidas/`` (fuera de git): ``miradas.jsonl`` con una línea por mirada y una foto cada pocos
segundos, idéntica a la que miró (PNG: hasta el 28-12-2026 se guardaban peores de lo que él veía). Un fallo al grabar nunca para el juego. ``python -m juego.grabar`` comprime las últimas en un .zip ligero, para subirlo a un chat.
"""
from __future__ import annotations

import io
import json
import shutil
import time
import zipfile
from pathlib import Path

from loguru import logger

from juego.adornos import Adornos, Dobles
from juego.marcador import ARCHIVO as MARCADOR

CARPETA = Path(__file__).resolve().parents[1] / "partidas"
REGISTRO = CARPETA / "registro.txt"     # avisos y errores del bot, por ejemplo por qué se cortó la imagen
CADA_FOTO = 1.0       # segundos. Provisional desde el 30-12-2026 (pedido del dueño, para ver la partida entera); antes, 10
ENTRE_FOTOS = 1.0     # lo mínimo entre dos fotos, también al tirar; antes, 2
GUARDAR = 20          # partidas; las más viejas se borran
SIN_RECONOCER = "sin_reconocer"      # fotos de cuando el bot no sabe en qué pantalla está, por si era una partida
CADA_DUDA, DUDAS = 3.0, 80           # segundos entre esas fotos y cuántas se guardan
TOPE = 3_000_000      # bytes: el dueño tiene que subirlo con mal internet
OTRAS, DUDAS_INFORME = 9, 12         # partidas anteriores y fotos sin reconocer que viajan en el informe
TORRES = ("left_enemy_princess", "right_enemy_princess", "left_ally_princess", "right_ally_princess", "enemy_king", "ally_king")


def fotos_de(partida: Path) -> list[Path]:
    """Las fotos de una partida en orden. Las viejas son .jpg."""
    return sorted((f for f in Path(partida).iterdir() if f.suffix in (".png", ".jpg")), key=lambda f: float(f.stem))


def ligera(foto: Path) -> bytes:
    """Para mandarla con mal internet."""
    if foto.suffix == ".jpg":
        return foto.read_bytes()
    from PIL import Image
    b = io.BytesIO()
    Image.open(foto).save(b, "JPEG", quality=70)
    return b.getvalue()


class Grabadora:
    """Hace de ``policy`` (delega en la de verdad) y de ``visualizer`` (recibe la foto) del bot del framework."""

    def __init__(self, politica, mazo, carpeta: Path = CARPETA, reloj=time.monotonic, vista=None):
        self.vista = vista                                 # la partida en la ventana de PowerShell
        self.politica, self.mazo, self.carpeta, self.reloj = politica, mazo, Path(carpeta), reloj
        self.espejo = self.sitio = self.foto = None
        self.ultima_foto = self.ultima_duda = -99.0
        self.rota = False
        self.adornos, self.dobles = Adornos(), Dobles()

    def run(self, foto, state) -> None:
        self.foto = foto
        try:
            if state.screen.name == "UNKNOWN" and self.reloj() - self.ultima_duda >= CADA_DUDA:
                self.ultima_duda = self.reloj()
                self._duda(foto)
        except Exception:
            logger.exception("No se pudo guardar la foto; el bot sigue")

    def _duda(self, foto):
        from PIL import Image
        sitio = self.carpeta / SIN_RECONOCER
        sitio.mkdir(parents=True, exist_ok=True)
        Image.fromarray(foto[..., :3]).save(sitio / f"{time.time_ns() // 1_000_000}.jpg", quality=85)
        for vieja in sorted(sitio.glob("*.jpg"))[:-DUDAS]:
            vieja.unlink()

    def choose(self, state):
        t0 = self.reloj()
        if self.adornos is not None:
            try:
                self.adornos.quitar(state, t0)
                self.dobles.quitar(state, t0)
            except Exception:
                self.adornos = None
                logger.exception("No se pudieron quitar los adornos del campo; el bot sigue jugando")
        jugada = self.politica.choose(state)
        if self.vista is not None:
            self.vista.mirar(state, jugada, self.politica)
        if not self.rota:
            try:
                self._apunta(state, jugada, t0, self.reloj() - t0)
            except Exception:
                self.rota = True
                logger.exception("No se pudo grabar la partida; el bot sigue jugando")
        return jugada

    def _apunta(self, s, jugada, t, tarda):
        p = self.politica
        if p.espejo is None:                               # aún no se lee la mano
            return
        if p.espejo is not self.espejo:                    # el cerebro empezó una partida nueva
            self.espejo = p.espejo
            self._nueva()
        def tropas(lista):
            return [[d.unit.name, d.position.tile_x, d.position.tile_y, round(float(d.position.conf), 2)] for d in lista]
        linea = {
            "t": round(t, 3), "tarda": round(tarda, 3), "queda": s.timer.time_left, "extra": s.timer.overtime, "elixir": s.elixir,
            "cartas": [c.name if c else None for c in s.cards], "listas": list(s.ready),
            "torres": [[t.hp, t.level] for t in (getattr(s.towers, n) for n in TORRES)], "mias": tropas(s.allies), "suyas": tropas(s.enemies),
            "jugada": [jugada.hand_index, jugada.tile_x, jugada.tile_y] if jugada else None,
            "espejo": p.espejo.lista().tolist(), "fallos": {str(k): v for k, v in p.fallos.items()},
            "retrasos": list(p.retrasos), "cerebros": 2 + len(p.mas) if hasattr(p, "mas") else 1}
        if linea["fallos"].get("error"):
            linea["error"] = p.ultimo_error
        with open(self.sitio / "miradas.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(linea, separators=(",", ":"), default=str) + "\n")
        if self.foto is not None and (jugada or t - self.ultima_foto >= CADA_FOTO) and t - self.ultima_foto >= ENTRE_FOTOS:
            self.ultima_foto = t
            from PIL import Image
            Image.fromarray(self.foto[..., :3]).save(self.sitio / f"{t:.1f}.png", compress_level=1)

    def _nueva(self):
        self.carpeta.mkdir(exist_ok=True)
        for vieja in sorted(d for d in self.carpeta.iterdir() if d.is_dir() and d.name != SIN_RECONOCER)[:-GUARDAR + 1]:
            shutil.rmtree(vieja, ignore_errors=True)
        base = time.strftime("%Y-%m-%d_%H%M%S")
        n = 0
        while (sitio := self.carpeta / (base + (f"_{n}" if n else ""))).exists():
            n += 1
        sitio.mkdir()
        self.sitio, self.ultima_foto = sitio, -99.0
        (sitio / "mazo.json").write_text(json.dumps({"mazo": self.mazo, "formas": self.politica.formas,
                                                     "cerebro": type(self.politica).__name__.removeprefix("Politica").lower()}), encoding="utf-8")


def informe(carpeta: Path = CARPETA, marcador: Path = MARCADOR) -> tuple[str, bytes]:
    """Las últimas partidas en un .zip ligero: la última con fotos, y de las anteriores (``otras/``) solo lo que vio y decidió."""
    partidas = sorted(d for d in Path(carpeta).glob("*") if (d / "miradas.jsonl").exists())
    dudas = sorted((Path(carpeta) / SIN_RECONOCER).glob("*.jpg"))[-DUDAS_INFORME:]
    if not partidas and not dudas:
        raise RuntimeError("todavía no hay ninguna partida grabada")
    sitio = partidas[-1] if partidas else dudas[0].parent
    fotos = [(f"{f.stem}.jpg", ligera(f)) for f in fotos_de(sitio)] if partidas else []
    otras = partidas[-OTRAS - 1:-1][::-1]
    while True:
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f in (sitio / "mazo.json", sitio / "miradas.jsonl", Path(marcador)):
                if f.exists():
                    z.write(f, f.name)
            for nombre, foto in fotos:
                z.writestr(nombre, foto)
            if (registro := Path(carpeta) / REGISTRO.name).exists():
                z.writestr(REGISTRO.name, registro.read_bytes()[-60_000:])
            for f in dudas:
                z.write(f, f"{SIN_RECONOCER}/{f.name}")
            for d in otras:
                for f in (d / "mazo.json", d / "miradas.jsonl"):
                    if f.exists():
                        z.write(f, f"otras/{d.name}/{f.name}")
        if b.tell() <= TOPE or not (fotos or dudas or otras):
            return f"{sitio.name}.zip", b.getvalue()
        if len(fotos) > 6:                                 # primero sobran fotos; después, partidas viejas
            fotos = fotos[::2]
        elif otras:
            otras = otras[:-1]
        else:
            fotos, dudas = fotos[::2] if len(fotos) > 1 else [], dudas[:len(dudas) // 2]


if __name__ == "__main__":
    nombre, datos = informe()
    (CARPETA.parent / nombre).write_bytes(datos)
    print(CARPETA.parent / nombre)
