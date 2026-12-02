"""Convidados do lote 5 (aprovados pela Viral War Room, reunião R001):
lula-colossal (às cegas: só o olho no escuro, depois adulta que encolhe até filhote), asteroide Phaethon (borda incandescente
escorrendo), a Lua (cinza-perolada, olheiras, caixa de mudança) e o meteorito Bendegó (ferro-níquel com marcas de derretimento).
STATE é preenchido pelos módulos de efeito (fx_*.py) a cada quadro: modo da lula, escala, posição do olho no mundo etc."""
import math
import estudio as ST
from scene import Layer
from convidados import _bob, _jaw
from convidados2 import _stamp, _limbs, _mouth
STATE = {}
AY = 170
def to_world(lx, ly, dx=0, ay=AY):
    """layer pixel -> world pixel (same transform as _stamp: anchor (54, ay), scale 0.8)"""
    return ST.JX + dx + (lx - 54) * 0.8, ST.FEET - 4 + (ly - ay) * 0.8

def _eyes(L, hx, hy, dx, blink, emo, look, iris='#140a18', lid='#000000', r=2):
    for ex in dx:
        if blink: L.line([(hx + ex - 2, hy), (hx + ex + 2, hy)], lid); continue
        L.ell(hx + ex, hy, r + 1, r + 1 + (emo == 'wide'), '#fbf6ff'); L.rect(hx + ex - 1 + (look if look in (-1, 0, 1) else 0), hy - 1, 2, 3, iris); L.px(hx + ex, hy - 1, '#ffffff')
        if emo in ('sad', 'scared'): L.line([(hx + ex - 3, hy - 5), (hx + ex + 3, hy - 4)], lid)

# ------------------------------------------------------------------ LULA-COLOSSAL: manto vermelho translúcido, olho gigante azul, braços com ganchos
LC = ['#7a1a2a', '#b02a40', '#d8506a', '#f08aa0', '#ffd0d8']
def lula(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    k = STATE.get('lula_k', 1.0)                                                                     # 1 = adulta, ~0.35 = filhote
    L = Layer(108, 192); x, y = 54, 170; y += _bob(t, nod, laugh, 10); jaw = _jaw(t, talk, laugh)
    ax_, ay_ = x, y - 62                                                                             # shrink toward a point above the desk
    def P(px, py): return (ax_ + (px - ax_) * k, ay_ + (py - ay_) * k)
    def ell(cx, cy, rx, ry, c):
        a, b = P(cx, cy); L.ell(round(a), round(b), max(1, round(rx * k)), max(1, round(ry * k)), c)
    for i in range(8):                                                                               # arms with hooks, curling under the desk
        ph = t * 1.6 + i * 0.8; bx = x - 30 + i * 8.5; pts = []
        for s in range(9):
            pts.append(P(bx + math.sin(ph + s * 0.6) * (2 + s * 0.9), y - 26 + s * 6))
        L.line([(round(a), round(b)) for a, b in pts], LC[1 + i % 2], max(1, round(3 * k)))
        for s in (3, 6): a, b = pts[s]; L.px(round(a) + 1, round(b), '#f0e0c0')
    ell(x + 2, y - 52, 26, 40, LC[0]); ell(x - 2, y - 56, 20, 32, LC[1]); ell(x - 8, y - 70, 8, 14, LC[2])                    # mantle
    for i in range(6): a, b = P(x - 14 + i * 6, y - 40 + (i % 2) * 6); L.px(round(a), round(b), LC[3])                    # chromatophores
    ell(x - 1, y - 92, 14, 6, LC[1]); ell(x - 1, y - 96, 8, 4, LC[2])                                                    # fins on top
    ex_, ey_ = x - 9, y - 50                                                                         # THE eye (27 cm)
    a, b = P(ex_, ey_); er = max(2, round(11 * k))
    L.ell(round(a), round(b), er + 1, er + 1, '#1a0a14'); L.ell(round(a), round(b), er, er, '#cfe8ff')
    if blink or STATE.get('lula_blink'): L.rect(round(a) - er, round(b) - 1, 2 * er + 1, 2, '#1a0a14')
    else:
        L.ell(round(a) + (look if look in (-1, 0, 1) else 0), round(b), max(1, round(6 * k)), max(1, round(6 * k)), '#2a6ad8')
        L.ell(round(a), round(b), max(1, round(3 * k)), max(1, round(3 * k)), '#06060e'); L.px(round(a) - max(1, round(3 * k)), round(b) - max(1, round(3 * k)), '#ffffff')
    STATE['eye_world'] = to_world(a, b); STATE['eye_r_world'] = er * 0.8
    m, n = P(x + 6, y - 28)                                                                         # small beak-mouth between the arms
    if jaw: L.ell(round(m), round(n) + jaw // 2, max(1, round(4 * k)), max(1, jaw // 2 + 1), '#2a0610')
    else: L.line([(round(m) - 3, round(n)), (round(m) + 3, round(n))], '#2a0610')
    if k < 0.6:                                                                                      # baby: cheeks
        L.ell(round(a) + 6, round(b) + 4, 2, 1, '#ff9ab0')
    _stamp(C, L)

# ------------------------------------------------------------------ PHAETHON: rocha escura, borda incandescente que escorre
PH = ['#2a2224', '#3e3436', '#584a4a', '#766462']
def phaethon(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 150; y += _bob(t, nod, laugh, 12); jaw = _jaw(t, talk, laugh)
    sneeze = STATE.get('espirro', 0.0)
    cy = y - 44 - round(sneeze * 4)
    l, r = _limbs(gest, t, x, y + 6, 26, 46)
    for a in (l, r): L.line([a[0:2], a[2:4], a[4:6]], PH[1], 5); L.ell(a[4], a[5], 4, 3, PH[2])
    for i, (ox, oy, rx, ry) in enumerate(((0, 0, 32, 30), (-14, -10, 16, 14), (14, 8, 18, 16), (8, -16, 14, 12))):          # lumpy body
        L.ell(x + ox, cy + oy, rx, ry, PH[0] if i == 0 else PH[1])
    for i in range(36):                                                                              # glowing rim (heat) — flickers
        a = i / 36 * math.tau; rr = 31 + 2 * math.sin(a * 3)
        hot = 0.6 + 0.4 * math.sin(t * 6 + i)
        c = '#ffd060' if hot > 0.85 else ('#ff8a30' if hot > 0.55 else '#d04010')
        L.px(round(x + rr * math.cos(a)), round(cy + rr * 0.95 * math.sin(a)), c)
    for i in range(5):                                                                               # molten drips running down
        ph = (t * 0.7 + i * 0.21) % 1.0; dx_ = -20 + i * 10; L.line([(x + dx_, cy + 26), (x + dx_, cy + 26 + round(ph * 10))], '#ff8a30')
        L.px(x + dx_, cy + 27 + round(ph * 10), '#ffd060')
    for (ox, oy, rr) in ((-12, 10, 4), (10, -6, 3), (16, 14, 5), (-4, -18, 3)): L.ell(x + ox, cy + oy, rr, rr - 1, PH[0])   # craters
    hx, hy = x - 4, cy - 2; _eyes(L, hx, hy, (-8, 6), blink or sneeze > 0.5, emo, look, iris='#ff6a20', lid='#ffb040')
    _mouth(L, hx, hy + 10, jaw, col='#ff5a10', line='#ffb040', w=5, sad=emo == 'sad')
    _stamp(C, L)

# ------------------------------------------------------------------ LUA: cinza-perolada, crateras, olheiras, caixa 'COISAS DA LUA'
LU = ['#8a8a96', '#b4b4c0', '#d6d6e0', '#eeeef6']
def lua(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 152; y += _bob(t, nod, laugh, 8); jaw = _jaw(t, talk, laugh)
    cy = y - 52 + STATE.get('lua_dy', 0)
    L.ell(x, cy, 30, 30, LU[1]); L.ell(x - 6, cy - 6, 22, 22, LU[2]); L.ell(x - 12, cy - 14, 8, 6, LU[3])
    for (ox, oy, rr) in ((12, -12, 5), (-16, 8, 4), (8, 14, 6), (18, 4, 3), (-6, -20, 3)):                                  # craters
        L.ell(x + ox, cy + oy, rr, rr - 1, LU[0]); L.ell(x + ox - 1, cy + oy - 1, max(1, rr - 2), max(1, rr - 3), LU[1])
    hx, hy = x - 2, cy - 2
    for ex in (-9, 7): L.ell(hx + ex, hy + 4, 4, 2, '#9a90b0')                                        # olheiras
    _eyes(L, hx, hy, (-9, 7), blink, emo, look, iris='#3a3a5a', lid='#6a6a80')
    _mouth(L, hx, hy + 12, jaw, col='#4a3a5a', line='#6a5a7a', w=5, sad=emo in ('sad', 'serious'))
    if STATE.get('lua_caixa', True):                                                                  # cardboard moving box held in front
        bx, by = x - 2, y - 20
        L.rect(bx - 22, by - 12, 44, 26, '#b8864a'); L.rect(bx - 22, by - 12, 44, 4, '#d8a868'); L.line([(bx, by - 12), (bx, by - 8)], '#8a5a2a')
        L.rect(bx - 14, by - 2, 28, 7, '#f0e6d0'); L.line([(bx - 11, by + 1), (bx + 11, by + 1)], '#5a4a3a')                   # label (text added at high res)
        for s in (-1, 1): L.ell(bx + s * 22, by - 2, 3, 3, LU[1])                                     # hands
    STATE['lua_world'] = to_world(x, cy); STATE['lua_r_world'] = 30 * 0.8
    _stamp(C, L)

# ------------------------------------------------------------------ BENDEGÓ: ferro-níquel, marcas de polegar (regmaglitos), brilho metálico
BG_ = ['#2a3038', '#3e4650', '#56606c', '#7a8694', '#b8c4d0']
def bendego(C, t, talk, gest, emo, blink, nod=0.0, laugh=False, look=-1):
    L = Layer(108, 192); x, y = 54, 146; y += _bob(t, nod, laugh, 6); jaw = _jaw(t, talk, laugh)
    cy = y - 30; wet = STATE.get('molhado', 0.0)
    pts = [(x - 40, cy + 14), (x - 34, cy - 14), (x - 12, cy - 26), (x + 18, cy - 24), (x + 40, cy - 6), (x + 42, cy + 16), (x + 10, cy + 24), (x - 22, cy + 24)]
    L.poly(pts, BG_[1]); L.poly([(px * 0.85 + x * 0.15 - 2, py * 0.85 + cy * 0.15 - 3) for px, py in pts], BG_[2])
    for (ox, oy, rr) in ((-20, -4, 5), (-6, -12, 4), (10, -8, 5), (24, 2, 4), (-26, 10, 4), (6, 10, 5), (28, -12, 3)):   # regmaglypts
        L.ell(x + ox, cy + oy, rr, rr - 1, BG_[0]); L.px(x + ox - 1, cy + oy - 1, BG_[3])
    sh = (t * 0.25) % 1.0                                                                            # metallic glint sweeping
    gx = x - 40 + sh * 90; L.line([(round(gx), cy - 18), (round(gx) + 6, cy + 18)], BG_[4]) if 0 < sh < 0.8 else None
    hx, hy = x - 6, cy - 8; _eyes(L, hx, hy, (-9, 7), blink, emo, look, iris='#1a2230', lid=BG_[0])
    _mouth(L, hx, hy + 11, jaw, col='#101418', line=BG_[0], w=5, sad=emo == 'sad')
    if wet > 0:                                                                                       # dripping after the creek
        for i in range(6): L.px(x - 30 + i * 12, cy + 26 + round((t * 3 + i) % 4), '#7ac0ff')
    _stamp(C, L)

GUESTS = {'lula': lula, 'phaethon': phaethon, 'lua': lua, 'bendego': bendego}
