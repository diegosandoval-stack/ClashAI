"""Guarda lo que el bot vio y decidió en cada partida, para poder arreglar en la nube lo que falle en el juego real.

Cada partida es una carpeta de ``partidas/`` (fuera de git): ``miradas.jsonl`` con una línea por mirada y una foto cada pocos
segundos. ``informe()`` la comprime para mandarla por Discord. Un fallo al grabar nunca para el juego.
"""
from __future__ import annotations

import io
import json
import shutil
import time
import zipfile
from pathlib import Path

from loguru import logger

from juego.marcador import ARCHIVO as MARCADOR

CARPETA = Path(__file__).resolve().parents[1] / "partidas"
CADA_FOTO = 10.0      # segundos
GUARDAR = 20          # partidas; las más viejas se borran
TOPE = 9_000_000      # bytes: Discord no admite adjuntos de más de 10 MB
TORRES = ("left_enemy_princess", "right_enemy_princess", "left_ally_princess", "right_ally_princess", "enemy_king", "ally_king")


class Grabadora:
    """Hace de ``policy`` (delega en la de verdad) y de ``visualizer`` (recibe la foto) del bot del framework."""

    def __init__(self, politica, mazo, carpeta: Path = CARPETA, reloj=time.monotonic):
        self.politica, self.mazo, self.carpeta, self.reloj = politica, mazo, Path(carpeta), reloj
        self.espejo = self.sitio = self.foto = None
        self.ultima_foto = -99.0
        self.rota = False

    def run(self, foto, state) -> None:
        self.foto = foto

    def choose(self, state):
        t0 = self.reloj()
        jugada = self.politica.choose(state)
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
            "retrasos": list(p.retrasos)}
        if linea["fallos"].get("error"):
            linea["error"] = p.ultimo_error
        with open(self.sitio / "miradas.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(linea, separators=(",", ":"), default=str) + "\n")
        if self.foto is not None and (jugada or t - self.ultima_foto >= CADA_FOTO) and t - self.ultima_foto >= 2:
            self.ultima_foto = t
            from PIL import Image
            Image.fromarray(self.foto[..., :3]).save(self.sitio / f"{t:.1f}.jpg", quality=70)

    def _nueva(self):
        self.carpeta.mkdir(exist_ok=True)
        for vieja in sorted(d for d in self.carpeta.iterdir() if d.is_dir())[:-GUARDAR + 1]:
            shutil.rmtree(vieja, ignore_errors=True)
        base = time.strftime("%Y-%m-%d_%H%M%S")
        n = 0
        while (sitio := self.carpeta / (base + (f"_{n}" if n else ""))).exists():
            n += 1
        sitio.mkdir()
        self.sitio, self.ultima_foto = sitio, -99.0
        (sitio / "mazo.json").write_text(json.dumps({"mazo": self.mazo, "formas": self.politica.formas}), encoding="utf-8")


def informe(carpeta: Path = CARPETA, marcador: Path = MARCADOR) -> tuple[str, bytes]:
    """La última partida en un .zip. Si no cabe en Discord, con menos fotos."""
    partidas = sorted(d for d in Path(carpeta).glob("*") if (d / "miradas.jsonl").exists())
    if not partidas:
        raise RuntimeError("todavía no hay ninguna partida grabada")
    sitio = partidas[-1]
    fotos = sorted(sitio.glob("*.jpg"), key=lambda f: float(f.stem))
    fijos = [f for f in (sitio / "mazo.json", sitio / "miradas.jsonl", Path(marcador)) if f.exists()]
    while True:
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f in [*fijos, *fotos]:
                z.write(f, f.name)
        if b.tell() <= TOPE or not fotos:
            return f"{sitio.name}.zip", b.getvalue()
        fotos = fotos[::2] if len(fotos) > 1 else []
