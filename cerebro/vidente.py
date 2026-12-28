"""La red de la fase 3: ve las tropas del tablero. Dice QUÉ carta, DÓNDE, CUÁNDO y quién va ganando.

Cada tropa es una ficha (qué es, de quién, dónde está) y las fichas se miran entre sí. Para elegir casilla se comparan
las 576 casillas con lo que la red busca, sumando un mapa local de lo que hay cerca de cada una.
"""
from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as Fn

from . import features as F
from . import tablero as T

CASILLAS = F.W * F.H
M = 24                        # canales del mapa: es lo más caro, porque son 576 casillas


def _usadas(tropas) -> int:
    """Cuántos huecos de tropa hacen falta en este lote: casi siempre muchos menos que 32."""
    hay = (tropas[..., 0] > 0).any(0).nonzero()
    return int(hay.max()) + 1 if len(hay) else 1


class Capa(nn.Module):
    """Atención entre fichas, con la máscara de las que no existen."""

    def __init__(self, d: int, cabezas: int):
        super().__init__()
        self.h, self.n1, self.n2 = cabezas, nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.sale = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.mlp = nn.Sequential(nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d))

    def forward(self, x, hay):
        b, n, d = x.shape
        q, k, v = self.qkv(self.n1(x)).view(b, n, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        a = Fn.scaled_dot_product_attention(q, k, v, attn_mask=hay[:, None, None, :])
        x = x + self.sale(a.transpose(1, 2).reshape(b, n, d))
        return x + self.mlp(self.n2(x))


class Vidente(nn.Module):
    def __init__(self, d: int = 96, capas: int = 3, cabezas: int = 4):
        super().__init__()
        self.medidas = {"d": d, "capas": capas, "cabezas": cabezas}
        self.carta = nn.Embedding(F.N_CARTAS, d)
        self.tropa = nn.Embedding(T.N_TIPOS, d)
        self.datos = nn.Linear(T.DATOS_TROPA.shape[1], d)
        self.lado = nn.Embedding(2, d)
        self.px, self.py = nn.Embedding(F.W, d), nn.Embedding(F.H, d)
        self.evento = nn.Linear(F.N_HIST, d)
        self.clase = nn.Embedding(4, d)                    # resumen, tropa, evento, carta
        self.costo = nn.Linear(3, d)
        self.escalar = nn.Sequential(nn.Linear(T.N_ESC + 1, d), nn.GELU(), nn.Linear(d, d))
        self.capas = nn.ModuleList(Capa(d, cabezas) for _ in range(capas))
        self.norma = nn.LayerNorm(d)
        self.que = nn.Linear(d, 1)
        self.busca = nn.Sequential(nn.Linear(2 * d, 2 * d), nn.GELU(), nn.Linear(2 * d, 2 * M))
        self.mapa = nn.Sequential(nn.Conv2d(M, M, 5, padding=2, groups=4), nn.GELU(), nn.Conv2d(M, M, 5, padding=2))
        self.a_mapa = nn.Linear(d, M)
        self.fijo = nn.Parameter(torch.randn(CASILLAS, M) * 0.1)      # lo que cada casilla es de por sí
        self.cuando = nn.Sequential(nn.Linear(d, d), nn.GELU(), nn.Linear(d, 1))
        self.valor = nn.Sequential(nn.Linear(d, d), nn.GELU(), nn.Linear(d, 1))
        self.register_buffer("tabla", torch.from_numpy(T.DATOS_TROPA.copy()), persistent=False)
        self.register_buffer("precio", torch.from_numpy(F.COSTO.copy()), persistent=False)

    def forward(self, tropas, h_ids, h_feat, esc, mazo, mano, sigue):
        """Devuelve el resumen, las 8 fichas de carta y el mapa. Todo lo demás sale de ahí."""
        b = len(tropas)
        tropas = tropas[:, :_usadas(tropas)]
        tipo, lado, x, y = tropas.unbind(-1)
        ft = (self.tropa(tipo) + self.datos(self.tabla[tipo]) + self.lado(lado) + self.px(x) + self.py(y)
              + self.clase.weight[1])
        fe = self.carta(h_ids) + self.evento(h_feat) + self.clase.weight[2]
        elixir = esc[:, 3:4] * 10
        precio = self.precio[mazo]
        rasgos = torch.stack([mano.float(), (mazo == sigue[:, None]).float(), (elixir - precio) / 10], -1)
        fc = self.carta(mazo) + self.costo(rasgos) + self.clase.weight[3]
        en_mano = torch.where(mano, precio, 99.0).min(1, keepdim=True).values
        fr = self.escalar(torch.cat([esc, (elixir - en_mano).clamp(-10, 10) / 10], 1))[:, None] + self.clase.weight[0]
        fichas = torch.cat([fr, fc, ft, fe], 1)
        hay = torch.cat([torch.ones(b, 9, dtype=torch.bool, device=tipo.device), tipo > 0, h_feat[..., 4] > 0], 1)
        for capa in self.capas:
            fichas = capa(fichas, hay)
        fichas = self.norma(fichas)
        sobre = self.a_mapa(fichas[:, 9:9 + tropas.shape[1]]) * (tipo > 0)[..., None]
        plano = torch.zeros(b, CASILLAS, sobre.shape[-1], dtype=sobre.dtype, device=sobre.device)
        plano = plano.scatter_add(1, (y * F.W + x)[..., None].expand_as(sobre), sobre)
        return fichas[:, 0], fichas[:, 1:9], plano

    def decide(self, r):
        """Inclinación a jugar AHORA. ``cuando`` habla del próximo segundo; se decide cada 0,4 s, y log(0,4) = -0,92."""
        return self.cuando(r).squeeze(-1) - 0.92

    def cartas(self, fc, mano):
        return self.que(fc).squeeze(-1).masked_fill(~mano, -1e9)

    def casillas(self, r, fc, plano, indice):
        """Puntos de cada casilla para la carta ``indice`` (0-7) del mazo."""
        carta = fc[torch.arange(len(fc), device=fc.device), indice]
        q = self.busca(torch.cat([r, carta], -1))
        m = self.mapa(plano.transpose(1, 2).reshape(len(plano), -1, F.H, F.W)).flatten(2)       # [B, M, 576]
        return torch.bmm(q[:, None, :M], m).squeeze(1) + q[:, M:] @ self.fijo.T


def guardar(m: Vidente, ruta, **extra):
    torch.save({"modelo": m.state_dict(), "medidas": m.medidas, **extra}, ruta)


def cargar(ruta) -> Vidente:
    z = torch.load(ruta, map_location="cpu", weights_only=True)
    m = Vidente(**z["medidas"])
    m.load_state_dict(z["modelo"])
    return m.eval()
