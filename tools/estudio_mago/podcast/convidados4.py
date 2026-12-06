"""Convidados do lote 4: KIKA (água-viva imortal), SERAFIM (bicho-preguiça), ZECA (tamarutaca)."""
import math
from scene import Layer
from convidados import _bob, _jaw
from convidados2 import _stamp, _limbs, _mouth


def _eyes(L, hx, hy, dx, blink, emo, look, iris='#140a18', lid='#000000', r=2):
    for ex in dx:
        if blink: L.line([(hx + ex - 2, hy), (hx + ex + 2, hy)], lid); continue
        L.ell(hx + ex, hy, r + 1, r + 1 + (emo == 'wide'), '#fbf6ff'); L.rect(hx + ex - 1 + (look if look in (-1, 0, 1) else 0), hy - 1, 2, 3, iris)
        L.px(hx + ex, hy - 1, '#ffffff')
        if emo in ('sad', 'scared'): L.line([(hx + ex - 3, hy - 5), (hx + ex + 3, hy - 4)], lid)
        elif emo in ('angry',): L.line([(hx + ex - 3, hy - 4), (hx + ex + 3, hy - 5 + (1 if ex > 0 else 0))], lid)


# ------------------------------------------------------------------ KIKA, a água-viva imortal (Turritopsis): sino translúcido, miolo vermelho
JV = ['#5a6cd0', '#8aa0f0', '#bcd0ff', '#e8f0ff']
def agua_viva(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x = 54; y = 128 + round(math.sin(t * 1.6) * 3) + _bob(t, nod, laugh, 14); jaw = _jaw(t, talk, laugh)
    pulse = math.sin(t * 3.2)                                                                                        # the bell breathes (pulsing swim)
    for k in range(9):                                                                                               # long thin tentacles drifting
        bx = x - 22 + k * 5.5; pts = []
        for s in range(8):
            yy = y - 8 + s * 4; xx = bx + math.sin(t * 2.2 + k * 0.9 + s * 0.6) * (1 + s * 0.7); pts.append((round(xx), yy))
        L.line(pts, JV[1] if k % 2 else JV[2])
    l, r = _limbs(gest, t, x, y + 4, 12, 24)                                                                         # frilly oral arms used as hands
    for a in (l, r):
        L.line([a[0:2], a[2:4], a[4:6]], '#ff8a9a', 4); L.line([a[0:2], a[2:4], a[4:6]], '#ffc0c8', 2)
        L.ell(a[4], a[5], 3, 3, '#ff8a9a')
    bw = 30 + round(pulse * 2); bh = 30 - round(pulse * 2); cy = y - 26
    L.ell(x, cy, bw, bh, JV[0]); L.ell(x, cy - 2, bw - 3, bh - 3, JV[1]); L.ell(x - 6, cy - 10, bw - 12, bh - 14, JV[2])
    for k in range(-3, 4): L.px(x + k * 8, cy + bh - 2, JV[3])                                                       # rim dots (little glowing bulbs)
    L.ell(x + 2, cy - 14, 10, 6, '#d02a3a'); L.ell(x, cy - 15, 6, 4, '#ff5a5a'); L.px(x - 3, cy - 17, '#ffb0a0')         # famous red core
    L.ell(x - 18, cy - 12, 4, 2, JV[3]); L.px(x - 21, cy - 9, '#ffffff')                                            # gloss
    hy = cy + 3; _eyes(L, x, hy, (-10, 10), blink, emo, look, lid='#2a3080')
    _mouth(L, x, hy + 9, jaw, col='#4a1030', line='#2a3080', w=5, sad=emo == 'sad')
    L.ell(x - 17, hy + 6, 3, 1, '#ff9ad0'); L.ell(x + 17, hy + 6, 3, 1, '#ff9ad0')
    halo = 0.5 + 0.5 * math.sin(t * 2)                                                                               # tiny "immortal" halo
    L.ell(x, cy - bh - 6, 12, 3, '#ffe070' if halo > 0.3 else '#ffd040'); L.ell(x, cy - bh - 6, 9, 1, JV[3])
    _stamp(C, L)


# ------------------------------------------------------------------ SERAFIM, o bicho-preguiça: pelo com alga verde, máscara escura, sorriso eterno
PG = ['#4a3a2a', '#7a6650', '#a08a6c', '#c8b494', '#e8dcc0']
def preguica(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    T = t * 0.6                                                                                                      # everything a bit slower
    L = Layer(108, 192); x, y = 54, 170; y += _bob(T, nod, laugh, 10); jaw = _jaw(t, talk, laugh)
    L.ell(x, y - 30, 24, 32, PG[1]); L.ell(x - 2, y - 28, 15, 22, PG[2])
    for k in range(14):                                                                                              # shaggy fur strokes + green algae patches
        fx = x - 20 + (k * 7) % 40; fy = y - 56 + (k * 11) % 46; L.line([(fx, fy), (fx - 1, fy + 4)], PG[0])
    for (ax_, ay_) in ((x + 14, y - 44), (x - 16, y - 20), (x + 8, y - 14)): L.ell(ax_, ay_, 4, 3, '#6a8a4a'); L.px(ax_ - 1, ay_ - 1, '#8ab060')
    l, r = _limbs(gest, round(T * 10) / 10, x, y, 18, 50)                                                          # long arms, three huge claws
    for a in (l, r):
        L.line([a[0:2], a[2:4], a[4:6]], PG[1], 6); L.line([a[0:2], a[2:4], a[4:6]], PG[2], 3)
        for k in (-1, 0, 1): L.line([(a[4] + k * 2, a[5]), (a[4] + k * 3 - 1, a[5] + 7)], '#efe6d0')
    hx, hy = x, y - 70 + (-2 if laugh else 0) + round(math.sin(T * 1.3) * 1)
    L.ell(hx, hy, 19, 16, PG[2]); L.ell(hx, hy + 2, 15, 12, PG[4])                                                  # round head, pale face
    for k in range(-16, 17, 4): L.line([(hx + k, hy - 15), (hx + k + 1, hy - 18)], PG[1])                           # messy hair
    for s in (-1, 1): L.poly([(hx + s * 3, hy - 3), (hx + s * 14, hy - 2), (hx + s * 15, hy + 3), (hx + s * 4, hy + 2)], PG[0])   # dark eye mask
    for ex in (-8, 8):
        if blink or emo == 'happy' and laugh: L.line([(hx + ex - 2, hy), (hx + ex + 2, hy)], '#1a1008'); continue
        L.ell(hx + ex, hy, 2, 2 + (emo == 'wide'), '#0a0604'); L.px(hx + ex - 1, hy - 1, '#ffffff')
        if emo in ('sad', 'scared'): L.line([(hx + ex - 3, hy - 5), (hx + ex + 3, hy - 4)], PG[0])
    L.ell(hx, hy + 5, 3, 2, '#2a1a10')                                                                               # nose
    my = hy + 10
    if jaw: L.ell(hx, my + jaw // 2, 5, max(1, jaw // 2 + 1), '#4a1a14')
    else: L.line([(hx - 7, my - 2), (hx - 3, my), (hx + 3, my), (hx + 7, my - 2)], '#3a2010')                      # eternal smile
    L.ell(hx - 12, hy + 7, 2, 1, '#e0a090'); L.ell(hx + 12, hy + 7, 2, 1, '#e0a090')
    L.ell(hx + 15, hy - 16, 7, 3, '#5a9a4a'); L.ell(hx + 19, hy - 18, 4, 3, '#7ac060'); L.line([(hx + 12, hy - 15), (hx + 22, hy - 21)], '#3a6a2a')   # leaf on head
    _stamp(C, L)


# ------------------------------------------------------------------ ZECA, a tamarutaca (camarão-louva-a-deus): cores neon, olhos em haste, clavas de soco
ZT = ['#1a7a5a', '#2ab07a', '#5ad8a0', '#a8f0c8']
def tamarutaca(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 170; y += _bob(t, nod, laugh, 18); jaw = _jaw(t, talk, laugh)
    for k in range(5):                                                                                               # segmented armored body, upright
        L.ell(x + 1, y - 14 - k * 11, 20 - k, 8, ZT[0] if k % 2 else ZT[1]); L.ell(x - 4, y - 17 - k * 11, 8, 2, ZT[3])
        L.px(x - 12 + k * 4, y - 12 - k * 11, '#ff6a3a')
    L.poly([(x + 12, y - 6), (x + 30, y - 2), (x + 26, y + 4), (x + 10, y + 2)], '#3a7ad0')                          # blue tail fan
    for s in (-1, 1): L.line([(x + s * 6, y - 4), (x + s * 9, y + 2)], '#ff7a3a', 2)                                # little legs
    punch = gest in ('point', 'slap', 'count', 'hand')
    sw, sy = 14, 56
    for s in (-1, 1):                                                                                                # raptorial club arms, folded like a mantis
        left = s < 0
        if punch and left:
            ph = (t * 1.4) % 1.0; ext = 1.0 if ph < 0.12 else max(0.0, 1 - (ph - 0.12) * 3)                        # lightning-fast strike, slow reload
            sx0, sy0 = x - sw, y - sy; hx_, hy_ = round(sx0 - 6 - 22 * ext), round(sy0 + 6 - 4 * ext)
            L.line([(sx0, sy0), (round(sx0 - 6 - 10 * ext), sy0 + 8), (hx_, hy_)], '#ff7a3a', 4)
            L.ell(hx_, hy_, 5, 4, '#ff4a2a'); L.ell(hx_ - 1, hy_ - 1, 2, 2, '#ffb080')
            if ext > 0.9:
                L.ell(hx_ - 8, hy_, 5, 5, '#e8fbff'); L.ell(hx_ - 8, hy_, 3, 3, '#a0e8ff')                           # cavitation bubble flash
                for k in range(6): L.px(hx_ - 8 + round(math.cos(k) * 8), hy_ + round(math.sin(k) * 8), '#ffffff')
        else:
            sx0, sy0 = x + s * sw, y - sy; wob = round(math.sin(t * 5 + s) * 1)
            L.line([(sx0, sy0), (sx0 + s * 9, sy0 + 10), (sx0 + s * 4, sy0 - 2 + wob)], '#ff7a3a', 4)
            L.ell(sx0 + s * 4, sy0 - 3 + wob, 4, 3, '#ff4a2a')
    hx, hy = x, y - 72 + (-2 if laugh else 0)
    L.ell(hx, hy, 14, 9, ZT[1]); L.ell(hx - 3, hy - 3, 7, 3, ZT[3])
    for k, s in enumerate((-1, 1)):                                                                                 # antennae + orange antennal scales
        L.line([(hx + s * 4, hy - 6), (hx + s * 18, hy - 24 + round(math.sin(t * 4 + k) * 2)), (hx + s * 26, hy - 20)], '#ffd040')
        L.ell(hx + s * 10, hy - 10, 4, 2, '#ff9a3a')
    for k, s in enumerate((-1, 1)):                                                                                 # eyes on stalks, each moving on its own
        wx = round(math.sin(t * 1.9 + k * 2.3) * 3); wy = round(math.cos(t * 1.3 + k * 1.7) * 2)
        ex_, ey_ = hx + s * 7 + wx, hy - 16 + wy
        L.line([(hx + s * 4, hy - 7), (ex_, ey_)], ZT[0], 3)
        if blink: L.line([(ex_ - 3, ey_), (ex_ + 3, ey_)], '#0a2a1a'); continue
        L.ell(ex_, ey_, 4, 4 + (emo == 'wide'), '#3a50c0'); L.rect(ex_ - 3, ey_ - 1, 7, 1, '#ffe070')             # trinocular stripe across the eye
        L.ell(ex_ + (look if look in (-1, 0, 1) else 0), ey_, 1, 1, '#0a0a18'); L.px(ex_ - 2, ey_ - 2, '#ffffff')
    _mouth(L, hx, hy + 5, jaw, col='#3a0a10', line='#0a3a2a', w=5, sad=emo == 'sad')
    if emo in ('angry', 'wide'): L.line([(hx - 9, hy - 4), (hx - 3, hy - 2)], '#0a3a2a'); L.line([(hx + 9, hy - 4), (hx + 3, hy - 2)], '#0a3a2a')
    _stamp(C, L)


GUESTS = {'agua_viva': agua_viva, 'preguica': preguica, 'tamarutaca': tamarutaca}


# ------------------------------------------------------------------ DONA MEL, um pote de mel de 3 mil anos (tumba egípcia): pote de barro, tampa-chapéu, mel escorrendo
ML = ['#8a4a1a', '#c07a2a', '#e8a838', '#ffd060', '#fff0a0']
def mel(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 150; y += _bob(t, nod, laugh, 12); jaw = _jaw(t, talk, laugh)
    l, r = _limbs(gest, t, x, y, 20, 46)                                                                             # little clay arms
    for a in (l, r):
        L.line([a[0:2], a[2:4], a[4:6]], '#9a5a2a', 5); L.line([a[0:2], a[2:4], a[4:6]], '#c08050', 3); L.ell(a[4], a[5], 3, 3, '#c08050')
    L.ell(x, y - 34, 27, 34, '#9a5a2a'); L.ell(x - 4, y - 38, 20, 26, '#b8743a'); L.ell(x - 10, y - 46, 6, 10, '#d8955a')   # round clay jar
    L.rect(x - 15, y - 72, 30, 8, '#8a4a20'); L.rect(x - 13, y - 71, 26, 2, '#b06a34')                                # neck
    for k in range(6): L.px(x - 18 + k * 7, y - 30 + (k % 2) * 2, '#e8c070'); L.px(x - 15 + k * 6, y - 18, '#3a7ab0')   # painted egyptian band
    L.line([(x - 22, y - 26), (x + 22, y - 26)], '#3a7ab0'); L.line([(x - 20, y - 14), (x + 20, y - 14)], '#e8c070')
    drip = (t * 0.5) % 1.0                                                                                           # honey dripping from the rim
    L.ell(x + 10, y - 66, 7, 3, ML[2]); L.line([(x + 14, y - 66), (x + 15, y - 60 + round(drip * 12))], ML[2], 3); L.ell(x + 15, y - 59 + round(drip * 12), 2, 2, ML[3])
    hx, hy = x - 2, y - 44
    for ex in (-8, 8):
        if blink: L.line([(hx + ex - 3, hy), (hx + ex + 3, hy)], '#2a1006'); continue
        L.ell(hx + ex, hy, 3, 3 + (emo == 'wide'), '#fff6e0'); L.rect(hx + ex - 1, hy - 1, 2, 3, '#1a0a04'); L.px(hx + ex, hy - 1, '#ffffff')
        L.line([(hx + ex - 4, hy - 1), (hx + ex - 6, hy + 1)], '#1a0a04')                                          # egyptian eyeliner
        if emo in ('sad', 'scared'): L.line([(hx + ex - 3, hy - 6), (hx + ex + 3, hy - 5)], '#5a2a10')
    _mouth(L, hx, hy + 9, jaw, col='#4a1808', line='#4a2010', w=5, sad=emo == 'sad')
    L.ell(hx - 13, hy + 5, 3, 1, '#e88a6a'); L.ell(hx + 13, hy + 5, 3, 1, '#e88a6a')
    L.ell(x, y - 75, 18, 5, '#7a3a14'); L.ell(x, y - 78, 13, 4, '#a0582a'); L.ell(x, y - 82, 4, 3, '#c07a3a')         # lid worn like a hat
    for k in range(5): L.px(x - 10 + k * 5, y - 77, '#e8c070')
    _stamp(C, L)


# ------------------------------------------------------------------ VÊNUS, o planeta: bola amarelada com nuvens girando AO CONTRÁRIO, calor saindo
VN = ['#9a6a2a', '#d0a050', '#ecc878', '#fbe6b0']
def venus(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x = 54; y = 130 + round(math.sin(t * 1.2) * 2) + _bob(t, nod, laugh, 10); jaw = _jaw(t, talk, laugh)
    for k in range(5):                                                                                               # heat shimmer rising
        hx_ = x - 24 + k * 12; ph = (t * 0.8 + k * 0.23) % 1.0
        L.line([(hx_ + round(math.sin(t * 5 + k) * 2), y - 66 - round(ph * 22)), (hx_ + round(math.sin(t * 5 + k + 1) * 2), y - 62 - round(ph * 22))], '#ff8a3a' if k % 2 else '#ffb050')
    l, r = _limbs(gest, t, x, y + 6, 30, 30)
    for a in (l, r): L.line([a[0:2], a[2:4], a[4:6]], VN[1], 4); L.ell(a[4], a[5], 3, 3, VN[2])
    R = 32; L.ell(x, y - 26, R, R, VN[1]); L.ell(x - 4, y - 30, R - 5, R - 5, VN[2])
    sh = (t * 9) % 64                                                                                                # cloud bands drifting right-to-left (retrograde)
    for k, (yy, w) in enumerate(((-46, 18), (-36, 26), (-16, 28), (-6, 22), (4, 14))):
        for q in range(3):
            cx_ = x + 40 - round((sh + q * 22 + k * 9) % 66) ; 
            if abs(cx_ - x) < w: L.line([(cx_ - 5, y + yy), (cx_ + 5, y + yy)], VN[3] if (k + q) % 2 else VN[0])
    L.ell(x - 14, y - 46, 6, 3, '#fff6d8')
    hy = y - 28
    for ex in (-10, 10):
        if blink: L.line([(x + ex - 3, hy), (x + ex + 3, hy)], '#5a3a10'); continue
        L.ell(x + ex, hy, 3, 3 + (emo == 'wide'), '#fffaf0'); L.rect(x + ex - 1, hy - 1, 2, 3, '#2a1606'); L.px(x + ex, hy - 1, '#ffffff')
        if emo in ('sad', 'scared'): L.line([(x + ex - 3, hy - 6), (x + ex + 3, hy - 5)], VN[0])
    _mouth(L, x, hy + 10, jaw, col='#6a1a08', line='#6a3a10', w=6, sad=emo == 'sad')
    for s in (-1, 1): L.ell(x + s * 16, hy + 7, 3, 1, '#ff8a5a')
    for k in range(3): L.px(x + 22 + k * 2, hy - 2 + k * 3, '#7ad0ff')                                               # sweat drops (it's hot)
    _stamp(C, L)


# ------------------------------------------------------------------ LIA, a lontra-marinha: pelo denso, cara clara, bigodes, pedra favorita no bolso
LT = ['#3a2416', '#5a3a24', '#7a5236', '#a07a58', '#e8dcc8']
def lontra(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 164; y += _bob(t, nod, laugh, 14); jaw = _jaw(t, talk, laugh)
    L.ell(x, y - 28, 20, 30, LT[1]); L.ell(x - 2, y - 26, 13, 22, LT[2])
    for k in range(10): L.px(x - 14 + (k * 7) % 28, y - 50 + (k * 9) % 40, LT[3])                                  # fur sheen
    holding = gest in ('chest', 'cast', 'hand', 'count')
    l, r = _limbs('chest' if gest == 'rest' else gest, t, x, y, 15, 48)
    for a in (l, r): L.line([a[0:2], a[2:4], a[4:6]], LT[1], 5); L.ell(a[4], a[5], 3, 3, LT[0])
    if holding: L.ell(r[4] - 2, r[5] - 2, 5, 4, '#8a8a94'); L.ell(r[4] - 4, r[5] - 4, 2, 1, '#c0c0ca')               # favourite rock
    hx, hy = x, y - 64 + (-2 if laugh else 0)
    for s in (-1, 1): L.ell(hx + s * 14, hy - 10, 4, 4, LT[1]); L.px(hx + s * 14, hy - 10, LT[3])                     # small round ears
    L.ell(hx, hy, 17, 14, LT[2]); L.ell(hx, hy + 3, 13, 10, LT[4]); L.ell(hx - 4, hy - 6, 6, 3, LT[3])               # pale face
    for ex in (-7, 7):
        if blink or (laugh and emo == 'happy'): L.line([(hx + ex - 2, hy - 1), (hx + ex + 2, hy - 1)], '#120a06'); continue
        L.ell(hx + ex, hy - 1, 2, 2 + (emo == 'wide'), '#0a0604'); L.px(hx + ex - 1, hy - 2, '#ffffff')
        if emo in ('sad', 'scared'): L.line([(hx + ex - 3, hy - 6), (hx + ex + 3, hy - 5)], LT[1])
    L.ell(hx, hy + 4, 4, 3, '#2a1a14'); L.px(hx - 1, hy + 3, '#6a5a54')                                              # big nose
    my = hy + 9
    if jaw: L.ell(hx, my + jaw // 2, 4, max(1, jaw // 2 + 1), '#5a1a18')
    else: L.line([(hx - 4, my), (hx, my + 1), (hx + 4, my)], '#3a2016')
    for s in (-1, 1):                                                                                                # whiskers
        for k in (-1, 1): L.line([(hx + s * 6, hy + 6 + k), (hx + s * 17, hy + 4 + k * 3)], '#f8f4ec')
    L.ell(hx - 11, hy + 7, 2, 1, '#e0a0a0'); L.ell(hx + 11, hy + 7, 2, 1, '#e0a0a0')
    _stamp(C, L)


GUESTS.update({'mel': mel, 'venus': venus, 'lontra': lontra})
