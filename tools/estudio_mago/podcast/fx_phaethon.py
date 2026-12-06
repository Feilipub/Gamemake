"""Efeitos do episódio Phaethon (R001 · TH-1): risco de meteoro na janela no quadro 0 e no fim (loop reconhecível),
espirro que vira mini-meteoros, cena da Terra atravessando o rastro de poeira (com um Mago minúsculo de guarda-chuva),
dedo que solta fumaça, data do pico e 'faça um pedido'."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
import fx_util as U
import convidados5 as C5
BREAKS = ()
def _e(M, i): return U.ev(M, i)
def before(t, M):
    sn = U.by_flag(M, 'espirro'); s = 0.0
    if sn:
        u = t - sn[0]['a']; s = U.clamp(1 - abs(u - 0.15) / 0.5) if -0.4 < u < 0.7 else 0.0
    C5.STATE['espirro'] = s
WIN = (600, 200, 1060, 30)                                                                       # window-ish path high on the neon wall (camera px)
def _window_meteor(d, t, t0):
    u = (t - t0) / 0.45
    if 0 <= u <= 1.3: U.streak(d, WIN[0], WIN[1], WIN[2], WIN[3], min(1.0, u), width=12, tail=0.6)
def cam(img, t, M):
    E = M.E; dur = M.DUR; terra = _e(M, 3)
    if terra and terra['a'] + 1.2 <= t < terra['b'] + 0.1:                                       # (starts after the sneeze meteors had their moment)                                                               # ---- Earth crossing Phaethon's debris trail
        u = (t - terra['a'] - 1.2) / (terra['b'] - terra['a'] - 1.2); im, d = U.lowres((4, 4, 14))
        r = random.Random(3)
        for k in range(90): d.point((r.randrange(U.LW), r.randrange(U.LH)), fill=(150 + r.randrange(100),) * 3)
        for k in range(400):                                                                        # the dust trail (a long diagonal river)
            s = r.random(); off = r.gauss(0, 9); x = -20 + s * 320; y = 40 + s * 120 + off
            d.point((x, y), fill=(200, 160, 120) if r.random() < 0.7 else (255, 210, 150))
        ex, ey = 40 + u * 140, 150 - u * 50                                                          # Earth sliding into the trail
        d.ellipse([ex - 26, ey - 26, ex + 26, ey + 26], fill=(40, 90, 180)); d.ellipse([ex - 12, ey - 18, ex + 6, ey - 2], fill=(60, 150, 80)); d.ellipse([ex + 2, ey + 4, ex + 18, ey + 16], fill=(70, 160, 90))
        d.ellipse([ex - 28, ey - 28, ex + 28, ey + 28], outline=(120, 190, 255))
        for k in range(int(6 + u * 30)):                                                            # grains igniting on the atmosphere
            a = r.uniform(-2.4, -0.4); rr = 28 + r.uniform(0, 3); gx, gy = ex + rr * math.cos(a), ey + rr * math.sin(a)
            fl = (t * 7 + k) % 1.0
            if fl < 0.5: d.line([(gx, gy), (gx - 5 * math.cos(a), gy - 5 * math.sin(a))], fill=(255, 240, 200))
        mx, my = ex - 2, ey - 28                                                                   # tiny Mago with umbrella on top of the planet
        d.rectangle([mx - 1, my - 4, mx + 1, my], fill=(80, 50, 140)); d.point((mx, my - 5), fill=(240, 200, 160))
        d.pieslice([mx - 6, my - 12, mx + 6, my - 2], 180, 360, fill=(255, 70, 190)); d.line([(mx, my - 7), (mx, my - 2)], fill=(220, 220, 220))
        out = U.up(im); dd = ImageDraw.Draw(out, 'RGBA')
        U.card(out, 'TODO DEZEMBRO, A TERRA PASSA PELO RASTRO DO PHAETHON', 760, col=(255, 215, 30), size=44)
        return out
    d = ImageDraw.Draw(img, 'RGBA')
    _window_meteor(d, t, 0.9); _window_meteor(d, t, dur - 0.75)                                       # planted streak + same streak at the loop
    sn = U.by_flag(M, 'espirro')
    if sn:                                                                                          # sneeze dust -> mini meteors across the neon wall
        u = t - sn[0]['a'] - 0.15
        if 0 <= u < 2.2:
            gx, gy = M.world_to_cam(M.ST.JX - 4, 60)
            for k in range(9):
                r = random.Random(k); ang = r.uniform(-2.9, -1.7); sp = r.uniform(500, 900); t0 = r.uniform(0, 0.7); v = (u - t0)
                if 0 <= v < 1.0:
                    x1, y1 = gx + math.cos(ang) * sp, gy + math.sin(ang) * sp * 0.6
                    U.streak(d, gx, gy, x1, y1, min(1.0, v / 0.6), col=(255, 230, 180), width=5, tail=0.5)
    ai = next((e for e in M.main if e['txt'].startswith('Ai!')), None)
    if ai and ai['a'] <= t < ai['b'] + 0.8:                                                         # smoking finger
        fx_, fy_ = M.world_to_cam(M.ST.MX + 16, 62); u = t - ai['a']
        for k in range(6):
            v = (u * 0.9 + k * 0.17) % 1.0; d.ellipse([fx_ - 14 + 8 * math.sin(k + u * 3), fy_ - 20 - v * 160 - 14, fx_ + 14 + 8 * math.sin(k + u * 3), fy_ - 20 - v * 160 + 14], fill=(200, 200, 210, int(130 * (1 - v))))
    return img
def overlay(img, t, M):
    if t < 3.2: U.card(img, '750 °C (ESTIMATIVA)', 1200, col=(255, 140, 60), size=54, a=U.smooth(t / 0.3) * U.smooth((3.2 - t) / 0.3))
    pico = next((e for e in M.main if 'pico' in e['txt']), None)
    if U.window(t, pico): U.card(img, 'PICO: NOITE DE 13 PARA 14/12 · DEPOIS DA MEIA-NOITE', 1200, col=(120, 230, 255), size=50, a=U.smooth((t - pico['a']) / 0.3))
    ped = next((e for e in M.main if e['txt'].startswith('Faz um pedido')), None)
    if ped and ped['a'] <= t < ped['b'] + 2.0: U.card(img, 'FAZ UM PEDIDO!', 1200, col=(255, 215, 30), size=58, a=U.smooth((t - ped['a']) / 0.3))
def sfx(buf, M):
    dur = M.DUR; S1, S2 = U.S1, U.S2
    for t0 in (0.9, dur - 0.75): U.place(buf, t0 - 0.1, S1.whoosh(0.5, 1), 0.06)                       # the window streak: same sound twice (recognizable on replay)
    sn = U.by_flag(M, 'espirro')
    if sn:
        for k in range(9):
            r = random.Random(k); U.place(buf, sn[0]['a'] + 0.15 + r.uniform(0, 0.7), S1.whoosh(0.28, 1 if k % 2 else -1, 1.4), 0.05)
    terra = U.ev(M, 3)
    if terra:
        U.place(buf, terra['a'] + 0.2, S1.swell(1.0), 0.06, end_at=False); U.place(buf, terra['a'] + 1.6, S1.pop(2, 0), 0.08)        # umbrella 'plóc'
        for k in range(8): U.place(buf, terra['a'] + 2 + k * 0.55, S1.sparkle(2, 6 + k % 3, 1, 0.03), 0.035)
    ai = next((e for e in M.main if e['txt'].startswith('Ai!')), None)
    if ai: U.place(buf, ai['a'] + 0.05, U.noise_burst(0.6, 3000, 9000, 0.25), 0.04)                    # sizzle
    ped = next((e for e in M.main if e['txt'].startswith('Faz um pedido')), None)
    if ped: U.place(buf, ped['b'] + 0.05, S1.sparkle(5, 7, 1, 0.05), 0.09)                             # wish 'ding'
def music_gain(tt, M):
    g = np.ones(len(tt)); e = next((x for x in M.main if '750' in x['fl'].get('cap', '') and x['who'] != 'M'), None)
    if e: g[(tt > e['a'] - 0.45) & (tt < e['a'] + 0.05)] = 0.15                                        # dry pause before '750 graus'
    from scipy.ndimage import uniform_filter1d; return uniform_filter1d(g, 2205)
