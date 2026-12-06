"""Efeitos do episódio Bendegó (R001 · CI-2), com tom respeitoso sobre o incêndio do Museu Nacional: estúdio na penumbra com
cinzas caindo devagar (sem fogo), nota dos especialistas, cenas em pixel art da queda no sertão (1784), da carreta de bois
desembestando, do riacho (mais de 100 anos passando), do mapa Bahia → Rio, e o ponto de luz no céu no fim."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
import fx_util as U
import convidados5 as C5
BREAKS = ()
def _cena(M, nome): return next((e for e in M.main if e['fl'].get('cena') == nome), None)
def _find(M, start): return next((e for e in M.main if e['txt'].startswith(start)), None)
def before(t, M):
    r = _cena(M, 'riacho'); C5.STATE['molhado'] = 1.0 if (r and t > r['b']) else 0.0
def _sertao(d, h=170):
    d.rectangle([0, h, U.LW, U.LH], fill=(150, 110, 60))
    for k in range(9):
        x = 15 + k * 30; d.rectangle([x, h - 18, x + 3, h], fill=(70, 120, 60)); d.rectangle([x - 5, h - 12, x - 3, h - 6], fill=(70, 120, 60)); d.rectangle([x + 5, h - 14, x + 7, h - 8], fill=(70, 120, 60))
def _rock(d, x, y, s=1.0, col=(90, 100, 112)):
    pts = [(-12, 4), (-10, -4), (-3, -8), (6, -7), (12, -2), (13, 5), (3, 8), (-6, 8)]
    d.polygon([(x + px * s, y + py * s) for px, py in pts], fill=col); d.point((x - 3 * s, y - 2 * s), fill=(180, 190, 200))
def cam(img, t, M):
    cenas = {n: _cena(M, n) for n in ('queda', 'carreta', 'riacho', 'mapa')}
    for nome, e in cenas.items():
        if not U.window(t, e, 0.0, 0.05): continue
        u = (t - e['a']) / max(0.5, e['b'] - e['a']); r = random.Random(7)
        if nome == 'queda':                                                                         # fire through the sky -> impact in the sertão (1784)
            im, d = U.lowres((110, 160, 220)); d.rectangle([0, 0, U.LW, 60], fill=(70, 120, 200)); _sertao(d)
            k = min(1.0, u / 0.55); x, y = 240 - k * 150, 10 + k * 155
            for j in range(16): d.ellipse([x + j * 4 - 3, y - j * 4.6 - 3, x + j * 4 + 3, y - j * 4.6 + 3], fill=(255, 200 - j * 9, 80 - j * 4))
            _rock(d, x, y, 0.8, (120, 90, 70) if k < 1 else (90, 100, 112))
            if k >= 1:
                v = (u - 0.55) / 0.45
                for j in range(14): a = r.uniform(3.4, 6.0); d.point((x + math.cos(a) * 40 * v, y + math.sin(a) * 18 * v - 4), fill=(200, 170, 120))
            out = U.up(im); U.card(out, '1784 · SERTÃO DA BAHIA · +5 TONELADAS', 40, col=(255, 215, 30), size=46)
            U.card(out, 'O MAIOR METEORITO JÁ ACHADO NO BRASIL', 760, col=(255, 255, 255), size=44); return out
        if nome == 'carreta':                                                                       # ox cart running away downhill
            im, d = U.lowres((150, 200, 240)); d.polygon([(0, 70), (U.LW, 200), (U.LW, U.LH), (0, U.LH)], fill=(130, 150, 70))
            k = U.smooth(u) * 0.8 + u * 0.2; x = 30 + k * 200; y = 70 + (x / U.LW) * 130 - 14
            ang = math.atan2(130, U.LW)
            d.rectangle([x - 22, y - 6, x + 22, y + 4], fill=(120, 80, 40)); _rock(d, x, y - 12, 1.1)
            for wx in (-14, 14): d.ellipse([x + wx - 6, y, x + wx + 6, y + 12], outline=(60, 40, 20), width=2); d.line([(x + wx + 6 * math.cos(t * 20), y + 6 + 6 * math.sin(t * 20)), (x + wx - 6 * math.cos(t * 20), y + 6 - 6 * math.sin(t * 20))], fill=(60, 40, 20))
            for b in range(2):                                                                     # oxen running ahead
                bx = x + 36 + b * 26 + 4 * math.sin(t * 14 + b); by = y + (36 + b * 26) / U.LW * 130 - 4
                d.rectangle([bx - 10, by - 8, bx + 10, by + 2], fill=(230, 225, 215)); d.rectangle([bx + 8, by - 12, bx + 16, by - 4], fill=(230, 225, 215)); d.line([(bx + 10, by - 12), (bx + 14, by - 16)], fill=(200, 190, 170))
                for lg in (-6, 6): d.line([(bx + lg, by + 2), (bx + lg + 3 * math.sin(t * 20 + lg), by + 8)], fill=(200, 190, 180), width=2)
            out = U.up(im); U.card(out, 'A CARRETA DESEMBESTOU…', 40, col=(255, 215, 30), size=50); return out
        if nome == 'riacho':                                                                        # splash, then a century passes (sun/moon spinning)
            sky = (int(110 + 100 * (0.5 + 0.5 * math.sin(t * 9))),) * 1
            im, d = U.lowres((90, 150, 210) if math.sin(t * 9) > 0 else (20, 25, 60)); d.rectangle([0, 120, U.LW, U.LH], fill=(40, 100, 160))
            cx = U.LW / 2; s_ = (t * 9) % math.tau; d.ellipse([cx + 100 * math.cos(s_) - 8, 70 - 60 * math.sin(s_) - 8, cx + 100 * math.cos(s_) + 8, 70 - 60 * math.sin(s_) + 8], fill=(255, 230, 120) if math.sin(t * 9) > 0 else (230, 230, 240))
            _rock(d, cx, 170, 1.4, (70, 85, 100))
            if u < 0.25:
                for j in range(24): a = r.uniform(3.4, 6.0); v = u / 0.25; d.point((cx + math.cos(a) * 60 * v, 120 + math.sin(a) * 50 * v), fill=(200, 230, 255))
            for j in range(5): ph = (t * 0.8 + j * 0.2) % 1; d.ellipse([cx - 20 + j * 10, 160 - ph * 40, cx - 17 + j * 10, 157 - ph * 40], outline=(200, 230, 255))
            anos = int(1785 + min(1.0, u * 1.2) * 103)
            out = U.up(im); U.card(out, f'RIACHO BENDEGÓ · {anos}', 40, col=(120, 220, 255), size=54); return out
        if nome == 'mapa':                                                                          # stylized coast: Bahia -> Rio (1888)
            im, d = U.lowres((14, 30, 60))
            coast = [(150, 10), (190, 30), (205, 60), (200, 95), (190, 120), (175, 150), (150, 185), (120, 215), (100, 225)]
            d.polygon(coast + [(0, U.LH), (0, 0)], fill=(40, 90, 60)); d.line(coast, fill=(120, 200, 150), width=2)
            ba, rj = (170, 85), (130, 190)
            d.ellipse([ba[0] - 4, ba[1] - 4, ba[0] + 4, ba[1] + 4], fill=(255, 215, 30)); d.ellipse([rj[0] - 4, rj[1] - 4, rj[0] + 4, rj[1] + 4], fill=(255, 70, 190))
            k = U.smooth(u / 0.8)
            for j in range(int(k * 20)):
                v = j / 20; x = ba[0] + (rj[0] - ba[0]) * v + 30 * math.sin(v * math.pi); y = ba[1] + (rj[1] - ba[1]) * v
                if j % 2 == 0: d.point((x, y), fill=(255, 255, 255))
            vx = ba[0] + (rj[0] - ba[0]) * k + 30 * math.sin(k * math.pi); vy = ba[1] + (rj[1] - ba[1]) * k; _rock(d, vx, vy, 0.5)
            out = U.up(im); dd = ImageDraw.Draw(out); dd.text((ba[0] * 4 + 24, ba[1] * 4 - 30), 'BAHIA', font=U.F(52), fill=(255, 215, 30)); dd.text((rj[0] * 4 + 24, rj[1] * 4 - 30), 'RIO', font=U.F(52), fill=(255, 70, 190))
            U.card(out, '1888 · POR ORDEM DE DOM PEDRO II', 40, col=(255, 255, 255), size=48); return out
    k = 1 - U.smooth((t - 9.0) / 1.0)                                                               # first ~10 s: dim studio, slow ash (no fire)
    if k > 0:
        img = U.darken(img, 0.45 * k, (20, 18, 24)); d = ImageDraw.Draw(img, 'RGBA'); r = random.Random(11)
        for j in range(60):
            x = (r.uniform(0, M.CAM) + 30 * math.sin(t * 0.7 + j)) % M.CAM; y = (r.uniform(0, M.CAMH) + t * r.uniform(30, 70)) % M.CAMH; s_ = r.choice([5, 7, 9])
            d.rectangle([x, y, x + s_, y + s_], fill=(190, 185, 180, int(170 * k)))
    if t > M.main[-1]['a']:                                                                         # a point of light in the sky (where did he come from?)
        img = U.glow(img, M.CAM * 0.82, 90, 26, (255, 250, 230), 0.9 * U.smooth((t - M.main[-1]['a']) / 0.6))
    return img
def overlay(img, t, M):
    e = _find(M, 'Ferro e níquel')
    if e and e['b'] - 0.3 <= t < e['b'] + 1.6:
        U.card(img, e['fl'].get('nota', '').upper(), 1200, col=(220, 220, 230), size=40)
def sfx(buf, M):
    S1, S2 = U.S1, U.S2
    for e in M.main:
        if e['who'] == M.G: U.place(buf, e['a'] - 0.05, U.clang(1.0), 0.05)                       # metallic signature at each of his lines
    q = _cena(M, 'queda')
    if q: U.place(buf, q['a'] + 0.1, S1.swell(1.0), 0.08, end_at=False); U.place(buf, q['a'] + 0.55 * (q['b'] - q['a']), S2.rock_hit(), 0.16)
    c = _cena(M, 'carreta')
    if c:
        n = int((c['b'] - c['a']) * U.SR); tt = np.arange(n) / U.SR
        rum = np.random.default_rng(4).standard_normal(n) * (0.3 + 0.7 * tt / tt[-1]); from scipy.signal import butter, sosfilt
        rum = sosfilt(butter(2, 300, 'lowpass', fs=U.SR, output='sos'), rum); U.place(buf, c['a'], np.stack([rum, rum], 1).astype(np.float32) / max(1e-9, np.abs(rum).max()), 0.06)
        mt = np.arange(int(0.9 * U.SR)) / U.SR; f0 = 140 - 30 * mt                                   # a short synthetic 'moo'
        moo = sum(np.sin(2 * np.pi * np.cumsum(f0 * h) / U.SR) / h for h in range(1, 8)) * np.sin(np.pi * mt / 0.9)
        moo = sosfilt(butter(2, [300, 900], 'bandpass', fs=U.SR, output='sos'), moo); U.place(buf, c['a'] + 0.6, np.stack([moo, moo], 1).astype(np.float32) / np.abs(moo).max(), 0.08)
    r = _cena(M, 'riacho')
    if r: U.place(buf, r['a'] + 0.05, U.noise_burst(0.9, 200, 4000, 0.25), 0.14)                    # splash
    m = _cena(M, 'mapa')
    if m: U.place(buf, m['a'] + 0.1, S1.whoosh(0.8, -1), 0.08)
    U.place(buf, M.main[-1]['a'] + 0.3, S1.sparkle(4, 7, 1, 0.08), 0.06)
def music_gain(tt, M):
    g = np.where(tt < 10, 0.55, 1.0).astype(float); e = _find(M, 'Ferro e níquel')
    if e: g[(tt > e['b'] + 0.05) & (tt < e['b'] + 1.0)] = 0.0                                       # 1 s of silence after '1.500 graus'
    from scipy.ndimage import uniform_filter1d; return uniform_filter1d(g, 2205)
