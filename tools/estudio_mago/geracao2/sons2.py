"""SONS 2.0 — camada nova de sound design da geração 2 (tudo sintetizado aqui). Usa a identidade do sons.py e acrescenta:
  • AMBIÊNCIAS QUE MUDAM COM O LUGAR (curva por quadro): mar (corrente grave que escurece com a profundidade),
    céu (vento que some com a altitude até o silêncio do espaço), subsolo (ronco de rocha que cresce + estalos).
  • SOM DE MOVIMENTO proporcional à velocidade da viagem: água correndo e bolhas, ronco de foguete, broca triturando rocha.
  • FONTES 3D: um objeto que passa pela tela (avião, estação, peixe) tem posição no estéreo, atraso entre os ouvidos,
    efeito Doppler (o tom cai quando passa) e filtro de distância (longe = abafado).
  • CHEGADAS: sonar com eco que viaja entre os lados, bipe de rádio, pancada de rocha com detritos.
  • TEXTURAS DE CENA: rangido de casco sob pressão, batimento cardíaco de suspense, zumbido magnético (FM), coro sintético,
    lava borbulhando, metal líquido.
Todas as funções devolvem estéreo float32 (n, 2) a 44,1 kHz."""
import math, numpy as np
from scipy.signal import butter, sosfilt, stft, istft
import sons as S1
SR = 44100
def _sos(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
_r = np.random.default_rng(909)
def _t(d): return np.arange(int(d * SR)) / SR
def _st(x, pan=0.0):
    a = (pan + 1) * math.pi / 4; return np.stack([x * math.cos(a), x * math.sin(a)], 1).astype(np.float32) * 1.41
def _n(x, p=0.9): return (x / max(1e-9, np.abs(x).max()) * p).astype(np.float32)
def curve(c, n, fps=30): return np.interp(np.arange(n) / SR, np.arange(len(c)) / fps, c)
def brown(n): x = np.cumsum(_r.standard_normal(n)); x -= np.convolve(x, np.ones(4410) / 4410, 'same'); return x / max(1e-9, np.abs(x).max())

# ---------------------------------------------------------------- AMBIENCES (driven by per-frame curves)
def amb_ocean(dur, dark, speed):
    """dark 0..1 (depth), speed 0..1 per frame"""
    n = int(dur * SR); d = curve(dark, n); s = curve(speed, n)
    low = np.stack([brown(n), brown(n)], 1); low = sosfilt(_sos('lowpass', 260), low, axis=0)
    mid = sosfilt(_sos('bandpass', [300, 1600]), _r.standard_normal((n, 2)), axis=0)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * np.arange(n) / SR / 5.3)
    bed = low * (0.5 + 0.5 * d)[:, None] * lfo[:, None] + mid * (0.25 * (1 - d) + 0.05)[:, None]
    rush = sosfilt(_sos('bandpass', [500, 3500]), _r.standard_normal((n, 2)), axis=0) * (s ** 1.5)[:, None] * 0.6
    out = bed * 0.35 + rush * 0.35
    k = 0                                                                                        # bubbles: tiny rising chirps, more when moving
    while k < n:
        k += int(SR * _r.uniform(0.05, 0.35) / (0.3 + 2.5 * s[min(k, n - 1)]))
        if k >= n: break
        f0 = _r.uniform(500, 1600); dd = _r.uniform(0.02, 0.06); tt = _t(dd); f = f0 * (1 + 2.5 * tt / dd)
        b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / (dd / 3)) * _r.uniform(0.2, 0.6); x = _st(b, _r.uniform(-0.8, 0.8))
        m = min(len(x), n - k); out[k:k + m] += x[:m] * (0.15 + 0.5 * s[k])
    return out.astype(np.float32)
def amb_sky(dur, alt, speed):
    """alt 0..1 (0 = ground, 1 = space), speed 0..1"""
    n = int(dur * SR); a = curve(alt, n); s = curve(speed, n)
    w = _r.standard_normal((n, 2)); f, tt, Z = stft(w, SR, nperseg=2048, axis=0)
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * tt / 3.7) * np.sin(2 * np.pi * tt / 1.3 + 1)
    fc = 300 + 900 * gust; Z *= np.exp(-0.5 * (np.log2(np.maximum(f, 20)[:, None, None] / fc[None, None, :]) / 1.0) ** 2)
    _, wind = istft(Z, SR, nperseg=2048, time_axis=-1, freq_axis=0); wind = np.asarray(wind).T[:n] if np.asarray(wind).shape[0] == 2 else np.asarray(wind)[:n]
    wind = np.pad(wind, ((0, max(0, n - len(wind))), (0, 0)))[:n]
    air = (1 - np.clip(a / 0.85, 0, 1)) ** 1.5                                                  # air thins out: wind dies before space
    roar = sosfilt(_sos('lowpass', 500), np.stack([brown(n), brown(n)], 1), axis=0) * (s ** 1.2)[:, None] * (0.3 + 0.7 * air)[:, None]
    crackle = (_r.random((n, 2)) < 0.0015) * _r.standard_normal((n, 2)) * (s * air)[:, None] * 2
    hum = _st(sum(np.sin(2 * np.pi * 60 * h * np.arange(n) / SR) / h ** 1.5 for h in (1, 2, 3, 4)) * 0.05) * a[:, None]   # cabin hum fades in as the world goes quiet
    return (_n(wind) * (0.45 * air)[:, None] + roar * 0.8 + sosfilt(_sos('bandpass', [800, 6000]), crackle, axis=0) * 0.5 + hum).astype(np.float32)
def amb_earth(dur, depth, speed, heat):
    """depth 0..1, speed 0..1, heat 0..1"""
    n = int(dur * SR); d = curve(depth, n); s = curve(speed, n); h = curve(heat, n)
    rum = sosfilt(_sos('lowpass', 140), np.stack([brown(n), brown(n)], 1), axis=0) * (0.4 + 0.6 * d)[:, None]
    grind = sosfilt(_sos('bandpass', [180, 2200]), _r.standard_normal((n, 2)), axis=0)
    comb = np.zeros_like(grind); dl = int(SR / 95)                                             # comb filter = metallic drill tone
    comb[dl:] = grind[:-dl]; grind = (grind + 0.8 * comb) * (s ** 1.3)[:, None]
    out = rum * 0.6 + grind * 0.35
    k = 0                                                                                        # debris clicks / crumbles
    while k < n:
        k += int(SR * _r.uniform(0.01, 0.08) / (0.2 + 3 * s[min(k, n - 1)]))
        if k >= n: break
        tt = _t(0.012); c = sosfilt(_sos('bandpass', [800, 5000]), _r.standard_normal(len(tt))) * np.exp(-tt / 0.002) * _r.uniform(0.1, 0.5)
        x = _st(c, _r.uniform(-0.9, 0.9)); m = min(len(x), n - k); out[k:k + m] += x[:m] * (0.2 + 0.8 * s[k]) * (1 - 0.7 * h[k])
    k = 0                                                                                        # lava blubs as it gets hot
    while k < n:
        k += int(SR * _r.uniform(0.15, 0.6))
        if k >= n: break
        if h[k] < 0.3: continue
        tt = _t(0.18); f = _r.uniform(70, 140) * (1 + 1.5 * tt / 0.18); b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / 0.18) ** 2
        x = _st(b, _r.uniform(-0.7, 0.7)); m = min(len(x), n - k); out[k:k + m] += x[:m] * 0.35 * h[k]
    hiss = sosfilt(_sos('highpass', 5000), _r.standard_normal((n, 2)), axis=0) * (h ** 2)[:, None] * 0.12
    return (out + hiss).astype(np.float32)

# ---------------------------------------------------------------- 3D MOVING SOURCE
def moving(x, path_x, path_dist, fps=30):
    """mono x moving through space: path_x (-1..1 left/right) and path_dist (0 near .. 1 far) per frame.
    pan + inter-aural delay (up to 0.6 ms) + Doppler from distance change + distance low-pass + 1/d gain"""
    n = len(x); px = curve(path_x, n, fps); pd = np.clip(curve(path_dist, n, fps), 0.02, 1)
    vel = np.gradient(pd) * SR                                                                  # d(dist)/dt -> Doppler: approaching = higher pitch
    rate = 1 - np.clip(vel, -3, 3) * 0.04; pos = np.cumsum(rate); pos = np.clip(pos, 0, n - 1)
    y = np.interp(pos, np.arange(n), x)
    lp_near = y; lp_far = sosfilt(_sos('lowpass', 1200), y)
    y = lp_near * (1 - pd) + lp_far * pd; g = 1 / (0.35 + 2.2 * pd)
    itd = px * 0.0006 * SR; idx = np.arange(n)
    L = np.interp(idx + np.clip(itd, 0, None), idx, y) * np.cos((px + 1) * math.pi / 4)
    R = np.interp(idx - np.clip(-itd, 0, None) * 0 + np.clip(-itd, 0, None), idx, y) * np.sin((px + 1) * math.pi / 4)
    return (np.stack([L, R], 1) * g[:, None] * 1.41).astype(np.float32)
def jet(dur):
    n = int(dur * SR); w = _r.standard_normal(n); x = sosfilt(_sos('bandpass', [200, 4000]), w) + 0.3 * sosfilt(_sos('lowpass', 150), brown(n))
    whine = np.sin(2 * np.pi * np.cumsum(np.full(n, 1900.0)) / SR) * 0.05; return _n(x + whine)
def station(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((110, 0.5), (220, 0.3), (330, 0.15), (1320, 0.05))) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * t))
    return _n(x + sosfilt(_sos('bandpass', [2000, 6000]), _r.standard_normal(n)) * 0.08)
def fish_glow(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return _n(sum(np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 0.7 * t)) for f in (880, 1320, 1760)) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.1 * t)))

# ---------------------------------------------------------------- ARRIVALS / SCENE TEXTURES
def sonar():
    tt = _t(0.6); p = np.sin(2 * np.pi * 1250 * tt) * np.exp(-tt / 0.12) * (1 - np.exp(-tt / 0.004))
    out = np.zeros((int(2.6 * SR), 2), np.float32)
    for k in range(5):                                                                          # echo bouncing between the trench walls
        i = int(k * 0.38 * SR); g = 0.55 ** k; x = _st(sosfilt(_sos('lowpass', 4000 - 600 * k), p), (-0.7 if k % 2 else 0.7) if k else 0)
        out[i:i + len(x)] += x * g
    return S1.room(out, 0.35)
def radio():
    out = np.zeros(int(0.7 * SR))
    for k, (f, t0) in enumerate(((1700, 0), (2300, 0.11), (1700, 0.22))):
        tt = _t(0.08); b = np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 * np.exp(-tt / 0.05); i = int(t0 * SR); out[i:i + len(b)] += b
    stat = sosfilt(_sos('bandpass', [1500, 5000]), _r.standard_normal(len(out))) * 0.05 * np.exp(-np.arange(len(out)) / SR / 0.4)
    return _st(sosfilt(_sos('bandpass', [400, 5000]), out + stat))
def rock_hit():
    x = S1.impact(1.1, 0.7); deb = np.zeros_like(x)
    for k in range(14):
        i = int(_r.uniform(0.02, 0.6) * SR); tt = _t(0.01)
        c = sosfilt(_sos('bandpass', [900, 6000]), _r.standard_normal(len(tt))) * np.exp(-tt / 0.002); deb[i:i + len(c)] += _st(c, _r.uniform(-1, 1)) * _r.uniform(0.1, 0.4)
    return x + deb
def creak(intensity=1.0):
    """hull under pressure: inharmonic metal resonances with a slow pitch bend"""
    d = 1.6; tt = _t(d); y = np.zeros(len(tt))
    for f, a in ((92, 1), (231, 0.6), (418, 0.4), (677, 0.25), (1010, 0.15)):
        fb = f * (1 - 0.06 * tt / d); exc = sosfilt(_sos('bandpass', [f * 0.8, f * 1.25]), _r.standard_normal(len(tt)))
        y += a * (np.sin(2 * np.pi * np.cumsum(fb) / SR) * 0.3 + exc) * np.exp(-tt / 0.6)
    y *= np.clip(np.sin(np.pi * tt / d) * 1.5, 0, 1)
    return S1.room(_st(_n(y) * intensity, _r.uniform(-0.5, 0.5)), 0.4)
def heartbeat(n_beats=4, bpm=62):
    out = np.zeros((int((n_beats * 60 / bpm + 1) * SR), 2), np.float32)
    for k in range(n_beats):
        for off, g in ((0, 1.0), (0.22, 0.7)):
            tt = _t(0.25); b = np.sin(2 * np.pi * (55 + 25 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.07) * g; i = int((k * 60 / bpm + off) * SR); out[i:i + len(b)] += _st(b)
    return out
def magnet(dur=3.0):
    tt = _t(dur); y = np.sin(2 * np.pi * 70 * tt + 2.5 * np.sin(2 * np.pi * 140.5 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * tt))
    y += 0.3 * np.sin(2 * np.pi * 210 * tt + 1.5 * np.sin(2 * np.pi * 3 * tt)); y *= np.clip(np.sin(np.pi * tt / dur) * 2, 0, 1)
    y2 = np.sin(2 * np.pi * 70.6 * tt + 2.3 * np.sin(2 * np.pi * 141.7 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.63 * tt)); y2 += 0.3 * np.sin(2 * np.pi * 211 * tt + 1.4 * np.sin(2 * np.pi * 2.6 * tt))
    y2 *= np.clip(np.sin(np.pi * tt / dur) * 2, 0, 1)
    return S1.room(np.stack([y * 0.7 + y2 * 0.3, y2 * 0.7 + y * 0.3], 1).astype(np.float32) * 0.5, 0.3)
def choir(dur=4.0, root=64):
    """synthetic 'aah' choir: saw voices through vowel formants (a: 800/1150/2900 Hz)"""
    tt = _t(dur); y = np.zeros(len(tt))
    for m in (root - 12, root - 5, root, root + 4, root + 7):
        f = 440 * 2 ** ((m - 69) / 12)
        for dt in (-7, 0, 6): y += np.sin(2 * np.pi * np.cumsum(f * 2 ** (dt / 1200) * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * tt))) / SR)  # vibrato
        y += sum(np.sin(2 * np.pi * f * h * tt) / h for h in range(2, 12)) * 0.3
    v = sum(sosfilt(_sos('bandpass', [fc * 0.85, fc * 1.15]), y) * g for fc, g in ((800, 1), (1150, 0.6), (2900, 0.25)))
    v *= np.clip(tt / 1.2, 0, 1) * np.clip((dur - tt) / 1.4, 0, 1)
    return S1.room(np.stack([v, np.roll(v, 700)], 1).astype(np.float32) / max(1e-9, np.abs(v).max()) * 0.8, 0.5)
def portal_open():
    """swirl: rising spiral of filtered noise + logo motif + hit"""
    d = 1.0; tt = _t(d); x = _r.standard_normal(len(tt))
    f, t2, Z = stft(x, SR, nperseg=1024); fc = 300 * 2 ** (5 * t2 / d)
    Z *= np.exp(-0.5 * (np.log2(np.maximum(f, 20)[:, None] / fc[None, :]) / 0.5) ** 2); _, y = istft(Z, SR, nperseg=1024); y = y[:len(tt)]
    y = _n(y) * (tt / d) ** 2; pan = np.sin(2 * np.pi * 3 * tt)                              # spins around the listener
    sw = np.stack([y * np.cos((pan + 1) * math.pi / 4), y * np.sin((pan + 1) * math.pi / 4)], 1) * 1.41
    out = np.zeros((int(3.0 * SR), 2), np.float32); out[:len(sw)] += sw * 0.6
    lg = S1.logo(); out[int(d * SR):int(d * SR) + len(lg)] += lg[:len(out) - int(d * SR)] * 0.9
    im = S1.impact(1.0); out[int(d * SR):int(d * SR) + len(im)] += im[:len(out) - int(d * SR)] * 0.8
    return out
def portal_close():
    o = portal_open()[:int(1.0 * SR)][::-1].copy(); return o
