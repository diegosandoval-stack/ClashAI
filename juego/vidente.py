"""El bot de la fase 3: la red ve el tablero y decide todo, también la defensa."""
from __future__ import annotations

import numpy as np
import torch
from clashroyalebuildabot.bot.plays import Play, affordable_hand, tiles_for

from cerebro import features as F
from cerebro import tablero as T
from cerebro.vidente import Vidente, cargar
from juego.politica import PAUSA, RAIZ, PoliticaCerebro

CADA = 0.4            # segundos entre decisiones


class PoliticaVidente(PoliticaCerebro):
    """Usa la memoria de jugadas de ``PoliticaCerebro``; cambia cómo se decide.

    ``umbral``: probabilidad de que un humano juegue en el próximo segundo a partir de la cual juego yo.
    ``reglas``: opcional; si propone una jugada, manda sobre la red.
    ``diario``: con una lista, juega al azar según sus probabilidades y apunta cada decisión (autojuego).
    """

    def __init__(self, mazo, red: Vidente | None = None, umbral: float = 0.3, reloj=None, reglas=None, pausa=PAUSA,
                 diario: list | None = None):
        extra = {"reloj": reloj} if reloj else {}
        super().__init__(mazo, cerebro=red or cargar(RAIZ / "modelo" / "vidente.pt"), umbral=umbral, reglas=reglas,
                         **extra)
        self.pausa, self.diario = pausa, diario

    def _nueva_partida(self):
        super()._nueva_partida()
        self.torres = T.Torres()

    def entrada(self, state, t):
        """Lo que recibe la red, igual que en ``entrenamiento/extraer.py``."""
        mia = next((e[0] for e in reversed(self.eventos) if e[2]), None)
        suya = next((e[0] for e in reversed(self.eventos) if not e[2]), None)
        h_ids, h_feat = F.historial(self.eventos, t)
        esc = F.escalares(t, float(state.elixir), mia, suya) + self.torres.leer(state.towers)
        en_mano = {F.carta_id(c.name) for c in state.cards[1:] if c is not None}
        sigue = F.carta_id(state.cards[0].name) if state.cards[0] else 0
        return (torch.from_numpy(T.tropas(state)).long()[None], torch.from_numpy(h_ids).long()[None],
                torch.from_numpy(h_feat)[None], torch.tensor([esc], dtype=torch.float32), torch.tensor([self.mazo]),
                torch.tensor([[c in en_mano for c in self.mazo]]), torch.tensor([sigue]))

    @torch.no_grad()
    def choose(self, state) -> Play | None:
        t = self.segundo_de_partida(state)
        self._ver_rival(state, t)
        self._confirmar(state, t)
        torres = self.torres.leer(state.towers)
        if self.pendiente is not None or t < self.pausa_hasta or t - self.ultima_decision < CADA:
            return None
        self.ultima_decision = t
        if self.reglas is not None and (jugada := self.reglas.choose(state)) is not None:
            return self._apuntar(F.carta_id(state.cards[jugada.hand_index + 1].name), jugada, state, t)
        disponibles = {F.carta_id(c.name): (i, c) for i, c in affordable_hand(state)}
        puede = torch.from_numpy(np.array([[c in disponibles for c in self.mazo]]))
        if not puede.any():
            return None
        x = self.entrada(state, t)
        r, fc, plano = self.cerebro(*x)
        if self.diario is not None:
            return self._explorar(state, t, x, r, fc, plano, puede, disponibles, torres)
        if float(torch.sigmoid(self.cerebro.cuando(r))) < self.umbral and state.elixir < 10:
            return None
        indice = int(self.cerebro.cartas(fc, puede).argmax())
        cid = self.mazo[indice]
        posicion, carta = disponibles[cid]
        puntos = self.cerebro.casillas(r, fc, plano, torch.tensor([indice]))[0]
        legales = torch.full_like(puntos, float("-inf"))
        for x, y in tiles_for(carta, state):
            legales[y * F.W + x] = 0.0
        casilla = int((puntos + legales).argmax())
        jugada = self._apuntar(cid, Play(posicion, casilla % F.W, casilla // F.W), state, t)
        self.pausa_hasta = t + self.pausa
        return jugada

    def _explorar(self, state, t, x, r, fc, plano, puede, disponibles, torres):
        cuando = self.cerebro.decide(r)[0]
        juega = bool(torch.rand(()) < torch.sigmoid(cuando))
        logp = float(torch.nn.functional.logsigmoid(cuando if juega else -cuando))
        accion, jugada = (-1, 0), None
        legales = torch.zeros(1, F.W * F.H, dtype=torch.bool)
        if juega:
            lc = torch.log_softmax(self.cerebro.cartas(fc, puede)[0], -1)
            indice = int(torch.multinomial(lc.exp(), 1))
            posicion, carta = disponibles[self.mazo[indice]]
            for cx, cy in tiles_for(carta, state):
                legales[0, cy * F.W + cx] = True
            puntos = self.cerebro.casillas(r, fc, plano, torch.tensor([indice]))[0].masked_fill(~legales[0], -1e9)
            lp = torch.log_softmax(puntos, -1)
            casilla = int(torch.multinomial(lp.exp(), 1))
            logp += float(lc[indice] + lp[casilla])
            accion = (indice, casilla)
            jugada = self._apuntar(self.mazo[indice], Play(posicion, casilla % F.W, casilla // F.W), state, t)
            self.pausa_hasta = t + self.pausa
        ei, ed, mi, md, er, mr = torres
        self.diario.append({"t": t, "x": x, "puede": puede, "legales": legales, "accion": accion, "logp": logp,
                            "valor": float(torch.tanh(self.cerebro.valor(r)[0, 0] / 2)),
                            "torres": (mi + md + 2 * mr - ei - ed - 2 * er) / 4})
        return jugada
