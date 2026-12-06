"""MOTOR 10 — BATALHA DE MONSTRINHOS (Short vertical 1080x1920, 30 fps). Criaturas, golpes e interface ORIGINAIS.
Roteiro: JSON no formato de tools/estudio_mago/batalha/ROTEIRO_BATALHA.md.
  python3 batalha.py validar <roteiro.json>  |  compilar <roteiro.json>  (-> batalha/ep_<id>.py para a dublagem)
  (cbenv) PYTHONPATH=batalha python geracao2/dub2.py ep_<id>      -> voz_<id>/ (Chatterbox + conferência)
  python3 batalha.py test <roteiro.json> t1 t2 ...  |  render <roteiro.json> [--jobs 4]  -> reels/<id>.mp4
IMAGEM: arena mágica em pixel art (mundo 216x384 ×5), as duas criaturas de lado, barras de vida animadas, cada AÇÃO
  animada na sua fala (entrada, ataque com investida/impacto/tremor/número de dano, bolha de cavitação, forma barril,
  cura, desmaio), bolhas com o Mago e o TARDIGRAU falando (boca pela voz), legenda palavra a palavra, card, gancho.
SOM: voz dublada, trilha original (trilha.py), efeitos da casa presos às ações, ducking, master -14 LUFS."""
import os, sys, json, math, random, subprocess, importlib, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); REELS = os.path.join(HERE, '..')
sys.path[:0] = [HERE, os.path.join(REELS, 'doc16'), os.path.join(REELS, 'podcast'), os.path.join(REELS, 'geracao2'), REELS]
import criaturas as CR, doc16 as D16
from doc16 import F, texto, pilula, bolha, follower
WW, WH, FPS, SR = 1080, 1920, 30, 44100; W, H = 216, 384; FLOOR = 262
VOZ_T = 'D'                                                                                         # TARDIGRAU's voice: the library's tardigrade voice
EMO = D16.EMOCOES; GES = D16.GESTOS
ACOES = {'entrada', 'ataque', 'bolha_cavitacao', 'forma_barril', 'sai_barril', 'cura', 'desmaio', 'empate', 'escala_real', 'nenhuma'}
def ler(p): return json.load(open(p, encoding='utf-8'))
def slug(x): return x.lower().replace('-', '_')
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def validar(R):
    import re
    E, A = [], []
    if R.get('formato') != 'batalha': E.append(f'formato "{R.get("formato")}" (esperado batalha)')
    hp = {'socarao': 100, 'tardigrau': 100}
    for i, f in enumerate(R.get('falas') or []):
        if f.get('quem') not in ('M', 'tardigrau'): E.append(f'fala {i}: quem "{f.get("quem")}"')
        if f.get('emocao') not in EMO: E.append(f'fala {i}: emoção "{f.get("emocao")}"')
        if f.get('gesto') not in GES: E.append(f'fala {i}: gesto "{f.get("gesto")}"')
        a = f.get('acao') or {'tipo': 'nenhuma'}
        if a.get('tipo') not in ACOES: E.append(f'fala {i}: ação "{a.get("tipo")}" não existe ({", ".join(sorted(ACOES))})')
        if a.get('tipo') == 'ataque':
            if a.get('de') not in hp: E.append(f'fala {i}: ataque sem "de" válido')
            else: alvo = 'tardigrau' if a['de'] == 'socarao' else 'socarao'; hp[alvo] -= float(a.get('dano', 0))
        if a.get('tipo') == 'cura' and a.get('quem') in hp: hp[a['quem']] = min(100, hp[a['quem']] + float(a.get('valor', 0)))
        if re.search(r'\d', f.get('texto', '')): A.append(f'fala {i}: algarismo no texto falado')
        if len(f.get('texto', '').split()) > 20: A.append(f'fala {i}: {len(f["texto"].split())} palavras')
        if re.search(r'pok[eé]|super efetivo|eu escolho voc', (f.get('texto', '') + f.get('card', '') + f.get('legenda', '')).lower()): E.append(f'fala {i}: referência a franquia de terceiros')
    for k, v in hp.items():
        if v < 0: E.append(f'vida de {k} fica negativa ({v:.0f}): os danos não fecham')
    dur = sum(len(f.get('texto', '')) for f in R.get('falas', [])) / 14.5 + 0.3 * len(R.get('falas', []))
    return E, A, round(dur, 1)

def compilar(rpath):
    R = ler(rpath); sid = slug(R['id']); L = []
    for f in R['falas']:
        fl = {'pause': float(f['pausa'])} if f.get('pausa') else {}
        L.append(('M' if f['quem'] == 'M' else VOZ_T, f['texto'], f['emocao'], f['gesto'], fl))
    src = [f'"""MOTOR 10 · {R["id"]} — gerado de {os.path.basename(rpath)}. Não edite: edite o roteiro e recompile."""',
           f"GUEST = {VOZ_T!r}; VOZ = {'voz_' + sid!r}; HALF = True; TIGHT = True", f"SAY = {R.get('pronuncia', {})!r}", 'L = []'] + [f'L.append({x!r})' for x in L]
    out = os.path.join(HERE, f'ep_{sid}.py'); open(out, 'w', encoding='utf-8').write('\n'.join(src) + '\n'); return out

# ---------------------------------------------------------------- plan: timeline + battle state over time
class Plano:
    def __init__(self, rpath):
        self.R = R = ler(rpath); self.sid = slug(R['id']); self.F = R['falas']; self.voz = os.path.join(REELS, 'voz_' + self.sid)
        TL = ler(os.path.join(self.voz, 'timeline.json')); self.ev = [e for e in TL['ev'] if not e.get('bc')]; self.allev = TL['ev']
        self.fim = TL['dur']; self.DUR = self.fim + 2.5
        self.acoes = []                                                                                 # (t0, fala, acao)
        for e in self.ev:
            a = self.F[e['i']].get('acao') or {'tipo': 'nenhuma'}
            if a['tipo'] != 'nenhuma': self.acoes.append((e['a'] + 0.25, e, a))
        for k in range(1, len(self.acoes)):                                                                  # a miss right before 'escala_real': it vanishes ON the miss
            (t0p, ep, ap), (t0, e, a) = self.acoes[k - 1], self.acoes[k]
            if a['tipo'] == 'escala_real' and ap['tipo'] == 'ataque' and float(ap.get('dano', 0)) < 1: self.acoes[k] = (t0p + 0.4, e, a)
        self.acoes.sort(key=lambda x: x[0])
        import voz as VZ
        NF = int(self.DUR * FPS) + 2; self.NF = NF; RAW = {'M': np.zeros(NF), VOZ_T: np.zeros(NF)}
        epm = importlib.import_module(f'ep_{self.sid}')
        for e in self.allev:
            if e.get('laugh_audio') or e['who'] not in RAW: continue
            _, txt, emo, _, _ = epm.L[e['i']]; p = os.path.join(self.voz, 'cache', VZ.key(e['who'], txt, emo))
            if not os.path.exists(p): continue
            y = np.load(p).astype(np.float32); hop = SR // FPS; f0 = int(e['a'] * FPS)
            r = np.array([np.sqrt((y[k:k + hop] ** 2).mean()) for k in range(0, len(y), hop)])
            n = min(len(r), NF - f0); RAW[e['who']][f0:f0 + n] = np.maximum(RAW[e['who']][f0:f0 + n], r[:n])
        self.TALK = {}
        for w, x in RAW.items():
            x = x / max(1e-6, np.percentile(x[x > 0], 95) if (x > 0).any() else 1); v = 0.0; out = np.zeros(NF, int); cur = 0; held = 9
            for i in range(NF):
                v += (x[i] - v) * (0.75 if x[i] > v else 0.38); tgt = sum(v > th for th in (0.1, 0.3, 0.58))
                if tgt != cur and held >= 2: cur = tgt; held = 0
                out[i] = cur; held += 1
            self.TALK[w] = out
    def fala_em(self, t):
        best = None
        for e in self.ev:
            if e['a'] - 0.05 <= t: best = e
            else: break
        return best
    def estado(self, t):
        """battle state at time t: presence, hp (animated), barrel, damage flashes, attack phases"""
        st = dict(pres={'socarao': 0.0, 'tardigrau': 0.0}, hp={'socarao': 100.0, 'tardigrau': 100.0}, barril=0.0, ko={'socarao': 0.0, 'tardigrau': 0.0},
                  soco=0.0, lunge={'socarao': 0.0, 'tardigrau': 0.0}, hit={'socarao': 0.0, 'tardigrau': 0.0}, fx=[], cura=None, agua=1.0, mini=0.0)
        for t0, e, a in self.acoes:
            u = t - t0
            if u < 0: break
            tp = a['tipo']
            if tp == 'entrada': st['pres'][a['quem']] = ease(u / 0.6); st['fx'].append(('nome', a['quem'], u))
            elif tp == 'ataque':
                de = a['de']; alvo = 'tardigrau' if de == 'socarao' else 'socarao'; dano = float(a.get('dano', 0))
                k = max(0.0, min(1.0, (u - 0.35) / 0.5)); st['hp'][alvo] -= dano * ease(k)
                if u < 0.9:
                    ph = u / 0.9; lun = math.sin(min(1, ph * 1.6) * math.pi) if ph < 0.62 else 0
                    st['lunge'][de] = lun
                    if de == 'socarao': st['soco'] = 1.0 if 0.18 < ph < 0.55 else 0.0
                if 0.3 < u < 0.75: st['hit'][alvo] = 1 - (u - 0.3) / 0.45
                if u < 1.6: st['fx'].append(('dano', alvo, u, dano, a.get('golpe', ''), a.get('fx', 'investida')))
            elif tp == 'bolha_cavitacao':
                if u < 1.4: st['fx'].append(('cavitacao', a.get('de', 'socarao'), u))
            elif tp == 'forma_barril': st['agua'] = 1 - ease(u / 0.6); st['barril'] = ease((u - 0.3) / 0.7)          # the ring dries first, then the barrel
            elif tp == 'sai_barril': st['agua'] = ease(u / 0.6); st['barril'] = 1 - ease((u - 0.2) / 0.7)              # water back → rehydrates
            elif tp == 'cura': st['hp'][a['quem']] = min(100, st['hp'][a['quem']] + float(a.get('valor', 0)) * ease(u / 0.8)); st['cura'] = (a['quem'], u) if u < 1.2 else None
            elif tp == 'desmaio': st['ko'][a['quem']] = ease(u / 0.8)
            elif tp == 'empate': st['fx'].append(('empate', None, u))
            elif tp == 'escala_real':
                st['mini'] = ease(u / 0.35)                                                                        # true scale: < 1 mm
                if u < 0.6: st['fx'].append(('puf', 'tardigrau', u))
        for k in st['hp']: st['hp'][k] = max(0.0, st['hp'][k])
        return st

# ---------------------------------------------------------------- arena (world 216x384)
_arena = {}
def arena(t):
    key = int(t * 10) % 40
    if 'base' not in _arena:
        im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
        for y in range(H): d.line([(0, y), (W, y)], fill=CR.mix((24, 12, 52), (120, 50, 110), min(1, y / 240)))
        r = random.Random(3)
        for _ in range(90): d.point((r.randrange(W), r.randrange(170)), fill=CR.mix((80, 60, 130), (255, 255, 255), r.random()))
        for k, (cx, h) in enumerate(((30, 60), (190, 70), (110, 40))):                                       # distant pillars
            d.rectangle([cx - 6, 200 - h, cx + 6, 230], fill=(46, 30, 80)); d.rectangle([cx - 8, 200 - h - 4, cx + 8, 200 - h], fill=(60, 40, 100))
        d.ellipse([-20, FLOOR - 26, W + 20, FLOOR + 30], fill=(52, 38, 84))                                    # arena platform
        d.ellipse([-10, FLOOR - 20, W + 10, FLOOR + 22], fill=(78, 58, 120))
        d.rectangle([0, FLOOR + 22, W, H], fill=(30, 20, 50))
        _arena['base'] = im
    im = _arena['base'].copy(); d = ImageDraw.Draw(im)
    g = 0.6 + 0.4 * math.sin(t * 2.2)                                                                          # glowing rune circle
    d.ellipse([18, FLOOR - 15, W - 18, FLOOR + 15], outline=CR.mix((90, 70, 160), (190, 150, 255), g), width=1)
    for k in range(12):
        a = t * 0.4 + k * math.pi / 6; px = W / 2 + math.cos(a) * 88; py = FLOOR + math.sin(a) * 13; d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=CR.mix((160, 120, 255), (255, 240, 180), g))
    for k in range(3):                                                                                         # floating crystals
        cx = 40 + k * 68; cy = 150 + math.sin(t * 1.3 + k * 2) * 6
        d.polygon([(cx, cy - 10), (cx + 5, cy), (cx, cy + 10), (cx - 5, cy)], fill=[(120, 220, 255), (255, 120, 200), (180, 255, 150)][k]); d.line([(cx, cy - 10), (cx, cy + 10)], fill=(255, 255, 255))
    return im

# ---------------------------------------------------------------- frame
POS = {'socarao': 72, 'tardigrau': 166}
class Motor:
    def __init__(self, rpath):
        self.P = Plano(rpath)
        import estudio as ST, convidados as CV, convidados2 as CV2, convidados3 as CV3, convidados4 as CV4, convidados5 as CV5
        self.ST = ST; self.GF = {**CV.GUESTS, **CV2.GUESTS, **CV3.GUESTS, **CV4.GUESTS, **CV5.GUESTS}['tamarutaca']
    def mago_crop(self, t):
        P = self.P; f = min(int(t * FPS), P.NF - 1); e = P.fala_em(t); fa = P.F[e['i']] if e and e['who'] == 'M' else {}
        sp = dict(M=dict(talk=int(P.TALK['M'][f]), gest=fa.get('gesto', 'rest') if e and e['who'] == 'M' and t <= e['b'] + 0.5 else 'rest', emo=fa.get('emocao', 'happy'), blink=(t % 3.6) < 0.11),
                  J=dict(talk=0, gest='rest', emo='happy', blink=False))
        return self.ST.scene(t, sp, guest=self.GF).crop((40, 40, 108, 108))
    def frame(self, t):
        P = self.P; st = P.estado(t); im = arena(t); d = ImageDraw.Draw(im, 'RGBA')
        ag = st['agua']                                                                                     # shallow water in the ring: drains (dry, cracked) and refills
        if ag > 0.02:
            d.ellipse([-6, FLOOR - 18 + (1 - ag) * 8, W + 6, FLOOR + 20], fill=(70, 150, 230, int(110 * ag)))
            for k in range(14):
                px = (k * 17 + t * 12) % W; py = FLOOR - 8 + (k % 4) * 6; d.line([(px, py), (px + 6, py)], fill=(200, 240, 255, int(170 * ag)))
        if ag < 0.6:
            r = random.Random(9)
            for k in range(16):
                x0 = r.uniform(20, W - 20); y0 = FLOOR + r.uniform(-12, 14); d.line([(x0, y0), (x0 + r.uniform(-8, 8), y0 + r.uniform(-3, 3))], fill=(40, 26, 60, int(200 * (1 - ag / 0.6))))
        shake = 0
        for fx in st['fx']:
            if fx[0] == 'dano' and fx[2] < 0.5 and fx[2] > 0.3: shake = max(shake, 3 * (1 - (fx[2] - 0.3) / 0.2))
        sil = st['pres']['tardigrau'] <= 0                                                                     # hook: mystery opponent as a silhouette
        if sil: st['pres']['tardigrau'] = 1.0
        if t < 1.6: st['pres']['socarao'] = max(st['pres']['socarao'], ease(t / 0.3)); st['soco'] = 1.0 if 0.5 < t < 0.9 else st['soco']
        for q in ('socarao', 'tardigrau'):
            pres = st['pres'][q]
            if pres <= 0: continue
            ko = st['ko'][q]; base = POS[q]; enter = (1 - pres) * (-120 if q == 'socarao' else 120)
            lun = st['lunge'][q] * (22 if q == 'socarao' else -26); x = base + enter + lun
            y = FLOOR + 4 + ko * 6 + (math.sin(t * 9) * 1 if st['hit'][q] > 0 else 0)
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            if q == 'socarao': CR.socarao(dl, x, y, t, s=1.45, soco=st['soco'], dano=st['hit'][q])
            else:
                talk = P.TALK[VOZ_T][min(int(t * FPS), P.NF - 1)] if st['barril'] < 0.5 else 0
                CR.tardigrau(dl, x, y - talk * 0.6, t, s=1.45 * (1 - 0.95 * st['mini']), barril=st['barril'], dano=st['hit'][q])
                if sil:                                                                                          # silhouette: solid dark shape + '?'
                    a_ = np.asarray(lay).copy(); m_ = a_[..., 3] > 0; a_[m_, :3] = (30, 18, 50); lay = Image.fromarray(a_)
            if st['hit'][q] > 0.5:                                                                               # damage flash: white tint, 2 blinks
                a = np.asarray(lay).copy(); m = a[..., 3] > 0; a[m, :3] = (a[m, :3] * 0.3 + 255 * 0.7).astype(np.uint8); lay = Image.fromarray(a)
            if ko > 0: a = np.asarray(lay).copy(); a[..., 3] = (a[..., 3] * (1 - 0.7 * ko)).astype(np.uint8); lay = Image.fromarray(a)
            im = im.convert('RGBA'); im.alpha_composite(lay); im = im.convert('RGB')
        d = ImageDraw.Draw(im, 'RGBA')
        if 0.5 < t < 1.3:                                                                                      # hook: cavitation flash at the club
            u = t - 0.5; cx = POS['socarao'] + 40; cy = FLOOR - 16; r = 4 + u * 40
            if u < 0.25: d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=(255, 255, 230, int(240 * (1 - u / 0.25)))); d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 255, 255, int(255 * (1 - u / 0.25))))
            d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], outline=(190, 240, 255, int(255 * (1 - u / 0.8))), width=2)
        if st['mini'] > 0.3:                                                                                   # spotlight on the dot
            k = (st['mini'] - 0.3) / 0.7; cx = POS['tardigrau']; cy = FLOOR + 2
            sp = Image.new('RGBA', (W, H), (0, 0, 0, int(150 * k))); ds = ImageDraw.Draw(sp); ds.ellipse([cx - 22, cy - 14, cx + 22, cy + 10], fill=(0, 0, 0, 0))
            im = im.convert('RGBA'); im.alpha_composite(sp); im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
            d.ellipse([cx - 22, cy - 14, cx + 22, cy + 10], outline=(255, 240, 160, int(255 * k)), width=1)
        for fx in st['fx']:
            if fx[0] == 'puf':                                                                                  # smoke puff hides the shrink
                u = fx[2]; cx = POS['tardigrau']; cy = FLOOR - 10
                for j in range(9):
                    ang = j * 0.7; rr = 6 + u * 40; px = cx + math.cos(ang) * rr; py = cy + math.sin(ang) * rr * 0.6; rad = 12 * (1 - u / 0.6) + 3
                    d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(235, 230, 245, int(230 * (1 - u / 0.6))))
        for fx in st['fx']:                                                                                    # world-space effects
            if fx[0] == 'cavitacao':
                u = fx[2]; cx = POS['tardigrau'] - 40; cy = FLOOR - 18; r = 4 + u * 30; a = int(255 * max(0, 1 - u / 1.4))
                if u < 0.18: d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(255, 255, 230, int(220 * (1 - u / 0.18))))   # flash
                d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], outline=(190, 240, 255, a), width=2)
                for k in range(10):
                    ang = k * 0.63 + u; rr = r * 0.7; d.ellipse([cx + math.cos(ang) * rr - 2, cy + math.sin(ang) * rr - 2, cx + math.cos(ang) * rr + 2, cy + math.sin(ang) * rr + 2], outline=(220, 250, 255, a))
            if fx[0] == 'dano' and fx[2] > 0.3 and fx[2] < 0.7:
                alvo = fx[1]; cx = POS[alvo] + (-22 if alvo == 'tardigrau' else 22); cy = FLOOR - 16; k = (fx[2] - 0.3) / 0.4
                for j in range(8):
                    ang = j * 0.785; d.line([(cx + math.cos(ang) * 6, cy + math.sin(ang) * 6), (cx + math.cos(ang) * (10 + k * 18), cy + math.sin(ang) * (10 + k * 18))], fill=(255, 230, 120, int(255 * (1 - k))), width=2)
        if st['cura']:
            q, u = st['cura']
            for j in range(10): d.text((POS[q] - 20 + j * 4, FLOOR - 20 - u * 40 - (j % 3) * 6), '+', fill=(120, 255, 150, int(255 * (1 - u / 1.2))))
        big = im.resize((WW, WH), Image.NEAREST)
        if shake: big = Image.fromarray(np.roll(np.asarray(big), int(shake * 5 * math.sin(t * 90)), axis=1))
        return self.hud(big.convert('RGBA'), t, st).convert('RGB')
    def hud(self, im, t, st):
        P = self.P; d = ImageDraw.Draw(im, 'RGBA'); R = P.R
        g = R.get('gancho_tela', ['', ''])                                                                     # hook title (always)
        d.rectangle([0, 0, WW, 330], fill=(10, 6, 24, 150))
        texto(d, (WW / 2, 120), g[0].upper(), 104, (255, 255, 255), stroke=10); texto(d, (WW / 2, 235), g[1].upper(), 104, (255, 215, 30), stroke=10)
        for q, (x0, col, nome) in {'socarao': (40, (90, 220, 130), 'SOCARÃO'), 'tardigrau': (560, (250, 190, 140), 'TARDIGRAU')}.items():
            pres = st['pres'][q]
            if pres <= 0.05: continue
            a = int(255 * pres); y0 = 380; hp = st['hp'][q]
            d.rounded_rectangle([x0, y0, x0 + 480, y0 + 118], radius=22, fill=(12, 8, 30, int(215 * pres)), outline=col + (a,), width=4)
            d.text((x0 + 26, y0 + 12), nome, font=F(54), fill=(255, 255, 255, a))
            d.text((x0 + 454, y0 + 14), f'{int(round(hp))}', font=F(50), fill=col + (a,), anchor='ra')
            d.rounded_rectangle([x0 + 26, y0 + 76, x0 + 454, y0 + 100], radius=10, fill=(40, 30, 60, a))
            wv = 428 * hp / 100; cb = (90, 230, 120) if hp > 50 else (250, 200, 60) if hp > 20 else (250, 80, 80)
            if wv > 2: d.rounded_rectangle([x0 + 26, y0 + 76, x0 + 26 + wv, y0 + 100], radius=10, fill=cb + (a,))
        for fx in st['fx']:                                                                                     # move name + damage number
            if fx[0] == 'dano':
                u = fx[2]; alvo = fx[1]; X = (POS[alvo] / W) * WW; Y = (FLOOR - 60) / H * WH - u * 120
                if fx[4] and u < 1.4 and fx[3] >= 1: pilula(im, WW / 2, 560, fx[4].upper(), 76, (255, 120, 170), min(1, u / 0.15, (1.4 - u) / 0.3))
                if u > 0.35: texto(d, (X, Y), f'-{int(fx[3])}' if fx[3] >= 1 else 'ERROU!', 110 if fx[3] >= 1 else 96, (255, 90, 90) if fx[3] >= 1 else (200, 220, 255), stroke=10)
            if fx[0] == 'nome' and fx[2] < 1.4:
                q = fx[1]; X = (POS[q] / W) * WW; pilula(im, X, 1180, ('SOCARÃO' if q == 'socarao' else 'TARDIGRAU'), 60, (120, 220, 255), min(1, fx[2] / 0.2, (1.4 - fx[2]) / 0.3))
            if fx[0] == 'empate': texto(d, (WW / 2, 880), 'EMPATE?', 170, (255, 215, 30), stroke=14)
        if st['barril'] > 0.6: pilula(im, (POS['tardigrau'] / W) * WW, 1180, 'MODO BARRIL', 56, (140, 230, 255), min(1, (st['barril'] - 0.6) / 0.3))
        if st['mini'] > 0.5: pilula(im, (POS['tardigrau'] / W) * WW - 60, 1180, 'MENOS DE 1 MM', 56, (255, 240, 160), min(1, (st['mini'] - 0.5) / 0.3))
        if t < 1.8 and st['pres'].get('tardigrau', 0) and not any(a['tipo'] == 'entrada' and a.get('quem') == 'tardigrau' and t0 <= t for t0, e, a in P.acoes):
            texto(d, ((POS['tardigrau'] / W) * WW, 1000), '?', 160, (255, 255, 255), stroke=12)
        e = P.fala_em(t)
        if e and t <= e['b'] + 0.3:
            f = P.F[e['i']]
            if f.get('card'): pilula(im, WW / 2, 680, f['card'].upper(), 70, (255, 215, 30), min(1, max(0, (t - e['a']) / 0.25), max(0, (e['b'] + 0.3 - t) / 0.3)))
            self.legenda(im, f, e, t)
        quem = e['who'] if e and e['a'] - 0.05 <= t <= e['b'] + 0.2 else None                                    # speaker bubbles
        bolha(im, self.mago_crop(t), 200, 1480, 150 if quem == 'M' else 120, (140, 110, 255), 'MAGO', t)
        entrou = any(a['tipo'] == 'entrada' and a.get('quem') == 'tardigrau' and t0 <= t for t0, e, a in P.acoes)
        if st['pres']['tardigrau'] > 0.5 and entrou:
            lay = Image.new('RGBA', (68, 68), (60, 40, 90, 255)); dl = ImageDraw.Draw(lay)
            talk = P.TALK[VOZ_T][min(int(t * FPS), P.NF - 1)] if quem == VOZ_T else 0
            CR.tardigrau(dl, 50, 52 - talk * 1.2, t, s=1.25, barril=min(st['barril'], 0.6))
            bolha(im, lay.convert('RGB'), WW - 200, 1480, 150 if quem == VOZ_T else 120, (255, 170, 110), 'TARDIGRAU', t)
            if st['mini'] > 0.5: pilula(im, WW - 470, 1480, 'AMPLIADO 100x', 44, (255, 240, 160))
        if t > P.fim + 0.2:
            a = min(1, (t - P.fim - 0.2) / 0.4); d = ImageDraw.Draw(im, 'RGBA'); d.rectangle([0, 0, WW, WH], fill=(6, 4, 18, int(200 * a)))
            texto(d, (WW / 2, 820), 'QUEM GANHA', 150, (255, 255, 255, int(255 * a)), stroke=12); texto(d, (WW / 2, 990), 'A REVANCHE?', 150, (255, 215, 30, int(255 * a)), stroke=12)
            pilula(im, WW / 2, 1220, 'COMENTA AQUI!', 80, (255, 90, 160), a)
        d = ImageDraw.Draw(im); d.text((WW - 30, 1890), 'MAGO PIXEL', font=F(40), fill=(255, 255, 255, 140), anchor='rb')
        return im
    def legenda(self, im, f, e, t):
        txt = (f.get('legenda') or f['texto']).upper(); words = txt.split(); dur = max(0.3, e['b'] - e['a'])
        tot = sum(len(w) + 1 for w in words); acc = 0; times = []
        for w in words: times.append(e['a'] + dur * acc / tot); acc += len(w) + 1
        cur = max([i for i, tw in enumerate(times) if tw <= t] or [0])
        nch = math.ceil(len(words) / 4); per = math.ceil(len(words) / max(1, nch)); ch0 = (cur // per) * per; chunk = words[ch0:ch0 + per]
        d = ImageDraw.Draw(im, 'RGBA'); f_ = F(84); xs = sum(f_.getlength(w + ' ') for w in chunk); x = WW / 2 - xs / 2; y = 1720
        d.rounded_rectangle([x - 30, y - 62, x + xs + 10, y + 54], radius=26, fill=(10, 8, 24, 215))
        for i, w in enumerate(chunk):
            d.text((x, y), w, font=f_, fill=(255, 215, 30) if ch0 + i == cur else (255, 255, 255), anchor='lm', stroke_width=7, stroke_fill=(10, 8, 24)); x += f_.getlength(w + ' ')

# ---------------------------------------------------------------- audio
def audio(M_, out_wav):
    import trilha as TR, sons as SN, sons2 as S2
    P = M_.P; N = int(P.DUR * SR)
    V, _ = sf.read(os.path.join(P.voz, 'conversa.wav'), dtype='float32'); V = V if V.ndim == 1 else V.mean(1); V = np.pad(V, (0, max(0, N - len(V))))[:N]; V2 = np.stack([V, V], 1)
    climax = next((t0 for t0, e, a in P.acoes if a['tipo'] in ('forma_barril',)), P.fim * 0.6)
    mus = TR.render(P.R.get('trilha', 'magma'), P.DUR, lambda tt: min(1.0, 0.55 + 0.45 * tt / max(1, P.fim)), breaks=[(climax - 0.6, climax)], climax=climax, outro=P.fim + 0.2, deep_from=climax - 6)[:N]
    mus = np.pad(mus, ((0, max(0, N - len(mus))), (0, 0)))[:N]
    env = follower(V, 15, 350); act = np.clip(env / (0.35 * np.percentile(env[env > 1e-4], 90)), 0, 1); mus = mus * (10 ** (-9.0 * act / 20))[:, None]
    sp_ = act > 0.6; mus *= min(1.2, (np.sqrt((V2[sp_] ** 2).mean()) + 1e-9) / (np.sqrt((mus[sp_] ** 2).mean()) + 1e-9) * 10 ** (-14 / 20))
    fx = np.zeros((N, 2), np.float32); SN.place(fx, 0.0, SN.impact(1.0), 0.25); SN.place(fx, 0.02, SN.logo(), 0.16)
    for t0, e, a in P.acoes:
        tp = a['tipo']
        if tp == 'entrada': SN.place(fx, t0, SN.whoosh(0.5, 1 if a['quem'] == 'socarao' else -1), 0.12); SN.place(fx, t0 + 0.5, SN.pop(4, 0), 0.08)
        if tp == 'ataque': SN.place(fx, t0 + 0.1, SN.whoosh(0.3, 1 if a['de'] == 'socarao' else -1, 1.4), 0.12); SN.place(fx, t0 + 0.32, SN.impact(1.2), 0.22); SN.place(fx, t0 + 0.34, S2.rock_hit(), 0.12)
        if tp == 'bolha_cavitacao': SN.place(fx, t0, SN.impact(1.4, 1.4), 0.20); SN.place(fx, t0 + 0.05, SN.sparkle(6, 7, 1), 0.10)
        if tp == 'forma_barril': SN.place(fx, t0, S2.magnet(1.2), 0.10); SN.place(fx, t0 + 0.6, SN.sparkle(5, 5, 1), 0.10)
        if tp == 'cura': SN.place(fx, t0, SN.sparkle(6, 3, 1), 0.10)
        if tp == 'desmaio': SN.place(fx, t0, SN.swell(1.0), 0.10)
    SN.place(fx, P.fim + 0.2, SN.question(), 0.12)
    out = V2 + mus + fx
    vd = 20 * np.log10(np.sqrt((V2[sp_] ** 2).mean()) + 1e-9); md = 20 * np.log10(np.sqrt((mus[sp_] ** 2).mean()) + 1e-9); print(f'QA áudio: voz {vd:.1f} dB | trilha {md:.1f} dB (voz {vd - md:.1f} dB acima)')
    sf.write(out_wav + '.raw.wav', out.astype(np.float32), SR, subtype='FLOAT')
    pre = 'alimiter=limit=0.84:attack=2:release=60:level=false'
    meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', out_wav + '.raw.wav', '-af', pre + ',loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', out_wav + '.raw.wav', '-af', pre + ',' + ln + ',aresample=44100', '-c:a', 'pcm_s16le', out_wav], check=True); os.remove(out_wav + '.raw.wav')

def _seg(args):
    rpath, f0, f1, path = args; M_ = Motor(rpath)
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WW}x{WH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(M_.frame(f / FPS).tobytes())
    p.stdin.close(); p.wait(); return path
def render(rpath, jobs=4):
    M_ = Motor(rpath); P = M_.P; NF = int(P.DUR * FPS); tmp = tempfile.mkdtemp(dir=REELS); wav = os.path.join(tmp, 'a.wav'); audio(M_, wav)
    step = math.ceil(NF / jobs); segs = [(rpath, k, min(NF, k + step), os.path.join(tmp, f's{k:06d}.mp4')) for k in range(0, NF, step)]
    from multiprocessing import Pool
    with Pool(jobs) as pool: paths = pool.map(_seg, segs)
    lst = os.path.join(tmp, 'l.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in paths)); out = os.path.join(REELS, P.sid + '.mp4')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    for p in paths + [lst, wav]: os.remove(p)
    os.rmdir(tmp); print('OK', out, round(P.DUR, 1), 's'); return out

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'validar':
        E_, A_, d_ = validar(ler(a[1])); print('ERROS:', E_ or 'nenhum'); print('AVISOS:', A_ or 'nenhum'); print('duração estimada', d_, 's'); sys.exit(1 if E_ else 0)
    elif a[0] == 'compilar':
        E_, A_, d_ = validar(ler(a[1]))
        if E_: print('não compilado:', E_); sys.exit(1)
        print(compilar(a[1]))
    elif a[0] == 'test':
        M_ = Motor(a[1]); ts = [float(x) for x in a[2:]]; ims = [M_.frame(t).resize((360, 640)) for t in ts]
        Sh = Image.new('RGB', (360 * min(4, len(ims)), 640 * math.ceil(len(ims) / 4)))
        for k, im in enumerate(ims): Sh.paste(im, ((k % 4) * 360, (k // 4) * 640))
        Sh.save(os.path.join(REELS, '..', 'bat_teste.png')); print('folha')
    elif a[0] == 'render': render(a[1], int(a[a.index('--jobs') + 1]) if '--jobs' in a else 4)
