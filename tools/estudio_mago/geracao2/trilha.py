"""TRILHA 2.0 — compositor e sintetizador de trilhas ORIGINAIS do Mago Pixel (nada de biblioteca: cada nota é gerada aqui).

Como funciona
  • A música é escrita numa grade contínua de compassos (o groove nunca "pula"), e a CENA dirige a mixagem por automação:
    intensidade (0..1) ao longo do vídeo, pausas estratégicas (break) quando um fato importante aparece, clímax na
    chegada e encerramento com o motivo do Mago na tonalidade da trilha.
  • Camadas (cada uma com timbre próprio): pad (dentes-de-serra desafinados + chorus estéreo), baixo (sub + serra filtrada),
    arpejo (cordas dedilhadas por Karplus-Strong), sinos FM, bateria sintetizada (bumbo, caixa, chimbal, shaker, tambores
    graves tipo taiko), e uma camada de textura (ruído filtrado que respira).
  • Pós: sidechain do bumbo no pad e no baixo nas partes com ritmo, reverb de sala grande por convolução, delay ping-pong
    no arpejo, filtro que abre com a intensidade, saturação suave no master.
  • Estilos por vídeo (STYLE): 'abismo' (ré menor, escuro, lento), 'orbita' (dó lídio, synthwave brilhante),
    'magma' (mi frígio, pesado, tambores).
API: render(style, dur, intensity_fn, breaks=[(t0,t1)], climax=t, outro=t) -> np.ndarray (n, 2) float32"""
import math, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def _sos(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
_rng = np.random.default_rng(77)

# ---------------------------------------------------------------- oscillators (band-limited wavetables)
_TAB = {}
def _saw_table(f):
    k = max(1, min(40, int(15000 / max(f, 20)))); key = k
    if key not in _TAB:
        ph = np.arange(4096) / 4096; _TAB[key] = sum(np.sin(2 * np.pi * h * ph) / h for h in range(1, k + 1)) * (2 / math.pi)
    return _TAB[key]
def saw(f, n, detune_cents=0.0, phase=0.0):
    fr = f * 2 ** (detune_cents / 1200); ph = (phase + np.arange(n) * fr / SR) % 1.0; tab = _saw_table(fr)
    return np.interp(ph * 4096, np.arange(4096), tab, period=4096)
def sine(f, n, phase=0.0): return np.sin(2 * np.pi * (phase + np.arange(n) * f / SR))
def adsr(n, a, d, s, r, hold=None):
    hold = n - int(r * SR) if hold is None else int(hold * SR); env = np.zeros(n); ia, idd = int(a * SR), int(d * SR)
    t = np.arange(n); env = np.where(t < ia, t / max(1, ia), np.where(t < ia + idd, 1 - (1 - s) * (t - ia) / max(1, idd), s))
    rel = t >= hold; env[rel] = env[min(hold, n - 1)] * np.exp(-(t[rel] - hold) / max(1, r * SR / 5))
    return env
def ks(f, dur, bright=0.5, decay=0.996):
    n = int(dur * SR); p = max(2, int(SR / f)); buf = _rng.uniform(-1, 1, p); out = np.empty(n)
    reps = n // p + 1; y = np.empty(reps * p); y[:p] = buf
    for r in range(1, reps):                                                               # vectorised per period
        prev = y[(r - 1) * p:r * p]; y[r * p:(r + 1) * p] = decay * (bright * prev + (1 - bright) * np.roll(prev, -1))
    return y[:n]
def fm_bell(f, dur, idx=3.0, ratio=3.5):
    n = int(dur * SR); t = np.arange(n) / SR; e = np.exp(-t / (dur * 0.35))
    return np.sin(2 * np.pi * f * t + idx * e * np.sin(2 * np.pi * f * ratio * t)) * e * (1 - np.exp(-t / 0.003))

# ---------------------------------------------------------------- drums
def kick(dur=0.45, f0=140, f1=42):
    t = np.arange(int(dur * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t / 0.035)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16) + sosfilt(_sos('lowpass', 3000), _rng.standard_normal(len(t))) * np.exp(-t / 0.004) * 0.3
    return np.tanh(y * 1.5)
def snare(dur=0.3):
    t = np.arange(int(dur * SR)) / SR; nz = sosfilt(_sos('bandpass', [1200, 8000]), _rng.standard_normal(len(t))) * np.exp(-t / 0.07)
    return nz * 1.4 + np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05) * 0.8
def hat(dur=0.06, open_=False):
    d = 0.25 if open_ else dur; t = np.arange(int(d * SR)) / SR
    return sosfilt(_sos('highpass', 7500), _rng.standard_normal(len(t))) * np.exp(-t / (0.08 if open_ else 0.015))
def shaker(dur=0.12):
    t = np.arange(int(dur * SR)) / SR; return sosfilt(_sos('bandpass', [3500, 9000]), _rng.standard_normal(len(t))) * np.sin(np.pi * t / dur) ** 2
def taiko(dur=1.1, f0=95):
    t = np.arange(int(dur * SR)) / SR; f = 48 + (f0 - 48) * np.exp(-t / 0.06)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35); skin = sosfilt(_sos('bandpass', [200, 1400]), _rng.standard_normal(len(t))) * np.exp(-t / 0.03)
    return np.tanh((body + skin * 0.6) * 1.8)

# ---------------------------------------------------------------- space
def _ir(dur, rt, lp, seed):
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    ir = np.stack([r.standard_normal(n), r.standard_normal(n)], 1) * np.exp(-6.9 * t / rt)[:, None]
    ir = sosfilt(_sos('lowpass', lp), ir, axis=0); ir[:int(0.02 * SR)] = 0
    return ir / np.sqrt((ir ** 2).sum(0))
HALL = _ir(3.2, 2.6, 6000, 5)
def reverb(x, wet):
    y = np.stack([fftconvolve(x[:, c], HALL[:, c])[:len(x)] for c in range(2)], 1); return x * (1 - wet * 0.4) + y * wet
def pingpong(x, t_d, fb=0.42, n=5):
    out = x.copy(); d = int(t_d * SR)
    for k in range(1, n + 1):
        sh = np.zeros_like(x); s = d * k
        if s >= len(x): break
        src = x[:-s]; sh[s:, 0 if k % 2 else 1] = src[:, 0 if k % 2 else 1] * 0 + src.mean(1)        # alternate sides
        out += sh * fb ** k
    return out
def _st(x, pan=0.0):
    a = (pan + 1) * math.pi / 4; return np.stack([x * math.cos(a), x * math.sin(a)], 1) * 1.41

STYLE = {
    'abismo': dict(bpm=84, root=50, mode=[0, 2, 3, 5, 7, 8, 10],                                # D dorian/aeolian, dark and slow
                   prog=[[50, 57, 62, 65], [46, 53, 58, 62], [41, 48, 53, 57], [48, 55, 60, 64]],        # Dm  Bb  F  C
                   prog_deep=[[50, 57, 60, 65], [46, 53, 57, 62], [43, 50, 55, 58], [45, 52, 57, 61]],   # Dm7 Bbmaj7 Gm A (tension)
                   arp_div=2, pad_lp=1300, bright=0.42, drums='soft', motif=[62, 66, 69, 74]),
    'orbita': dict(bpm=100, root=48, mode=[0, 2, 4, 6, 7, 9, 11],                               # C lydian, wonder
                   prog=[[48, 55, 60, 64, 71], [50, 57, 62, 66, 69], [52, 59, 64, 67, 71], [45, 52, 57, 60, 64]],  # Cmaj7 D Em7 Am
                   prog_deep=[[48, 55, 62, 64, 71], [50, 57, 62, 66, 72], [43, 50, 55, 62, 67], [45, 52, 59, 64, 69]],
                   arp_div=4, pad_lp=4200, bright=0.55, drums='synthwave', motif=[60, 64, 67, 72]),
    'gelo':   dict(bpm=76, root=45, mode=[0, 2, 3, 5, 7, 8, 10],                                 # A aeolian, vast and cold (era do gelo)
                   prog=[[45, 52, 57, 60, 64], [41, 48, 53, 57, 64], [48, 55, 60, 64, 67], [43, 50, 55, 59, 62]],    # Am F C G
                   prog_deep=[[45, 52, 55, 60, 64], [41, 48, 52, 57, 60], [38, 45, 50, 53, 57], [40, 47, 52, 56, 59]],  # Am7 Fmaj7 Dm E
                   arp_div=2, pad_lp=2400, bright=0.48, drums='taiko', motif=[69, 72, 76, 81]),
    'magma':  dict(bpm=92, root=40, mode=[0, 1, 3, 5, 7, 8, 10],                                 # E phrygian, heavy
                   prog=[[40, 47, 52, 55], [41, 48, 53, 57], [40, 47, 52, 55], [38, 45, 50, 54]],          # Em F Em D
                   prog_deep=[[40, 47, 52, 55, 58], [41, 48, 53, 56], [43, 50, 55, 58], [41, 48, 53, 57]],
                   arp_div=2, pad_lp=1800, bright=0.35, drums='taiko', motif=[64, 68, 71, 76]),
}

def render(style, dur, intensity, breaks=(), climax=None, outro=None, deep_from=None):
    """intensity: callable t -> 0..1 ; breaks: list of (t0, t1) with drums/arp pulled out ; climax/outro/deep_from: times"""
    S = STYLE[style]; bpm = S['bpm']; beat = 60 / bpm; bar = 4 * beat; N = int((dur + 4) * SR)
    pad = np.zeros((N, 2)); bass = np.zeros((N, 2)); arp = np.zeros((N, 2)); bell = np.zeros((N, 2)); kik = np.zeros((N, 2)); drm = np.zeros((N, 2)); tex = np.zeros((N, 2))
    def put(buf, t, x, gain=1.0):
        i = int(t * SR); n = min(len(x), N - i)
        if n > 0 and i >= 0: buf[i:i + n] += x[:n] * gain
    nbars = int(dur / bar) + 2
    end_t = outro if outro is not None else dur
    for b in range(nbars):
        t0 = b * bar
        if t0 >= end_t: break
        deep = deep_from is not None and t0 >= deep_from - bar * 0.5
        ch = (S['prog_deep'] if deep else S['prog'])[b % 4]
        # pad: 3 detuned saws per note + chorus, slow attack, lowpass
        dl = min(bar * 1.08, end_t - t0 + 2.0); n = int(dl * SR); env = adsr(n, 0.6, 0.4, 0.8, 0.9, hold=dl - 0.6)
        for k, m in enumerate(ch[1:]):
            f = mtof(m); vL = (saw(f, n, -9) + saw(f, n, 4, 0.3)) * 0.5; vR = (saw(f, n, 9, 0.6) + saw(f, n, -3, 0.1)) * 0.5
            x = np.stack([vL, vR], 1) * env[:, None] * 0.16; put(pad, t0, x)
        # bass: sub + filtered saw, pattern follows the style
        f = mtof(ch[0] - 12 if ch[0] > 45 else ch[0]); steps = [0, 2.5, 3] if style != 'orbita' else [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]
        for st in steps:
            d = beat * (0.9 if style != 'orbita' else 0.45); n = int(d * SR); e = adsr(n, 0.005, 0.1, 0.7, 0.08)
            x = (sine(f, n) * 0.8 + sosfilt(_sos('lowpass', 420), saw(f, n)) * 0.5) * e; put(bass, t0 + st * beat, _st(x), 0.5)
        # arp: plucked strings walking the chord (up-down), delay adds the echo
        notes = ch[1:] + [ch[1] + 12, ch[2] + 12]; seq = notes + notes[-2:0:-1]; div = S['arp_div']; n_steps = 4 * div
        for k in range(n_steps):
            m = seq[k % len(seq)] + (12 if style == 'orbita' else 0); tt = t0 + k * beat / div
            if tt >= end_t: break
            x = ks(mtof(m), 0.9, S['bright']) * (0.9 if k % div == 0 else 0.6); put(arp, tt, _st(x, math.sin(k * 0.9) * 0.5), 0.22)
        # bells: one high note per bar, sparse
        if b % 2 == 1: put(bell, t0 + beat * 2, _st(fm_bell(mtof(ch[-1] + 12), 2.4, 2.2, 3.5), 0.3), 0.12)
        # drums
        for q in range(4):
            tb = t0 + q * beat
            if S['drums'] == 'synthwave':
                put(kik, tb, _st(kick()), 0.8)
                if q in (1, 3): put(drm, tb, _st(snare()), 0.35)
                for h in (0, 0.5): put(drm, tb + h * beat, _st(hat(), 0.3), 0.12 if h else 0.08)
            elif S['drums'] == 'soft':
                if q in (0, 2): put(kik, tb, _st(kick(0.5, 90, 38)), 0.6)
                put(drm, tb + 0.5 * beat, _st(shaker(), -0.3), 0.10); put(drm, tb, _st(shaker(0.08), 0.3), 0.06)
            else:
                if q in (0, 2) or (q == 3 and b % 2): put(kik, tb, _st(taiko(1.0, 90 if q == 0 else 120), -0.15 if q == 2 else 0.1), 0.7)
                if q == 3: put(drm, tb + 0.5 * beat, _st(taiko(0.6, 150), 0.35), 0.35)
                put(drm, tb + 0.5 * beat, _st(hat(), -0.2), 0.05)
    # texture: breathing filtered noise
    nz = sosfilt(_sos('bandpass', [300, 2400] if style != 'orbita' else [2000, 9000]), _rng.standard_normal((N, 2)), axis=0)
    tex += nz * (0.5 + 0.5 * np.sin(2 * np.pi * np.arange(N) / SR / 7.0))[:, None] * 0.015
    # climax hits and outro motif
    if climax is not None:
        put(drm, climax, _st(taiko(1.6, 80)), 0.9); put(drm, climax, _st(kick(0.8, 120, 35)), 0.6)
        for k, m in enumerate(S['prog_deep'][0]):
            put(pad, climax, _st(saw(mtof(m + 12), int(4 * SR), 6) * adsr(int(4 * SR), 0.02, 1.5, 0.5, 1.5), -0.4 + 0.2 * k), 0.08)
    if outro is not None:
        ch = S['prog'][0]; n = int(5 * SR); env = adsr(n, 0.05, 2.0, 0.5, 2.5)
        for k, m in enumerate(ch): put(pad, outro, _st((saw(mtof(m), n, -6) + saw(mtof(m), n, 6)) * env * 0.5, -0.3 + 0.2 * k), 0.16)
        for k, m in enumerate(S['motif']):                                              # Mago motif, in this score's key
            put(bell, outro + 0.15 + k * 0.12, _st(ks(mtof(m), 2.2, 0.6), -0.4 + 0.27 * k), 0.35)
            put(bell, outro + 0.15 + k * 0.12, _st(fm_bell(mtof(m + 12), 1.8, 1.5, 3.5), -0.4 + 0.27 * k), 0.06)
        put(kik, outro, _st(kick(0.9, 110, 36)), 0.7)
    # ---------------- automation from the scene
    t = np.arange(N) / SR; I = np.array([intensity(x) for x in t[::441]]); I = np.interp(t, t[::441], I)
    brk = np.zeros(N)
    for a, b_ in breaks: brk[int(a * SR):int(b_ * SR)] = 1
    k = int(0.25 * SR); brk = np.convolve(brk, np.ones(k) / k, 'same')
    post = (t >= end_t).astype(float); post = np.convolve(post, np.ones(int(0.08 * SR)) / int(0.08 * SR), 'same')
    rhythm = np.clip((I - 0.25) / 0.5, 0, 1) * (1 - brk) * (1 - post)
    kenv = np.convolve(np.abs(kik).sum(1), np.ones(int(0.02 * SR)) / int(0.02 * SR), 'same'); kenv /= max(1e-9, kenv.max())
    side = 1 - 0.45 * kenv * rhythm                                                          # sidechain pump only when the groove is on
    lp_pad = sosfilt(_sos('lowpass', S['pad_lp']), pad, axis=0); open_ = np.clip(I, 0, 1)[:, None]
    pad = lp_pad * (1 - open_) + sosfilt(_sos('lowpass', S['pad_lp'] * 3), pad, axis=0) * open_
    mix = (pad * (0.55 + 0.45 * I)[:, None] * side[:, None] + bass * (0.3 + 0.7 * I)[:, None] * side[:, None] * (1 - 0.6 * brk)[:, None]
           + reverb(pingpong(arp, beat * 0.75, 0.35), 0.35) * (0.25 + 0.75 * np.clip(I * 1.3, 0, 1) * (1 - 0.7 * brk))[:, None]
           + bell + kik * rhythm[:, None] + drm * rhythm[:, None] + tex * ((0.4 + 0.6 * I) * (1 - post))[:, None])
    mix = reverb(mix, 0.18)
    mix = np.tanh(mix * 1.2) / 1.2
    mix = sosfilt(_sos('highpass', 28), mix, axis=0); mix = sosfilt(_sos('lowpass', 13000), mix, axis=0)
    return (mix[:int(dur * SR) + int(3 * SR)] / max(1e-9, np.abs(mix).max()) * 0.9).astype(np.float32)

if __name__ == '__main__':
    import sys, soundfile as sf, time
    for st in ('abismo', 'orbita', 'magma'):
        t0 = time.time(); dur = 40
        y = render(st, dur, lambda t: min(1, t / 25), breaks=[(14, 17)], climax=26, outro=34, deep_from=20)
        sf.write(f'demo_{st}.wav', y, SR, subtype='PCM_16'); print(st, round(time.time() - t0, 1), 's para', dur, 's de música')
