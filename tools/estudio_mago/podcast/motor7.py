"""Cortes verticais do Podcast do Mago — MOTOR 7.0: acabamento de pós-produção sobre o motor 3.0.
Usa os mesmos roteiros (podcast/corte3_*.py), a mesma dublagem e os mesmos personagens; muda o acabamento.

IMAGEM
  • Boca: envelope da voz suavizado (ataque/soltura) e adiantado 1 quadro (a boca abre um pouco antes do som,
    como na animação tradicional). Não há mais a abertura alternada por relógio, que era mecânica.
  • Câmera: profundidade real por PARALLAX (personagens e mesa numa camada, parede e cenário em outra, que se
    move menos); travelling lateral lento; desfoque de fundo (profundidade de campo) nos closes; troca de quem fala
    com WHIP-PAN e motion blur direcional; tremor de impacto com ruído suave que decai (não é uma senoide).
  • Luz: bloom nos neons e brilhos; correção de cor leve (sombras frias, altas luzes quentes).
  • Impacto: estouro de partículas em pixel quando uma foto real entra; traços de impacto nas figurinhas.
SOM
  • Voz: deesser, corte de embolado (300 Hz), presença (4,8 kHz), compressão suave, e cada personagem com leve
    posição no estéreo (Mago à esquerda, convidado à direita, como na tela).
  • Música: duas trilhas licenciadas por vídeo (troca disfarçada por uma pausa e um "swell" antes da revelação),
    crescendo gradual, filtro abafado nas perguntas, pausa estratégica antes de cada foto, ducking por envelope
    (ataque de 15 ms, soltura de 350 ms) e recorte de médios na música enquanto alguém fala.
  • Efeitos: identidade sonora própria (podcast/sons.py), 100% sintetizada, em lá maior pentatônica. Cada efeito
    nasce de um evento da imagem, no lado da tela onde acontece: motivo do Mago no quadro 0, whoosh com pico no
    corte do whip-pan, swell que termina no quadro da revelação + obturador + impacto + brilho, impacto grave no
    susto, tique quando o nome do personagem entra, pops afinados nas figurinhas, ar do estúdio com zumbido de neon
    que cai junto com a piscada do neon.
  • Master: limitador e loudness em 2 passagens (-14 LUFS, pico -1,5 dBTP) sem bombeamento.
EXTENSÕES OPCIONAIS (só valem quando o roteiro pede; roteiros antigos ficam idênticos):
  • FX = 'modulo': efeitos próprios do episódio — before(t, M), cam(img, t, M), overlay(img, t, M), sfx(buf, M), music_gain(tt, M)
  • MUSIC = 'tr:<estilo>': trilha ORIGINAL do trilha.py (abismo, orbita, magma) em vez da biblioteca
  • ECO_CONVIDADO = True: eco na voz do convidado · 'cap' em cada fala: legenda diferente do texto falado (números)
uso: python3 podcast/motor7.py corte3_x [test t1 t2 ...] | [audio]"""
import json, os, sys, math, random, subprocess, importlib
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path[:0] = [HERE, ROOT, os.path.join(ROOT, '..')]
import estudio as ST, biblia as BB, convidados as CV, convidados2 as CV2, convidados3 as CV3, convidados4 as CV4, convidados5 as CV5, voz as VZ
import media as MD, musicas2 as MU
E = importlib.import_module(sys.argv[1]); ARGS = sys.argv[2:]; G = E.GUEST; GFN = {**CV.GUESTS, **CV2.GUESTS, **CV3.GUESTS, **CV4.GUESTS, **CV5.GUESTS}[E.GUEST_FN]
VOZ = os.path.join(ROOT, E.VOZ); TL = json.load(open(os.path.join(VOZ, 'timeline.json')))
SR = 44100; FPS = 30; W, H = 1080, 1920; CAM_Y = 430; CAM = 1080; CAMH = 900; AR = CAM / CAMH
BEBAS = '/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf'; SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OUTNAME = getattr(E, 'OUT7', 'm7_' + E.OUT.split('_', 1)[-1])
_F = {}
def F(p, n):
    if (p, n) not in _F: _F[(p, n)] = ImageFont.truetype(p, n)
    return _F[(p, n)]
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def noise1(x, s=0.0):                                                                        # smooth pseudo-noise in [-1, 1]
    return (math.sin(x * 1.0 + s) * 0.5 + math.sin(x * 2.37 + s * 1.7) * 0.3 + math.sin(x * 5.11 + s * 2.9) * 0.2)

EV = TL['ev']
for e in EV:
    if not e.get('laugh_audio') and e['i'] < len(E.L): e['fl'] = dict(E.L[e['i']][4])               # flags always from the current script
main = [e for e in EV if not e['bc']]; DUR = TL['dur'] + 0.3
FXM = importlib.import_module(E.FX) if getattr(E, 'FX', None) else None
M = sys.modules.get(__name__)
LAST_CAM = (120.0, 67.5, 135 * (1080 / 900))
NF = int(DUR * FPS) + 2; WHO = ('M', G)

# ---------------------------------------------------------------- mouth: smoothed voice envelope, 1-frame lead
RAW = {w: np.zeros(NF) for w in WHO}; LAUGH = {w: np.zeros(NF, bool) for w in WHO}
for e in EV:
    f0 = int(e['a'] * FPS)
    if e.get('laugh_audio'): LAUGH[e['who']][f0:int(e['b'] * FPS)] = True; continue
    _, txt, emo, _, _ = E.L[e['i']]; y = np.load(os.path.join(VOZ, 'cache', VZ.key(e['who'], txt, emo))).astype(np.float32)
    hop = SR // FPS; r = np.array([np.sqrt((y[k:k + hop] ** 2).mean()) for k in range(0, len(y), hop)]) * e['gain']
    n = min(len(r), NF - f0); RAW[e['who']][f0:f0 + n] = np.maximum(RAW[e['who']][f0:f0 + n], r[:n])
ENV = {}
for w in WHO:
    x = RAW[w] / max(1e-6, np.percentile(RAW[w][RAW[w] > 0], 95)); y_ = np.zeros(NF); v = 0.0
    for i in range(NF):
        v += (x[i] - v) * (0.75 if x[i] > v else 0.38); y_[i] = v                    # fast attack, softer release
    ENV[w] = np.concatenate([y_[1:], y_[-1:]])                                         # mouth leads the sound by one frame
TH = [0.1, 0.3, 0.58]                                                                     # mouth shapes 0..3 with hysteresis + 2-frame minimum hold
TALK = {}
for w in WHO:
    out = np.zeros(NF, int); cur = 0; held = 9
    for i, v in enumerate(ENV[w]):
        tgt = sum(v > th for th in TH)
        if tgt != cur and held >= 2:
            edge = TH[min(tgt, cur)]                                                       # need to clear the boundary by a margin
            if (tgt > cur and v > edge + 0.04) or (tgt < cur and v < edge - 0.04) or abs(tgt - cur) > 1: cur = tgt; held = 0
        out[i] = cur; held += 1
    TALK[w] = out
def main_at(t):
    cur = None
    for e in main:
        if e['a'] <= t + 0.05: cur = e
        else: break
    return cur

# ---------------------------------------------------------------- camera director
CX = {'M': (ST.MX + 4, 54), G: (ST.JX - 4 + getattr(E, 'CAM_DX', 0), 58 + getattr(E, 'CAM_DY', 0))}
def view(name):
    if name == 'two': return (124, 67.5, 135 * AR)
    who, kind = name.split('_'); x, y = CX[who]
    return (x, y + 2, 80) if kind == 'close' else (x + (12 if who == 'M' else -12), y + 6, 108)
CUTS = []; last = None; rng = random.Random(7)
for e in main:
    who = e['who']; d = e['b'] - e['a']
    s = 'two' if e['fl'].get('laugh') == 'both' and d < 2.5 else (f'{who}_close' if (last != f'{who}_close' or rng.random() < 0.5) else f'{who}_med')
    if e['fl'].get('img'): s = f'{who}_med'
    if s != last: CUTS.append((e['a'] - 0.12, s)); last = s
    if d > 6.5 and not e['fl'].get('img'):
        o = 'M' if who == G else G; CUTS.append((e['a'] + d * 0.55, f'{o}_close')); CUTS.append((e['a'] + d * 0.55 + 1.3, s))
    if e['fl'].get('laugh') == 'both': CUTS.append((e['b'] + 0.05, 'two')); last = 'two'
CUTS.sort()
if main: CUTS.append((main[-1]['b'] + 0.02, CUTS[0][1] if CUTS else 'two'))      # loop: end on the opening shot
WHIP = []                                                                             # (time of cut, direction): speaker changes
for (t0, a), (t1, b) in zip(CUTS, CUTS[1:]):
    if t1 > 0.3 and 'two' not in (a, b) and a.split('_')[0] != b.split('_')[0]: WHIP.append((t1, 1 if view(b)[0] > view(a)[0] else -1))
WH_HALF = 0.09
SHAKES = [(e['a'], 1.0) for e in main if e['emo'] in ('wide', 'angry', 'scared') and e['a'] > 0.5]
SHAKES += [(e['a'] + 0.04, 0.45) for e in main if e['fl'].get('img')]
def _cam_raw(t):
    s, t0, prev = 'two', -1.0, 'two'
    for tc, sc in CUTS:
        if tc <= t: prev, s, t0 = s, sc, tc
        else: break
    x, y, side = view(s)
    same_who = prev.split('_')[0] == s.split('_')[0] or 'two' in (prev, s)
    if same_who and t - t0 < 0.45 and t0 > 0.05:                                    # smooth dolly between framings of the same person
        px_, py_, ps = view(prev); k = smooth((t - t0) / 0.45); x, y, side = px_ + (x - px_) * k, py_ + (y - py_) * k, ps + (side - ps) * k; punch = 0
    else: punch = 0.035 * (1 - smooth((t - t0) / 0.3)) if t0 > 0.05 else 0.0
    side /= 1 + 0.035 * smooth((t - t0) / 4) + punch                                 # slow push-in through each shot
    return x, y, side, s
def whip(t):
    """returns (x offset in world px, blur 0..1)"""
    for tc, d in WHIP:
        u = t - tc
        if -WH_HALF <= u < 0: k = smooth((u + WH_HALF) / WH_HALF); return d * k * k * 34, k
        if 0 <= u < WH_HALF: k = 1 - smooth(u / WH_HALF); return -d * k * k * 34, k
    return 0.0, 0.0
def camera(t):
    x, y, side, shot = _cam_raw(t)
    x += 2.2 * math.sin(t * 0.21) + 0.35 * noise1(t * 0.9, 1); y += 0.3 * noise1(t * 0.8, 4)   # slow truck + handheld
    for ts, amp in SHAKES:                                                          # trauma shake: decays quadratically
        u = t - ts
        if 0 <= u < 0.5: tr = amp * (1 - u / 0.5) ** 2; x += tr * 2.6 * noise1(u * 38, ts); y += tr * 1.8 * noise1(u * 41, ts + 3)
    wx, blur = whip(t); x += wx
    side = min(side, ST.WH * AR); hh = side / AR; x = clamp(x, side / 2, ST.WW - side / 2); y = clamp(y, hh / 2, ST.WH - hh / 2)
    return x, y, side, shot, blur

def perf(t, f):
    cur = main_at(t); sp = {}
    for who in WHO:
        talk = int(TALK[who][min(f, NF - 1)])
        speaking = cur and cur['who'] == who and cur['a'] <= t < cur['b'] + 0.1
        gest = cur['gest'] if speaking else 'rest'; emo = cur['emo'] if cur else 'happy'
        if not speaking and cur and cur['emo'] in ('angry',): emo = 'wide'
        bc = [e for e in EV if e['bc'] and e['who'] == who and e['a'] <= t < e['b'] and not e.get('laugh_audio')]
        nod = ((t - bc[0]['a']) * 2) % 1 if bc else (((t * 0.7) % 1) if (not speaking and cur and (t - cur['a']) % 6 < 1.0) else 0.0)
        blink = ((t + (0 if who == 'M' else 1.7)) % 4.1) < 0.13 or ((t + 2.3 + (0 if who == 'M' else 0.9)) % 11.3) < 0.1
        sp[who] = dict(talk=talk, gest=gest, emo=emo, blink=blink, nod=nod, laugh=bool(LAUGH[who][min(f, NF - 1)]))
    sp[G]['look'] = -1
    return {'M': sp['M'], 'J': sp[G]}

# ---------------------------------------------------------------- layered scene (foreground = characters, desk, mugs)
BG = ST.background().convert('RGB'); BGA = np.asarray(BG).astype(np.int16)
def scene_layers(t, sp):
    C = ST.Canvas(ST.WW, ST.WH); C.im = BG.copy(); C.d = ImageDraw.Draw(C.im)
    ST.mago(C, t, **{k: v for k, v in sp['M'].items() if k != 'drip'}); GFN(C, t, **{k: v for k, v in sp['J'].items() if k != 'drip'})
    base = C.im.convert('RGBA'); base.alpha_composite(ST.desk_layer()); C.im = base.convert('RGB'); C.d = ImageDraw.Draw(C.im)
    ST.mug(C, t, ST.MX + 32, True, '#e04060'); ST.mug(C, t, ST.JX - 32, True, '#3a8ad0')
    m = (np.abs(np.asarray(C.im).astype(np.int16) - BGA).max(-1) > 4)
    return C.im, Image.fromarray((m * 255).astype('uint8'))

_Yw, _Xw = np.mgrid[:ST.WH, :ST.WW].astype(np.float32)
NEON = np.exp(-np.hypot(_Xw - 120, (_Yw - 22) * 1.3) / 55.0)[..., None]
SPOT = {'M': np.exp(-(((_Xw - ST.MX) / 42) ** 2 + ((_Yw - 58) / 50) ** 2))[..., None], G: np.exp(-(((_Xw - ST.JX) / 42) ** 2 + ((_Yw - 58) / 50) ** 2))[..., None]}
VIG = (1 - 0.35 * np.clip((np.hypot((_Xw - 120) / 120, (_Yw - 67) / 67) - 0.55) / 0.6, 0, 1))[..., None]
SPK = np.zeros(NF); a_ = 0.5
for f_ in range(NF):
    cur_ = main_at(f_ / FPS); tgt = 0.5 if cur_ is None else (1.0 if cur_['who'] == 'M' else 0.0); a_ += (tgt - a_) * 0.12; SPK[f_] = a_
MOTES = [(random.Random(k).uniform(10, 230), random.Random(k + 99).uniform(5, 95), random.Random(k + 7).uniform(0.15, 0.5), random.Random(k + 3).uniform(0, 6.28)) for k in range(22)]
FLICK = [(13.9 * k + 4.3, 0.12) for k in range(8)]                                    # rare neon flicker (on the wall layer only)
def light(img, t, f, motes):
    a = np.asarray(img).astype(np.float32) / 255
    pulse = 0.85 + 0.1 * math.sin(t * 2.1) + 0.05 * math.sin(t * 13.7) * (math.sin(t * 0.37) > 0.6)
    if not motes and any(0 <= t - ts < d for ts, d in FLICK): pulse *= 0.55
    m = SPK[min(f, NF - 1)]; spot = SPOT['M'] * m + SPOT[G] * (1 - m)
    neon_col = np.array([1.0, 0.35, 0.8]) * 0.5 + np.array([0.35, 0.9, 1.0]) * 0.5
    a = a * (0.80 + 0.32 * spot) * np.array([1.04, 1.0, 0.94]) ** spot + NEON * neon_col * 0.10 * pulse
    a *= VIG
    if motes:
        for x0, y0, sp_, ph in MOTES:
            x = int((x0 + t * sp_ * 6 + 4 * math.sin(t * 0.5 + ph)) % ST.WW); y = int((y0 - t * sp_ * 3) % 98)
            tw = 0.25 + 0.25 * math.sin(t * 3 + ph); a[y, x] = a[y, x] * (1 - tw) + np.array([1.0, 0.92, 0.75]) * tw
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))

# ---------------------------------------------------------------- lens: parallax + depth of field + whip blur + bloom + grade
PAR = 0.80
def _box(x, y, side):
    hh = side / AR; return (x - side / 2, y - hh / 2, x + side / 2, y + hh / 2)
def _lut():
    lut = []
    for c, (sh, hi) in enumerate(((0.012, 0.025), (0.0, 0.012), (0.035, -0.012))):           # R, G, B: cool shadows, warm highlights
        for v in range(256):
            x = v / 255; y = 0.5 + (x - 0.5) * 1.05 + 0.03 * math.sin(2 * math.pi * x) * 0.5
            y += sh * (1 - x) ** 2 + hi * x ** 2; lut.append(int(clamp(y) * 255))
    return lut
LUT = _lut()
def lens(world_fg, mask, bg_lit, t):
    global LAST_CAM
    x, y, side, shot, blur = camera(t); LAST_CAM = (x, y, side)
    fb = _box(x, y, side)
    sb = 240 - (240 - side) * PAR; bx = 120 + (x - 120) * PAR; by = 67.5 + (y - 67.5) * PAR
    sb = min(sb, ST.WH * AR); bx = clamp(bx, sb / 2, ST.WW - sb / 2); by = clamp(by, sb / AR / 2, ST.WH - sb / AR / 2)
    cfg = world_fg.resize((CAM, CAMH), Image.NEAREST, box=fb); cm = mask.resize((CAM, CAMH), Image.NEAREST, box=fb)
    cbg = bg_lit.resize((CAM, CAMH), Image.NEAREST, box=_box(bx, by, sb))
    closeness = clamp((108 - side) / 28)                                                    # 0 = medium/wide, 1 = close
    if closeness > 0.02: cbg = cbg.filter(ImageFilter.GaussianBlur(3.2 * closeness))
    cam = Image.composite(cfg, cbg, cm)
    if blur > 0.02:                                                                          # directional motion blur (whip-pan)
        a = np.asarray(cam).astype(np.float32); acc = np.zeros_like(a); n = 9; dist = int(150 * blur)
        for k in range(n): acc += np.roll(a, int((k / (n - 1) - 0.5) * dist), axis=1)
        cam = Image.fromarray((acc / n).astype('uint8'))
    a = np.asarray(cam).astype(np.float32) / 255; lum = a.max(-1, keepdims=True)                   # bloom on neons/highlights
    br = np.clip((lum - 0.68) / 0.32, 0, 1) * a
    small = Image.fromarray((br * 255).astype('uint8')).resize((CAM // 6, CAMH // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    glow = np.asarray(small.resize((CAM, CAMH), Image.BILINEAR)).astype(np.float32) / 255
    a = 1 - (1 - a) * (1 - glow * 0.55)                                                       # screen blend
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).point(LUT)

# ---------------------------------------------------------------- reaction stickers (+ impact lines)
STK = []
for e in main:
    if e['emo'] in ('wide', 'scared') and e['a'] > 0.5: STK.append((e['a'] + 0.1, e['who'], '?!' if e['txt'].rstrip().endswith('?') else '!', (255, 215, 30)))
    lg = e['fl'].get('laugh')
    if lg: STK.append((e['b'] + 0.1, 'M' if lg == 'M' else (G if lg != 'both' else 'two'), 'KKKK', (255, 255, 255)))
def stickers(img, t):
    d = ImageDraw.Draw(img, 'RGBA')
    for ts, who, txt, col in STK:
        u = t - ts
        if not (0 <= u < 1.1): continue
        s = back(u / 0.25) if u < 0.25 else 1.0; a = smooth((1.1 - u) / 0.25); f = F(BEBAS, max(10, int((150 if txt != 'KKKK' else 120) * s)))
        cx = {'M': 250, G: W - 250, 'two': W / 2}[who]; cy = CAM_Y + 150 - 20 * math.sin(u * 6) * (txt == 'KKKK')
        if u < 0.22:                                                                          # impact lines
            k = u / 0.22
            for q in range(8):
                ang = q * math.pi / 4 + 0.3; r0 = 70 + 120 * k; r1 = r0 + 50 * (1 - k)
                d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=col + (int(230 * (1 - k)),), width=10)
        rot_txt = Image.new('RGBA', (int(f.getlength(txt)) + 40, f.size + 40), (0, 0, 0, 0)); rd = ImageDraw.Draw(rot_txt)
        rd.text((20, 10), txt, font=f, fill=col + (int(255 * a),), stroke_width=10, stroke_fill=(20, 6, 30, int(255 * a)))
        rot_txt = rot_txt.rotate(8 * math.sin(u * 9) if txt == 'KKKK' else -8, expand=True, resample=Image.BICUBIC)
        img.paste(rot_txt, (int(cx - rot_txt.width / 2), int(cy - rot_txt.height / 2)), rot_txt)

# ---------------------------------------------------------------- overlays (identity kept from motor 3.0)
_bg = None
def base_bg():
    global _bg
    if _bg is None:
        b = BG.resize((W * 2 // 3, H * 2 // 3), Image.NEAREST).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(22))
        _bg = Image.blend(b, Image.new('RGB', (W, H), (14, 6, 30)), 0.55)
    return _bg
def header(img, t):
    d = ImageDraw.Draw(img, 'RGBA'); f = F(BEBAS, 46); tx = f'PODCAST DO MAGO · ENTREVISTA IMPOSSÍVEL #{E.EP}'; w = f.getlength(tx)
    d.rounded_rectangle([W / 2 - w / 2 - 50, 52, W / 2 + w / 2 + 30, 118], radius=33, fill=(255, 70, 190))
    rec = (int(t * 2) % 2 == 0); d.ellipse([W / 2 - w / 2 - 32, 74, W / 2 - w / 2 - 10, 96], fill=(255, 255, 255) if rec else (255, 170, 220))
    d.text((W / 2 - w / 2, 58), tx, font=f, fill=(255, 255, 255))
    for k, (line, col) in enumerate(zip(E.HOOK, ((255, 255, 255), (255, 215, 30)))):
        s = 1.0 + 0.08 * (1 - smooth(t / 0.3)); fs = F(BEBAS, max(10, int(118 * s)))
        while fs.getlength(line) > W - 70: fs = F(BEBAS, fs.size - 4)
        lw = fs.getlength(line); y = 140 + k * 128 + (118 - fs.size) // 2
        d.text((W / 2 - lw / 2 + 6, y + 8), line, font=fs, fill=(0, 0, 0, 160), stroke_width=10, stroke_fill=(0, 0, 0, 160))
        d.text((W / 2 - lw / 2, y), line, font=fs, fill=col, stroke_width=10, stroke_fill=(20, 6, 30))
def name_chip(img, t):
    cur = main_at(t)
    if not cur: return
    nm = BB.CAST[cur['who']]['name']; col = BB.CAST[cur['who']]['color']; d = ImageDraw.Draw(img, 'RGBA'); f = F(BEBAS, 48); w = f.getlength(nm)
    u = t - cur['a']; slide = (1 - back(u / 0.3)) * 60 if u < 0.3 else 0                     # chip slides in with each new speaker
    x = (34 - slide) if cur['who'] == 'M' else (W - 34 - w - 40 + slide)
    d.rounded_rectangle([x, CAM_Y + 24, x + w + 40, CAM_Y + 86], radius=14, fill=col + (240,)); d.text((x + 20, CAM_Y + 30), nm, font=f, fill=(20, 10, 20))
def words_timed(e):
    ws = e['fl'].get('cap', e['txt']).split(); ln = [len(w) + 2 for w in ws]; tot = sum(ln); dur = e['b'] - e['a'] - 0.15; acc = 0; out = []
    for w, l in zip(ws, ln): out.append((w, e['a'] + dur * acc / tot)); acc += l
    return out
CH = {}
for e in main:
    wt = words_timed(e); chunks = []; cur = []
    for w, ta in wt:
        cur.append((w, ta))
        if len(cur) == 3 or w[-1] in '.?!,' and len(cur) >= 2: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    CH[e['i']] = chunks
NUMW = ('MIL', 'MILHÕES', 'MILHÃO', 'TONELADAS', 'QUILOS', 'METROS', 'ANOS', 'DOIS', 'TRÊS', 'QUATRO', 'TRINTA', 'QUARENTA', 'SETENTA', 'CENTENAS', 'CEM',
        'MEIO', 'MILÍMETRO', 'MILÍMETROS', 'VINTE', 'SESSENTA', 'OITENTA', 'DOZE', 'DUZENTOS', 'QUATROCENTOS', 'GRAUS', 'DIAS', 'MINUTOS', 'QUILÔMETROS')
def caption(img, t):
    cur = main_at(t)
    if cur is None and main: cur = main[0]
    if not cur or not (cur['a'] - 0.1 <= t < cur['b'] + 0.3): return
    chunks = CH[cur['i']]; ch = chunks[0]; t = max(t, cur['a'])
    for c in chunks:
        if c[0][1] <= t: ch = c
    act = max(k for k, (w, ta) in enumerate(ch) if ta <= t or k == 0); u = t - ch[0][1]
    s = 0.85 + 0.15 * back(u / 0.18) if u < 0.18 else 1.0; f = F(BEBAS, int(112 * s)); d = ImageDraw.Draw(img, 'RGBA')
    txt = [w.upper() for w, _ in ch]; sp = f.getlength(' ')
    while sum(f.getlength(w) for w in txt) + sp * (len(txt) - 1) > W - 80: f = F(BEBAS, f.size - 4)
    tw = sum(f.getlength(w) for w in txt) + sp * (len(txt) - 1); x = W / 2 - tw / 2; y = CAM_Y + CAMH + 150 - (f.size - 112) // 2
    col_act = (255, 215, 30) if cur['who'] == 'M' else tuple(BB.CAST[cur['who']]['color'])
    for k, w in enumerate(txt):
        c = col_act if k == act else (255, 255, 255)
        if any(ch_.isdigit() for ch_ in w) or w.strip('.,!?:') in NUMW: c = (255, 90, 90) if k != act else (255, 140, 140)
        d.text((x + 5, y + 7), w, font=f, fill=(0, 0, 0, 170), stroke_width=11, stroke_fill=(0, 0, 0, 170))
        d.text((x, y), w, font=f, fill=c, stroke_width=11, stroke_fill=(15, 5, 25)); x += f.getlength(w) + sp
_ph = {}
PHOTO_C = (W // 2, CAM_Y + CAMH // 2 - 10)
def photo(img, t):
    cur = main_at(t)
    if not cur or not cur['fl'].get('img'): return
    key, note = E.IMG[cur['fl']['img']]; u = t - cur['a']; dur = cur['b'] - cur['a'] + 0.3
    if u > dur or u < 0: return
    if key not in _ph:
        im = Image.open(MD.fetch(key)).convert('RGB'); s = min(940 / im.width, 700 / im.height); _ph[key] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    p = _ph[key]; a = smooth(u / 0.2) * smooth((dur - u) / 0.25); sc = 0.7 + 0.3 * back(u / 0.35) if u < 0.35 else 1.0 + 0.04 * (u - 0.35) / dur
    q = p.resize((max(1, int(p.width * sc)), max(1, int(p.height * sc))), Image.BILINEAR)
    lay = Image.new('RGBA', (q.width + 24, q.height + 64), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([0, 0, q.width + 23, q.height + 63], radius=22, fill=(255, 255, 255, 255)); lay.paste(q, (12, 12))
    cr = f"{note} · {MD.credit(key)}"; fc = F(SANS, 20)
    while fc.getlength(cr) > q.width and fc.size > 11: fc = F(SANS, fc.size - 1)
    ld.text((14, q.height + 22), cr, font=fc, fill=(40, 40, 50))
    if u < 0.9:
        sx = int((u / 0.9) * (lay.width + 300)) - 150; sh = Image.new('L', lay.size, 0); sd = ImageDraw.Draw(sh)
        sd.polygon([(sx, 0), (sx + 70, 0), (sx - 80, lay.height), (sx - 150, lay.height)], fill=90); sh = sh.filter(ImageFilter.GaussianBlur(12))
        white = Image.new('RGBA', lay.size, (255, 255, 255, 0)); white.putalpha(Image.fromarray(np.minimum(np.asarray(sh), np.asarray(lay.getchannel('A')))))
        lay.alpha_composite(white)
    lay = lay.rotate(-2.5 if cur['who'] == G else 2.5, expand=True, resample=Image.BICUBIC)
    lay.putalpha(Image.fromarray((np.asarray(lay.getchannel('A')) * a).astype('uint8')))
    img.paste(lay, (PHOTO_C[0] - lay.width // 2, PHOTO_C[1] - lay.height // 2), lay)
BURSTS = []                                                                                    # pixel particle bursts when a real photo lands
for e in main:
    if e['fl'].get('img'):
        r = random.Random(int(e['a'] * 100)); ps = []
        for k in range(34):
            ang = r.uniform(0, 2 * math.pi); sp = r.uniform(700, 1300); ps.append((ang, sp, r.choice([(255, 215, 30), (255, 255, 255), (255, 110, 200), (120, 230, 255)]), r.choice([10, 12, 16])))
        BURSTS.append((e['a'] + 0.12, ps))
def particles(img, t):
    d = ImageDraw.Draw(img, 'RGBA')
    for ts, ps in BURSTS:
        u = t - ts
        if not (0 <= u < 0.8): continue
        for ang, sp, col, sz in ps:
            r0 = 330; x = PHOTO_C[0] + math.cos(ang) * (r0 * 1.25 + sp * u * (1 - u * 0.6)); y = PHOTO_C[1] + math.sin(ang) * (r0 * 0.9 + sp * u * 0.7 * (1 - u * 0.6)) + 900 * u * u
            al = int(255 * (1 - u / 0.8) ** 1.4); s2 = sz if u < 0.5 else max(4, int(sz * (1 - (u - 0.5) * 2)))
            d.rectangle([x - s2 / 2, y - s2 / 2, x + s2 / 2, y + s2 / 2], fill=col + (al,))
CTA_T = DUR * 0.55
def footer(img, t):
    d = ImageDraw.Draw(img, 'RGBA'); u = t - CTA_T
    if 0 <= u < 3.2:
        s = back(u / 0.3) if u < 0.3 else 1.0; a = smooth((3.2 - u) / 0.3); f = F(BEBAS, max(10, int(64 * s))); tx = 'SIGA: TODO DIA UM CONVIDADO IMPOSSÍVEL'
        while f.getlength(tx) > W - 140: f = F(BEBAS, f.size - 2)
        w = f.getlength(tx); y = 1710; wob = 6 * math.sin(u * 8) * (u < 1.2)
        d.rounded_rectangle([W / 2 - w / 2 - 40, y + wob, W / 2 + w / 2 + 40, y + f.size + 30 + wob], radius=26, fill=(255, 40, 80, int(240 * a)))
        d.text((W / 2 - w / 2, y + 12 + wob), tx, font=f, fill=(255, 255, 255, int(255 * a)))
    elif t > DUR - 3.0:
        a = smooth((t - DUR + 3.0) / 0.3); f = F(BEBAS, 54); tx = f'PRÓXIMO CONVIDADO: {E.NEXT}'
        while f.getlength(tx) > W - 120: f = F(BEBAS, f.size - 2)
        w = f.getlength(tx); d.rounded_rectangle([W / 2 - w / 2 - 34, 1720, W / 2 + w / 2 + 34, 1720 + f.size + 26], radius=22, fill=(20, 10, 40, int(230 * a)), outline=(255, 215, 30, int(255 * a)), width=4)
        d.text((W / 2 - w / 2, 1732), tx, font=f, fill=(255, 215, 30, int(255 * a)))
    else:
        f = F(BEBAS, 44); tx = 'MAGO PIXEL'; w = f.getlength(tx); d.text((W / 2 - w / 2, 1770), tx, font=f, fill=(220, 210, 255, 150))

def world_to_cam(wx, wy):
    """world pixel -> pixel inside the 1080x900 camera window (for FX modules)"""
    x, y, side = LAST_CAM; k = CAM / side; return (wx - (x - side / 2)) * k, (wy - (y - side / AR / 2)) * k
def render(t, f):
    if FXM and hasattr(FXM, 'before'): FXM.before(t, M)
    img = base_bg().copy(); sp = perf(t, f)
    fg, mask = scene_layers(t, sp)
    cam = lens(light(fg, t, f, True), mask, light(BG, t, f, False), t)
    if FXM and hasattr(FXM, 'cam'): cam = FXM.cam(cam, t, M)
    img.paste(cam, (0, CAM_Y))
    d = ImageDraw.Draw(img); d.rectangle([0, CAM_Y - 6, W, CAM_Y - 1], fill=(255, 70, 190)); d.rectangle([0, CAM_Y + CAMH, W, CAM_Y + CAMH + 5], fill=(255, 70, 190))
    header(img, t); name_chip(img, t); stickers(img, t); photo(img, t); particles(img, t)
    if FXM and hasattr(FXM, 'overlay'): FXM.overlay(img, t, M)
    caption(img, t); footer(img, t)
    return img

# ================================================================ SOUND
def pan_gains(p): a = (p + 1) * math.pi / 4; return math.cos(a), math.sin(a)                # constant-power pan, p in [-1, 1]
def follower(x, att_ms, rel_ms):
    a = math.exp(-1 / (SR * att_ms / 1000)); r = math.exp(-1 / (SR * rel_ms / 1000)); out = np.empty_like(x); v = 0.0
    xs = np.abs(x)[::32]; o = np.empty_like(xs)                                              # run at SR/32 for speed
    a = a ** 32; r = r ** 32
    for i, s in enumerate(xs): v = s + (v - s) * (a if s > v else r); o[i] = v
    return np.interp(np.arange(len(x)), np.arange(len(o)) * 32, o).astype(np.float32)
def sosf(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
def ffm(x, chain, ch=1):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-af', chain, '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-'],
                         input=np.ascontiguousarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).copy(); y = y.reshape(-1, ch) if ch > 1 else y
    return y[:len(x)] if len(y) >= len(x) else np.pad(y, ((0, len(x) - len(y)),) + (((0, 0),) if ch > 1 else ()))
def smooth_gate(mask, ms):
    k = int(SR * ms / 1000) | 1; return np.convolve(mask.astype(np.float32), np.ones(k) / k, 'same')

def build_audio(path, report=True):
    N = int(DUR * SR); conv, _ = sf.read(os.path.join(VOZ, 'conversa.wav'), dtype='float32')
    if conv.ndim > 1: conv = conv.mean(1)
    voice = np.zeros(N, np.float32); voice[:min(N, len(conv))] = conv[:N]
    # --- voice bus: de-ess, de-mud, presence, gentle glue compression
    voice = ffm(voice, 'highpass=f=80,deesser=i=0.35:m=0.5:f=0.5,equalizer=f=300:t=q:w=1.1:g=-2,equalizer=f=4800:t=q:w=1.4:g=1.8,'
                       'acompressor=threshold=-21dB:ratio=2.2:attack=6:release=140:makeup=1.6')
    # --- speakers placed on their side of the screen (subtle)
    who_m = np.zeros(N, bool); who_g = np.zeros(N, bool)
    for e in EV:
        a, b = int(e['a'] * SR), min(N, int(e['b'] * SR) + 2205)
        (who_m if e['who'] == 'M' else who_g)[a:b] = True
    if getattr(E, 'ECO_CONVIDADO', False):                                                     # cavernous echo on the guest only
        gv = voice * smooth_gate(who_g & ~who_m, 30); ec = np.zeros_like(voice)
        for dl, g in ((0.11, 0.32), (0.23, 0.2), (0.37, 0.11)):
            k = int(dl * SR); ec[k:] += gv[:-k] * g
        voice = voice + sosfilt(sosf('lowpass', 2800), ec).astype(np.float32)
    pm = smooth_gate(who_m & ~who_g, 40); pg = smooth_gate(who_g & ~who_m, 40); pos = -0.22 * pm + 0.22 * pg
    ang = (pos + 1) * math.pi / 4; V = np.stack([voice * np.cos(ang) * 1.41, voice * np.sin(ang) * 1.41], 1)
    # --- music: two licensed tracks, swap hidden in the first reveal pause, gradual crescendo
    imgs = [e for e in main if e['fl'].get('img')]
    if E.MUSIC.startswith('tr:'):                                                              # ORIGINAL score (geração 2 trilha.py)
        sys.path.insert(0, os.path.join(ROOT, 'geracao2')); import trilha as TRL
        m1 = TRL.render(E.MUSIC[3:], DUR + 0.5, lambda x: 0.35 + 0.4 * clamp(x / max(1, DUR * 0.8)), breaks=getattr(FXM, 'BREAKS', ()) if FXM else (), outro=DUR - 2.5)
        m1 = m1[:N]
    else: m1 = MU.render(E.MUSIC, DUR + 0.5, 'x')[:N]
    m1 = np.pad(m1, ((0, N - len(m1)), (0, 0)))
    swap = imgs[0]['a'] if (imgs and getattr(E, 'MUSIC2', None)) else None
    if swap:
        m2 = MU.render(E.MUSIC2, DUR + 0.5, 'x')[:N]; m2 = np.pad(m2, ((0, N - len(m2)), (0, 0)))
        xf = np.clip((np.arange(N) / SR - (swap - 0.35)) / 0.35, 0, 1)[:, None]; mus = m1 * np.cos(xf * math.pi / 2) + m2 * np.sin(xf * math.pi / 2)
    else: mus = m1
    tt = np.arange(N) / SR
    mus *= (0.82 + 0.18 * np.clip(tt / max(1, DUR * 0.8), 0, 1))[:, None]                  # crescendo over the video
    if FXM and hasattr(FXM, 'music_gain'): mus *= np.asarray(FXM.music_gain(tt, M), np.float32)[:, None]   # scripted silences
    q = np.zeros(N, bool)                                                                       # muffle the bed under the host's questions (not the first line)
    for e in main[1:]:
        if e['who'] == 'M': q[int(e['a'] * SR):int(e['b'] * SR)] = True
    qg = smooth_gate(q, 300)[:, None]; lp = sosfilt(sosf('lowpass', 1100), mus, axis=0)
    mus = mus * (1 - qg) + lp * qg * 1.15
    drop = np.ones(N, np.float32)                                                               # strategic pause right before each reveal
    for e in imgs:
        a0 = e['a'] - 0.42; drop[max(0, int(a0 * SR)):int((e['a'] + 0.02) * SR)] = 0.18
    drop = smooth_gate(drop < 0.5, 120); mus *= (1 - 0.82 * drop)[:, None]
    # --- ducking: envelope follower on the voice, -9 dB under speech, + mid scoop so words sit on top
    env = follower(voice, 15, 350); act = np.clip(env / (0.35 * np.percentile(env[env > 1e-4], 90)), 0, 1)
    duck_db = -9.0 * act; mus *= (10 ** (duck_db / 20))[:, None]
    mid = sosfilt(sosf('bandpass', [900, 4000]), mus, axis=0); mus = mus - mid * (0.5 * act)[:, None]
    # --- room tone: soft filtered noise, decorrelated L/R (the room is never digital silence)
    # --- sound design, every cue tied to an on-screen event
    import sons as SN                                                                           # MAGO PIXEL sonic identity: every cue synthesized, tied to an on-screen event
    fx = np.zeros((N, 2), np.float32)
    SN.place(fx, 0.0, SN.logo(), 0.30); SN.place(fx, 0.0, SN.impact(0.9), 0.30)                  # frame 0: signature motif + hook hit
    for tc, d in WHIP: SN.place(fx, tc - 0.42 * 0.62, SN.whoosh(0.42, d), 0.13)                   # whoosh peaks exactly on the cut, moves with the pan
    for ts, amp in SHAKES:
        if amp >= 1.0: SN.place(fx, ts, SN.impact(1.25), 0.20)                                   # surprise: heavy hit with the shake
    chip_t = [e['a'] for k, e in enumerate(main) if k and main[k - 1]['who'] != e['who']]
    for ta in chip_t:                                                                             # name chip slides in: soft tick on its side
        SN.place(fx, ta, SN.tick(-0.6 if main_at(ta + 0.01)['who'] == 'M' else 0.6), 0.05)
    for e in imgs:                                                                                # reveal: swell ENDS on the reveal frame -> shutter + impact + sparkle with the light sweep
        SN.place(fx, e['a'] + 0.02, SN.swell(1.1), 0.12, end_at=True)
        SN.place(fx, e['a'] + 0.02, SN.shutter(), 0.20); SN.place(fx, e['a'] + 0.04, SN.impact(0.7, 1.2), 0.16)
        SN.place(fx, e['a'] + 0.12, SN.sparkle(6, 5, 1), 0.09)
    for ts, who, txt, col in STK:
        pn = {'M': -0.5, G: 0.5, 'two': 0.0}[who]
        SN.place(fx, ts, SN.laugh_pops(pn) if txt == 'KKKK' else SN.pop(4, 0, pn), 0.10)
    SN.place(fx, CTA_T, SN.pop(5, 0), 0.10); SN.place(fx, CTA_T + 0.05, SN.sparkle(4, 7, 1, 0.05), 0.07)   # follow CTA
    SN.place(fx, DUR - 3.0, SN.question(), 0.12)                                                   # next guest: unresolved two-note motif
    fx = sosfilt(sosf('lowpass', 12000), fx, axis=0).astype(np.float32)                          # keep the top end smooth
    neon = np.array([0.85 + 0.1 * math.sin(f / FPS * 2.1) - (0.4 if any(0 <= f / FPS - ts < d for ts, d in FLICK) else 0) for f in range(NF)])
    rt = SN.ambience(DUR + 0.1, neon)[:N]; rt = np.pad(rt, ((0, N - len(rt)), (0, 0)))             # studio air + neon buzz that dips with the flicker
    sp_ = act > 0.6                                                                             # auto-gain: bed sits 14 dB under speech, whatever the track
    v_rms = np.sqrt((V[sp_] ** 2).mean()) + 1e-9; m_rms = np.sqrt((mus[sp_] ** 2).mean()) + 1e-9
    MUS_GAIN = min(1.2, v_rms / m_rms * 10 ** (-14 / 20))
    if FXM and hasattr(FXM, 'sfx'): FXM.sfx(fx, M)                                              # episode-specific sound design
    out = V + mus * MUS_GAIN + fx + rt
    if report:                                                                                  # QA: is the voice always on top?
        sp = act > 0.6; v_db = 20 * np.log10(np.sqrt((V[sp] ** 2).mean()) + 1e-9); m_db = 20 * np.log10(np.sqrt(((mus * MUS_GAIN)[sp] ** 2).mean()) + 1e-9)
        f_db = 20 * np.log10(np.sqrt((fx[sp] ** 2).mean()) + 1e-9)
        print(f'QA áudio: voz {v_db:.1f} dB | música sob a fala {m_db:.1f} dB (voz {v_db - m_db:.1f} dB acima) | efeitos sob a fala {f_db:.1f} dB')
    sf.write(path + '.raw.wav', out.astype(np.float32), SR, subtype='FLOAT')
    pre = 'alimiter=limit=0.84:attack=2:release=60:level=false'                              # master: limiter + 2-pass loudness
    meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', path + '.raw.wav', '-af', pre + ',loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path + '.raw.wav', '-af', pre + ',' + ln + ',aresample=44100', '-c:a', 'pcm_s16le', path], check=True)
    os.remove(path + '.raw.wav')

if __name__ == '__main__':
    print('DUR', round(DUR, 1), 'cortes', len(CUTS), 'whips', len(WHIP))
    if ARGS and ARGS[0] == 'test':
        ts = [float(v) for v in ARGS[1:]]; ims = [render(tt, int(tt * FPS)).resize((360, 640)) for tt in ts]
        Sh = Image.new('RGB', (len(ims) * 364, 640), 'white')
        for k, im in enumerate(ims): Sh.paste(im, (k * 364, 0))
        Sh.save(os.path.join(ROOT, 'sheet_m7.png')); sys.exit()
    OUT = os.path.join(ROOT, OUTNAME); build_audio(OUT + '.wav')
    if ARGS and ARGS[0] == 'audio': sys.exit()
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT + '.wav',
                          '-c:v', 'libx264', '-preset', 'medium', '-tune', 'animation', '-crf', '19', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', OUT + '.mp4'], stdin=subprocess.PIPE)
    for fr in range(int(DUR * FPS)): p.stdin.write(render(fr / FPS, fr).tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT + '.wav'); print('done', OUT)
