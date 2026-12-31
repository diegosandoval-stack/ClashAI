"""Mastermind sobre un trozo de partida entero de una vez, para entrenar. El suyo (``mastermind/history.py``) va mirada a mirada; aquí las capas de
tiempo miran todo el trozo con una máscara: cada mirada ve las 128 anteriores (la memoria larga) y las 16 últimas (la corta), como él.
``entrenamiento/destilar.py --comprobar`` mira que salga lo mismo. No depende del resto del bot: solo de PyTorch y del código de Mastermind.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

CARPETA = Path(os.environ.get("MASTERMIND", Path(__file__).parents[1] / "mastermind-v1"))
NADA = -1e4
APARTE = 7        # partidas con semilla % 20 == 7: no se entrenan, con ellas se mira si mejora (fabricar.py les guarda todas las casillas)


# Al entrenar, el tablero y las casillas se calculan en tandas de ``TANDA`` y sin guardar lo intermedio (se recalcula al aprender): la memoria de
# la tarjeta gráfica ya no crece con los datos. Sale lo mismo, un tercio más despacio. ``destilar.py`` la achica sola si aún no cabe.
TANDA = 64


def por_tandas(funcion, *tensores):
    """``funcion(*tensores)`` por filas, en tandas de ``TANDA`` cuando hay que aprender; las salidas, pegadas."""
    n = tensores[0].shape[0]
    if not torch.is_grad_enabled() or not n:
        return funcion(*tensores)
    partes = [checkpoint(funcion, *(t[i:i + TANDA] for t in tensores), use_reentrant=False) for i in range(0, n, TANDA)]
    if isinstance(partes[0], tuple):
        return tuple(None if p[0] is None else torch.cat(p) for p in zip(*partes))
    return torch.cat(partes)


def mastermind():
    if str(CARPETA) not in sys.path:
        sys.path.insert(0, str(CARPETA))
    from mastermind import model
    return model


def abrir(pesos=None):
    """(red, todo lo guardado en el archivo). La red es la de su autor, sin tocar."""
    m = mastermind()
    guardado = torch.load(pesos or CARPETA / "weights" / "mastermind_v1.pt", map_location="cpu", weights_only=True)
    red = m.MastermindActor(m.MastermindConfig.from_dict(guardado["config"]))
    red.load_state_dict(guardado["state_dict"], strict=True)
    return red.eval(), guardado


def guardar(red, guardado, archivo):
    """En el mismo formato que el original: el bot lo abre igual."""
    parte = Path(f"{archivo}.parte")
    torch.save({**guardado, "state_dict": {k: v.detach().float().cpu() for k, v in red.state_dict().items()}}, parte)
    os.replace(parte, archivo)


def _ventana(pasos, por_paso, largo, device):
    """Máscara (pasos*por_paso)²: cada ficha ve las de su paso y las de los ``largo - 1`` anteriores."""
    t = torch.arange(pasos, device=device).repeat_interleave(por_paso)
    atras = t[:, None] - t[None, :]
    return (atras >= 0) & (atras < largo)


def _capa(bloque, h, cos, sin, mascara):
    q, k, v = bloque.project_qkv_step(h, cos, sin)
    y = F.scaled_dot_product_attention(q, k.to(q.dtype), v.to(q.dtype), attn_mask=mascara[None, None])
    h = h + bloque.out(y.transpose(1, 2).reshape_as(h))
    return h + bloque.ffn(bloque.norm2(h))


def pasos(red, x, tablero=None):
    """``x``: tensores (trozos, pasos, ...) con ``role, identity, buff_ids, nums, prev, ability_card, legal_cand, ability_unit_slot``.
    Devuelve, con las dos primeras dimensiones juntas, lo que hace falta para las salidas."""
    B, T = x["role"].shape[:2]
    plano = {k: v.flatten(0, 1) for k, v in x.items()}
    mod = sys.modules[red.__module__]
    role, identidad = plano["role"], plano["identity"]
    board, key_mask, sp_xy, sp_radius = por_tandas(red.encode_board, role, identidad, plano["buff_ids"], plano["nums"])
    cond = red.conditioning_embed(B * T, board.dtype)
    scene = red.extract_scene_tokens(board, key_mask)
    h = red.make_long_token(board[:, 0], red.short_pool_proj(scene), plano["prev"], cond).view(B, T, -1)
    cfg, donde = red.config, board.device
    cos, sin = mod.rope_cos_sin(torch.arange(T, device=donde), cfg.head_dim, donde, h.dtype)
    larga = _ventana(T, 1, cfg.long_window, donde)
    for bloque in red.long_blocks:
        h = _capa(bloque, h, cos, sin, larga)
    h_long = red.long_norm(h).flatten(0, 1)
    fichas = scene.shape[1]
    corta = (scene + red.scene_slot_emb.to(scene.dtype)).view(B, T * fichas, -1)
    corta = _capa(red.short_blocks[0], corta, cos.repeat_interleave(fichas, 0), sin.repeat_interleave(fichas, 0),
                  _ventana(T, fichas, cfg.short_window, donde))
    h_short = red.short_norm(corta).reshape(B * T, fichas, -1)
    d = red.fuse_decision(h_long, red.short_pool_proj(h_short), cond, board, key_mask)
    cands = red.build_candidates(board, identidad, plano["ability_card"], *red.gather_heroes(board, role, plano["ability_unit_slot"]))
    legal = plano["legal_cand"]
    return {"d": d, "cands": cands, "board": board, "h_short": h_short, "sp_xy": sp_xy, "sp_radius": sp_radius, "key_mask": key_mask,
            "puerta": red.gate_logits(d, cands, legal), "cartas": red.cand_logits(d, cands, legal)}


def casillas(red, s, filas, huecos):
    """Las 576 casillas de la carta del hueco ``huecos[i]`` en el paso ``filas[i]``."""
    return por_tandas(red.tile_head, s["d"][filas], s["cands"][filas, huecos], s["board"][filas], s["h_short"][filas], s["sp_xy"][filas],
                      s["sp_radius"][filas], s["key_mask"][filas])
