"""MOTOR 10 — criaturas ORIGINAIS do Mago Pixel para as batalhas (pixel art lateral, desenhadas no código).
SOCARÃO: inspirado no camarão-louva-a-deus (tamarutaca) — escudo de carapaça grande, corpo que afina até o leque da
  cauda, cores de arco-íris, olhos em pedúnculo listrados, garra-martelo dobrada que DISPARA para a frente. Vira à direita.
TARDIGRAU: inspirado no tardígrado — corpo gordinho em gomos, 8 patinhas redondas com garras, focinho em tubo,
  bochechas; forma 'barril' (criptobiose) encolhida e blindada. Vira para a esquerda.
Coordenadas do mundo (216x384) com os pés em (x, y); s = escala; flash de dano é feito pelo motor (tinta branca)."""
import math, random

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, k):
    a = hexc(a) if isinstance(a, str) else a; b = hexc(b) if isinstance(b, str) else b; k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
CONT = (22, 14, 30)
class _Seguro:
    """ImageDraw proxy that normalizes boxes (mirrored creatures produce x1 < x0)"""
    def __init__(self, d): self._d = d
    def __getattr__(self, k):
        f = getattr(self._d, k)
        if k in ('rectangle', 'ellipse', 'arc', 'chord', 'pieslice', 'rounded_rectangle'):
            def g(xy, *a, **kw):
                x0, y0, x1, y1 = xy; return f([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], *a, **kw)
            return g
        return f
def _ell(d, cx, cy, rx, ry, fill, out=True, ow=1.2):
    if out: d.ellipse([cx - rx - ow, cy - ry - ow, cx + rx + ow, cy + ry + ow], fill=CONT)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)
def _seg(d, a, b, w, fill):
    d.line([a, b], fill=CONT, width=max(1, int(w + 2))); d.line([a, b], fill=fill, width=max(1, int(w)))
    for p in (a, b): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=fill)

# ------------------------------------------------------------------ SOCARÃO
def socarao(d, x, y, t, s=1.0, soco=0.0, dano=0.0):
    """soco: 0 club folded under the head .. 1 club shot straight forward"""
    d = _Seguro(d); S = lambda v: v * s
    bob = math.sin(t * 3.2) * 1.0 * (1 - soco); rx = -dano * 6 + soco * 3
    X = lambda v: x + S(v) + rx; Y = lambda v: y - S(v) + bob
    VERDE, VERDE_C, VERDE_E = (52, 168, 104), (132, 228, 150), (26, 102, 72)
    LAR, AZUL, TURQ, ROSA = (246, 126, 52), (64, 140, 246), (64, 220, 210), (250, 96, 140)
    for k in range(5):                                                                                       # orange walking legs
        lx = -12 + k * 6; sw = math.sin(t * 6 + k) * 1.0
        _seg(d, (X(lx), Y(9)), (X(lx + 1.5 + sw), Y(1)), S(1.6), LAR)
    pts = [(-30, 15), (-46, 26), (-50, 16), (-48, 6), (-30, 10)]                                              # tail fan (blue → turquoise, eye spots)
    d.polygon([(X(a), Y(b)) for a, b in pts], fill=CONT)
    d.polygon([(X(a), Y(b)) for a, b in [(-31, 14.5), (-45, 24.5), (-48.5, 16), (-46.5, 7.5), (-31, 10.5)]], fill=AZUL)
    d.polygon([(X(a), Y(b)) for a, b in [(-36, 13.5), (-44, 21), (-46, 16), (-44, 10), (-36, 11)]], fill=TURQ)
    for k, (ex, ey) in enumerate(((-42, 20), (-43, 12))): _ell(d, X(ex), Y(ey), S(1.6), S(1.6), ROSA, out=False)
    for k in range(5):                                                                                       # abdomen: growing toward the front
        cx = -27 + k * 6.2; r = 5.2 + k * 0.9; cy = 14 + k * 0.7
        _ell(d, X(cx), Y(cy), S(r * 0.82), S(r), VERDE)
        d.arc([X(cx - r * 0.7), Y(cy + r * 0.9), X(cx + r * 0.7), Y(cy - r * 0.3)], 200, 330, fill=VERDE_C, width=max(1, int(S(1.4))))
        d.line([(X(cx + r * 0.75), Y(cy - r * 0.8)), (X(cx + r * 0.75), Y(cy + r * 0.8))], fill=VERDE_E)
        d.point((X(cx - 1), Y(cy + r * 0.4)), fill=(255, 220, 120))                                           # yellow dots
    _ell(d, X(10), Y(19), S(11), S(11), VERDE)                                                                 # carapace shield
    d.arc([X(1), Y(29), X(19), Y(10)], 195, 330, fill=VERDE_C, width=max(1, int(S(2.2))))
    _ell(d, X(18), Y(20), S(7.5), S(7.5), mix(VERDE, TURQ, 0.35))                                               # head
    for k, (ex, ey) in enumerate(((16, 35), (23, 34))):                                                         # stalked rainbow-band eyes
        _seg(d, (X(ex - 1.5), Y(25)), (X(ex), Y(ey - 3)), S(1.4), VERDE)
        _ell(d, X(ex), Y(ey), S(4.2), S(3.4), (252, 236, 110))
        for bnd, cb in enumerate((ROSA, (96, 210, 252), ROSA)): yy = Y(ey + 1.7 - bnd * 1.7); d.line([(X(ex - 3.6), yy), (X(ex + 3.6), yy)], fill=cb)
        d.rectangle([X(ex + 0.6), Y(ey + 1.6), X(ex + 1.8), Y(ey + 0.4)], fill=(255, 255, 255))
    for k in range(2): d.line([(X(24), Y(22)), (X(36 + k * 5), Y(30 + k * 6))], fill=(250, 170, 90))          # antennae
    d.polygon([(X(24), Y(24)), (X(33), Y(28)), (X(25), Y(20))], fill=(250, 170, 90))                           # antennal scale
    # raptorial club: folded (pointing down-back) → straight forward
    ang = math.radians(-115 + 115 * soco); L1 = 8; bx, by = 19, 12
    ex, ey = bx + math.cos(ang) * L1, by + math.sin(ang) * L1
    a2 = ang + math.radians(80 * (1 - soco)); cx2, cy2 = ex + math.cos(a2) * 7, ey + math.sin(a2) * 7
    _seg(d, (X(bx), Y(by)), (X(ex), Y(ey)), S(2.6), LAR); _seg(d, (X(ex), Y(ey)), (X(cx2), Y(cy2)), S(3.2), ROSA)
    _ell(d, X(cx2), Y(cy2), S(3.4), S(3.4), (255, 120, 150)); d.point((X(cx2 - 1), Y(cy2 + 1.2)), fill=(255, 235, 240))

# ------------------------------------------------------------------ TARDIGRAU
def tardigrau(d, x, y, t, s=1.0, barril=0.0, dano=0.0):
    """barril: 0 (walking 'water bear') .. 1 (tun: legs in, shrunken, armored shell); faces left"""
    d = _Seguro(d); S = lambda v: v * s; b = barril
    bob = math.sin(t * 2.6) * 1.2 * (1 - b); rx = dano * 6
    X = lambda v: x - S(v) + rx; Y = lambda v: y - S(v) + bob
    CORPO = mix((238, 200, 168), (196, 146, 104), b); SOMBRA = mix((212, 166, 132), (150, 104, 72), b); LUZ = (255, 236, 214)
    w = 25 * (1 - 0.3 * b); h = 13 * (1 - 0.25 * b); cy = 7 + h
    if b < 0.9:                                                                                              # 4 pairs of round stubby legs with tiny claws
        ll = 7 * (1 - b)
        for k in range(4):
            lx = -18 + k * 12; sw = math.sin(t * 5 + k * 1.3) * 1.4 * (1 - b)
            for side, dx, col in ((1, 2.5, SOMBRA), (0, 0, CORPO)):
                px = lx + dx + sw * (1 if side else -1)
                _ell(d, X(px), Y(6 - ll * 0.3), S(3.4), S(ll * 0.55 + 1.6), col)
                for c in range(3): d.line([(X(px - 2 + c * 2), Y(6 - ll * 0.85)), (X(px - 2.6 + c * 2), Y(5 - ll))], fill=(70, 46, 40))
    for k in range(4):                                                                                       # body in plump segments
        sx = -w + 8 + k * (2 * w - 16) / 3; _ell(d, X(sx), Y(cy), S(w / 3.2 + 3), S(h), CORPO)
    for k in range(4):
        sx = -w + 8 + k * (2 * w - 16) / 3
        d.arc([X(sx + w / 3.2), Y(cy + h - 1), X(sx - w / 3.2), Y(cy - h + 2)], 250, 290, fill=SOMBRA, width=max(1, int(S(1.2))))
        d.arc([X(sx + w / 4), Y(cy + h - 1), X(sx - w / 4), Y(cy + h * 0.1)], 200, 340, fill=LUZ, width=max(1, int(S(1.4))))
    r = random.Random(4)
    for k in range(int(22 * s)): d.point((X(r.uniform(-w + 5, w - 5)), Y(cy + r.uniform(-h + 4, h - 4))), fill=mix(CORPO, (120, 160, 90), 0.45))
    if b < 0.75:                                                                                              # head: snout tube, big cute eye, blush
        hx = w + 3; _ell(d, X(hx), Y(cy + 1), S(8.5), S(8.2), CORPO)
        d.ellipse([X(hx + 13), Y(cy + 2.2), X(hx + 7), Y(cy - 1.2)], fill=CONT); d.ellipse([X(hx + 12.2), Y(cy + 1.4), X(hx + 7.5), Y(cy - 0.4)], fill=SOMBRA)
        d.ellipse([X(hx + 3.5), Y(cy + 6.5), X(hx - 0.5), Y(cy + 2.5)], fill=CONT); d.rectangle([X(hx + 2.6), Y(cy + 5.6), X(hx + 1.6), Y(cy + 4.6)], fill=(255, 255, 255))
        d.ellipse([X(hx + 1), Y(cy + 0.5), X(hx - 3), Y(cy - 1.5)], fill=(250, 150, 150))
    else:                                                                                                       # tun: armored rings + shield shimmer
        for k in range(4): d.arc([X(w - k * w * 0.5), Y(cy + h), X(w - (k + 1) * w * 0.5), Y(cy - h)], 70, 290, fill=SOMBRA, width=max(1, int(S(1.5))))
        a = 0.5 + 0.5 * math.sin(t * 6)
        d.ellipse([X(w + 7), Y(cy + h + 7), X(-w - 7), Y(cy - h - 7)], outline=mix((120, 220, 255), (255, 255, 255), a), width=max(1, int(S(1.6))))
        for k in range(6):
            ang = t * 2 + k * 1.05; d.point((X(math.cos(ang) * (w + 7)), Y(cy + math.sin(ang) * (h + 7))), fill=(255, 255, 255))
