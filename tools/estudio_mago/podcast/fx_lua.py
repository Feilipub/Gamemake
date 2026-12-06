"""Efeitos do episódio da Lua (R001 · CD-2 + AL-1): etiqueta 'COISAS DA LUA' na caixa, bipe de laser com eco de ida e volta
(~2,5 s, o tempo real da luz Terra-Lua-Terra), T-rex do fundo com relógio marcando 23:30, mini-eclipse com coroa de luz em volta
da Lua, Mago na penumbra e a pergunta final 'de quem é a culpa'."""
import math
import numpy as np
from PIL import Image, ImageDraw
import fx_util as U
import convidados5 as C5
BREAKS = ()
def _flag(M, k): return next((e for e in M.main if e['fl'].get(k)), None)
def _find(M, start): return next((e for e in M.main if e['txt'].startswith(start)), None)
def eclipse(t, M):
    e = _flag(M, 'eclipse')
    if not e: return 0.0
    k = U.smooth((t - (e['a'] + 2.5)) / 1.2)
    if t > M.DUR - 0.5: k *= U.smooth((M.DUR - t) / 0.4)                                           # light back for the loop
    return k
def cam(img, t, M):
    d = ImageDraw.Draw(img, 'RGBA')
    lw = C5.STATE.get('lua_world')
    if lw is not None:                                                                              # box label at high resolution
        lx, ly = M.world_to_cam(lw[0] - 1.5, lw[1] + 26); s = M.CAM / M.LAST_CAM[2]
        if 0 < lx < M.CAM and 0 < ly < M.CAMH: d.text((lx - 6.5 * s, ly - 1.6 * s), 'COISAS DA LUA', font=U.F(max(10, 2.2 * s)), fill=(60, 40, 30, 255))
    tr = _flag(M, 'trex')
    if tr and tr['a'] <= t < tr['b'] + 0.5:                                                        # T-rex walks along the back wall holding a clock
        u = (t - tr['a']) / (tr['b'] - tr['a'] + 0.5); x = -140 + u * (M.CAM + 280); y = 8; s = 3                  # along the top of the back wall, small
        bob = abs(math.sin(u * 30)) * 6
        body = [(0, 10), (14, 4), (24, 6), (30, 14), (26, 22), (10, 24), (-2, 20), (-16, 14), (-26, 18), (-12, 8)]
        d.polygon([(x + px * s, y + py * s - bob) for px, py in body], fill=(70, 120, 70, 230))
        d.rectangle([x + 22 * s, y + 4 * s - bob, x + 36 * s, y + 12 * s - bob], fill=(70, 120, 70, 230))                    # head
        d.point((x + 32 * s, y + 6 * s - bob), fill=(0, 0, 0, 255)); d.line([(x + 16 * s, y + 14 * s - bob), (x + 20 * s, y + 18 * s - bob)], fill=(70, 120, 70, 230), width=s)
        for lx_ in (4, 12):
            ph = math.sin(u * 30 + lx_); d.line([(x + lx_ * s, y + 22 * s - bob), (x + (lx_ + 3 * ph) * s, y + 32 * s)], fill=(60, 105, 60, 230), width=2 * s)
        cx, cy = x + 22 * s, y + 20 * s - bob; d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(250, 245, 230, 240), outline=(40, 30, 20, 255), width=4)
        d.line([(cx, cy), (cx, cy - 20)], fill=(30, 30, 30, 255), width=4); d.line([(cx, cy), (cx - 4, cy + 18)], fill=(30, 30, 30, 255), width=3)   # 23:30
    k = eclipse(t, M)
    if k > 0 and lw is not None:                                                                  # mini-eclipse: room goes dark, corona around the Moon
        img = U.darken(img, 0.85 * k); lx, ly = M.world_to_cam(*lw); r = C5.STATE.get('lua_r_world', 24) * (M.CAM / M.LAST_CAM[2])
        a = np.asarray(img).astype(np.float32); yy, xx = np.mgrid[:img.height, :img.width].astype(np.float32); dd = np.hypot(xx - lx, yy - ly)
        ring = np.exp(-((dd - r * 1.06) / (r * 0.08)) ** 2) + 0.5 * np.exp(-np.maximum(0, dd - r) / (r * 0.35)) * (dd > r)
        a = 255 - (255 - a) * (1 - np.clip(ring[..., None] * np.array([1.0, 0.95, 0.85]) * k, 0, 1))
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return img
def overlay(img, t, M):
    e = _find(M, 'Três vírgula')
    if e and e['a'] <= t < e['b'] + 0.3: U.card(img, '3,8 CM/ANO ≈ O QUE A UNHA CRESCE', 1200, col=(255, 215, 30), size=48)
    tr = _flag(M, 'trex')
    if tr and tr['a'] <= t < tr['b'] + 0.5: U.card(img, '~70 MILHÕES DE ANOS ATRÁS: DIA DE ~23H30', 1200, col=(140, 230, 140), size=46)
    if t > M.main[-1]['a'] + 0.4: U.card(img, 'DE QUEM É A CULPA: DA TERRA OU DA LUA?', 1200, col=(255, 215, 30), size=50)
def sfx(buf, M):
    S1, S2 = U.S1, U.S2
    e = _find(M, 'Os astronautas')
    if e:
        beep = U.tone(2400, 0.18, 0.08, 'square'); t0 = e['a'] + 2.0
        U.place(buf, t0, beep, 0.07); U.place(buf, t0 + 2.5, U.S1.room(beep * 0.5, 0.5), 0.05)       # echo back after ~2.5 s (Earth-Moon-Earth)
    tr = _flag(M, 'trex')
    if tr:
        tk = 0.0; gap = 0.18
        while tk < tr['b'] - tr['a']: U.place(buf, tr['a'] + tk, S1.tick(0.3), 0.06); tk += gap; gap *= 1.12   # clock ticking slower and slower
    ec = _flag(M, 'eclipse')
    if ec:
        n = int(1.6 * U.SR); tt = np.arange(n) / U.SR; f = 120 * (1 - 0.35 * tt / 1.6)
        hum = np.sin(2 * np.pi * np.cumsum(f) / U.SR) * (1 - tt / 1.6) * 0.5; U.place(buf, ec['a'] + 2.5, np.stack([hum, hum], 1).astype(np.float32), 0.05)   # neon hum dying
    U.place(buf, M.DUR - 1.8, S1.logo(), 0.12)
def music_gain(tt, M):
    g = np.ones(len(tt)); e = _find(M, 'Três vírgula')
    if e: g[(tt > e['a'] - 0.4) & (tt < e['a'] + 0.05)] = 0.15
    ec = _flag(M, 'eclipse')
    if ec: g[(tt > ec['a'] + 2.5) & (tt < M.main[-1]['a'])] = 0.12                                   # near silence under the eclipse
    from scipy.ndimage import uniform_filter1d; return uniform_filter1d(g, 2205)
