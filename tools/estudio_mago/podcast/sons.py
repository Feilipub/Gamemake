"""IDENTIDADE SONORA DO MAGO PIXEL — todos os efeitos são sintetizados aqui, do zero (nenhum arquivo de terceiros).
Cada função devolve um array estéreo float32 (n, 2) a 44,1 kHz, já com envelope, filtro, espaço e posição.

Regras da identidade:
  • Tonalidade fixa: lá maior pentatônica (A, B, C#, E, F#). Todo som afinado (logo, brilhos, pops) mora nela,
    então os efeitos nunca brigam entre si.
  • Assinatura: o "motivo do Mago" — harpa mágica subindo A-C#-E-A, com brilho por cima. Abre o vídeo e volta na
    chamada para seguir, como um logo sonoro.
  • Movimento: whooshes com filtro varrendo e posição andando no estéreo, na direção do movimento da câmera.
  • Peso: impactos em 3 camadas (clique de ataque, corpo, grave que cai) + cauda de sala.
  • Tudo passa pela mesma "sala" (reverb do estúdio) para soar como um lugar só.
uso rápido: python3 podcast/sons.py vitrine   (gera sons_vitrine.wav com todos os efeitos em sequência)"""
import math, numpy as np
from scipy.signal import butter, sosfilt, stft, istft, fftconvolve
SR = 44100
A4 = 440.0
PENTA = [0, 2, 4, 7, 9]                                                                    # A major pentatonic (semitones from A)
def note(deg, octv=0):
    """frequency of the pentatonic degree (can be > 4 or negative), octave offset from A4"""
    o, d = divmod(deg, 5); return A4 * 2 ** (octv + o + PENTA[d] / 12)
def _t(d): return np.arange(int(d * SR)) / SR
def _sos(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
def _st(x, pan=0.0, width=0.0):
    a = (pan + 1) * math.pi / 4; L = x * math.cos(a) * 1.41; R = x * math.sin(a) * 1.41
    if width:                                                                               # micro-delay decorrelation for width
        k = int(0.011 * SR); R = (1 - width) * R + width * np.concatenate([np.zeros(k), R[:-k]])
    return np.stack([L, R], 1).astype(np.float32)
def _norm(x, peak=0.9): return (x / max(1e-9, np.abs(x).max()) * peak).astype(np.float32)
_rng = np.random.default_rng(2026)
def _noise(n, color='pink'):
    w = _rng.standard_normal(n)
    if color == 'white': return w
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]; s = np.fft.rfft(w) / (np.sqrt(f) if color == 'pink' else f)
    return np.fft.irfft(s, n) / 1.0

# ---------------------------------------------------------------- the room (shared reverb: small treated studio)
def _ir(dur=0.9, rt=0.45, bright=5000, seed=1):
    r = np.random.default_rng(seed); t = _t(dur)
    ir = np.stack([r.standard_normal(len(t)), r.standard_normal(len(t))], 1) * np.exp(-6.9 * t / rt)[:, None]
    ir = sosfilt(_sos('lowpass', bright), ir, axis=0); ir[:int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]   # pre-delay feel
    return (ir / np.sqrt((ir ** 2).sum(0))).astype(np.float32)
IR = _ir()
def room(x, wet=0.18):
    y = np.stack([fftconvolve(x[:, c], IR[:, c])[:len(x)] for c in range(2)], 1)
    tail = np.stack([fftconvolve(x[:, c], IR[:, c]) for c in range(2)], 1)[len(x):]
    out = np.concatenate([x * (1 - wet * 0.5), np.zeros((len(tail), 2))]) + np.concatenate([y, tail]) * wet
    return out.astype(np.float32)

# ---------------------------------------------------------------- MOVEMENT
def whoosh(dur=0.42, direction=1, bright=1.0, peak_at=0.62):
    """air whoosh: noise through a band that sweeps up then down, loudness peaking at `peak_at`, travelling across the stereo field"""
    n = int(dur * SR); x = _noise(n + 1024, 'pink')[:n]
    f, tt, Z = stft(x, SR, nperseg=1024, noverlap=768); u = np.clip(tt / dur, 0, 1)
    fc = np.where(u < peak_at, 350 + (3200 * bright - 350) * (u / peak_at) ** 1.6, 3200 * bright - (3200 * bright - 700) * ((u - peak_at) / (1 - peak_at)))
    bw = 0.9                                                                                   # octaves
    M = np.exp(-0.5 * (np.log2(np.maximum(f[:, None], 20) / fc[None, :]) / bw) ** 2)
    _, y = istft(Z * M, SR, nperseg=1024, noverlap=768); y = y[:n]
    tv = _t(dur); env = np.where(tv / dur < peak_at, (tv / dur / peak_at) ** 2.2, np.exp(-((tv / dur - peak_at) / (1 - peak_at)) * 4.5))
    y = _norm(y * env)
    pan = np.clip(-0.7 * direction + 1.4 * direction * np.clip(tv / dur, 0, 1), -1, 1)       # moves with the camera
    a = (pan + 1) * math.pi / 4
    return np.stack([y * np.cos(a) * 1.41, y * np.sin(a) * 1.41], 1).astype(np.float32)
def swell(dur=1.1):
    """reverse-cymbal style rise that ENDS exactly at the last sample (put its end on the reveal frame)"""
    n = int(dur * SR); tv = _t(dur); u = tv / dur
    nz = sosfilt(_sos('highpass', 2500), _noise(n, 'white'))
    f, tt, Z = stft(nz, SR, nperseg=1024, noverlap=768); fc = 1500 + 9000 * (tt / dur) ** 2
    Z *= np.clip(f[:, None] / fc[None, :], 0, 1) ** 0.5; _, nz = istft(Z, SR, nperseg=1024, noverlap=768); nz = nz[:n]
    tone = np.zeros(n)
    for k, d in enumerate([0, 2, 4]):                                                        # rising A-major cluster under the air
        ph = 2 * np.pi * np.cumsum(note(d, -1) * (1 + 0.5 * u ** 2)) / SR; tone += np.sin(ph) * (0.5 / (k + 1))
    nz = sosfilt(_sos('lowpass', 8500), nz)
    y = _norm(nz) * 0.5 + _norm(tone) * 0.55
    y *= u ** 3.2; y[-int(0.004 * SR):] *= np.linspace(1, 0, int(0.004 * SR))
    return _st(_norm(y), 0, 0.5)

# ---------------------------------------------------------------- WEIGHT
def impact(weight=1.0, bright=1.0):
    """three layers: click transient, body thud, sub drop; then the room"""
    d = 0.9; tv = _t(d); n = len(tv)
    click = sosfilt(_sos('bandpass', [1800, 7000 * bright]), _noise(n, 'white')) * np.exp(-tv / 0.004)
    body = sosfilt(_sos('lowpass', 900), _noise(n, 'pink')) * np.exp(-tv / 0.06)
    f = 38 + (95 - 38) * np.exp(-tv / 0.07); sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tv / (0.22 * weight))
    y = _norm(click) * 0.35 + _norm(body) * 0.45 + _norm(sub) * 0.9 * weight
    y = np.tanh(y * 1.6) / np.tanh(1.6)                                                     # gentle saturation glues the layers
    return room(_st(_norm(y), 0, 0.3), 0.22)
def shutter():
    """'FOTO REAL': mechanical camera shutter, two blades 28 ms apart"""
    out = np.zeros(int(0.18 * SR))
    for k, (t0, g) in enumerate(((0.0, 1.0), (0.028, 0.7))):
        i = int(t0 * SR); m = int(0.03 * SR); tv = _t(0.03)
        c = sosfilt(_sos('bandpass', [1200, 6500]), _noise(m, 'white')) * np.exp(-tv / 0.005)
        c += np.sin(2 * np.pi * (2400 - 900 * k) * tv) * np.exp(-tv / 0.004) * 0.6
        out[i:i + m] += c * g
    return room(_st(_norm(out), 0.1, 0.2), 0.12)

# ---------------------------------------------------------------- MAGIC / TONAL (A major pentatonic)
def _pluck(freq, dur=1.2, bright=0.6):
    """Karplus-Strong harp pluck"""
    n = int(dur * SR); p = max(2, int(SR / freq)); buf = _rng.uniform(-1, 1, p) * 0.8; out = np.zeros(n); k = 0
    for i in range(n):
        out[i] = buf[k]; nxt = (k + 1) % p; buf[k] = 0.996 * (bright * buf[k] + (1 - bright) * buf[nxt]) if True else 0; k = nxt
    return out
def _bell(freq, dur=1.0, decay=0.35):
    tv = _t(dur); y = np.zeros(len(tv))
    for r, g, dk in ((1, 1, 1), (2.76, 0.45, 0.6), (5.4, 0.25, 0.35), (8.93, 0.12, 0.2)):     # inharmonic bell partials
        y += g * np.sin(2 * np.pi * freq * r * tv) * np.exp(-tv / (decay * dk))
    return y * (1 - np.exp(-tv / 0.002))
def sparkle(n=6, start_deg=5, octv=1, gap=0.045, spread=0.8):
    """rising run of tiny bells across the stereo field + shimmer"""
    total = gap * n + 1.0; out = np.zeros((int(total * SR), 2), np.float32)
    for k in range(n):
        b = _bell(note(start_deg + k, octv), 0.9, 0.22) * (0.9 - 0.06 * k); i = int(k * gap * SR)
        out[i:i + len(b)] += _st(b, -spread + 2 * spread * k / max(1, n - 1))
    sh = sosfilt(_sos('highpass', 7000), _noise(len(out), 'white')) * np.exp(-_t(total) / 0.25) * 0.08
    out += _st(sh, 0, 0.6)[:len(out)]
    return room(_norm(out, 0.8), 0.3)
def logo():
    """MOTIVO DO MAGO (assinatura): harp A-C#-E-A rising + bell on top + soft sub, ~1.6 s"""
    out = np.zeros((int(1.8 * SR), 2), np.float32)
    for k, (deg, oc, t0) in enumerate(((0, -1, 0.0), (2, -1, 0.07), (3, -1, 0.14), (5, -1, 0.21))):
        p = _pluck(note(deg, oc), 1.4, 0.55); i = int(t0 * SR); out[i:i + len(p)] += _st(p, -0.4 + 0.27 * k) * 0.8
    b = _bell(note(5, 0), 1.3, 0.5); i = int(0.21 * SR); out[i:i + len(b)] += _st(b, 0.15, 0.4) * 0.5
    tv = _t(1.8); out += _st(np.sin(2 * np.pi * 55 * tv) * np.exp(-tv / 0.25) * (1 - np.exp(-tv / 0.01)) * 0.35)
    return room(_norm(out, 0.85), 0.28)
def pop(deg=4, octv=0, pan=0.0):
    """clean pitched 'bloop' (stickers): sine with a fast downward glide + tiny click"""
    d = 0.16; tv = _t(d); f0 = note(deg, octv) * 2; f = f0 * (0.55 + 0.45 * np.exp(-tv / 0.02))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tv / 0.045) * (1 - np.exp(-tv / 0.0015))
    y += sosfilt(_sos('highpass', 4000), _noise(len(tv), 'white')) * np.exp(-tv / 0.002) * 0.3
    return room(_st(_norm(y), pan), 0.15)
def laugh_pops(pan=0.0):
    """'KKKK' sticker: three bouncy pops going up"""
    out = np.zeros((int(0.6 * SR), 2), np.float32)
    for k, deg in enumerate((2, 3, 5)):
        p = pop(deg, 0, pan) * (0.8 + 0.1 * k); i = int(k * 0.075 * SR); out[i:i + len(p)] += p[:len(out) - i]
    return out
def tick(pan=0.0):
    """name chip sliding in: soft UI tick"""
    tv = _t(0.05); y = np.sin(2 * np.pi * note(4, 1) * tv) * np.exp(-tv / 0.008) + sosfilt(_sos('highpass', 5000), _noise(len(tv), 'white')) * np.exp(-tv / 0.0015) * 0.5
    return _st(_norm(y), pan)
def question():
    """'próximo convidado': two-note curious motif (E -> F# up, unresolved)"""
    out = np.zeros((int(1.3 * SR), 2), np.float32)
    for k, (deg, t0) in enumerate(((3, 0.0), (4, 0.16))):
        p = _pluck(note(deg, 0), 1.0, 0.5); i = int(t0 * SR); out[i:i + len(p)] += _st(p, -0.2 + 0.4 * k)
    return room(_norm(out, 0.8), 0.3)

# ---------------------------------------------------------------- ROOM TONE (the studio is never digital silence)
def ambience(dur, neon_curve=None):
    """air of the studio + faint neon buzz that follows the on-screen neon brightness (neon_curve sampled at 30 fps)"""
    n = int(dur * SR); air = sosfilt(_sos('lowpass', 1800), np.stack([_noise(n, 'pink'), _noise(n, 'pink')], 1), axis=0)
    air /= max(1e-9, air.std()); tv = _t(dur)
    buzz = sum(np.sin(2 * np.pi * 120 * h * tv) / h ** 1.3 for h in (1, 2, 3, 5)); buzz /= np.abs(buzz).max()
    if neon_curve is not None: buzz *= np.interp(tv, np.arange(len(neon_curve)) / 30, neon_curve)
    return (air * 10 ** (-54 / 20) + _st(buzz, 0, 0.3)[:n] * 10 ** (-66 / 20)).astype(np.float32)

def place(buf, t, x, vol=1.0, end_at=False):
    """mix stereo x into buf at time t (or so that x ENDS at t when end_at=True)"""
    i = int(t * SR) - (len(x) if end_at else 0)
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i)
    if n > 0: buf[i:i + n] += x[:n] * vol

if __name__ == '__main__':
    import sys, soundfile as sf
    parts = [('logo', logo()), ('whoosh →', whoosh(direction=1)), ('whoosh ←', whoosh(direction=-1)), ('swell+impact', np.concatenate([swell(), impact(0.8)])),
             ('impacto pesado', impact(1.3)), ('obturador', shutter()), ('brilho', sparkle()), ('pop', pop()), ('KKKK', laugh_pops()), ('tick', tick()), ('pergunta', question())]
    gap = np.zeros((int(0.5 * SR), 2), np.float32); out = []
    for name, x in parts: out += [x, gap]; print(f'{name:15s} {len(x) / SR:4.2f} s  pico {20 * np.log10(np.abs(x).max()):5.1f} dBFS')
    y = np.concatenate(out); y += ambience(len(y) / SR)[:len(y)]
    sf.write('sons_vitrine.wav', y, SR, subtype='PCM_16'); print('sons_vitrine.wav', round(len(y) / SR, 1), 's')
