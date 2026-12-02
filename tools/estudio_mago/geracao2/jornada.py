"""MOTOR 8 — "PORTAL DO MAGO": viagens narradas em tela cheia (geração 2 do MagoPixel).
O Mago viaja dentro da BOLHA DO PORTAL (esfera de vidro com runa mágica) por lugares extremos; cada parada é um fato.

IMAGEM (pixel art 296x526 com margem de câmera, ampliada para 1080x1920)
  • Mundo em camadas com parallax real (fundo distante, meio, objetos, partículas próximas desfocadas em alta resolução).
  • Paleta e luz que mudam com a profundidade/altitude: raios de sol que somem, escuridão, faróis da bolha iluminando
    só o cone à frente, bioluminescência; céu que escurece até as estrelas e a curvatura da Terra; rocha que esquenta até
    o brilho do núcleo, com distorção de calor.
  • Física: a bolha atrasa quando acelera e passa do ponto quando freia (mola), balança na corrente, achata ao chegar
    (squash & stretch); bolhas de ar, chama de propulsão ou broca com faíscas conforme o mundo.
  • O Mago dentro da bolha é o mesmo boneco do podcast (gestos, boca pela voz com histerese, piscadas, emoções).
  • Câmera: empurrão lento em cada parada, pancada e tremor na chegada, linhas de velocidade na viagem, abertura com
    portal girando e encerramento com o portal fechando.
SOM: ambiência do mundo (sons2), movimento proporcional à velocidade, fontes 3D, chegada (sonar/rádio/rocha),
  texturas de cena, contador que "tica" com a velocidade, trilha ORIGINAL composta para a viagem (trilha.py).
uso: python3 geracao2/jornada.py portal_oceano [test t1 t2 ...] | [audio]"""
import os, sys, json, math, random, subprocess, importlib
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REELS = os.path.join(HERE, '..'); POD = os.path.join(REELS, 'podcast')
sys.path[:0] = [HERE, POD, REELS, os.path.join(REELS, '..')]
import estudio as ST, voz as VZ, media as MD, sons as S1, sons2 as S2, trilha as TR
from scipy.signal import butter, sosfilt
def _safe(fn):                                                                                   # shapes partly/fully off-screen: skip degenerate boxes instead of crashing
    def g(self, xy, *a, **k):
        x0, y0, x1, y1 = (xy[0][0], xy[0][1], xy[1][0], xy[1][1]) if isinstance(xy[0], (tuple, list)) else xy
        if x1 < x0 or y1 < y0: return
        return fn(self, [x0, y0, x1, y1], *a, **k)
    return g
ImageDraw.ImageDraw.rectangle = _safe(ImageDraw.ImageDraw.rectangle); ImageDraw.ImageDraw.ellipse = _safe(ImageDraw.ImageDraw.ellipse)
E = importlib.import_module(sys.argv[1]); ARGS = sys.argv[2:]; KIND = E.KIND
VOZD = os.path.join(REELS, E.VOZ); TL = json.load(open(os.path.join(VOZD, 'timeline.json')))
SR = 44100; FPS = 30; W, H = 1080, 1920; WI, HI = 296, 526; VW, VH = 270, 480; SC = W / VW
BEBAS = '/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf'; SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_F = {}
def F(p, n):
    n = max(8, int(n))
    if (p, n) not in _F: _F[(p, n)] = ImageFont.truetype(p, n)
    return _F[(p, n)]
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def smoother(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def back(x): x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
def noise1(x, s=0.0): return math.sin(x + s) * 0.5 + math.sin(x * 2.37 + s * 1.7) * 0.3 + math.sin(x * 5.11 + s * 2.9) * 0.2

# ================================================================ TIMELINE: value (depth/altitude) over time
EV = TL['ev']
for e in EV:
    if not e.get('laugh_audio'): e['fl'] = dict(E.L[e['i']][4])                                        # flags always from the current script
main = [e for e in EV if not e['bc']]; END_CARD = 3.2; DUR = TL['dur'] + END_CARD; NF = int(DUR * FPS)
for e in main: e['fl'].setdefault('v', main[main.index(e) - 1]['fl']['v'] if main.index(e) else 0)
MICRO = KIND == 'micro'
def Lv(v): return math.log10(1.7 / v) if MICRO else math.log10(1 + v)
VMAX = max(e['fl']['v'] for e in main); LMAX = max(Lv(e['fl']['v']) for e in main)
KEYS = [(0.0, 0.0)]
for i, e in enumerate(main):
    if i == 0: continue
    v0, v1 = main[i - 1]['fl']['v'], e['fl']['v']
    if v1 == v0: continue
    ta = e['a'] + 0.5; td = min(main[i - 1]['b'] - 0.05, ta - 1.2); KEYS += [(td, Lv(v0)), (ta, Lv(v1))]
if MICRO:                                                                                         # snap back to full size at the end (the reveal 'O SEU')
    KEYS += [(TL['dur'] - 0.25, Lv(main[-1]['fl']['v'])), (TL['dur'] + 0.3, 0.0)]
KEYS.append((DUR + 1, KEYS[-1][1] if MICRO else Lv(main[-1]['fl']['v'])))
LT = np.zeros(NF + 2)
for f in range(NF + 2):
    t = f / FPS; val = KEYS[-1][1]
    for (ta, la), (tb, lb) in zip(KEYS, KEYS[1:]):
        if ta <= t <= tb: val = lerp(la, lb, smoother((t - ta) / max(1e-6, tb - ta))) if la != lb else la; break
        if t < ta: val = la; break
    LT[f] = val
P = LT / LMAX                                                                                    # 0..1 progress along the journey (log scale)
SPD = np.abs(np.gradient(LT)) * FPS; SPD = np.clip(SPD / max(1e-6, np.percentile(SPD[SPD > 1e-4], 90) if (SPD > 1e-4).any() else 1), 0, 1.4)
ACC = np.gradient(np.gradient(LT)) * FPS * FPS
def value_at(f): return 1.7 / 10 ** LT[min(f, NF + 1)] if MICRO else 10 ** LT[min(f, NF + 1)] - 1
DIR = 1 if E.SIGN < 0 else -1                                                                    # +1: world scrolls up (going down)
SCROLL = 3600 / LMAX * LT + np.arange(NF + 2) / FPS * 4                                          # px; plus a slow drift so the world never freezes
ARRIVE = []                                                                                      # (time of arrival, line index)
for i, e in enumerate(main):
    if i and e['fl']['v'] != main[i - 1]['fl']['v']: ARRIVE.append((e['a'] + 0.5, i))
def main_at(t):
    cur = None
    for e in main:
        if e['a'] <= t + 0.05: cur = e
        else: break
    return cur
OBJ = {}                                                                                         # object key -> (world z, line)
for i, e in enumerate(main):
    o = e['fl'].get('obj')
    if o and o != 'end':
        fa = int((e['a'] + 0.5) * FPS); OBJ[o] = (SCROLL[min(fa, NF)], e)

# ================================================================ MAGO inside the bubble (podcast sprite, difference matting)
RAW = np.zeros(NF + 2)
for e in EV:
    if e.get('laugh_audio') or e['who'] != 'M': continue
    _, txt, emo, _, _ = E.L[e['i']]; y = np.load(os.path.join(VOZD, 'cache', VZ.key('M', txt, emo))).astype(np.float32)
    hop = SR // FPS; r = np.array([np.sqrt((y[k:k + hop] ** 2).mean()) for k in range(0, len(y), hop)]); f0 = int(e['a'] * FPS)
    n = min(len(r), NF + 2 - f0); RAW[f0:f0 + n] = np.maximum(RAW[f0:f0 + n], r[:n])
RAW /= max(1e-6, np.percentile(RAW[RAW > 0], 95)); ENV = np.zeros_like(RAW); v = 0
for i, x in enumerate(RAW): v += (x - v) * (0.75 if x > v else 0.38); ENV[i] = v
ENV = np.concatenate([ENV[1:], ENV[-1:]]); TALK = np.zeros(NF + 2, int); cur = 0; held = 9; TH = [0.1, 0.3, 0.58]
for i, x in enumerate(ENV):
    tgt = sum(x > th for th in TH)
    if tgt != cur and held >= 2 and ((tgt > cur and x > TH[min(tgt, cur)] + 0.04) or (tgt < cur and x < TH[min(tgt, cur)] - 0.04) or abs(tgt - cur) > 1): cur = tgt; held = 0
    TALK[i] = cur; held += 1
KEYA, KEYB = (255, 0, 255), (0, 255, 0)
def mago_sprite(t, f):
    cur = main_at(t); speaking = cur and cur['a'] <= t < cur['b'] + 0.1
    gest = cur['gest'] if speaking else 'rest'; emo = cur['emo'] if cur else 'happy'
    if SPD[min(f, NF)] > 0.6 and not speaking: emo = 'wide'
    blink = (t % 4.1) < 0.13 or ((t + 2.3) % 11.3) < 0.1
    nod = ((t * 0.7) % 1) if (not speaking and (t % 6) < 1.0) else 0.0
    out = []
    for key in (KEYA, KEYB):
        C = ST.Canvas(ST.WW, ST.WH); C.im = Image.new('RGB', (ST.WW, ST.WH), key); C.d = ImageDraw.Draw(C.im)
        ST.mago(C, t, talk=int(TALK[min(f, NF)]), gest=gest, emo=emo, blink=blink, nod=nod, laugh=False); out.append(np.asarray(C.im.crop((48, 28, 102, 138))).astype(np.float32))
    a, b = out; dk = np.array(KEYA, np.float32) - np.array(KEYB, np.float32)
    alpha = 1 - np.clip(((a - b) * dk).sum(-1) / (dk * dk).sum(), 0, 1)
    col = np.where(alpha[..., None] > 0.01, (a - (1 - alpha[..., None]) * np.array(KEYA, np.float32)) / np.maximum(alpha[..., None], 0.01), 0)
    return np.clip(col / 255, 0, 1), alpha                                                         # 110 x 54 sprite

# ================================================================ WORLD PALETTES
PAL = {
    'oceano': [(0.0, '#5cc8ff', '#1a78c0'), (0.45, '#1a6aa8', '#0c3a70'), (0.6, '#0a2a5a', '#06183a'), (0.75, '#041028', '#020814'), (1.0, '#02060f', '#010309')],
    'espaco': [(0.0, '#6ab8f0', '#a8d8f8'), (0.55, '#3a8ae0', '#8cc4f4'), (0.72, '#1c4aa8', '#5a9ae8'), (0.8, '#0a1a50', '#2a5ab0'), (0.88, '#02040e', '#0a1c48'), (1.0, '#000004', '#02081c')],
    'micro': [(0.0, '#f0a0b8', '#c86080'), (0.35, '#d86a90', '#8a2a58'), (0.6, '#6a2a6a', '#3a1040'), (0.8, '#24102e', '#120818'), (1.0, '#05030a', '#020104')],
    'centro': [(0.0, '#6a4a2a', '#4a3020'), (0.5, '#4a4048', '#2e2830'), (0.66, '#3a3034', '#5a2a1a'), (0.8, '#7a2a10', '#a8400c'), (0.95, '#d86a10', '#ff9a20'), (1.0, '#ffe8a0', '#fff6d8')],
}
def palette(p):
    st = PAL[KIND]
    for (pa, ta, ba), (pb, tb, bb) in zip(st, st[1:]):
        if pa <= p <= pb: k = (p - pa) / max(1e-6, pb - pa); return lerp(hexc(ta), hexc(tb), k), lerp(hexc(ba), hexc(bb), k)
    return hexc(st[-1][1]), hexc(st[-1][2])
_Y = np.linspace(0, 1, HI)[:, None, None]; _yy, _xx = np.mgrid[:HI, :WI].astype(np.float32)
BX, BY, BR = WI // 2, int(HI * 0.53), 58                                                         # bubble anchor (world px)

R_ = random.Random(3)
SNOW = [(R_.uniform(0, WI), R_.uniform(0, 3000), R_.uniform(0.4, 1.0), R_.uniform(0, 6.28)) for _ in range(160)]
NEAR = [(R_.uniform(0, W), R_.uniform(0, 6000), R_.uniform(10, 34), R_.uniform(0, 6.28)) for _ in range(14)]
STARS = [(R_.uniform(0, WI), R_.uniform(0, HI), R_.uniform(0.3, 1.0), R_.uniform(0, 6.28)) for _ in range(140)]
def draw_world(t, f):
    p = P[min(f, NF)]; s = SCROLL[min(f, NF)]; sp = SPD[min(f, NF)]
    top, bot = palette(p); img = (top[None, None] * (1 - _Y) + bot[None, None] * _Y) * np.ones((1, WI, 1), np.float32)
    emis = np.zeros((HI, WI, 3), np.float32)                                                     # emissive light (not affected by darkness)
    amb = 1.0
    L = Image.new('RGBA', (WI, HI), (0, 0, 0, 0)); d = ImageDraw.Draw(L)                           # mid-ground drawing layer
    if KIND == 'oceano':
        amb = float(np.interp(p, [0, 0.5, 0.62, 0.75, 1], [1, 0.78, 0.42, 0.2, 0.15]))
        ray = clamp(1 - p / 0.58)
        if ray > 0:                                                                               # god rays from the surface
            for k in range(7):
                x0 = (k * 53 + t * 6 + 20 * math.sin(t * 0.3 + k)) % (WI + 120) - 60
                d.polygon([(x0, 0), (x0 + 16, 0), (x0 - 40 + 10 * math.sin(t * 0.5 + k), HI), (x0 - 80, HI)], fill=(200, 235, 255, int(38 * ray)))
        if p > 0.86:                                                                              # trench walls closing in (parallax)
            w = int(40 + 50 * clamp((p - 0.86) / 0.1))
            for side in (0, 1):
                pts = []
                for yy in range(-20, HI + 40, 18):
                    xw = w + 12 * math.sin((yy + s * 0.7 * DIR) * 0.05 + side * 2) + 6 * math.sin((yy + s * 0.7 * DIR) * 0.13)
                    pts.append((xw if side == 0 else WI - xw, yy))
                d.polygon(([(0, -20)] + pts + [(0, HI + 40)]) if side == 0 else ([(WI, -20)] + pts + [(WI, HI + 40)]), fill=(18, 22, 30, 255))
        for x0, y0, sz, ph in SNOW:                                                               # marine snow drifting
            y = (y0 - s * 0.9 * DIR - t * 6 * sz) % HI; x = (x0 + 4 * math.sin(t * 0.6 + ph)) % WI
            c = int(150 + 80 * sz); d.point((x, y), fill=(c, c, min(255, c + 20), int(120 + 100 * sz)))
        if p > 0.6:                                                                               # bioluminescent sparks
            for x0, y0, sz, ph in SNOW[:90]:
                bl = max(0, math.sin(t * 2.2 + ph * 3)) ** 3
                if bl > 0.05:
                    y = (y0 * 1.7 - s * 0.5 * DIR) % HI; x = (x0 * 1.3) % WI; yi, xi = int(y), int(x)
                    emis[max(0, yi - 1):yi + 2, max(0, xi - 1):xi + 2] += np.array([0.2, 0.9, 1.0]) * bl * 0.8
    elif KIND == 'espaco':
        amb = 1.0
        stars = clamp((p - 0.74) / 0.12)
        if stars > 0:
            for x0, y0, b, ph in STARS:
                tw = b * (0.7 + 0.3 * math.sin(t * 3 + ph)) * stars; yi, xi = int((y0 + s * 0.05) % HI), int(x0)
                emis[yi, xi] += tw * 0.9
        g = clamp(1 - p / 0.35)                                                                    # ground and city lights far below
        if g > 0:
            gy = HI - 40 + int((1 - g) * 120) + int((s * 0.4) % 1)
            d.rectangle([0, gy, WI, HI], fill=(60, 80, 60, 255))
            for k in range(30):
                bx = (k * 37) % WI; bh = 20 + (k * 53) % 60
                d.rectangle([bx, gy - bh, bx + 14, gy], fill=(70 + k % 3 * 10, 80, 100, 255))
        cl = clamp(1 - abs(p - 0.5) / 0.2)                                                         # cloud deck we pass through
        if cl > 0:
            for k in range(9):
                cx = (k * 61 + t * (4 + k % 3)) % (WI + 100) - 50; cy = (k * 97 + s * 0.6) % (HI + 80) - 40
                for q in range(4): d.ellipse([cx + q * 14 - 22, cy - 10 - (q % 2) * 6, cx + q * 14 + 22, cy + 12], fill=(255, 255, 255, int(150 * cl)))
        cu = clamp((p - 0.8) / 0.15)                                                               # curvature of the Earth
        if cu > 0:
            rr = 900 - 500 * cu; cy_ = HI + rr - 60 - 40 * cu
            d.ellipse([BX - rr, cy_ - rr, BX + rr, cy_ + rr], fill=(30, 90, 170, 255))
            d.ellipse([BX - rr + 30, cy_ - rr + 8, BX + rr - 30, cy_ + rr], fill=(40, 120, 70, 255))
            emis += np.clip(1 - np.abs(np.hypot(_xx - BX, _yy - cy_) - rr) / 6, 0, 1)[..., None] * np.array([0.3, 0.6, 1.0]) * 0.8 * cu   # atmosphere glow
        sun = clamp((p - 0.6) / 0.3)
        if sun > 0: emis += np.exp(-np.hypot(_xx - WI * 0.85, _yy - HI * 0.12) / 14)[..., None] * np.array([1.0, 0.95, 0.8]) * 1.2 * sun
    elif KIND == 'micro':
        amb = float(np.interp(p, [0, 0.5, 0.8, 1], [1, 0.85, 0.5, 0.35]))
        ridge = clamp(1 - p / 0.3)                                                                 # fingerprint ridges (curved dunes) at full size
        if ridge > 0:
            for k in range(-4, 40):
                pts = []
                for xx in range(-10, WI + 12, 6):
                    yy = k * 16 - (s * 0.9) % 16 + 260 + 0.0016 * (xx - WI / 2) ** 2 + 4 * math.sin(xx * 0.05 + k)
                    pts.append((xx, yy))
                d.line(pts, fill=(255, 190, 210, int(150 * ridge)), width=3); d.line([(x_, y_ + 3) for x_, y_ in pts], fill=(150, 60, 100, int(120 * ridge)), width=2)
        cells = clamp(1 - abs(p - 0.42) / 0.2)                                                     # skin cells / scales mid-way
        if cells > 0:
            for k in range(60):
                cx_ = (k * 47) % (WI + 40) - 20; cy_ = ((k * 83) - s * 0.7) % (HI + 60) - 30
                d.polygon([(cx_ + 14 * math.cos(a), cy_ + 9 * math.sin(a)) for a in np.linspace(0, math.tau, 7)[:-1]], outline=(255, 170, 200, int(90 * cells)))
        if 0.45 < p < 0.9:                                                                         # drifting fluid specks
            for x0, y0, sz, ph in SNOW[:80]:
                y = (y0 - s * 0.8) % HI; x = (x0 + 5 * math.sin(t * 0.7 + ph)) % WI; d.point((x, y), fill=(255, 200, 230, int(90 * sz)))
        beat = 0.0
        for e_ in main[1:4]:                                                                       # heartbeat makes the ground pulse (2-13 s)
            if e_['a'] - 1.5 <= t < e_['b']: beat = max(0, math.sin(t * 2 * math.pi * 1.1)) ** 8
        emis += np.exp(-((_yy - HI * 0.85) / 60) ** 2)[..., None] * np.array([1.0, 0.3, 0.6]) * 0.25 * beat
    else:
        heat = clamp((p - 0.62) / 0.36); amb = float(np.interp(p, [0, 0.1, 0.6, 1], [1, 0.8, 0.55, 1.0]))
        for k in range(-2, 40):                                                                   # rock strata scrolling past (parallax)
            yy = (k * 26 - s * DIR * 0.9) % (HI + 60) - 30; sh = 0.85 + 0.15 * math.sin(k * 2.1)
            col = (np.array(palette(clamp(p + (yy - HI / 2) / 4000))[0]) * 255 * sh).astype(int)
            d.rectangle([0, yy, WI, yy + 26], fill=tuple(col) + (255,))
            for q in range(6): d.line([(q * 53 + k * 7) % WI, yy + 4 + q % 3 * 6, (q * 53 + k * 7) % WI + 18, yy + 6 + q % 3 * 6], fill=tuple((col * 0.7).astype(int)) + (255,))
        tun = 26                                                                                   # the tunnel we dug, behind the bubble
        tc = (np.array(palette(p)[0]) * 255 * 0.45 + np.array([120, 40, 0]) * heat * 0.5).astype(int)
        d.polygon([(BX - tun + 6, 0), (BX + tun - 6, 0), (BX + tun, BY), (BX - tun, BY)], fill=tuple(tc) + (255,))
        if heat > 0:
            emis += np.exp(-((_yy - HI) / (HI * (0.3 + 0.7 * heat))) ** 2)[..., None] * np.array([1.0, 0.45, 0.1]) * heat * 0.9
            for x0, y0, sz, ph in SNOW[:70]:                                                       # rising embers
                y = (y0 + s * 0.8 + t * 30 * sz) % HI; y = HI - y; x = (x0 + 6 * math.sin(t + ph)) % WI; yi, xi = int(y), int(x)
                emis[yi, xi] += np.array([1.0, 0.6, 0.2]) * sz * heat
    O = Image.new('RGBA', (WI, HI), (0, 0, 0, 0)); draw_objects(ImageDraw.Draw(O), emis, t, f, s)   # objects get their own layer and light
    lay = np.asarray(L).astype(np.float32) / 255; a = lay[..., 3:4]
    img = img * (1 - a) + lay[..., :3] * a
    return img, emis, amb, np.asarray(O).astype(np.float32) / 255

def obj_y(key, f):
    z, e = OBJ[key]; return BY + DIR * (z - SCROLL[min(f, NF)])
def draw_objects(d, emis, t, f, s):
    for key in OBJ:
        y = obj_y(key, f)
        if not (-260 < y < HI + 260): continue
        x = BX
        if KIND == 'oceano':
            if key == 'angler':
                ax = 62 + 8 * math.sin(t * 0.7); ay = y - 30 + 5 * math.sin(t * 1.1)
                d.ellipse([ax - 30, ay - 18, ax + 26, ay + 18], fill=(48, 34, 40, 255)); d.polygon([(ax + 22, ay), (ax + 42, ay - 14), (ax + 40, ay + 14)], fill=(40, 28, 34, 255))
                d.polygon([(ax - 30, ay - 4), (ax - 12, ay - 2), (ax - 12, ay + 10), (ax - 32, ay + 8)], fill=(10, 4, 8, 255))
                for k in range(5): d.polygon([(ax - 30 + k * 4, ay - 4), (ax - 28 + k * 4, ay + 2), (ax - 26 + k * 4, ay - 4)], fill=(240, 240, 220, 255)); d.polygon([(ax - 30 + k * 4, ay + 8), (ax - 28 + k * 4, ay + 2), (ax - 26 + k * 4, ay + 8)], fill=(240, 240, 220, 255))
                d.ellipse([ax - 10, ay - 10, ax - 4, ay - 4], fill=(220, 220, 200, 255)); d.point((ax - 8, ay - 8), fill=(0, 0, 0, 255))
                lx, ly = ax - 34 + 3 * math.sin(t * 1.7), ay - 34 + 2 * math.sin(t * 2.3); d.line([(ax - 6, ay - 16), (ax - 22, ay - 34), (lx, ly)], fill=(70, 50, 56, 255))
                bl = 0.7 + 0.3 * math.sin(t * 5)
                emis += np.exp(-np.hypot(_xx - lx, _yy - ly) / 3.5)[..., None] * np.array([0.4, 1.0, 0.9]) * 1.6 * bl
            elif key == 'titanic':
                hx = -30 + 6 * math.sin(t * 0.2); fy = y + 70
                d.rectangle([0, fy, WI, fy + 300], fill=(42, 38, 34, 255))
                d.polygon([(hx, fy + 4), (hx + 150, fy - 6), (hx + 168, fy - 120), (hx + 120, fy - 128), (hx, fy - 110)], fill=(58, 34, 26, 255))
                for k in range(9): d.line([(hx + 10 + k * 15, fy - 112 - k), (hx + 12 + k * 15, fy - 60 - k)], fill=(96, 52, 30, 255))     # rust drips
                d.line([(hx, fy - 112), (hx + 120, fy - 128), (hx + 168, fy - 120)], fill=(120, 110, 96, 255), width=2)
                for k in range(16): d.line([(hx + 4 + k * 10, fy - 113 - k), (hx + 4 + k * 10, fy - 121 - k)], fill=(110, 100, 90, 255))     # railing
                for k in range(6): d.ellipse([hx + 30 + k * 18, fy - 80 - k, hx + 34 + k * 18, fy - 76 - k], fill=(20, 14, 10, 255))     # portholes
            elif key == 'snail':
                sx = (WI - 10) - ((t - OBJ[key][1]['a']) * 24) % (WI + 80); sy = y - 50 + 4 * math.sin(t * 2)
                d.ellipse([sx - 14, sy - 9, sx + 10, sy + 9], fill=(232, 190, 200, 210)); d.polygon([(sx + 8, sy - 6), (sx + 34, sy - 2 + 3 * math.sin(t * 6)), (sx + 34, sy + 3 + 3 * math.sin(t * 6)), (sx + 8, sy + 6)], fill=(238, 200, 210, 170))
                d.point((sx - 8, sy - 2), fill=(30, 20, 30, 255))
            elif key == 'floor':
                fy = y + 66; d.rectangle([0, fy, WI, HI + 300], fill=(64, 60, 56, 255))
                for k in range(40): d.point(((k * 41) % WI, fy + 3 + (k * 13) % 30), fill=(90, 86, 80, 255))
                d.ellipse([200, fy - 6, 226, fy + 2], fill=(150, 90, 110, 255)); d.ellipse([40, fy - 4, 58, fy + 1], fill=(200, 200, 190, 255))
        elif KIND == 'espaco':
            if key == 'burj':
                bx = 52
                for k, (w, h) in enumerate(((26, 0), (20, 60), (14, 120), (9, 170), (4, 210))):
                    d.rectangle([bx - w, y + 60 - h - 40, bx + w, y + 400], fill=(150 - k * 6, 170 - k * 6, 196 - k * 4, 255))
                d.line([(bx, y - 210 + 60), (bx, y - 120)], fill=(200, 210, 230, 255), width=2)
                for k in range(30): d.line([(bx - 18, y - 60 + k * 9), (bx + 18, y - 60 + k * 9)], fill=(120, 140, 170, 255))
            elif key == 'everest':
                pts = [(-20, HI + 40), (60, y + 10), (78, y - 4), (96, y + 14), (210, HI + 40)]; d.polygon(pts, fill=(96, 92, 104, 255))
                d.polygon([(60, y + 10), (78, y - 4), (96, y + 14), (88, y + 26), (70, y + 22)], fill=(240, 246, 255, 255))
                d.polygon([(40, y + 40), (60, y + 10), (70, y + 22), (52, y + 48)], fill=(220, 230, 245, 255))
            elif key == 'plane':
                px_ = WI + 60 - ((t - OBJ[key][1]['a']) * 70) % (WI + 160); py_ = y - 70
                d.line([(px_ + 30, py_), (WI + 200, py_ + 2)], fill=(255, 255, 255, 120), width=3)
                d.ellipse([px_ - 26, py_ - 5, px_ + 26, py_ + 5], fill=(240, 244, 250, 255)); d.polygon([(px_ + 16, py_), (px_ + 28, py_ - 14), (px_ + 30, py_)], fill=(220, 60, 60, 255))
                d.polygon([(px_ - 4, py_), (px_ + 10, py_ + 16), (px_ + 14, py_ + 1)], fill=(200, 206, 216, 255))
            elif key == 'ozone':
                for k in range(3):
                    yy = y - 20 + k * 14 + 3 * math.sin(t + k)
                    emis += np.exp(-((_yy - yy) / 6) ** 2)[..., None] * np.array([0.5, 0.4, 1.0]) * 0.35 * (0.7 + 0.3 * math.sin(t * 2 + k))
            elif key == 'balloon':
                gx, gy = 215, y - 70 + 4 * math.sin(t * 0.6)
                d.ellipse([gx - 34, gy - 50, gx + 34, gy + 30], fill=(236, 236, 240, 235)); d.polygon([(gx - 26, gy + 18), (gx + 26, gy + 18), (gx, gy + 60)], fill=(226, 226, 232, 235))
                d.line([(gx, gy + 60), (gx, gy + 76)], fill=(160, 160, 170, 255)); d.rectangle([gx - 7, gy + 76, gx + 7, gy + 88], fill=(200, 200, 210, 255))
            elif key == 'karman':
                pass                                                                                # drawn at high resolution (dashed line + label)
            elif key == 'iss':
                ix = WI + 80 - ((t - OBJ[key][1]['a']) * 24) % (WI + 200); iy = y - 120
                for sx in (-34, 34):
                    for k in range(2): d.rectangle([ix + sx - 12 + k * 13, iy - 26, ix + sx - 2 + k * 13, iy + 26], fill=(170, 130, 60, 255)); d.line([(ix + sx - 12 + k * 13, iy), (ix + sx - 2 + k * 13, iy)], fill=(90, 70, 40, 255))
                d.rectangle([ix - 40, iy - 2, ix + 40, iy + 2], fill=(200, 200, 210, 255)); d.rectangle([ix - 6, iy - 8, ix + 6, iy + 14], fill=(230, 230, 236, 255))
                emis += np.exp(-np.hypot(_xx - ix, _yy - iy) / 4)[..., None] * 0.6 * max(0, math.sin(t * 1.3))
        elif KIND == 'micro':
            if key == 'poro':                                                                       # sweat pore crater with a drop rising
                py_ = y + 46; d.ellipse([BX - 70, py_ - 14, BX + 10, py_ + 14], fill=(140, 50, 90, 255)); d.ellipse([BX - 62, py_ - 9, BX + 2, py_ + 9], fill=(60, 15, 40, 255))
                u = (t - OBJ[key][1]['a']) % 3.0 / 3.0; gy = py_ - u * 140; gr = 10 + 8 * u
                d.ellipse([BX - 30 - gr, gy - gr, BX - 30 + gr, gy + gr], fill=(200, 230, 255, 150)); d.ellipse([BX - 34 - gr * 0.3, gy - gr * 0.6, BX - 30, gy - gr * 0.2], fill=(255, 255, 255, 200))
            elif key == 'escama':                                                                   # dead skin flake peeling like a tectonic plate
                u = clamp((t - OBJ[key][1]['a']) / 2.5); lift = 30 * u
                d.polygon([(BX - 130, y + 70), (BX + 20, y + 60 - lift), (BX + 60, y + 30 - lift * 1.4), (BX - 90, y + 40)], fill=(240, 200, 190, 255))
                d.line([(BX - 130, y + 70), (BX + 20, y + 60 - lift), (BX + 60, y + 30 - lift * 1.4)], fill=(255, 235, 225, 255), width=2)
            elif key == 'bacterias':                                                                # staphylococcus-like grape clusters
                for c_ in range(3):
                    gx, gy = (40, 200, 120)[c_], y + (30, 10, 70)[c_]
                    for k in range(9):
                        a_ = k * 0.7 + c_; r_ = 12 + (k % 3) * 9; bx_, by_ = gx + r_ * math.cos(a_), gy + r_ * 0.8 * math.sin(a_) + 2 * math.sin(t * 2 + k)
                        d.ellipse([bx_ - 9, by_ - 9, bx_ + 9, by_ + 9], fill=(190, 150, 230, 255)); d.ellipse([bx_ - 6, by_ - 7, bx_ - 1, by_ - 3], fill=(230, 210, 255, 255))
            elif key == 'fago':                                                                     # bacteriophage landing (icosahedral head, tail, legs)
                land = clamp((t - OBJ[key][1]['a']) / 1.2); fx_, fy_ = 205, y - 60 + 70 * land
                d.ellipse([60, y + 30, 250, y + 120], fill=(180, 140, 220, 255))
                d.regular_polygon((fx_, fy_ - 34, 16), 6, fill=(200, 210, 230, 255), outline=(255, 255, 255, 255))
                d.rectangle([fx_ - 3, fy_ - 18, fx_ + 3, fy_ + 10], fill=(170, 180, 200, 255))
                for lg in (-1, 1): d.line([(fx_, fy_ + 10), (fx_ + lg * 14, fy_ + 24), (fx_ + lg * 18, fy_ + 32)], fill=(170, 180, 200, 255), width=2)
            elif key == 'atomo':                                                                    # electron cloud rings like stadium tiers, nucleus at the centre
                for k in range(7):
                    rr = 28 + k * 22; al = int(70 * (1 - k / 8))
                    d.ellipse([BX - rr, y + 10 - rr * 0.7, BX + rr, y + 10 + rr * 0.7], outline=(150, 120, 255, al), width=2)
                emis += np.exp(-np.hypot(_xx - BX, _yy - (y + 10)) / 2.0)[..., None] * np.array([1.0, 0.95, 0.8]) * 1.2
        else:
            if key == 'mine':
                my = y - 30; d.rectangle([0, my - 22, BX - 30, my + 22], fill=(26, 20, 16, 255))
                for k in range(4):
                    xx = 10 + k * 26; d.rectangle([xx, my - 22, xx + 4, my + 22], fill=(110, 76, 40, 255)); d.rectangle([xx - 2, my - 24, xx + 22, my - 20], fill=(110, 76, 40, 255))
                    emis += np.exp(-np.hypot(_xx - (xx + 12), _yy - (my - 12)) / 5)[..., None] * np.array([1, 0.8, 0.4]) * 0.9
                d.rectangle([40, my + 6, 70, my + 20], fill=(90, 90, 96, 255))
            elif key == 'kola':
                kx = 222; d.rectangle([kx - 3, -40, kx + 3, y + 10], fill=(30, 26, 26, 255)); d.line([(kx, -40), (kx, y + 6)], fill=(150, 150, 160, 255))
                d.polygon([(kx - 4, y + 6), (kx + 4, y + 6), (kx, y + 16)], fill=(200, 200, 210, 255))
            elif key == 'moho':
                d.rectangle([0, y + 40, WI, y + 44], fill=(255, 200, 120, 255)); emis += np.exp(-((_yy - (y + 42)) / 5) ** 2)[..., None] * np.array([1, 0.5, 0.2]) * 0.6
            elif key == 'mantle':
                for k in range(5):
                    cx = 40 + k * 55; cy = y + 40 * math.sin(k)
                    for q in range(12):
                        a0 = t * 0.4 + q * 0.52 + k; r = 18 + q * 1.5
                        d.point((cx + r * math.cos(a0), cy + r * 0.6 * math.sin(a0)), fill=(255, 140, 40, 200))
            elif key == 'outer':
                for k in range(14):
                    yy = y - 120 + k * 18; off = (t * 40 * (1 + k % 3) + k * 37) % WI
                    d.line([(off, yy), (off + 60, yy + 3 * math.sin(t + k))], fill=(255, 220, 120, 230), width=2)
            elif key == 'magnet':
                pass                                                                                # field lines drawn at high resolution
            elif key == 'core':
                cy = y + 210; rr = 150 + 6 * math.sin(t * 2)
                emis += np.clip(1 - np.hypot(_xx - BX, _yy - cy) / rr, 0, 1)[..., None] ** 0.6 * np.array([1, 0.92, 0.7]) * 0.95
                emis += np.exp(-np.maximum(0, np.hypot(_xx - BX, _yy - cy) - rr) / 18)[..., None] * np.array([1, 0.7, 0.3]) * 0.8

# ================================================================ BUBBLE (vehicle) with spring physics
def _spring(target, f_hz, zeta):
    k = (2 * math.pi * f_hz) ** 2; c = 2 * zeta * math.sqrt(k); x = target[0]; v = 0.0; out = np.zeros(len(target)); dt = 1 / FPS
    for i in range(len(target)): v += (k * (target[i] - x) - c * v) * dt; x += v * dt; out[i] = x
    return out
LAG = _spring(-np.clip(ACC * 2.2, -40, 40) * DIR, 1.3, 0.32)                                    # bubble lags behind on acceleration, overshoots on braking
SQ = _spring(np.clip(-ACC * 0.012 * np.sign(np.gradient(LT) + 1e-9), -0.12, 0.12), 3.0, 0.3)    # squash & stretch amount
def draw_bubble(img, emis, t, f, amb):
    sp = SPD[min(f, NF)]; cy = BY + LAG[min(f, NF)] + 2.5 * math.sin(t * 1.4); cx = BX + 4 * math.sin(t * 0.5) + 2 * noise1(t * 0.7)
    dist = np.hypot(_xx - cx, _yy - cy); inside = dist < BR
    glass = np.array([0.75, 0.85, 1.0]); img[inside] = img[inside] * 0.82 + glass * 0.06 * amb
    spr, al = mago_sprite(t, f); sh, sw = spr.shape[:2]; ox, oy = int(cx - sw / 2), int(cy + BR - 14 - sh)
    sub = img[oy:oy + sh, ox:ox + sw]; m = al[..., None]
    lit = 0.55 + 0.45 * max(amb, 0.45)
    img[oy:oy + sh, ox:ox + sw] = sub * (1 - m) + spr * lit * m
    ry = cy + BR - 12                                                                              # rune disk: magic floor of the bubble (identity colors)
    ring = np.exp(-((np.hypot((_xx - cx) / 1.0, (_yy - ry) / 0.28) - 34) / 2.2) ** 2) * (_yy > ry - 12)
    pulse = 0.7 + 0.3 * math.sin(t * 3); emis += ring[..., None] * np.array([1.0, 0.35, 0.85]) * 0.9 * pulse
    for k in range(6):
        a = t * 1.2 + k * 1.047; rx, ryy = cx + 30 * math.cos(a), ry + 8 * math.sin(a)
        emis += np.exp(-np.hypot(_xx - rx, _yy - ryy) / 1.6)[..., None] * np.array([0.4, 0.9, 1.0]) * 0.9
    rim = np.abs(dist - BR) < 1.6; img[rim] = img[rim] * 0.4 + np.array([0.75, 0.8, 0.9]) * 0.6 * max(0.5, amb)
    hl = (np.abs(dist - (BR - 7)) < 1.4) & (_xx < cx - 8) & (_yy < cy - 12); img[hl] = img[hl] * 0.3 + 0.7          # specular highlight
    emis += ((np.abs(dist - (BR - 7)) < 1.2) & (_xx < cx - 8) & (_yy < cy - 12))[..., None] * 0.25
    if KIND == 'oceano':                                                                          # headlights: cone toward the travel direction
        if amb < 0.7:
            for side in (-1, 1):
                lx, ly = cx + side * 26, cy + BR - 4; ang = np.arctan2(_yy - ly, (_xx - lx) * 1.0)
                cone = np.clip(1 - np.abs(ang - math.pi / 2 - side * 0.12) / 0.32, 0, 1) * (_yy > ly) * np.exp(-np.maximum(0, _yy - ly) / 160)
                emis += cone[..., None] * np.array([0.55, 0.75, 0.9]) * 0.38 * (1 - amb)
                emis += np.exp(-np.hypot(_xx - lx, _yy - ly) / 2.5)[..., None] * 1.2
        for k in range(10):                                                                       # air bubbles rising from the vent
            ph = (t * (0.6 + sp) + k * 0.13) % 1.0; bx = cx + 30 * math.sin(k * 2.3) + 3 * math.sin(t * 4 + k); by = cy - BR - ph * 90
            if 0 <= by < HI: rr = 1.2 + (k % 3) * 0.6; mm = np.hypot(_xx - bx, _yy - by) < rr; img[mm] = img[mm] * 0.5 + 0.5 * np.array([0.8, 0.9, 1.0])
    elif KIND == 'espaco':
        fl = 0.25 + 0.75 * clamp(sp)                                                              # thrust plume below
        for k in range(26):
            u = k / 26; yy = cy + BR + u * 60 * fl; ww = (1 - u) * 10 * fl + 1
            emis[int(max(0, yy)):int(min(HI, yy + 3)), int(cx - ww):int(cx + ww)] += np.array([1.0, 0.7 - 0.5 * u, 0.3 * (1 - u)]) * (1 - u) * 1.1 * (0.8 + 0.2 * math.sin(t * 40 + k))
    elif KIND == 'micro':
        pass                                                                                      # nothing attached: the bubble shrinks by magic
    else:
        rot = t * (3 + 12 * sp)                                                                   # drill cone with spinning ridges + sparks
        tip = cy + BR + 30
        for k in range(30):
            u = k / 30; yy = int(cy + BR - 4 + u * 34); ww = int((1 - u) * 20)
            if 0 <= yy < HI:
                img[yy, int(cx - ww):int(cx + ww) + 1] = np.array([0.55, 0.55, 0.6]) * (0.7 + 0.3 * math.sin(rot + u * 10)) * max(0.5, amb)
        for k in range(int(4 + 14 * sp)):
            a = random.Random(f * 31 + k).uniform(-2.6, -0.5); r = random.Random(f * 7 + k).uniform(3, 22)
            sx, sy = cx + r * math.cos(a) * (1 if k % 2 else -1), tip - 4 + r * math.sin(-a) * 0.5
            if 0 <= sy < HI and 0 <= sx < WI: emis[int(sy), int(sx)] += np.array([1.0, 0.8, 0.3]) * 1.5
    return cx, cy

# ================================================================ PORTAL (opening / closing)
def portal_fx(emis, t, cx, cy):
    for t0, opening in ((0.0, True), (TL['dur'] + 0.15, False)):
        u = (t - t0) / 1.0
        if not (0 <= u <= 1.3): continue
        k = smooth(u) if opening else 1 - smooth(u); rr = (BR + 22) * (k if opening else max(k, 0.0)) + 2
        ang = np.arctan2(_yy - cy, _xx - cx); dd = np.hypot(_xx - cx, _yy - cy)
        swirl = np.clip(1 - np.abs(dd - rr) / 4, 0, 1) * (0.5 + 0.5 * np.sin(ang * 6 + t * 14 * (1 if opening else -1)))
        fade = (1 - clamp((u - 0.7) / 0.6)) if opening else clamp(u * 2)
        emis += swirl[..., None] * np.array([1.0, 0.4, 0.95]) * 1.6 * fade
        if opening and u < 0.35: emis += np.exp(-dd / (20 + 200 * u))[..., None] * (1 - u / 0.35) * 2.0             # flash

# ================================================================ HIGH-RES: camera, post, overlays
def camera(t, f, cx, cy):
    cur = main_at(t); z = 1.0
    if cur is not None:
        u = t - cur['a']; z = 1.0 + 0.07 * smooth(u / max(1.0, cur['b'] - cur['a']))                  # slow push-in through each line
    z *= 1 - 0.04 * clamp(SPD[min(f, NF)])                                                         # wider while travelling fast
    ox = (cx - BX) * 0.5; oy = (cy - BY) * 0.35
    for ta, i in ARRIVE:                                                                          # arrival punch + shake
        u = t - ta
        if 0 <= u < 0.5: tr = (1 - u / 0.5) ** 2; ox += tr * 3 * noise1(u * 40, ta); oy += tr * 3 * noise1(u * 37, ta + 2); z *= 1 + 0.03 * tr
    if t < 0.6: z *= 1.25 - 0.25 * smooth(t / 0.6)                                                 # opening: pull back out of the portal
    return WI / 2 + ox, HI / 2 + oy - 6, z
def lut():
    out = []
    for c, (sh, hi) in enumerate(((0.01, 0.03), (0.0, 0.015), (0.04, -0.01))):
        for v in range(256):
            x = v / 255; y = 0.5 + (x - 0.5) * 1.06 + sh * (1 - x) ** 2 + hi * x ** 2; out.append(int(clamp(y) * 255))
    return out
LUT = lut()
VIG = None
def post(frame_lo, t, f, cx, cy, heat):
    global VIG
    x, y, z = camera(t, f, cx, cy); vw, vh = VW / z, VH / z
    if heat > 0.25:                                                                                # heat shimmer: rows wobble
        a = (np.clip(frame_lo, 0, 1) * 255).astype(np.uint8); rows = np.arange(HI); sh = (np.sin(rows * 0.21 + t * 9) * 1.4 * (heat - 0.25) / 0.75).astype(int)
        for r_ in range(0, HI, 1): a[r_] = np.roll(a[r_], sh[r_], axis=0)
        im = Image.fromarray(a)
    else: im = Image.fromarray((np.clip(frame_lo, 0, 1) * 255).astype(np.uint8))
    hi = im.resize((W, H), Image.NEAREST, box=(x - vw / 2, y - vh / 2, x + vw / 2, y + vh / 2))
    arr = np.asarray(hi).astype(np.float32) / 255
    lum = arr.max(-1, keepdims=True); br = np.clip((lum - 0.72) / 0.28, 0, 1) * arr               # bloom
    small = Image.fromarray((br * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    glow = np.asarray(small.resize((W, H), Image.BILINEAR)).astype(np.float32) / 255; arr = 1 - (1 - arr) * (1 - glow * 0.7)
    if VIG is None:
        yy, xx = np.mgrid[:H, :W].astype(np.float32); VIG = (1 - 0.42 * np.clip((np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) - 0.6) / 0.7, 0, 1))[..., None]
    arr *= VIG
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).point(LUT), (x, y, z)
def near_particles(img, t, f, cam):
    if KIND == 'espaco' and P[min(f, NF)] > 0.75: return
    d = ImageDraw.Draw(img, 'RGBA'); s = SCROLL[min(f, NF)]; sp = SPD[min(f, NF)]
    col = {'oceano': (200, 230, 255), 'espaco': (255, 255, 255), 'centro': (255, 170, 80), 'micro': (255, 190, 220)}[KIND]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for x0, y0, sz, ph in NEAR:                                                                    # out-of-focus foreground (bokeh), fastest parallax
        y = (y0 - s * 4.2 * DIR) % (H + 200) - 100; x = x0 + 20 * math.sin(t * 0.4 + ph); st = 1 + sp * 5
        ld.ellipse([x - sz, y - sz * st, x + sz, y + sz * st], fill=col + (int(46 + 30 * sp),))
    lay = lay.filter(ImageFilter.GaussianBlur(9)); img.alpha_composite(lay)
    if sp > 0.15:                                                                                  # speed lines
        for k in range(18):
            r = random.Random(k * 7 + int(t * 12)); x = r.uniform(0, W); L_ = 60 + 260 * sp; y = r.uniform(0, H)
            d.line([(x, y), (x, y + L_ * (1 if DIR > 0 else -1))], fill=(255, 255, 255, int(60 * min(1, sp))), width=3)

def fmt_value(v):
    if MICRO:                                                                                     # Mago's size, with '~'
        for div, u in ((1, 'm'), (1e-3, 'mm'), (1e-6, 'µm'), (1e-9, 'nm')):
            if v >= div * 0.999 or u == 'nm':
                x = v / div; txt = (f'{x:.1f}' if x < 10 else f'{x:.0f}').replace('.', ',')
                return ('' if u == 'm' and x > 1.65 else '~') + txt + ' ' + u
    if E.UNIT == 'm' or v < 10000: s = f'{int(round(v)):,}'.replace(',', '.') + ' m'
    else: s = f'{int(round(v / 1000)):,}'.replace(',', '.') + ' km'
    return ('-' if E.SIGN < 0 and v > 0 else '') + s
def gauge_and_counter(img, t, f):
    if MICRO and TL['dur'] - 0.25 <= t < TL['dur'] + 0.35: return                              # no in-between sizes during the snap back to full size
    d = ImageDraw.Draw(img, 'RGBA'); v = value_at(f); p = P[min(f, NF)]; sp = SPD[min(f, NF)]
    x0 = W - 58; y0, y1 = 470, 1380                                                                # vertical rail on the right
    d.rounded_rectangle([x0 - 6, y0 - 10, x0 + 6, y1 + 10], radius=6, fill=(10, 6, 24, 150))
    for e in main:
        if e['fl'].get('obj') and e['fl']['obj'] != 'end' or (main.index(e) and e['fl']['v'] != main[main.index(e) - 1]['fl']['v']):
            q = Lv(e['fl']['v']) / LMAX; yy = y0 + q * (y1 - y0) if DIR > 0 else y1 - q * (y1 - y0); d.line([(x0 - 14, yy), (x0 + 2, yy)], fill=(255, 255, 255, 110), width=3)
    yy = y0 + p * (y1 - y0) if DIR > 0 else y1 - p * (y1 - y0)
    d.ellipse([x0 - 14, yy - 14, x0 + 14, yy + 14], fill=(255, 70, 190, 255), outline=(255, 255, 255, 255), width=3)
    big = 0.6 + 0.4 * clamp(sp * 2); txt = fmt_value(v); f_ = F(BEBAS, 92 * big + 40)           # big counter, grows while travelling
    w = f_.getlength(txt); y = 400
    d.text((W / 2 - w / 2 + 5, y + 6), txt, font=f_, fill=(0, 0, 0, 150), stroke_width=8, stroke_fill=(0, 0, 0, 150))
    d.text((W / 2 - w / 2, y), txt, font=f_, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(20, 6, 30, 255))
def header(img, t):
    d = ImageDraw.Draw(img, 'RGBA'); k = smooth((t - 3.0) / 0.6)                                    # big hook first, compact after 3 s
    f = F(BEBAS, 46); tx = f'{E.SERIE} · #{E.EP}'; w = f.getlength(tx)
    d.rounded_rectangle([W / 2 - w / 2 - 40, 46, W / 2 + w / 2 + 40, 112], radius=33, fill=(255, 70, 190, 240)); d.text((W / 2 - w / 2, 52), tx, font=f, fill=(255, 255, 255))
    for i, (line, col) in enumerate(zip(E.HOOK, ((255, 255, 255), (255, 215, 30)))):
        size = lerp(124, 70, k) * (1 + 0.08 * (1 - smooth(t / 0.3))); fs = F(BEBAS, size)
        while fs.getlength(line) > W - 70: fs = F(BEBAS, fs.size - 4)
        lw = fs.getlength(line); yy = 130 + i * lerp(126, 72, k)
        d.text((W / 2 - lw / 2 + 6, yy + 8), line, font=fs, fill=(0, 0, 0, 160), stroke_width=10, stroke_fill=(0, 0, 0, 160))
        d.text((W / 2 - lw / 2, yy), line, font=fs, fill=col, stroke_width=10, stroke_fill=(20, 6, 30))
def hires_overlays(img, t, f, cam):
    d = ImageDraw.Draw(img, 'RGBA'); x, y, z = cam
    def to_hi(wx, wy): return ((wx - (x - VW / z / 2)) * SC * z, (wy - (y - VH / z / 2)) * SC * z)
    if 'atomo' in OBJ:                                                                            # the nucleus is the Formiga (ant) in the middle of the stadium
        e = OBJ['atomo'][1]; u = t - e['a']
        if 0 <= u < e['b'] - e['a'] + 1.0:
            ax, ay = to_hi(BX, obj_y('atomo', f) + 10); g = smooth((u - 2.0) / 1.5); s_ = 4 + 10 * g
            if g > 0:
                d.ellipse([ax - 5 * s_, ay - 2 * s_, ax + 5 * s_, ay + 2 * s_], fill=(60, 30, 20, int(255 * g)))
                d.ellipse([ax + 3 * s_, ay - 3 * s_, ax + 7 * s_, ay + 1 * s_], fill=(70, 35, 25, int(255 * g)))
                for k in (-1, 0, 1): d.line([(ax + k * 3 * s_, ay + s_), (ax + k * 4 * s_ - s_, ay + 4 * s_)], fill=(60, 30, 20, int(255 * g)), width=max(1, int(s_ / 2)))
                wave = math.sin(t * 8) * s_ * 1.5; d.line([(ax + 6 * s_, ay - 2 * s_), (ax + 9 * s_, ay - 6 * s_ + wave)], fill=(60, 30, 20, int(255 * g)), width=max(1, int(s_ / 2)))
            if u > 0.5:
                fl = F(BEBAS, 58); txt_ = 'SE O ÁTOMO FOSSE UM ESTÁDIO…'; w_ = fl.getlength(txt_)
                d.text((W / 2 - w_ / 2, 600), txt_, font=fl, fill=(255, 215, 30, int(255 * smooth((u - 0.5) / 0.4))), stroke_width=6, stroke_fill=(10, 4, 20))
    if MICRO and t >= TL['dur'] - 0.2:                                                           # reveal: it's YOUR finger on YOUR phone
        a = smooth((t - TL['dur'] + 0.2) / 0.35)
        d.rounded_rectangle([60, 380, W - 60, 1500], radius=70, outline=(20, 20, 26, int(255 * a)), width=34)
        d.rounded_rectangle([W / 2 - 90, 395, W / 2 + 90, 425], radius=14, fill=(20, 20, 26, int(255 * a)))
        fx_, fy_ = W / 2 + 60, 1120
        d.rounded_rectangle([fx_ - 90, fy_, fx_ + 90, fy_ + 700], radius=90, fill=(236, 176, 150, int(255 * a)))
        d.ellipse([fx_ - 60, fy_ + 20, fx_ + 60, fy_ + 120], fill=(250, 205, 190, int(255 * a)))
        fl = F(BEBAS, 240); txt_ = 'O SEU.'; w_ = fl.getlength(txt_)
        d.text((W / 2 - w_ / 2, 640), txt_, font=fl, fill=(255, 255, 255, int(255 * a)), stroke_width=14, stroke_fill=(255, 70, 190, int(255 * a)))
    if 'karman' in OBJ:
        hx, hy = to_hi(0, obj_y('karman', f))
        if -50 < hy < H + 50:
            for k in range(0, W, 46): d.line([(k, hy), (k + 26, hy)], fill=(120, 220, 255, 230), width=5)
            fl = F(BEBAS, 52); d.text((40, hy - 62), 'LINHA DE KÁRMÁN · 100 KM', font=fl, fill=(120, 220, 255, 255), stroke_width=6, stroke_fill=(0, 10, 30))
    if 'everest' in OBJ and KIND == 'oceano':
        e = OBJ['everest'][1]; u = t - e['a']
        if 0 <= u < e['b'] - e['a'] + 0.6:
            a = smooth(u / 0.5) * smooth((e['b'] - e['a'] + 0.6 - u) / 0.4); top = lerp(H + 50, 760, smoother(u / 1.4))
            pts = [(80, H), (380, top + 140), (560, top), (720, top + 170), (1000, H)]
            d.polygon(pts, fill=(255, 255, 255, int(26 * a)))
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                n = int(math.hypot(bx - ax, by - ay) / 30)
                for q in range(0, n, 2): d.line([(lerp(ax, bx, q / n), lerp(ay, by, q / n)), (lerp(ax, bx, (q + 1) / n), lerp(ay, by, (q + 1) / n))], fill=(255, 255, 255, int(230 * a)), width=6)
            fl = F(BEBAS, 56); d.text((640, top + 50), 'EVEREST 8.849 M', font=fl, fill=(255, 255, 255, int(255 * a)), stroke_width=6, stroke_fill=(0, 10, 30))
            d.line([(560, top - 20), (560, 560)], fill=(255, 215, 30, int(220 * a)), width=5)
            d.text((590, 570), '~2 KM ATÉ A SUPERFÍCIE', font=F(BEBAS, 50), fill=(255, 215, 30, int(255 * a)), stroke_width=6, stroke_fill=(0, 10, 30))
    if 'magnet' in OBJ:
        e = OBJ['magnet'][1]; u = t - e['a']
        if -0.3 <= u < e['b'] - e['a'] + 0.5:
            a = smooth((u + 0.3) / 0.5) * smooth((e['b'] - e['a'] + 0.5 - u) / 0.4); cxh, cyh = W / 2, H * 0.55
            for k in range(1, 7):
                r = 120 * k
                for s_ in (-1, 1):
                    pts = [(cxh + s_ * r * math.sin(th) ** 2 * 1.6, cyh - r * math.sin(th) ** 2 * math.cos(th) * 2.2) for th in np.linspace(0.15, math.pi - 0.15, 40)]
                    d.line(pts, fill=(120, 230, 255, int(150 * a * (1 - k / 8))), width=4)
                ph = (t * 0.6 + k * 0.17) % 1; th = 0.15 + ph * (math.pi - 0.3)
                for s_ in (-1, 1):
                    px_, py_ = cxh + s_ * r * math.sin(th) ** 2 * 1.6, cyh - r * math.sin(th) ** 2 * math.cos(th) * 2.2; d.ellipse([px_ - 8, py_ - 8, px_ + 8, py_ + 8], fill=(200, 250, 255, int(230 * a)))
WORDS_NUM = re.compile(r'[\d]') if False else None
import re
def caption(img, t):
    cur = main_at(t)
    if cur is None or not (cur['a'] - 0.1 <= t < cur['b'] + 0.3): return
    text = cur['fl'].get('cap', cur['txt']); ws = text.split(); ln = [len(w_) + 2 for w_ in ws]; tot = sum(ln); dur = cur['b'] - cur['a'] - 0.15
    times = []; acc = 0
    for w_, l in zip(ws, ln): times.append(cur['a'] + dur * acc / tot); acc += l
    chunks = []; cc = []
    for w_, ta in zip(ws, times):
        cc.append((w_, ta))
        if len(cc) == 3 or (w_[-1] in '.?!,:' and len(cc) >= 2): chunks.append(cc); cc = []
    if cc: chunks.append(cc)
    t = max(t, cur['a']); ch = chunks[0]
    for c in chunks:
        if c[0][1] <= t: ch = c
    act = max(k for k, (w_, ta) in enumerate(ch) if ta <= t or k == 0); u = t - ch[0][1]
    s = 0.85 + 0.15 * back(u / 0.18) if u < 0.18 else 1.0; f = F(BEBAS, 104 * s); d = ImageDraw.Draw(img, 'RGBA')
    txt = [w_.upper() for w_, _ in ch]; sp = f.getlength(' ')
    while sum(f.getlength(w_) for w_ in txt) + sp * (len(txt) - 1) > W - 90: f = F(BEBAS, f.size - 4)
    tw = sum(f.getlength(w_) for w_ in txt) + sp * (len(txt) - 1); x = W / 2 - tw / 2; y = 1560
    for k, w_ in enumerate(txt):
        c = (255, 215, 30) if k == act else (255, 255, 255)
        if any(ch_.isdigit() for ch_ in w_): c = (120, 230, 255) if k != act else (170, 245, 255)
        d.text((x + 5, y + 7), w_, font=f, fill=(0, 0, 0, 170), stroke_width=11, stroke_fill=(0, 0, 0, 170))
        d.text((x, y), w_, font=f, fill=c, stroke_width=11, stroke_fill=(15, 5, 25)); x += f.getlength(w_) + sp
_ph = {}
def photo(img, t):
    cur = main_at(t)
    if not cur or not cur['fl'].get('img'): return
    key, note = E.IMG[cur['fl']['img']]; u = t - cur['a'] - 0.6; dur = cur['b'] - cur['a'] - 0.3
    if u > dur or u < 0: return
    if key not in _ph:
        im = Image.open(MD.fetch(key)).convert('RGB'); s = min(470 / im.width, 340 / im.height); _ph[key] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    p = _ph[key]; a = smooth(u / 0.2) * smooth((dur - u) / 0.25); sc = 0.7 + 0.3 * back(u / 0.35) if u < 0.35 else 1.0
    q = p.resize((max(1, int(p.width * sc)), max(1, int(p.height * sc))), Image.BILINEAR)
    lay = Image.new('RGBA', (q.width + 20, q.height + 54), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([0, 0, q.width + 19, q.height + 53], radius=18, fill=(255, 255, 255, 255)); lay.paste(q, (10, 10))
    cr = f"FOTO REAL · {note} · {MD.credit(key)}"; fc = F(SANS, 17)
    while fc.getlength(cr) > q.width and fc.size > 10: fc = F(SANS, fc.size - 1)
    ld.text((12, q.height + 18), cr, font=fc, fill=(40, 40, 50))
    lay = lay.rotate(3, expand=True, resample=Image.BICUBIC); lay.putalpha(Image.fromarray((np.asarray(lay.getchannel('A')) * a).astype('uint8')))
    img.paste(lay, (30, 520), lay)
def end_card(img, t):
    u = t - (TL['dur'] + 0.2)
    if u < 0: return
    d = ImageDraw.Draw(img, 'RGBA'); a = smooth(u / 0.4); f = F(BEBAS, 70); tx = E.NEXT
    while f.getlength(tx) > W - 120: f = F(BEBAS, f.size - 2)
    w = f.getlength(tx); y = 1700
    d.rounded_rectangle([W / 2 - w / 2 - 36, y, W / 2 + w / 2 + 36, y + f.size + 30], radius=24, fill=(20, 10, 40, int(235 * a)), outline=(255, 215, 30, int(255 * a)), width=5)
    d.text((W / 2 - w / 2, y + 12), tx, font=f, fill=(255, 215, 30, int(255 * a)))
    fs = F(BEBAS, 64); s2 = 'SIGA O MAGO PIXEL'; w2 = fs.getlength(s2); d.text((W / 2 - w2 / 2, 1590), s2, font=fs, fill=(255, 255, 255, int(255 * a)), stroke_width=8, stroke_fill=(255, 70, 190, int(255 * a)))

def render(t, f):
    img, emis, amb, obj = draw_world(t, f)
    img *= amb
    ol = max(amb, 0.82); oa = obj[..., 3:4]                                                         # objects lit by the headlights / sun
    img = img * (1 - oa) + obj[..., :3] * ol * oa
    if oa.any():                                                                                    # cool rim light on object edges (reads in the dark)
        edge = np.clip(oa[..., 0] - np.roll(oa[..., 0], 2, axis=1), 0, 1)
        emis += edge[..., None] * np.array([0.35, 0.55, 0.8]) * (1 - amb) * 0.8
    cx, cy = draw_bubble(img, emis, t, f, amb)
    portal_fx(emis, t, cx, cy)
    frame = 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(emis, 0, 1.5) * 0.85)
    heat = clamp((P[min(f, NF)] - 0.62) / 0.36) if KIND == 'centro' else 0.0
    hi, cam = post(frame, t, f, cx, cy, heat); hi = hi.convert('RGBA')
    near_particles(hi, t, f, cam)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)                          # readability gradients top and bottom
    sd.rectangle([0, 0, W, 560], fill=(8, 4, 20, 120)); sd.rectangle([0, 1480, W, H], fill=(8, 4, 20, 140)); hi.alpha_composite(sh.filter(ImageFilter.GaussianBlur(60)))
    hi = hi.convert('RGB')                                                                          # RGB target: ImageDraw(..., 'RGBA') now alpha-blends
    hires_overlays(hi, t, f, cam); header(hi, t); gauge_and_counter(hi, t, f); photo(hi, t); caption(hi, t); end_card(hi, t)
    return hi

# ================================================================ SOUND
def sosf(kind, fr, order=2): return butter(order, fr, kind, fs=SR, output='sos')
def follower(x, att_ms, rel_ms):
    a = math.exp(-1 / (SR * att_ms / 1000)) ** 32; r = math.exp(-1 / (SR * rel_ms / 1000)) ** 32; xs = np.abs(x)[::32]; o = np.empty_like(xs); v = 0.0
    for i, s in enumerate(xs): v = s + (v - s) * (a if s > v else r); o[i] = v
    return np.interp(np.arange(len(x)), np.arange(len(o)) * 32, o).astype(np.float32)
def ffm(x, chain):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', chain, '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'],
                         input=np.ascontiguousarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).copy(); return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))
def build_audio(path, report=True):
    N = int(DUR * SR); conv, _ = sf.read(os.path.join(VOZD, 'conversa.wav'), dtype='float32')
    voice = np.zeros(N, np.float32); voice[:min(N, len(conv))] = conv[:N]
    voice = ffm(voice, 'highpass=f=80,deesser=i=0.35:m=0.5:f=0.5,equalizer=f=300:t=q:w=1.1:g=-2,equalizer=f=4800:t=q:w=1.4:g=1.8,acompressor=threshold=-21dB:ratio=2.2:attack=6:release=140:makeup=1.6')
    V = np.stack([voice, voice], 1)
    # ---- original score driven by the journey
    obj_lines = [e for e in main if e['fl'].get('obj') and e['fl']['obj'] != 'end']
    breaks = [(e['a'] + 0.4, e['a'] + 2.2) for e in obj_lines[::2]]
    deepest = max(range(len(main)), key=lambda i: main[i]['fl']['v']); climax = main[deepest]['a'] + 0.5
    spd_t = np.arange(len(SPD)) / FPS
    def inten(t): return clamp(0.25 + 0.55 * float(np.interp(t, spd_t, P[:len(spd_t)])) + 0.35 * float(np.interp(t, spd_t, np.convolve(SPD, np.ones(30) / 30, 'same'))))
    style = {'oceano': 'abismo', 'espaco': 'orbita', 'centro': 'magma', 'micro': 'abismo'}[KIND]
    if MICRO:                                                                                     # inverted: the score LOSES layers as the Mago shrinks; no climax hits
        def inten(t): return clamp(0.95 - 0.95 * float(np.interp(t, spd_t, P[:len(spd_t)])))
        mus = TR.render(style, DUR, inten, breaks=(), climax=None, outro=TL['dur'] + 0.15, deep_from=None)[:N]
    else: mus = TR.render(style, DUR, inten, breaks=breaks, climax=climax, outro=TL['dur'] + 0.15, deep_from=climax - 8)[:N]
    mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
    if MICRO:
        at = OBJ.get('atomo', (0, {'a': 1e9}))[1]['a']; tt_ = np.arange(N) / SR
        mus *= np.where((tt_ > at - 1.2) & (tt_ < at - 0.1), 0.0, 1.0)[:, None]                       # 1 s of total silence before the atom
    # ---- world ambience + movement
    pc = P[:NF + 2]; spc = np.clip(SPD[:NF + 2], 0, 1)
    if KIND == 'oceano': amb = S2.amb_ocean(DUR, np.clip((pc - 0.45) / 0.5, 0, 1), spc)
    elif KIND == 'espaco': amb = S2.amb_sky(DUR, np.clip((pc - 0.3) / 0.6, 0, 1), spc)
    elif MICRO: amb = S2.amb_ocean(DUR, np.clip(pc, 0, 1), spc) * 0.6                               # fluid-ish micro world
    else: amb = S2.amb_earth(DUR, pc, spc, np.clip((pc - 0.62) / 0.36, 0, 1))
    amb = amb[:N]; amb = np.pad(amb, ((0, N - len(amb)), (0, 0)))
    # ---- events
    fx = np.zeros((N, 2), np.float32)
    S1.place(fx, 0.0, S2.portal_open(), 0.35)
    for ta, i in ARRIVE:
        if MICRO: S1.place(fx, ta, S1.pop(2, -1), 0.10); continue
        S1.place(fx, ta, {'oceano': S2.sonar, 'espaco': S2.radio, 'centro': S2.rock_hit}[KIND](), 0.18 if KIND != 'centro' else 0.22)
        S1.place(fx, ta - 0.42 * 0.62 - 0.35, S1.whoosh(0.42, 1 if DIR > 0 else -1), 0.08)
    for f_ in range(0, NF, 2):                                                                    # counter ticks, faster when moving fast
        if SPD[f_] > 0.25 and (f_ // 2) % max(1, int(6 - 5 * min(1, SPD[f_]))) == 0: S1.place(fx, f_ / FPS, S1.tick(0.7), 0.02)
    for key, (z, e) in OBJ.items():
        a = e['a']; dd = e['b'] - e['a']
        if key == 'angler': S1.place(fx, a + 0.3, S2.moving(S2.fish_glow(dd), np.linspace(-0.6, -0.3, int(dd * FPS)), np.full(int(dd * FPS), 0.4)), 0.10)
        elif key == 'titanic': S1.place(fx, a + 0.6, S2.creak(0.8), 0.20); S1.place(fx, a + 1.8, S2.creak(0.5), 0.12)
        elif key == 'floor': S1.place(fx, a + 0.4, S2.creak(1.0), 0.24); S1.place(fx, a + 0.9, S2.heartbeat(5), 0.22)
        elif key == 'everest': S1.place(fx, a + 0.1, S1.swell(1.2), 0.10, end_at=False); S1.place(fx, a + 1.3, S1.sparkle(6, 5, 1), 0.08)
        elif key == 'plane':
            n_ = int(4.5 * FPS); S1.place(fx, a, S2.moving(S2.jet(4.5), np.linspace(1, -1, n_), 0.15 + 0.5 * np.abs(np.linspace(-1, 1, n_))), 0.22)
        elif key == 'ozone': S1.place(fx, a + 0.2, S1.sparkle(7, 5, 1, 0.07), 0.08)
        elif key == 'karman': S1.place(fx, a + 0.2, S2.choir(5.0, 60), 0.16)
        elif key == 'iss':
            n_ = int(6 * FPS); S1.place(fx, a, S2.moving(S2.station(6), np.linspace(0.9, -0.9, n_), 0.25 + 0.4 * np.abs(np.linspace(-1, 1, n_))), 0.10); S1.place(fx, a + 0.2, S2.radio(), 0.12)
        elif key in ('mine', 'kola'): S1.place(fx, a + 0.3, S2.creak(0.6), 0.12)
        elif key == 'moho': S1.place(fx, a + 0.2, S2.rock_hit(), 0.2)
        elif key == 'magnet': S1.place(fx, a, S2.magnet(dd + 1), 0.16)
        elif key == 'core': S1.place(fx, a + 0.2, S2.choir(6.0, 64), 0.2); S1.place(fx, a + 0.5, S1.impact(1.4), 0.2)
        elif key == 'poro':                                                                        # liquid 'blob'
            for k in range(3): S1.place(fx, a + 0.3 + k * 1.0, S1.pop(0, -1) * 0.8, 0.10)
        elif key == 'escama': S1.place(fx, a + 0.3, S2.creak(0.4), 0.10)
        elif key == 'bacterias':
            for k in range(6): S1.place(fx, a + 0.4 + k * 0.33, S1.tick(0.3 * (-1) ** k), 0.05)
        elif key == 'fago':
            n_ = int(1.2 * FPS); S1.place(fx, a, S2.moving(S1.impact(0.7, 1.3)[:, 0], np.linspace(0.8, 0.3, n_), np.linspace(0.6, 0.1, n_)), 0.16)
        elif key == 'atomo': S1.place(fx, a + 0.2, S1.sparkle(3, 5, 1, 0.12), 0.08)
        if e['fl'].get('img'): S1.place(fx, a + 0.6, S1.shutter(), 0.16); S1.place(fx, a + 0.7, S1.sparkle(5, 5, 1), 0.06)
    if MICRO:
        for e in main[1:4]: S1.place(fx, e['a'], S2.heartbeat(3, 66), 0.16)                       # the finger's owner's heartbeat as an earthquake
        at = OBJ.get('atomo', (0, None))[1]
        if at:
            for k in range(3): S1.place(fx, at['a'] - 1.9 + k * 0.3, S1.tick(0.0), 0.08)             # three dry ticks on the final drop (100 -> 1 -> 0,1 nm)
        S1.place(fx, TL['dur'] - 0.2, S1.swell(0.5), 0.12, end_at=False); S1.place(fx, TL['dur'] + 0.3, S1.impact(1.0), 0.18); S1.place(fx, TL['dur'] + 0.35, S1.logo(), 0.20)
    else: S1.place(fx, TL['dur'] + 0.15, S2.portal_close(), 0.3)
    fx = sosfilt(sosf('lowpass', 13000), fx, axis=0).astype(np.float32)
    # ---- mix: everything sits under the narration
    env = follower(voice, 15, 350); act = np.clip(env / (0.35 * np.percentile(env[env > 1e-4], 90)), 0, 1)
    duck = 10 ** (-9 * act / 20); mus *= duck[:, None]; amb *= (10 ** (-6 * act / 20))[:, None]
    mid = sosfilt(sosf('bandpass', [900, 4000]), mus, axis=0); mus -= mid * (0.5 * act)[:, None]
    sp_ = act > 0.6; vr = np.sqrt((V[sp_] ** 2).mean()) + 1e-9
    g_m = vr / (np.sqrt((mus[sp_] ** 2).mean()) + 1e-9) * 10 ** (-15 / 20); g_a = vr / (np.sqrt((amb[sp_] ** 2).mean()) + 1e-9) * 10 ** (-24 / 20)
    out = V + mus * g_m + amb * g_a + fx
    if report:
        def db(x): return 20 * np.log10(np.sqrt((x[sp_] ** 2).mean()) + 1e-9)
        print(f'QA áudio: voz {db(V):.1f} dB | trilha {db(mus * g_m):.1f} | ambiência {db(amb * g_a):.1f} | efeitos {db(fx):.1f} (sob a fala)')
    sf.write(path + '.raw.wav', out.astype(np.float32), SR, subtype='FLOAT')
    pre = 'alimiter=limit=0.84:attack=2:release=60:level=false'
    meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', path + '.raw.wav', '-af', pre + ',loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path + '.raw.wav', '-af', pre + ',' + ln + ',aresample=44100', '-c:a', 'pcm_s16le', path], check=True); os.remove(path + '.raw.wav')

if __name__ == '__main__':
    print('DUR', round(DUR, 1), 'quadros', NF, 'chegadas', len(ARRIVE), 'objetos', list(OBJ))
    OUT = os.path.join(HERE, E.OUT)
    if ARGS and ARGS[0] == 'test':
        ts = [float(v_) for v_ in ARGS[1:]]; ims = [render(tt, int(tt * FPS)).resize((360, 640)) for tt in ts]
        Sh = Image.new('RGB', (len(ims) * 364, 640), 'white')
        for k, im in enumerate(ims): Sh.paste(im, (k * 364, 0))
        Sh.save(OUT + '_teste.png'); print('teste', OUT + '_teste.png'); sys.exit()
    build_audio(OUT + '.wav')
    if ARGS and ARGS[0] == 'audio': sys.exit()
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT + '.wav',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', OUT + '.mp4'], stdin=subprocess.PIPE)
    for fr in range(NF): p.stdin.write(render(fr / FPS, fr).tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT + '.wav'); print('done', OUT + '.mp4')
