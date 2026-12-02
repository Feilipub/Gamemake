"""Ferramentas comuns dos módulos de efeito (fx_*.py) do motor 7: cenas em pixel art (270x225 ampliadas 4x para a
janela de câmera 1080x900), brilho, rastros de meteoro, partículas, cartões de texto e acesso aos sons sintetizados."""
import math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
def _ordenado(fn):                                                                              # boxes drawn by effects may come with corners swapped: sort them
    def g(self, xy, *a, **k):
        if len(xy) == 4 and not isinstance(xy[0], (tuple, list)): x0, y0, x1, y1 = xy; xy = [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]
        elif len(xy) == 2 and isinstance(xy[0], (tuple, list)): (x0, y0), (x1, y1) = xy; xy = [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]
        return fn(self, xy, *a, **k)
    return g
if not getattr(ImageDraw.ImageDraw, '_fx_ordenado', False):
    ImageDraw.ImageDraw.rectangle = _ordenado(ImageDraw.ImageDraw.rectangle); ImageDraw.ImageDraw.ellipse = _ordenado(ImageDraw.ImageDraw.ellipse); ImageDraw.ImageDraw._fx_ordenado = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'geracao2')]
import sons as S1, sons2 as S2
CW, CH = 1080, 900; LW, LH = 270, 225
BEBAS = '/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf'
_F = {}
def F(n):
    n = max(8, int(n))
    if n not in _F: _F[n] = ImageFont.truetype(BEBAS, n)
    return _F[n]
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def ev(M, i): return M.main[i] if i < len(M.main) else None
def by_flag(M, key):
    return [e for e in M.main if e['fl'].get(key)]
def window(t, e, pre=0.0, post=0.0): return e is not None and e['a'] - pre <= t < e['b'] + post
def lowres(bg=(0, 0, 0)): im = Image.new('RGB', (LW, LH), bg); return im, ImageDraw.Draw(im)
def up(im):
    """pixel scene -> camera window, crisp pixels + a soft bloom on bright spots"""
    big = im.resize((CW, CH), Image.NEAREST); a = np.asarray(big).astype(np.float32) / 255
    br = np.clip((a.max(-1, keepdims=True) - 0.7) / 0.3, 0, 1) * a
    g = Image.fromarray((br * 255).astype(np.uint8)).resize((CW // 8, CH // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((CW, CH), Image.BILINEAR)
    a = 1 - (1 - a) * (1 - np.asarray(g).astype(np.float32) / 255 * 0.7); return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def darken(img, k, tint=(10, 6, 24)):
    """k=0 untouched, k=1 almost black (tinted)"""
    if k <= 0: return img
    return Image.blend(img, Image.new('RGB', img.size, tint), clamp(k) * 0.92)
def glow(img, cx, cy, r, col, strength=1.0):
    a = np.asarray(img).astype(np.float32) / 255; yy, xx = np.mgrid[:img.height, :img.width].astype(np.float32)
    g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None] * np.array(col, np.float32) / 255 * strength
    return Image.fromarray((np.clip(1 - (1 - a) * (1 - np.clip(g, 0, 1)), 0, 1) * 255).astype(np.uint8))
def streak(d, x0, y0, x1, y1, u, col=(255, 240, 200), width=6, tail=0.35):
    """meteor: head at fraction u of the path, fading tail behind"""
    for k in range(12):
        a = max(0.0, u - tail * k / 12); b = max(0.0, u - tail * (k + 1) / 12)
        if a <= 0: break
        al = int(255 * (1 - k / 12) ** 1.5)
        d.line([(x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a)], fill=col + (al,), width=max(1, int(width * (1 - k / 14))))
def card(img, txt, y, col=(255, 215, 30), bg=(20, 10, 40, 225), size=60, a=1.0, x=None):
    d = ImageDraw.Draw(img, 'RGBA'); f = F(size)
    while f.getlength(txt) > img.width - 100 and f.size > 20: f = F(f.size - 2)
    w = f.getlength(txt); x = img.width / 2 - w / 2 if x is None else x
    d.rounded_rectangle([x - 26, y, x + w + 26, y + f.size + 22], radius=20, fill=bg[:3] + (int(bg[3] * a),), outline=col + (int(255 * a),), width=4)
    d.text((x, y + 10), txt, font=f, fill=col + (int(255 * a),))
def place(buf, t, x, vol=1.0, end_at=False): S1.place(buf, t, x, vol, end_at)
SR = 44100
def tone(f, dur, decay=0.2, kind='sine'):
    tt = np.arange(int(dur * SR)) / SR; ph = 2 * np.pi * f * tt
    y = np.sin(ph) if kind == 'sine' else np.sign(np.sin(ph)) * 0.6
    y *= np.exp(-tt / decay) * (1 - np.exp(-tt / 0.003)); return np.stack([y, y], 1).astype(np.float32)
def clang(pitch=1.0):
    """metallic strike: inharmonic partials of a struck iron bar"""
    d = 1.6; tt = np.arange(int(d * SR)) / SR; y = np.zeros(len(tt))
    for r, g, dk in ((1, 1, 0.9), (2.76, 0.6, 0.5), (5.4, 0.4, 0.3), (8.93, 0.25, 0.18), (13.3, 0.15, 0.1)):
        y += g * np.sin(2 * np.pi * 180 * pitch * r * tt) * np.exp(-tt / dk)
    y *= (1 - np.exp(-tt / 0.002)); y /= np.abs(y).max(); return S1.room(np.stack([y, y], 1).astype(np.float32), 0.3)
def noise_burst(dur, lo, hi, decay):
    from scipy.signal import butter, sosfilt
    n = int(dur * SR); x = np.random.default_rng(int(dur * 1000 + lo)).standard_normal(n)
    x = sosfilt(butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x) * np.exp(-np.arange(n) / SR / decay)
    x /= max(1e-9, np.abs(x).max()); return np.stack([x, x], 1).astype(np.float32)
