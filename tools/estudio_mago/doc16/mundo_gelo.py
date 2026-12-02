"""MOTOR 9 — MUNDOS DA ERA DO GELO em pixel art 16:9 (mundo 384x216, ampliado 5x para 1920x1080).
Cada cena é uma função cena(t, u, p) -> Image RGB 384x216:  t = tempo absoluto (s, para animações contínuas: neve, vento,
piscar de janelas), u = progresso 0..1 da tomada (o gelo cresce, o mar baixa...), p = parâmetros do roteiro.
Tudo é desenhado aqui, com ruído determinístico (mesma entrada → mesmo quadro): nada de imagem de terceiros."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H = 384, 216

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, k): k = max(0.0, min(1.0, k)); a = hexc(a) if isinstance(a, str) else a; b = hexc(b) if isinstance(b, str) else b; return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def grad(img, top, bot, y0=0, y1=H):
    d = ImageDraw.Draw(img)
    for y in range(y0, y1): d.line([(0, y), (W, y)], fill=mix(top, bot, (y - y0) / max(1, y1 - y0 - 1)))
def ridge(seed, n, amp, base, rough=0.55):
    """1-D fractal ridge (midpoint displacement), deterministic"""
    r = random.Random(seed); pts = [base + r.uniform(-amp, amp), base + r.uniform(-amp, amp)]
    a = amp
    while len(pts) < n:
        new = []
        for i in range(len(pts) - 1): new += [pts[i], (pts[i] + pts[i + 1]) / 2 + r.uniform(-a, a)]
        new.append(pts[-1]); pts = new; a *= rough
    return np.interp(np.linspace(0, len(pts) - 1, n), np.arange(len(pts)), pts)
_cache = {}
def ruido2(seed, w, h, escalas=((24, 1.0), (10, 0.5), (4, 0.22))):
    """smooth 2-D value noise in [-1, 1] approx, deterministic"""
    from scipy.ndimage import zoom
    rng = np.random.default_rng(seed); n = np.zeros((h, w))
    for s_, a in escalas:
        g = rng.normal(0, 1, (h // s_ + 3, w // s_ + 3)); z = zoom(g, s_, order=3)[:h, :w]; n += a * z
    return n / sum(a for _, a in escalas)
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

# ------------------------------------------------------------------ shared particles
def neve(img, t, dens, vento=0.0, seed=3, cor=(235, 245, 255), big=True):
    if dens <= 0: return
    d = ImageDraw.Draw(img); r = random.Random(seed); n = int(260 * dens)
    for i in range(n):
        x0, y0, sp, ph, sz = r.uniform(0, W), r.uniform(0, H), r.uniform(10, 26), r.uniform(0, 6.28), r.random()
        y = (y0 + t * sp) % (H + 6) - 3; x = (x0 + t * (vento * 40 + 4) + math.sin(t * 1.3 + ph) * 3) % W
        if big and sz > 0.82: d.rectangle([x, y, x + 1, y + 1], fill=cor)
        else: d.point((x, y), fill=mix(cor, (120, 140, 170), 0.3 if sz < 0.4 else 0))
def vinheta(img, k=0.55):
    a = cached(('vin', k), lambda: _vin(k)); return Image.fromarray((np.asarray(img).astype(np.float32) * a).astype(np.uint8))
def _vin(k):
    yy, xx = np.mgrid[:H, :W]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return (1 - k * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None].astype(np.float32)

# ------------------------------------------------------------------ 1. CIDADE CONGELANDO
def _predios():
    r = random.Random(11); bs = []; x = -4
    while x < W:
        w = r.randint(14, 30); h = r.randint(40, 120) if r.random() < 0.8 else r.randint(120, 150)
        bs.append((x, w, h, r.choice(['#1a2440', '#202a4a', '#182036', '#26304e']), r.randint(0, 999))); x += w + r.randint(1, 4)
    return bs
def cidade(t, u, p):
    g = lerp(p.get('gelo_de', 0.0), p.get('gelo_ate', 1.0), ease(u))
    img = Image.new('RGB', (W, H)); grad(img, mix('#2a3c78', '#5a6070', g), mix('#e08a6a', '#a8b0bc', g), 0, 150)
    d = ImageDraw.Draw(img)
    sx, sy = 300, 100 + g * 30; sun = mix('#ffd08a', '#e8eef4', g)                                             # sun sinks and goes pale
    for rr, a in ((22, 0.12), (14, 0.25), (9, 1.0)): d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=mix(mix('#2a3c78', '#5a6070', g), sun, a))
    far = ridge(5, W, 14, 120); [d.line([(x, far[x]), (x, 150)], fill=mix('#3a4a80', '#8a96aa', g)) for x in range(W)]
    muro = ease(min(1, u * 3.0 + 0.25)) * 110; fr = ridge(6, W, 4, 0)                                             # the ice sheet towers behind the city (the hook)
    for x in range(W):
        top = 150 - muro - fr[x] - 6 * math.sin(x * 0.02)
        d.line([(x, top), (x, 150)], fill=mix('#b8d8f0', '#e8f6ff', 0.5 + 0.3 * math.sin(x * 0.15)))
        d.point((x, top), fill='#ffffff')
    for (x, w, h, col, s) in cached('predios', _predios):                                                     # skyline
        top = 168 - h; c = mix(col, '#5a6478', g * 0.5); d.rectangle([x, top, x + w, 168], fill=c)
        if g > 0.15: d.rectangle([x, top, x + w, top + 1 + int(g * 3)], fill=mix('#c8d8ea', '#f4faff', g))    # snow on roofs
        rr = random.Random(s)
        for wy in range(top + 5, 162, 6):
            for wx in range(x + 3, x + w - 2, 5):
                if rr.random() < 0.55 * (1 - g * 0.6):
                    on = (math.sin(t * 0.7 + wx * 0.3 + wy) > -0.85); d.rectangle([wx, wy, wx + 1, wy + 2], fill=mix('#ffd27a', '#9ab8d8', g) if on else c)
        if g > 0.35:                                                                                          # icicles
            for ix in range(x + 2, x + w - 1, 4): d.line([(ix, top + 2), (ix, top + 2 + int((g - 0.35) * 10 * (1 + (ix % 3))))], fill='#dff2ff')
    river = mix('#2a4a7a', '#cfe6f6', ease((g - 0.2) / 0.6)); d.rectangle([0, 172, W, 186], fill=river)       # river freezes
    if g > 0.45:
        for k in range(14): cx = (k * 37 + 11) % W; d.line([(cx, 174), (cx + 9, 182)], fill='#a8c8e0')        # cracks in the ice
    d.rectangle([0, 168, W, 172], fill=mix('#3a3a48', '#e6eef6', g)); d.rectangle([0, 186, W, H], fill=mix('#2a2a36', '#eef6fc', g))
    neve(img, t, 0.15 + g * 0.9, vento=0.3 + g * 0.8)
    if g > 0.6: img = Image.blend(img, Image.new('RGB', (W, H), (220, 232, 244)), (g - 0.6) * 0.55)                # whiteout
    return vinheta(img)

# ------------------------------------------------------------------ 2. GLOBO (capa de gelo + albedo)
def _continentes():
    """stylized continents on an equirectangular texture 360x180 (not a real map — a pixel-art planet)"""
    rng = np.random.default_rng(7); n = np.zeros((180, 360))
    for s, a in ((6, 1.0), (14, 0.5), (30, 0.25)):
        g = rng.normal(0, 1, (180 // s + 2, 360 // s + 2)); n += a * np.kron(g, np.ones((s, s)))[:180, :360]
    from scipy.ndimage import gaussian_filter
    n = gaussian_filter(n, 4, mode='wrap'); return n > 0.35
def globo(t, u, p):
    g = lerp(p.get('gelo_de', 0.1), p.get('gelo_ate', 0.6), ease(u))
    img = Image.new('RGB', (W, H), (4, 6, 18)); d = ImageDraw.Draw(img); r = random.Random(2)
    for _ in range(160): x, y = r.randrange(W), r.randrange(H); d.point((x, y), fill=mix('#3a4a70', '#ffffff', r.random() * (0.6 + 0.4 * math.sin(t * 2 + x))))
    cx, cy, R = (150 if p.get('albedo') else 192), 108, 82
    land = cached('cont', _continentes); yy, xx = np.mgrid[:H, :W]; dx, dy = (xx - cx) / R, (yy - cy) / R; rr = dx * dx + dy * dy; m = rr <= 1
    z = np.sqrt(np.clip(1 - rr, 0, 1)); lat = np.degrees(np.arcsin(np.clip(-dy, -1, 1))); lon = (np.degrees(np.arctan2(dx, z)) + t * 12) % 360
    L = land[np.clip((90 - lat).astype(int), 0, 179), np.clip(lon.astype(int), 0, 359)]
    lim = 90 - g * 55                                                                                            # ice reaches this latitude (both poles, north more)
    ice = (lat > lim + 4 * np.sin(np.radians(lon * 3))) | (lat < -(lim + 8))
    col = np.where(L[..., None], np.array([70, 140, 70]), np.array([30, 80, 170])).astype(np.float32)
    col = np.where((L & (np.abs(lat) < 25))[..., None], np.array([60, 130, 60]), col)
    col = np.where(ice[..., None], np.array([236, 246, 255]), col)
    shade = (0.35 + 0.65 * np.clip(dx * -0.5 + z * 0.8 - dy * 0.2, 0, 1))[..., None]
    a = np.asarray(img).astype(np.float32); a[m] = (col * shade)[m]
    rim = (rr > 0.92) & m; a[rim] = a[rim] * 0.6 + np.array([90, 160, 255]) * 0.4
    img = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(img)
    if p.get('albedo'):                                                                                          # sunlight in, reflected out
        for rr2, a2 in ((26, 0.15), (18, 0.35), (12, 1.0)): d.ellipse([372 - rr2, 108 - rr2, 372 + rr2, 108 + rr2], fill=mix((4, 6, 18), '#ffd860', a2))
        for k in range(6):
            yk = 50 + k * 22; ph = (t * 0.8 + k * 0.17) % 1; x0 = 360; xh = cx + R * 0.8
            bate = (abs((yk - cy) / R) > (np.sin(np.radians(lim)) * 0.9))                                           # hits ice → bounces
            xe = lerp(x0, xh, min(1, ph * 2)); d.line([(x0 - 14, yk), (xe, yk)], fill='#ffd860', width=2)
            if ph > 0.5:
                back = (ph - 0.5) * 2; col_r = '#ffffff' if bate else '#ff9a50'
                if bate: d.line([(xh, yk), (lerp(xh, x0, back), yk - back * 30 * (1 if yk < cy else -1))], fill=col_r, width=2)
                else: d.ellipse([xh - 2, yk - 2, xh + 2, yk + 2], fill='#ff7a30')                                # absorbed → heat
    return vinheta(img, 0.4)

# ------------------------------------------------------------------ 3. GELEIRA x PRÉDIOS (escala)
CHAO_G = 196
def geleira_esc(alt): return (CHAO_G - 34) / (alt * 1.12)                                                       # pixels per meter: the wall always fills the frame
def geleira_marcas(alt):
    passo = next(p_ for p_ in (100, 200, 250, 500, 1000) if alt / p_ <= 6); return [m for m in range(0, int(alt * 1.12) + 1, passo)]
def geleira(t, u, p):
    """ice-sheet front seen from the plain, with a height ruler in meters (numbers drawn by the engine HUD)"""
    alt = p.get('altura_m', 800); k = ease(min(1, u * 2.6)); esc = geleira_esc(alt); chao = CHAO_G
    img = Image.new('RGB', (W, H)); grad(img, '#6a8ab8', '#dce8f4', 0, H); d = ImageDraw.Draw(img)
    hm = alt * k * esc; front = ridge(9, W, 3, 0)
    for x in range(120, 352):
        top = chao - hm - front[x] - (x - 120) * 0.04 * k
        for y in range(int(top), chao):
            band = ((y - top) // 7) % 2; sh = 0.15 * math.sin(x * 0.21 + y * 0.05) + (0.12 if band else 0) - 0.25 * (x - 120) / 232
            d.point((x, y), fill=mix('#9cc6ea', '#e8f6ff', 0.55 + sh))
        d.line([(x, top), (x, top + 2)], fill='#ffffff')
        if (x * 7) % 23 == 0: d.line([(x, top + 6), (x + 1, chao)], fill='#6a9cc8')
    for i in range(9):                                                                                          # tiny generic town at its foot (no size claim)
        bx = 18 + i * 11; bh = 4 + (i * 5) % 7; d.rectangle([bx, chao - bh, bx + 7, chao], fill='#3a4660'); d.point((bx + 3, chao - bh + 2), fill='#ffd27a')
    if p.get('predio_m'):                                                                                       # a real building at TRUE scale (height from the script, with source)
        hb = p['predio_m'] * esc; bx = 104
        d.rectangle([bx, chao - hb, bx + 14, chao], fill='#2a3450'); d.rectangle([bx + 4, chao - hb - 3, bx + 10, chao - hb], fill='#2a3450')
        for wy in range(int(chao - hb) + 3, chao - 2, 4):
            for wx in (bx + 2, bx + 6, bx + 10): d.point((wx, wy), fill='#ffd27a' if (wx + wy) % 3 else '#3a4660')
    d.rectangle([0, chao, W, H], fill='#e8f0f8')
    for m in geleira_marcas(alt): y = chao - m * esc; d.line([(358, y), (368, y)], fill='#20304a'); d.line([(368, y), (368, chao)], fill='#20304a')
    neve(img, t, 0.35, vento=0.6, seed=5)
    return vinheta(img, 0.3)

# ------------------------------------------------------------------ 4. MAR BAIXANDO (corte do litoral)
def mar(t, u, p):
    met = p.get('metros', 120) * ease(u); img = Image.new('RGB', (W, H)); grad(img, '#8ab8e0', '#e4eef6', 0, H); d = ImageDraw.Draw(img)
    esc = 0.62; nivel0 = 90; nivel = nivel0 + met * esc                                                             # pixels per meter (vertical exaggeration)
    def fundo(x): return 70 + x * 0.42 + 6 * math.sin(x * 0.05)                                                  # continental shelf profile (land on the left)
    agua = [(x, nivel) for x in range(W)]
    for x in range(W):
        yb = fundo(x); top = min(yb, nivel) if yb > nivel else yb
        if yb > nivel: d.line([(x, nivel), (x, yb)], fill=mix('#2a6ab0', '#123a70', min(1, (yb - nivel) / 80)))  # water column
        d.line([(x, yb), (x, H)], fill=mix('#c8a870', '#8a6a40', (x % 7) / 7))                                    # seabed / land
        if yb < nivel0 and yb < nivel: d.point((x, yb), fill='#6aa04a')                                           # old land: grass
        elif nivel0 <= yb < nivel: d.point((x, yb), fill='#e0d0a0')                                                # newly exposed seabed: sand
    for x in range(0, W, 2):                                                                                       # waves
        d.point((x, nivel + math.sin(x * 0.3 + t * 3) * 1.2), fill='#dff0ff')
    px = 165; d.rectangle([px, nivel0 - 8, px + 40, nivel0 - 6], fill='#6a4a2a')                                    # old pier stays at old level
    for k in range(5): d.line([(px + k * 10, nivel0 - 6), (px + k * 10, fundo(px + k * 10))], fill='#5a3a1a')
    bx = 230; by = min(fundo(bx + 8) - 4, nivel - 4); d.polygon([(bx, by), (bx + 16, by), (bx + 13, by + 4), (bx + 3, by + 4)], fill='#c04040')
    d.line([(bx + 8, by), (bx + 8, by - 10)], fill='#3a2a1a'); d.polygon([(bx + 8, by - 10), (bx + 8, by - 2), (bx + 14, by - 3)], fill='#f0f0f0')
    d.line([(4, nivel0), (W, nivel0)], fill='#ffffff'); [d.point((x, nivel0), fill='#2a4a6a') for x in range(4, W, 4)]  # dashed: today's level
    return vinheta(img, 0.35)


# ------------------------------------------------------------------ sprites (side view, pixel art) — animals drawn here
def mamute(d, x, y, t, s=1.0, face=1, fur='#6a4428', ph=0.0):
    """woolly mammoth, feet at (x, y), facing right (face=1) or left; walking legs; shaggy fur; s = scale"""
    def P(px, py): return (x + px * s * face, y - py * s)
    def E(x0, y0, x1, y1, c):
        a, b = P(x0, y0), P(x1, y1); d.ellipse([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], fill=c)
    esc, cl = mix(fur, '#000000', 0.3), mix(fur, '#ffffff', 0.18); sw = math.sin(t * 5 + ph)
    for lx, o, far in ((-9, sw, 1), (5, -sw, 1), (-4, -sw, 0), (9, sw, 0)):                                      # far legs darker
        c = esc if far else mix(fur, '#000000', 0.15); a, b = P(lx - 2 + o, 10), P(lx + 2 + o, 0)
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], fill=c)
        f = P(lx + o, 0); d.rectangle([f[0] - 2 * s, f[1] - 1 * s, f[0] + 2 * s, f[1]], fill=mix(c, '#000000', 0.3))
    E(-15, 24, 12, 5, fur); E(-16, 27, -2, 14, esc); E(-14, 26, -4, 17, fur)                                     # body + shoulder hump
    E(-13, 22, 8, 12, cl)                                                                                         # top light
    E(7, 25, 20, 12, fur); E(9, 26, 17, 21, cl)                                                                   # domed head
    E(4, 22, 9, 14, esc)                                                                                          # small ear
    tr = math.sin(t * 2 + ph) * 1.2
    for k in range(9):                                                                                            # curling trunk
        a = k / 8; tx, ty = 17 + a * 3 + tr * a, 14 - a * 12 + (a ** 3) * 3
        E(tx - 1.6 * (1 - a * 0.4), ty + 1.3, tx + 1.6 * (1 - a * 0.4), ty - 1.3, fur if k % 2 else mix(fur, '#000000', 0.1))
    for k in range(10):                                                                                           # curved tusk
        a = k / 9; tx, ty = 15 + a * 9 - (a ** 2) * 2, 11 - a * 5 + (a ** 2) * 9
        q = P(tx, ty); d.rectangle([q[0] - 0.8 * s, q[1] - 0.8 * s, q[0] + 0.8 * s, q[1] + 0.8 * s], fill='#f2e8d2')
    q = P(15, 19); d.rectangle([q[0] - 0.6 * s, q[1] - 0.6 * s, q[0] + 0.6 * s, q[1] + 0.6 * s], fill='#101010')
    r = random.Random(int(ph * 100))
    for k in range(int(34 * s)):                                                                                  # shaggy hair strands
        hx, hy = r.uniform(-14, 10), r.uniform(6, 22); a = P(hx, hy); b = P(hx + r.uniform(-1, 1), hy - r.uniform(2, 4))
        d.line([a, b], fill=esc if r.random() < 0.6 else cl)
    for k in range(int(12 * s)):
        hx = -14 + k * 24 / max(1, int(12 * s)); a = P(hx, 7); b = P(hx + 0.5, 3 + math.sin(k + t * 3) * 0.6); d.line([a, b], fill=esc)
def preguica(d, x, y, t, s=1.0, ph=0.0):
    """giant ground sloth (Eremotherium) rearing up on hind legs and thick tail, reaching a branch"""
    c, esc, cl = '#7a5a3c', '#4e3624', '#a07a52'; up = math.sin(t * 1.1 + ph) * 1.5
    def E(x0, y0, x1, y1, col): d.ellipse([x + x0 * s, y - y1 * s, x + x1 * s, y - y0 * s], fill=col)
    d.polygon([(x - 6 * s, y - 10 * s), (x - 20 * s, y), (x - 4 * s, y)], fill=esc)                             # tail tripod
    E(-6, 0, 2, 12, esc); E(4, 0, 12, 12, esc)                                                                    # hind legs
    E(-10, 8, 12, 40, c); E(-6, 14, 8, 36, cl)                                                                    # body (pear shape)
    E(-4, 36 + up, 10, 48 + up, c); d.point((x + 7 * s, y - (44 + up) * s), fill='#0a0a0a')                        # head
    d.line([(x + 8 * s, y - 30 * s), (x + 14 * s, y - (50 + up * 2) * s)], fill=c, width=int(4 * s))              # raised arm
    for k in range(3): d.line([(x + (13 + k) * s, y - (50 + up * 2) * s), (x + (15 + k) * s, y - (54 + up * 2) * s)], fill='#efe6cc', width=max(1, int(s)))  # claws
    d.line([(x - 6 * s, y - 28 * s), (x - 8 * s, y - 14 * s)], fill=esc, width=int(3 * s))
    r = random.Random(5)
    for k in range(int(40 * s)): hx, hy = r.uniform(-8, 10), r.uniform(10, 38); d.point((x + hx * s, y - hy * s), fill=esc if k % 2 else cl)
def gliptodonte(d, x, y, t, s=1.0, ph=0.0):
    """glyptodont: car-sized armadillo relative — domed shell of hexagonal plates, armored club tail"""
    sw = math.sin(t * 3 + ph) * s
    for lx in (-9, -3, 5, 10): d.rectangle([x + lx * s + sw * (1 if lx % 2 else -1), y - 5 * s, x + (lx + 3) * s, y], fill='#3e3022')
    d.polygon([(x - 13 * s, y - 8 * s), (x - 24 * s, y - 6 * s), (x - 26 * s, y - 3 * s), (x - 13 * s, y - 4 * s)], fill='#6a5236')   # tail
    d.ellipse([x - 28 * s, y - 8 * s, x - 22 * s, y - 2 * s], fill='#7a6040')
    d.chord([x - 16 * s, y - 26 * s, x + 16 * s, y + 4 * s], 180, 360, fill='#7a6040')
    for row in range(4):
        for k in range(-5, 6):
            hx = k * 2.8 + (row % 2) * 1.4; hy = 4 + row * 4.6; lim = math.sqrt(max(0, 1 - (hx / 15) ** 2)) * 14 + 3
            if hy < lim: d.ellipse([x + (hx - 1.2) * s, y - (hy + 1.2) * s, x + (hx + 1.2) * s, y - (hy - 1.2) * s], outline='#a88a62')
    d.chord([x - 16 * s, y - 26 * s, x + 16 * s, y + 4 * s], 200, 250, fill='#9a7c54')
    d.ellipse([x + 13 * s, y - 11 * s, x + 21 * s, y - 3 * s], fill='#5a4430'); d.rectangle([x + 13 * s, y - 12 * s, x + 19 * s, y - 9 * s], fill='#7a6040')  # head + cap
    d.point((x + 18 * s, y - 8 * s), fill='#0a0a0a')
def gente(d, x, y, t, ph=0.0, c='#3a2a20'):
    sw = int(math.sin(t * 6 + ph) * 1.5); d.rectangle([x - 1, y - 7, x + 1, y - 3], fill=c); d.point((x, y - 9), fill='#c89a70'); d.point((x, y - 8), fill=c)
    d.line([(x, y - 3), (x - 1 + sw, y)], fill=c); d.line([(x, y - 3), (x + 1 - sw, y)], fill=c); d.line([(x + 1, y - 6), (x + 3, y - 9)], fill='#7a5a3a')  # spear

# ------------------------------------------------------------------ 5. ÓRBITA (Milankovitch)
def orbita(t, u, p):
    cic = p.get('ciclo', 'excentricidade'); img = Image.new('RGB', (W, H), (4, 6, 18)); d = ImageDraw.Draw(img); r = random.Random(4)
    for _ in range(170): x, y = r.randrange(W), r.randrange(H); d.point((x, y), fill=mix('#2a3a60', '#ffffff', r.random() * 0.8))
    cx, cy = 192, 108; e = 0.05 + (0.5 * (0.5 + 0.5 * math.sin(u * math.pi * 2 - 1.5)) if cic == 'excentricidade' else 0.15)
    a = 140; b = a * math.sqrt(1 - e * e); fx = cx + a * e * 0.6
    pts = [(cx + a * math.cos(k / 60 * 6.283), cy + b * 0.45 * math.sin(k / 60 * 6.283)) for k in range(61)]
    for i in range(60):
        if i % 2 == 0: d.line([pts[i], pts[i + 1]], fill='#4a5a90')
    for rr, al in ((20, 0.18), (13, 0.4), (9, 1.0)): d.ellipse([fx - rr, cy - rr, fx + rr, cy + rr], fill=mix((4, 6, 18), '#ffcc50', al))
    th = t * 0.9; ex, ey = cx + a * math.cos(th), cy + b * 0.45 * math.sin(th)
    tilt = math.radians(23.4 + (math.sin(u * math.pi * 2) * 1.2 if cic == 'inclinacao' else 0)) * (4 if cic == 'inclinacao' else 1)
    if cic == 'precessao': tilt = math.radians(23.4) * 1.5; ang = u * math.pi * 2
    else: ang = 0
    d.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill='#2a6ab8'); d.ellipse([ex - 8, ey - 8, ex + 2, ey + 8], fill='#3a8a5a')
    d.chord([ex - 8, ey - 8, ex + 8, ey + 8], 200, 340, fill='#eef6ff')
    dx, dy = math.sin(tilt) * math.cos(ang) * 14, -math.cos(tilt) * 14; d.line([(ex - dx, ey - dy), (ex + dx, ey + dy)], fill='#ffffff')
    if cic == 'precessao':
        for k in range(24): aa = k / 24 * 6.283; d.point((ex + math.sin(tilt) * math.cos(aa) * 14, ey - 14 + math.sin(aa) * 3), fill='#8a9ac0')
    return img

# ------------------------------------------------------------------ 6. BERÍNGIA (mapa estilizado)
def _mapa_ber():
    n = ruido2(77, W, H); yy, xx = np.mgrid[:H, :W]
    base = (np.abs(xx - 193) - 34) / 42 - ((yy - 112) / 112) ** 2 * 1.3 + 0.38 * n                              # Asia (left) | strait | America (right); seas N and S
    plat = 0.75 - np.abs(xx - 193) / 48 - np.abs(yy - 112) / 62 + 0.25 * n                                       # the shallow shelf between them
    return base, plat, n
def beringia(t, u, p):
    k = ease(min(1, u * 4.0)); base, plat, n = cached('ber', _mapa_ber)
    terra = base > 0; ponte = (plat > (1 - k) * 0.9 - 0.15) & ~terra
    prof = np.clip(-base, 0, 2) / 2
    a = np.zeros((H, W, 3), np.float32)
    agua = np.array([42, 92, 160]) * (1 - prof[..., None] * 0.45) + np.array([20, 40, 80]) * prof[..., None] * 0.45
    a[:] = agua
    tund = np.array([118, 140, 92]) + 22 * n[..., None]; a[terra] = tund[terra]
    a[ponte] = (np.array([176, 166, 120]) + 18 * n[..., None])[ponte]                                             # newly exposed land
    costa = np.zeros_like(terra); costa[1:-1, 1:-1] = (terra | ponte)[1:-1, 1:-1] & ~((terra | ponte)[:-2, 1:-1] & (terra | ponte)[2:, 1:-1] & (terra | ponte)[1:-1, :-2] & (terra | ponte)[1:-1, 2:])
    a[costa] = [220, 208, 160]
    yy, xx = np.mgrid[:H, :W]; gel = (yy < 34 + 14 * n + 8 * np.sin(xx / 23.0)) | ((xx > 290) & (yy < 70 + 20 * n))  # ice sheets (north / east)
    a[gel] = (np.array([232, 242, 252]) - 18 * np.abs(n[..., None]))[gel]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for y in range(4, H, 6):
        for x in range((y * 5) % 11, W, 11):
            if not (terra[y, x] or ponte[y, x]): d.point((x + int(2 * math.sin(t * 1.5 + y)), y), fill='#6a9ad0')   # sea shimmer
    if k > 0.55:                                                                                                    # crossing: mammoths and people walk east
        f = t * 0.05
        for i in range(4): mamute(d, int(lerp(150, 236, (f + i * 0.21) % 1)), 104 + i * 7, t, s=0.42, ph=i)
        for i in range(5): gente(d, int(lerp(145, 240, (f * 1.1 + 0.05 + i * 0.17) % 1)), 120 + (i % 2) * 5, t, ph=i)
    return vinheta(img, 0.35)

# ------------------------------------------------------------------ 7. ESTEPE DOS MAMUTES
def estepe(t, u, p):
    img = Image.new('RGB', (W, H)); grad(img, '#0a1430', '#2a4a6a', 0, 140); d = ImageDraw.Draw(img)
    a = np.asarray(img).astype(np.float32); yy, xx = np.mgrid[:H, :W]                                              # aurora: soft vertical curtains
    for k, col in ((0, (90, 255, 176)), (1, (138, 106, 255)), (2, (90, 230, 200))):
        y0 = 34 + k * 14 + 12 * np.sin(xx * 0.022 + t * 0.35 + k * 2) + 4 * np.sin(xx * 0.09 - t * 0.8 + k)
        h = 26 + 10 * np.sin(xx * 0.03 - t * 0.5 + k); v = (yy - y0) / h
        inten = np.where((v > 0) & (v < 1), (1 - v) ** 1.6 * np.clip(v * 8, 0, 1), 0) * (0.45 + 0.25 * np.sin(xx * 0.15 + t * 2 + k))
        a += inten[..., None] * np.array(col) * 0.55
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    far = ridge(31, W, 12, 140); mid = ridge(32, W, 8, 160)
    for x in range(W): d.line([(x, far[x]), (x, H)], fill='#5a7a9a'); d.line([(x, mid[x]), (x, H)], fill='#c8d8e6')
    d.rectangle([0, 182, W, H], fill='#e8f0f6')
    for i in range(5): mamute(d, int((40 + i * 70 + t * 6) % (W + 60)) - 30, 184 - (i % 2) * 6, t, s=1.0 if i % 2 else 0.8, ph=i)
    if p.get('maneco'): mamute(d, 300, 206, t * 0.3, s=2.0, face=-1, fur='#7a4e2e')
    neve(img, t, 0.3, vento=0.5, seed=8)
    return vinheta(img, 0.45)

# ------------------------------------------------------------------ 8. MEGAFAUNA BRASILEIRA
def megafauna_br(t, u, p):
    img = Image.new('RGB', (W, H)); grad(img, '#a8bcd0', '#e8dcc0', 0, 150); d = ImageDraw.Draw(img)
    far = ridge(41, W, 10, 140)
    for x in range(W): d.line([(x, far[x]), (x, 170)], fill='#8a9a7a')
    d.rectangle([0, 170, W, H], fill='#b8a870')
    for x in range(0, W, 3): d.line([(x, 170), (x + math.sin(t * 2 + x) * 1, 166 - (x * 7) % 5)], fill='#9a8a50')   # dry grass
    for tx in (40, 120, 330):                                                                                       # twisted cerrado trees
        d.line([(tx, 172), (tx + 3, 150)], fill='#5a4030', width=2); d.ellipse([tx - 12, 136, tx + 16, 154], fill='#5a7a40')
    for k in range(3):                                                                                              # birds circling (constant motion)
        bx = (t * 22 + k * 130) % (W + 40) - 20; by = 40 + k * 14 + math.sin(t * 2 + k) * 6; fl = int(math.sin(t * 9 + k) * 2)
        d.line([(bx - 4, by - fl), (bx, by), (bx + 4, by - fl)], fill='#3a3a44')
    preguica(d, 160 + math.sin(t * 0.6) * 10, 186, t * 1.6, s=1.6); gliptodonte(d, int(-40 + ((t * 14) % (W + 80))), 192, t * 1.5, s=1.3)
    r = random.Random(17)
    for k in range(40):                                                                                             # cold wind carrying dust and dry leaves
        x0, y0, sp = r.uniform(0, W), r.uniform(120, 200), r.uniform(30, 60)
        x = (x0 + t * sp) % W; y = y0 + math.sin(t * 3 + k) * 3; d.point((x, y), fill='#8a7a50' if k % 3 else '#c8b890')
    neve(img, t, 0.06, vento=0.2, seed=9, cor=(240, 240, 250), big=False)
    return vinheta(img, 0.4)

# ------------------------------------------------------------------ 9. FLORESTA RECUANDO
def floresta(t, u, p):
    rc = max(0.5, lerp(p.get('recuo_de', 0.0), p.get('recuo_ate', 0.7), ease(u))); img = Image.new('RGB', (W, H)); grad(img, '#7aa8d8', '#dce8ec', 0, 90); d = ImageDraw.Draw(img)
    for y in range(90, H):                                                                                           # aerial landscape
        d.line([(0, y), (W, y)], fill=mix('#c8b070', '#b0a060', (y - 90) / 126))
    r = random.Random(12); trees = [(r.uniform(0, W), r.uniform(92, H), r.uniform(0, 1)) for _ in range(900)]
    trees.sort(key=lambda q: q[1])
    ilhas = [(80, 150), (230, 130), (320, 190), (160, 200)]
    for x, y, q in trees:
        dmin = min(math.hypot(x - ix, (y - iy) * 1.6) for ix, iy in ilhas) / 140
        if dmin > (1 - rc) * 0.62 - 0.1: continue                                                                  # retreated to refugia (open grassland between)
        sz = 3 + (y - 90) / 30; c = mix('#1f6a2a', '#3a8a3a', q)
        d.ellipse([x - sz, y - sz, x + sz, y + sz * 0.7], fill=c); d.point((x - 1, y - sz + 1), fill='#5aaa5a')
    rio = [(0, 120), (90, 140), (180, 132), (270, 160), (W, 150)]; d.line(rio, fill='#4a7aa0', width=3)
    return vinheta(img, 0.4)

# ------------------------------------------------------------------ 10. LINHA DO TEMPO (curva esquemática)
def _serra():
    """schematic 100-kyr sawtooth: slow cooling, fast warming (shape only — labeled as schematic on screen)"""
    xs = np.linspace(-800, 100, 900); y = np.zeros_like(xs)
    for i, x in enumerate(xs):
        ph = ((x + 800) % 100) / 100; y[i] = -ph if ph < 0.9 else -(1 - (ph - 0.9) / 0.1) * 0.9
    y += 0.08 * np.sin(xs / 41 * 6.283) + 0.05 * np.sin(xs / 23 * 6.283); return xs, y
def linha_tempo(t, u, p):
    img = Image.new('RGB', (W, H)); grad(img, '#0c1426', '#182640', 0, H); d = ImageDraw.Draw(img)
    xs, y = cached('serra', _serra); x0, x1, ytop, ybot = 20, 364, 50, 170
    for gx in range(int(x0), int(x1), 43): d.line([(gx, ytop - 10), (gx, ybot + 6)], fill='#22304e')
    mk = p.get('marca', 'agora'); fim = {'passado': -20, 'agora': 0, 'futuro': 0}[mk]                                                     # never draw a 'future curve': the future is unknown
    ini = {'passado': -800, 'agora': -800, 'futuro': -60}[mk]                                                     # the future discussion starts with the past already drawn
    vis = lerp(ini, fim, ease(min(1, u * (1.2 if mk != 'futuro' else 2.0))))
    pts = [(lerp(x0, x1, (xx + 800) / 900), lerp(ytop, ybot, -yy)) for xx, yy in zip(xs, y) if xx <= vis]
    for a, b in zip(pts, pts[1:]): d.line([a, b], fill=mix('#ff8a50', '#60c0ff', (b[1] - ytop) / (ybot - ytop)), width=2)
    if pts: px, py = pts[-1]; d.ellipse([px - 3, py - 3, px + 3, py + 3], fill='#ffffff')
    if mk == 'futuro':                                                                                               # future: shaded '?' band, pulsing marker, CO2 pushing the next glacial away
        hx0 = lerp(x0, x1, 800 / 900)
        for yy in range(ytop, ybot, 3):
            for xx in range(int(hx0) + 2, int(x1), 5): d.point((xx + (yy // 3) % 5 * 0, yy), fill='#3a2a1a' if (xx + yy) % 2 else '#24324e')
        pul = 3 + 2 * math.sin(t * 5); d.ellipse([hx0 - pul, ybot - 40 - pul, hx0 + pul, ybot - 40 + pul], outline='#ffd860')
        push = lerp(820, 880, ease(u)); fx_ = lerp(x0, x1, (push + 800) / 900 * 0 + (push) / 900)
        fxp = lerp(x0, x1, push / 900); d.line([(fxp, ytop), (fxp, ybot)], fill='#60c0ff'); d.polygon([(fxp + 6, ytop + 10), (fxp, ytop + 4), (fxp, ytop + 16)], fill='#60c0ff')
    hx = lerp(x0, x1, 800 / 900); d.line([(hx, ytop - 12), (hx, ybot + 8)], fill='#ffffff')
    return img

def titulo(t, u, p):
    img = Image.new('RGB', (W, H)); grad(img, '#06101e', '#0e2238', 0, H); neve(img, t, 0.5, vento=0.4, seed=13)
    return vinheta(img, 0.6)

CENAS = dict(cidade=cidade, globo=globo, geleira=geleira, mar=mar, orbita=orbita, beringia=beringia, estepe=estepe,
             megafauna_br=megafauna_br, floresta=floresta, linha_tempo=linha_tempo, titulo=titulo)
