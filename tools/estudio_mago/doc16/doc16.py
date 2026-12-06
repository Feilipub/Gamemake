"""MOTOR 9 — DOCUMENTÁRIO 16:9 do Mago Pixel (1920x1080, 30 fps, vídeo longo para o YouTube).
Roteiro: JSON no formato de tools/estudio_mago/doc16/ROTEIRO_DOC16.md (escrito pelo Storytelling Master).
  python3 doc16.py compilar <roteiro.json>      -> doc16/ep_<id>.py (falas para a dublagem) + doc16/<id>_plano.json
  (cbenv) PYTHONPATH=doc16 python geracao2/dub2.py ep_<id>   -> voz_<id>/conversa.wav + timeline.json (Chatterbox + conferência)
  python3 doc16.py test <roteiro.json> t1 t2 ... -> folha de quadros
  python3 doc16.py render <roteiro.json> [--jobs 4] -> reels/<id>.mp4
IMAGEM: cada fala tem uma cena. Falas seguidas com o mesmo tipo de cena = uma tomada contínua (a animação progride ao longo
  delas). Estúdio do podcast em 16:9 (mesma arte do motor 7) ou mundo da era do gelo em tela cheia (mundo_gelo.py) com o
  Mago narrando numa bolha mágica. Cartela de capítulo na pausa antes de cada capítulo, transição em fusão, legenda
  palavra a palavra, card, contador, rótulos de cena e câmera lenta (empurrão) em cada tomada.
SOM: voz dublada, trilha ORIGINAL (trilha.py, estilo do roteiro) com intensidade por capítulo e pausa nas cartelas,
  ducking sob a fala (cama 14 dB abaixo), vento por cena, efeitos da casa presos a eventos da tela, master -14 LUFS."""
import os, sys, json, math, random, subprocess, importlib, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REELS = os.path.join(HERE, '..'); POD = os.path.join(REELS, 'podcast'); G2 = os.path.join(REELS, 'geracao2')
sys.path[:0] = [HERE, POD, G2, REELS]
import mundo_gelo as MG
WW, WH, FPS, SR = 1920, 1080, 30, 44100
BEBAS = '/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf'
_F = {}
def F(n):
    n = int(n)
    if n not in _F: _F[n] = ImageFont.truetype(BEBAS, n)
    return _F[n]
LETRA = {'mamute': 'U'}

def ler(p): return json.load(open(p, encoding='utf-8'))
def slug(x): return x.lower().replace('-', '_')

# ---------------------------------------------------------------- validation (errors block; warnings go to the report)
EMOCOES = {'happy', 'wide', 'curious', 'serious', 'sad', 'mystic', 'scared', 'angry'}
GESTOS = {'rest', 'point', 'hand', 'cast', 'chest', 'shrug', 'think', 'count', 'slap', 'clap', 'facepalm'}
def validar(R):
    import re
    E, A = [], []
    if R.get('formato') != 'doc16': E.append(f'formato "{R.get("formato")}" (esperado doc16)')
    if R.get('convidado', 'mamute') not in LETRA: E.append(f'convidado "{R.get("convidado")}" sem letra de voz no motor 9')
    falas = R.get('falas') or []
    if not falas: E.append('sem falas')
    for i, f in enumerate(falas):
        c = (f.get('cena') or {}).get('tipo', 'estudio')
        if f.get('quem') not in ('M', 'convidado'): E.append(f'fala {i}: quem "{f.get("quem")}"')
        if c not in MG.CENAS and c != 'estudio': E.append(f'fala {i}: cena "{c}" não existe (opções: estudio, {", ".join(MG.CENAS)})')
        if f.get('emocao') not in EMOCOES: E.append(f'fala {i}: emoção "{f.get("emocao")}"')
        if f.get('gesto') not in GESTOS: E.append(f'fala {i}: gesto "{f.get("gesto")}"')
        if f.get('quem') == 'convidado' and c not in ('estudio', 'estepe'): A.append(f'fala {i}: MANECO fala na cena "{c}" (aparece na bolha)')
        if re.search(r'\d', f.get('texto', '')): A.append(f'fala {i}: algarismo no texto falado')
        if len(f.get('texto', '').split()) > 25: A.append(f'fala {i}: {len(f["texto"].split())} palavras')
        if f.get('card') and len(f['card'].split()) > 5: A.append(f'fala {i}: card com {len(f["card"].split())} palavras')
        n = f.get('numero')
        if n and not isinstance(n.get('ate'), (int, float)): E.append(f'fala {i}: numero sem "ate" numérico')
    dur = sum(len(f.get('texto', '')) for f in falas) / 14.5 + 0.45 * len(falas) + 2.0 * sum(1 for f in falas if f.get('capitulo'))
    return E, A, round(dur, 1)

# ---------------------------------------------------------------- compile: script JSON -> dubbing module
def compilar(rpath):
    R = ler(rpath); sid = slug(R['id']); g = LETRA[R.get('convidado', 'mamute')]; L = []
    falas = R['falas']
    for k, f in enumerate(falas):
        fl = {}
        if f.get('pausa'): fl['pause'] = float(f['pausa'])
        if k + 1 < len(falas) and falas[k + 1].get('capitulo'): fl['pause'] = fl.get('pause', 0) + 1.8          # room for the chapter card
        if f.get('risada'): fl['laugh'] = f['risada']
        L.append(('M' if f['quem'] == 'M' else g, f['texto'], f['emocao'], f['gesto'], fl))
    src = [f'"""MOTOR 9 · {R["id"]} — gerado de {os.path.basename(rpath)}. Não edite: edite o roteiro e recompile."""',
           f"GUEST = {g!r}; VOZ = {'voz_' + sid!r}; HALF = True; TIGHT = False", f"SAY = {R.get('pronuncia', {})!r}", 'L = []']
    src += [f'L.append({x!r})' for x in L]
    out = os.path.join(HERE, f'ep_{sid}.py'); open(out, 'w', encoding='utf-8').write('\n'.join(src) + '\n'); return out

# ---------------------------------------------------------------- plan: timeline -> shots, chapters, captions
class Plano:
    def __init__(self, rpath):
        self.R = R = ler(rpath); self.sid = slug(R['id']); self.g = LETRA[R.get('convidado', 'mamute')]
        self.voz = os.path.join(REELS, 'voz_' + self.sid); TL = ler(os.path.join(self.voz, 'timeline.json'))
        self.ev = [e for e in TL['ev'] if not e.get('bc')]; self.allev = TL['ev']
        self.fim_fala = TL['dur']; self.DUR = self.fim_fala + 4.5                                                # + end card
        F_ = R['falas']; self.F = F_
        ev_of = {e['i']: e for e in self.ev}; self.ev_of = ev_of
        # shots: consecutive falas with the same scene type
        self.tomadas = []; cur = None
        for i, f in enumerate(F_):
            c = f.get('cena') or {'tipo': 'estudio'}
            if cur is None or c['tipo'] != cur['tipo'] or (c.get('ciclo') and c.get('ciclo') != cur['p'].get('ciclo')):   # a new orbital cycle is a new shot
                cur = dict(tipo=c['tipo'], p=dict(c), falas=[i]); self.tomadas.append(cur)
            else:
                cur['falas'].append(i)
                for k in ('gelo_ate', 'recuo_ate', 'marca', 'albedo', 'maneco', 'altura_m', 'metros', 'ciclo', 'texto'):
                    if k in c: cur['p'][k] = c[k]
        for k, s in enumerate(self.tomadas):
            a = ev_of[s['falas'][0]]['a']
            if F_[s['falas'][0]].get('capitulo') and s['falas'][0] > 0: a = ev_of[s['falas'][0] - 1]['b'] + 0.25   # shot starts under the chapter card
            s['t0'] = 0.0 if k == 0 else a
        for k, s in enumerate(self.tomadas): s['t1'] = self.tomadas[k + 1]['t0'] if k + 1 < len(self.tomadas) else self.DUR
        self.caps = []                                                                                           # chapter cards: in the pause before the chapter's first line
        n = 0
        for i, f in enumerate(F_):
            if f.get('capitulo'):
                n += 1; b = ev_of[i - 1]['b'] if i > 0 else 0.0; self.caps.append(dict(n=n, titulo=f['capitulo'], a=b + 0.15, b=ev_of[i]['a'] - 0.05))
        # mouths from the cached clips (same method as motor 7)
        import voz as VZ
        NF = int(self.DUR * FPS) + 2; self.NF = NF; RAW = {w: np.zeros(NF) for w in ('M', self.g)}
        epm = importlib.import_module(f'ep_{self.sid}')
        for e in self.allev:
            if e.get('laugh_audio') or e['who'] not in RAW: continue
            _, txt, emo, _, _ = epm.L[e['i']]; p = os.path.join(self.voz, 'cache', VZ.key(e['who'], txt, emo))
            if not os.path.exists(p): continue
            y = np.load(p).astype(np.float32); hop = SR // FPS; f0 = int(e['a'] * FPS)
            r = np.array([np.sqrt((y[k:k + hop] ** 2).mean()) for k in range(0, len(y), hop)]) * e.get('gain', 1.0)
            n_ = min(len(r), NF - f0); RAW[e['who']][f0:f0 + n_] = np.maximum(RAW[e['who']][f0:f0 + n_], r[:n_])
        self.TALK = {}
        for w, x in RAW.items():
            x = x / max(1e-6, np.percentile(x[x > 0], 95) if (x > 0).any() else 1); v = 0.0; y_ = np.zeros(NF)
            for i in range(NF): v += (x[i] - v) * (0.75 if x[i] > v else 0.38); y_[i] = v
            y_ = np.concatenate([y_[1:], y_[-1:]]); out = np.zeros(NF, int); cur_ = 0; held = 9
            for i, v in enumerate(y_):
                tgt = sum(v > th for th in (0.1, 0.3, 0.58))
                if tgt != cur_ and held >= 2: cur_ = tgt; held = 0
                out[i] = cur_; held += 1
            self.TALK[w] = out
    def fala_em(self, t):
        best = None
        for e in self.ev:
            if e['a'] - 0.05 <= t: best = e
            else: break
        return best
    def tomada_em(self, t):
        for k, s in enumerate(self.tomadas):
            if s['t0'] <= t < s['t1']: return k
        return len(self.tomadas) - 1

# ---------------------------------------------------------------- drawing helpers (1920x1080)
def texto(d, xy, s, size, fill=(255, 255, 255), anchor='mm', stroke=8, sc=(10, 8, 24)):
    d.text(xy, s, font=F(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sc)
def pilula(img, cx, cy, s, size, cor=(255, 215, 30), a=1.0):
    d = ImageDraw.Draw(img, 'RGBA'); f = F(size); w = f.getlength(s); h = size
    d.rounded_rectangle([cx - w / 2 - 34, cy - h / 2 - 14, cx + w / 2 + 34, cy + h / 2 + 10], radius=28, fill=(14, 10, 30, int(215 * a)), outline=cor + (int(255 * a),), width=5)
    d.text((cx, cy), s, font=f, fill=cor + (int(255 * a),), anchor='mm')
def bolha(img, sub, cx, cy, R=150, cor=(140, 110, 255), nome='MAGO', t=0.0):
    """magic bubble with the narrator (crop of the studio render), glowing rim"""
    s = sub.resize((2 * R, 2 * R), Image.NEAREST).convert('RGBA'); m = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
    glow = Image.new('RGBA', (2 * R + 60, 2 * R + 60), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for k in range(6): gd.ellipse([30 - k * 4, 30 - k * 4, 2 * R + 30 + k * 4, 2 * R + 30 + k * 4], outline=cor + (int(120 - k * 18),), width=4)
    img.paste(glow, (cx - R - 30, cy - R - 30), glow); img.paste(s, (cx - R, cy - R), m)
    d = ImageDraw.Draw(img); d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=cor, width=6)
    a = t * 1.3
    for k in range(3):                                                                                    # orbiting sparkle
        ang = a + k * 2.09; px, py = cx + math.cos(ang) * (R + 8), cy + math.sin(ang) * (R + 8); d.rectangle([px - 4, py - 4, px + 4, py + 4], fill=(255, 240, 160))
    pilula(img, cx, cy + R + 4, nome, 40, (255, 255, 255) if nome == 'MAGO' else (255, 190, 120))

ROTULOS = {                                                                                               # on-screen labels per scene (world px coords)
    'beringia': [('ÁSIA', 70, 58), ('AMÉRICA', 318, 58)],
    'mar': [('NÍVEL DO MAR HOJE', 300, 84)],
    'linha_tempo': [('ESQUEMA (NÃO É ESCALA EXATA)', 300, 176), ('HOJE', 326, 30)],
    'linha_tempo_futuro': [('PRÓXIMA GLACIAÇÃO?', 296, 92)],
    'orbita': [('SOL', 0, 0)],
    'megafauna_br': [],
    'estepe': [], 'cidade': [], 'globo': [], 'floresta': [], 'geleira': [], 'titulo': []}

# ---------------------------------------------------------------- render one frame
class Motor:
    def __init__(self, rpath):
        self.P = P = Plano(rpath)
        import estudio as ST, convidados as CV, convidados2 as CV2, convidados3 as CV3, convidados4 as CV4, convidados5 as CV5
        self.ST = ST; self.GF = {**CV.GUESTS, **CV2.GUESTS, **CV3.GUESTS, **CV4.GUESTS, **CV5.GUESTS}[P.R.get('convidado', 'mamute')]
        self.nome_g = 'MANECO'
    def estado(self, t):
        P = self.P; f = int(t * FPS); e = P.fala_em(t); spk = e['who'] if e and e['a'] - 0.05 <= t <= e['b'] + 0.15 else None
        def sp(w):
            last = None
            for x in P.ev:
                if x['who'] == w and x['a'] - 0.05 <= t: last = x
            fa = P.F[last['i']] if last else {'gesto': 'rest', 'emocao': 'happy'}
            g = fa.get('gesto', 'rest') if last and t <= last['b'] + 0.6 else 'rest'
            blink = ((t + (0 if w == 'M' else 1.7)) % (3.6 if w == 'M' else 4.4)) < 0.11
            return dict(talk=int(P.TALK[w][min(f, P.NF - 1)]), gest=g, emo=fa.get('emocao', 'happy'), blink=blink)
        return spk, dict(M=sp('M'), J=sp(P.g))
    def estudio(self, t):
        spk, sp = self.estado(t); return self.ST.scene(t, sp, guest=self.GF), spk
    def tomada_img(self, k, t, est):
        P = self.P; s = P.tomadas[k]; u = (t - s['t0']) / max(0.1, s['t1'] - s['t0'])
        if s['tipo'] == 'estudio':
            im = est.copy(); dd = ImageDraw.Draw(im); col = im.getpixel((60, 128)); dd.rectangle([100, 106, 140, 135], fill=col)   # hide desk badge under captions
            z = 1.0 + 0.04 * u                                                                      # slow push-in
            cw, ch = 240 / z, 135 / z; spk = self.estado(t)[0]; cx = 120 + (-14 if spk == 'M' else 14 if spk else 0) * min(1, u * 3) * 0.6
            im = im.crop((cx - cw / 2, 67.5 - ch / 2, cx + cw / 2, 67.5 + ch / 2)).resize((WW, WH), Image.NEAREST)
        else:
            w = MG.CENAS[s['tipo']](t, u, s['p']); z = 1.0 + 0.06 * MG.ease(u); cw, ch = 384 / z, 216 / z
            im = w.crop((192 - cw / 2, 108 - ch / 2, 192 + cw / 2, 108 + ch / 2)).resize((WW, WH), Image.NEAREST)
            self._p = s['p']; self._t = t; self.rotulos(im, s['tipo'], z)
        return im, u
    def rotulos(self, im, tipo, z):
        d = ImageDraw.Draw(im); rot = list(ROTULOS.get(tipo, []))
        if tipo == 'linha_tempo' and self._p.get('marca') == 'futuro': rot += ROTULOS['linha_tempo_futuro']
        if tipo == 'megafauna_br':                                                                         # labels follow the animals (same motion as mundo_gelo)
            t = self._t; rot += [('PREGUIÇA-GIGANTE', 160 + math.sin(t * 0.6) * 10, 104), ('GLIPTODONTE', -40 + ((t * 14) % (MG.W + 80)), 152)]
        if tipo == 'geleira':
            alt = self._p.get('altura_m', 800); esc = MG.geleira_esc(alt)
            rot += [(f'{m:,} M'.replace(',', '.'), 340, MG.CHAO_G - m * esc) for m in MG.geleira_marcas(alt)]
            if self._p.get('predio_m'): rot.append((self._p.get('predio_nome', 'PRÉDIO').upper(), 77, MG.CHAO_G - self._p['predio_m'] * esc - 14))
        for txt, x, y in rot:
            if tipo == 'orbita': continue
            X = WW / 2 + (x - 192) * 5 * z; Y = WH / 2 + (y - 108) * 5 * z; texto(d, (X, Y), txt, 54, (240, 248, 255), stroke=7)
    def frame(self, t):
        P = self.P; est, spk = self.estudio(t); k = P.tomada_em(t); s = P.tomadas[k]
        im, u = self.tomada_img(k, t, est)
        if k > 0 and t - s['t0'] < 0.4:                                                                        # crossfade from previous shot
            prev, _ = self.tomada_img(k - 1, t, est); im = Image.blend(prev, im, (t - s['t0']) / 0.4)
        im = im.convert('RGBA')
        if s['tipo'] != 'estudio' and t <= P.fim_fala + 0.3:                                                     # narrator bubbles (not on the end card)
            mag = est.crop((40, 40, 108, 108)); bolha(im, mag, 210, 820, 150, (140, 110, 255), 'MAGO', t)
            if spk == P.g and not (s['tipo'] == 'estepe' and s['p'].get('maneco')):
                gu = est.crop((132, 40, 200, 108)); bolha(im, gu, WW - 210, 820, 150, (255, 150, 80), self.nome_g, t)
        e = P.fala_em(t); d = ImageDraw.Draw(im)
        if e and t <= e['b'] + 0.3:
            f = P.F[e['i']]; dur = max(0.3, e['b'] - e['a']); v = (t - e['a']) / dur
            if f.get('numero'):                                                                                 # counter (eases to value in 60% of the line)
                n = f['numero']; kk = 1 - (1 - min(1, max(0, v) / 0.6)) ** 3; val = n.get('de', 0) + (n['ate'] - n.get('de', 0)) * kk
                txt = f"{val:,.{n.get('casas', 0)}f}".replace(',', 'X').replace('.', ',').replace('X', '.') + n.get('sufixo', '')
                fw = F(150).getlength(txt); dd = ImageDraw.Draw(im, 'RGBA')
                dd.rounded_rectangle([WW / 2 - fw / 2 - 50, 250 - 105, WW / 2 + fw / 2 + 50, 250 + 95], radius=36, fill=(8, 10, 28, 190))
                texto(d, (WW / 2, 250), txt, 150, (255, 255, 255), stroke=10)
            if f.get('card'):
                a = min(1, max(0, (t - e['a']) / 0.25), max(0, (e['b'] + 0.3 - t) / 0.3)); cx = 1560 if s['tipo'] == 'estudio' else WW / 2
                pilula(im, cx, 120, f['card'].upper(), 74 if s['tipo'] != 'estudio' else 60, (255, 215, 30), a)
            self.legenda(im, f, e, t)
        for c in P.caps:                                                                                         # chapter card
            if c['a'] <= t < c['b']:
                a = min(1, (t - c['a']) / 0.3, (c['b'] - t) / 0.3); ov = Image.new('RGBA', (WW, WH), (6, 10, 24, int(200 * a))); im.alpha_composite(ov)
                d = ImageDraw.Draw(im); d.rectangle([0, 0, WW, int(110 * a)], fill=(0, 0, 0)); d.rectangle([0, WH - int(110 * a), WW, WH], fill=(0, 0, 0))
                texto(d, (WW / 2, 430), f'CAPÍTULO {c["n"]}', 64, (140, 200, 255) + (int(255 * a),), stroke=0)
                sl = 30 * (1 - a); texto(d, (WW / 2, 560 + sl), c['titulo'].upper(), 140, (255, 255, 255) + (int(255 * a),), stroke=10)
        if t > P.fim_fala + 0.3:                                                                                  # end card
            a = min(1, (t - P.fim_fala - 0.3) / 0.5); ov = Image.new('RGBA', (WW, WH), (6, 10, 24, int(225 * a))); im.alpha_composite(ov); d = ImageDraw.Draw(im)
            rr = random.Random(21); te = t - P.fim_fala
            for k in range(220):                                                                                     # living end card: snow over everything
                x0, y0, sp = rr.uniform(0, WW), rr.uniform(0, WH), rr.uniform(60, 160); y = (y0 + te * sp) % WH; x = (x0 + math.sin(te * 1.5 + k) * 30) % WW
                sz = 3 + (k % 3) * 2; d.rectangle([x, y, x + sz, y + sz], fill=(235, 245, 255, int(200 * a)))
            pulso = 1 + 0.06 * math.sin(te * 5)
            texto(d, (WW / 2, 400 - 12 * math.sin(te * 2)), 'MAGO PIXEL', int(170 * pulso), (255, 215, 30) + (int(255 * a),), stroke=12)
            pilula(im, WW / 2, 640, 'INSCREVA-SE E ATIVE O SININHO', int(80 * pulso), (255, 90, 160), a)
            mag = est.crop((40, 40, 108, 108)); bolha(im, mag, int(WW / 2 + 520 * math.cos(te * 0.9)), 880, 110, (140, 110, 255), 'MAGO', t)
        d = ImageDraw.Draw(im); d.text((WW - 40, 40), 'MAGO PIXEL', font=F(40), fill=(255, 255, 255, 150), anchor='ra')   # watermark
        return im.convert('RGB')
    def legenda(self, im, f, e, t):
        """caption: the line in chunks of up to 7 words, timed by character share; current word in yellow"""
        txt = (f.get('legenda') or f['texto']).upper(); words = txt.split(); dur = max(0.3, e['b'] - e['a'])
        tot = sum(len(w) + 1 for w in words); acc = 0; times = []
        for w in words: times.append(e['a'] + dur * acc / tot); acc += len(w) + 1
        cur = max([i for i, tw in enumerate(times) if tw <= t] or [0])
        nch = math.ceil(len(words) / 7); per = math.ceil(len(words) / max(1, nch))                                   # balanced chunks: 9 words -> 5+4, never 7+2 or 8+1
        ch0 = (cur // per) * per; chunk = words[ch0:ch0 + per]
        d = ImageDraw.Draw(im); f_ = F(66); xs = sum(f_.getlength(w + ' ') for w in chunk); x = WW / 2 - xs / 2; y = WH - 120
        d.rounded_rectangle([x - 30, y - 50, x + xs + 10, y + 44], radius=24, fill=(10, 8, 24, 215))
        for i, w in enumerate(chunk):
            col = (255, 215, 30) if ch0 + i == cur else (255, 255, 255)
            d.text((x, y), w, font=f_, fill=col, anchor='lm', stroke_width=6, stroke_fill=(10, 8, 24)); x += f_.getlength(w + ' ')

# ---------------------------------------------------------------- audio
def follower(x, att_ms, rel_ms):
    a = math.exp(-1 / (SR * att_ms / 1000)); r = math.exp(-1 / (SR * rel_ms / 1000)); y = np.zeros(len(x)); v = 0.0; ax = np.abs(x)
    step = 64
    for i in range(0, len(x), step):
        m = ax[i:i + step].max(); v = a * v + (1 - a) * m if m > v else r * v + (1 - r) * m; y[i:i + step] = v
    return y
def audio(M_, out_wav):
    import trilha as TR, sons as SN, sons2 as S2
    from scipy.signal import butter, sosfilt
    P = M_.P; N = int(P.DUR * SR)
    V, _ = sf.read(os.path.join(P.voz, 'conversa.wav'), dtype='float32'); V = V if V.ndim == 1 else V.mean(1); V = np.pad(V, (0, max(0, N - len(V))))[:N]; V2 = np.stack([V, V], 1)
    caps = P.caps; nchap = max(1, len(caps))
    def inten(t):
        k = sum(1 for c in caps if c['a'] <= t); base = 0.35 + 0.55 * k / nchap
        s = P.tomadas[P.tomada_em(t)]; return min(1.0, base * (0.75 if s['tipo'] == 'estudio' else 1.0))
    breaks = [(c['a'], c['b']) for c in caps]; climax = caps[-1]['b'] if caps else P.fim_fala * 0.8
    mus = TR.render(P.R.get('trilha', 'gelo'), P.DUR, inten, breaks=breaks, climax=climax, outro=P.fim_fala + 0.3, deep_from=climax - 8)[:N]
    mus = np.pad(mus, ((0, max(0, N - len(mus))), (0, 0)))[:N]
    env = follower(V, 15, 350); act = np.clip(env / (0.35 * np.percentile(env[env > 1e-4], 90)), 0, 1)
    mus = mus * (10 ** (-9.0 * act / 20))[:, None]
    sp_ = act > 0.6; g = min(1.2, (np.sqrt((V2[sp_] ** 2).mean()) + 1e-9) / (np.sqrt((mus[sp_] ** 2).mean()) + 1e-9) * 10 ** (-14 / 20)); mus *= g
    # wind / room per shot
    rng = np.random.default_rng(3); wn = rng.normal(0, 1, (N, 2)).astype(np.float32)
    wn = sosfilt(butter(2, [180, 1400], 'bandpass', fs=SR, output='sos'), wn, axis=0)
    tt = np.arange(N) / SR; lvl = np.zeros(N, np.float32)
    for s in P.tomadas:
        a, b = int(s['t0'] * SR), int(s['t1'] * SR)
        v = {'cidade': 0.5, 'estepe': 0.7, 'geleira': 0.8, 'titulo': 0.6, 'beringia': 0.35, 'mar': 0.3, 'megafauna_br': 0.25, 'floresta': 0.15}.get(s['tipo'], 0.0)
        if s['tipo'] == 'cidade': v = 0.15 + 0.7 * s['p'].get('gelo_ate', 1.0)
        lvl[a:b] = v
    from scipy.ndimage import uniform_filter1d
    lvl = uniform_filter1d(lvl, SR // 2) * (0.75 + 0.25 * np.sin(tt * 0.7) * np.sin(tt * 0.23))
    vento = wn * lvl[:, None] * 0.05 * (1 - 0.5 * act[:, None])
    fx = np.zeros((N, 2), np.float32)
    SN.place(fx, 0.0, SN.impact(1.0), 0.28); SN.place(fx, 0.05, S2.creak(1.0), 0.10)
    for k, s in enumerate(P.tomadas[1:], 1): SN.place(fx, s['t0'] - 0.25, SN.whoosh(0.5, 1 if k % 2 else -1), 0.10)
    for c in caps: SN.place(fx, c['a'] + 0.05, SN.impact(1.1), 0.20); SN.place(fx, c['a'] + 0.05, SN.swell(1.2), 0.08)
    for s in P.tomadas:
        if s['tipo'] == 'geleira': SN.place(fx, s['t0'] + 0.6, S2.creak(1.2), 0.16)
        if s['tipo'] == 'mar': SN.place(fx, s['t0'] + 0.3, SN.swell(1.6), 0.07)
    for e in P.ev:
        f = P.F[e['i']]
        if f.get('numero'):
            for q in range(12): SN.place(fx, e['a'] + q * (e['b'] - e['a']) * 0.6 / 12, SN.tick(0.0), 0.05)
            SN.place(fx, e['a'] + (e['b'] - e['a']) * 0.6, SN.impact(0.6), 0.10)
        if f.get('card'): SN.place(fx, e['a'], SN.pop(5, 0), 0.06)
    SN.place(fx, P.fim_fala + 0.3, SN.logo(), 0.20)
    room = SN.ambience(P.DUR + 0.1, None)[:N]; room = np.pad(room, ((0, max(0, N - len(room))), (0, 0)))[:N]
    out = V2 + mus + vento + fx + room * 0.6
    sp = act > 0.6; vd = 20 * np.log10(np.sqrt((V2[sp] ** 2).mean()) + 1e-9); md = 20 * np.log10(np.sqrt((mus[sp] ** 2).mean()) + 1e-9)
    print(f'QA áudio: voz {vd:.1f} dB | trilha sob a fala {md:.1f} dB (voz {vd - md:.1f} dB acima)')
    sf.write(out_wav + '.raw.wav', out.astype(np.float32), SR, subtype='FLOAT')
    pre = 'alimiter=limit=0.84:attack=2:release=60:level=false'
    meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', out_wav + '.raw.wav', '-af', pre + ',loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', out_wav + '.raw.wav', '-af', pre + ',' + ln + ',aresample=44100', '-c:a', 'pcm_s16le', out_wav], check=True)
    os.remove(out_wav + '.raw.wav')

# ---------------------------------------------------------------- video (parallel segments)
def _seg(args):
    rpath, f0, f1, path = args; M_ = Motor(rpath)
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WW}x{WH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(M_.frame(f / FPS).tobytes())
    p.stdin.close(); p.wait(); return path
def render(rpath, jobs=4):
    M_ = Motor(rpath); P = M_.P; NF = int(P.DUR * FPS); tmp = tempfile.mkdtemp(dir=REELS)
    wav = os.path.join(tmp, 'audio.wav'); audio(M_, wav)
    step = math.ceil(NF / jobs); segs = [(rpath, k, min(NF, k + step), os.path.join(tmp, f's{k:06d}.mp4')) for k in range(0, NF, step)]
    from multiprocessing import Pool
    with Pool(jobs) as pool: paths = pool.map(_seg, segs)
    lst = os.path.join(tmp, 'lista.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in paths))
    out = os.path.join(REELS, P.sid + '.mp4')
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
        M_ = Motor(a[1]); ts = [float(x) for x in a[2:]]; ims = [M_.frame(t).resize((640, 360)) for t in ts]
        Sh = Image.new('RGB', (640 * min(3, len(ims)), 360 * math.ceil(len(ims) / 3)))
        for k, im in enumerate(ims): Sh.paste(im, ((k % 3) * 640, (k // 3) * 360))
        Sh.save(os.path.join(REELS, '..', 'doc16_teste.png')); print('folha', os.path.join(REELS, '..', 'doc16_teste.png'))
    elif a[0] == 'render': render(a[1], int(a[a.index('--jobs') + 1]) if '--jobs' in a else 4)
