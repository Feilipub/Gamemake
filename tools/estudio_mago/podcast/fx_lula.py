"""Efeitos do episódio 'às cegas' (R001 · PR-2): estúdio apagado com só o olho aceso (máscara de luz radial), bola de futebol
para escala, contador de pistas, anti-pista, 1 s de silêncio, interruptor de luz, a adulta que encolhe até o filhote,
comparação colossal x gigante e volta ao escuro no fim (loop idêntico ao quadro 0)."""
import math
import numpy as np
from PIL import Image, ImageDraw
import fx_util as U
import convidados5 as C5
BREAKS = ()
def _find(M, start): return next((e for e in M.main if e['txt'].startswith(start)), None)
def _times(M):
    acende = _find(M, 'Pode acender'); ultima = M.main[-1]
    t_on = acende['a'] + 0.75 if acende else 1e9                                                   # light switch right after 'Pode acender.'
    t_shrink = (acende['b'] - 0.9, acende['b'] + 0.4) if acende else (1e9, 1e9)
    t_off = ultima['a'] - 0.1
    return t_on, t_shrink, t_off
def dark(t, M):
    t_on, _, t_off = _times(M); return 1.0 if (t < t_on or t >= t_off) else max(0.0, 1 - (t - t_on) / 0.25)
def before(t, M):
    t_on, (s0, s1), t_off = _times(M)
    k = 1.0 if t < s0 or t >= t_off else 1 - 0.62 * U.smooth((t - s0) / (s1 - s0))
    C5.STATE['lula_k'] = k
    M.BB.CAST['q']['name'] = '???' if (t < t_on or t >= t_off) else 'LULA-COLOSSAL'
    C5.STATE['lula_blink'] = abs(t - (t_on - 0.5)) < 0.08                                           # the eye blinks in the 1 s of silence
def cam(img, t, M):
    D = dark(t, M); ew = C5.STATE.get('eye_world')
    if ew is None: return img
    ex, ey = M.world_to_cam(*ew); er = C5.STATE.get('eye_r_world', 8) * (M.CAM / M.LAST_CAM[2])
    if D > 0:                                                                                       # light mask: only the eye survives
        a = np.asarray(img).astype(np.float32); yy, xx = np.mgrid[:img.height, :img.width].astype(np.float32)
        m = np.exp(-((xx - ex) ** 2 + (yy - ey) ** 2) / (2 * (er * 1.25) ** 2))[..., None]
        keep = m + (1 - m) * (1 - D) * 1.0; base = a * (0.06 * D + (1 - D))
        a = base * (1 - m * D) + a * m * D
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); img = U.glow(img, ex, ey, er * 1.6, (80, 160, 255), 0.55 * D)
        d = ImageDraw.Draw(img, 'RGBA')
        if C5.STATE.get('lula_k', 1) > 0.9:                                                         # football for scale (22 cm vs 27 cm eye)
            br = er * 22 / 27; bx, by = ex - er - br - 40, ey + er - br
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=(235, 235, 235, int(255 * D)), outline=(20, 20, 20, int(255 * D)), width=4)
            for k in range(5):
                a_ = k * 1.2566 - 1.57; px_, py_ = bx + br * 0.55 * math.cos(a_), by + br * 0.55 * math.sin(a_)
                d.regular_polygon((px_, py_, br * 0.22), 5, fill=(30, 30, 30, int(255 * D)))
            d.regular_polygon((bx, by, br * 0.25), 5, fill=(30, 30, 30, int(255 * D)))
            f = U.F(46); d.text((bx - 50, by - br - 60), 'BOLA: 22 CM', font=f, fill=(255, 255, 255, int(230 * D)))
            d.text((ex - 50, ey - er - 60), 'OLHO: 27 CM', font=f, fill=(120, 200, 255, int(255 * D)))
    t_on, _, _ = _times(M); u = t - t_on
    if 0 <= u < 0.18: img = Image.blend(img, Image.new('RGB', img.size, (255, 255, 255)), 0.55 * (1 - u / 0.18))   # light switch flash
    return img
def overlay(img, t, M):
    pistas = [_find(M, 'Me descobriram'), _find(M, 'Faz cem anos'), _find(M, 'E antes que')]
    for k, e in enumerate(pistas):
        if U.window(e, ) if False else (e and e['a'] <= t < e['b'] + 0.2):
            blink = k == 2 and int(t * 6) % 2 == 0
            U.card(img, f'PISTA {k + 1}/3' + (' · ANTI-PISTA' if k == 2 else ''), 470, col=(255, 90, 90) if k == 2 and blink else (120, 200, 255), size=50, x=60)
    if dark(t, M) > 0.5 and t < (_find(M, 'Pode acender') or {'a': 0})['a']:
        U.card(img, 'SEU PALPITE NOS COMENTÁRIOS', 560, col=(255, 215, 30), size=46)
    comp = _find(M, 'Lula-colossal')
    if comp and comp['a'] <= t < comp['b'] + 0.3:
        U.card(img, 'COLOSSAL: A MAIS PESADA (~495 KG)', 1110, col=(255, 140, 160), size=46)
        U.card(img, 'GIGANTE: A MAIS COMPRIDA', 1200, col=(120, 200, 255), size=46)
    bebe = _find(M, 'Você é um bebê')
    if bebe and bebe['a'] - 0.6 <= t < bebe['b'] + 0.8: U.card(img, 'FILMADA VIVA EM 2025: UM FILHOTE DE ~30 CM', 1200, col=(255, 215, 30), size=44)
def sfx(buf, M):
    S1, S2 = U.S1, U.S2
    for k, start in enumerate(('Me descobriram', 'Faz cem anos', 'E antes que')):
        e = _find(M, start)
        if not e: continue
        U.place(buf, e['a'] - 0.05, S2.sonar(), 0.10)
        if k == 2: U.place(buf, e['a'] + 0.4, S1.impact(0.6, 0.5), 0.14); U.place(buf, e['a'] + 0.45, U.tone(311, 0.9, 0.4) + U.tone(330, 0.9, 0.4), 0.05)   # dissonant pulse
    t_on, (s0, s1), t_off = _times(M)
    U.place(buf, t_on - 0.02, U.noise_burst(0.05, 1500, 7000, 0.006) + U.tone(2200, 0.05, 0.01), 0.18)   # light switch click
    U.place(buf, t_on, S1.impact(0.5, 1.4), 0.10)
    up = S1.whoosh(s1 - s0 + 0.2, -1, 1.6); U.place(buf, s0, up, 0.10)                                # shrinking 'whoop'
    U.place(buf, s1, S1.pop(5, 1), 0.10)
    U.place(buf, t_off, U.noise_burst(0.05, 1500, 7000, 0.006), 0.14)                                 # lights off again (loop)
def music_gain(tt, M):
    t_on, _, t_off = _times(M); g = np.ones(len(tt))
    g[(tt > t_on - 1.15) & (tt < t_on - 0.05)] = 0.0                                                  # 1 s of total silence before the reveal
    g[tt < t_on] *= 0.7; g[tt >= t_off] *= 0.7
    from scipy.ndimage import uniform_filter1d; return uniform_filter1d(g, 1323)
