"""MAGOPIXEL 3.0 — BIBLIOTECA DE EFEITOS dirigida por storyboard (motor 7, gancho FX). O roteiro aponta STORYBOARD = caminho
de um JSON; cada evento diz QUAL efeito, EM QUAL fala, com qual atraso e duração. Nenhum efeito é aleatório: o tempo vem da
fala real dublada (M.main[i]). Funções v_* são visuais (alvo 'cam' = janela da câmera, 'tela' = quadro inteiro);
funções s_* são sonoras. A lista de efeitos disponíveis é lida deste arquivo pelo núcleo (nada a manter à mão).
Storyboard: {eventos:[{fala, efeito, offset, dur, params}], sons:[{fala, som, offset, vol, params}], silencios:[{fala, antes}]}"""
import json, math, random
import numpy as np
from PIL import Image, ImageDraw
import fx_util as U
_SB = {}
def sb(M):
    p = M.E.STORYBOARD
    if p not in _SB:
        with open(p, encoding='utf-8') as f: _SB[p] = json.load(f)
    return _SB[p]
def _t0(M, ev):
    i = ev.get('fala', 0); e = M.main[min(i, len(M.main) - 1)]
    base = e['b'] if ev.get('ancora') == 'fim' else e['a']
    return base + float(ev.get('offset', 0))
def _guest_cam(M, dy=0): return M.world_to_cam(M.ST.JX - 2, 58 + dy)

# ---------------------------------------------------------------- visual effects (u = 0..1 progress, d = duration s)
def v_escurecer(img, u, d, p, M): return U.darken(img, p.get('intensidade', 0.7) * min(1, u * 4, (1 - u) * 4))
v_escurecer.alvo = 'cam'
def v_holofote(img, u, d, p, M):
    """room goes dark except a pool of light on the guest (suspense)"""
    k = min(1, u * 5, (1 - u) * 5) * p.get('intensidade', 0.85); gx, gy = _guest_cam(M)
    a = np.asarray(img).astype(np.float32); yy, xx = np.mgrid[:img.height, :img.width].astype(np.float32)
    m = np.exp(-((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * p.get('raio', 260) ** 2))[..., None]
    return Image.fromarray(np.clip(a * (1 - k * (1 - m)), 0, 255).astype(np.uint8))
v_holofote.alvo = 'cam'
def v_flash(img, u, d, p, M):
    a = max(0.0, 1 - u * 3); col = tuple(p.get('cor', [255, 255, 255]))
    return Image.blend(img, Image.new('RGB', img.size, col), 0.6 * a) if a > 0 else img
v_flash.alvo = 'cam'
def v_tremor(img, u, d, p, M):
    tr = (1 - u) ** 2 * p.get('forca', 18); dx = int(tr * math.sin(u * 90)); dy = int(tr * 0.7 * math.cos(u * 77))
    return Image.fromarray(np.roll(np.roll(np.asarray(img), dx, 1), dy, 0))
v_tremor.alvo = 'cam'
def v_zoom(img, u, d, p, M):
    s = 1 + p.get('forca', 0.12) * (1 - u) ** 2; w, h = img.size; cw, ch = w / s, h / s
    return img.crop(((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)).resize((w, h), Image.BILINEAR)
v_zoom.alvo = 'cam'
def v_tinta(img, u, d, p, M):
    k = min(1, u * 4, (1 - u) * 4) * p.get('intensidade', 0.3); return Image.blend(img, Image.new('RGB', img.size, tuple(p.get('cor', [255, 120, 40]))), k)
v_tinta.alvo = 'cam'
def v_brilho(img, u, d, p, M):
    gx, gy = _guest_cam(M, p.get('dy', 0)); k = math.sin(math.pi * u)
    return U.glow(img, gx, gy, p.get('raio', 180), tuple(p.get('cor', [255, 220, 120])), 0.9 * k)
v_brilho.alvo = 'cam'
def v_meteoro(img, u, d, p, M):
    x0, y0, x1, y1 = p.get('trajeto', [620, 180, 1060, 30]); dd = ImageDraw.Draw(img, 'RGBA')
    U.streak(dd, x0, y0, x1, y1, min(1.0, u * 1.4), col=tuple(p.get('cor', [255, 240, 200])), width=p.get('largura', 10), tail=0.6); return img
v_meteoro.alvo = 'cam'
def v_particulas(img, u, d, p, M):
    """burst of pixel particles from the guest (reveal / impact)"""
    gx, gy = _guest_cam(M); dd = ImageDraw.Draw(img, 'RGBA'); r = random.Random(p.get('semente', 1))
    cores = [tuple(c) for c in p.get('cores', [[255, 215, 30], [255, 255, 255], [255, 110, 200], [120, 230, 255]])]
    for k in range(p.get('quantidade', 36)):
        a = r.uniform(0, math.tau); sp = r.uniform(300, 700); x = gx + math.cos(a) * sp * u; y = gy + math.sin(a) * sp * u * 0.8 + 500 * u * u
        s = r.choice([8, 10, 14]) * (1 - u * 0.6); dd.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=r.choice(cores) + (int(255 * (1 - u) ** 1.2),))
    return img
v_particulas.alvo = 'cam'
def v_neve(img, u, d, p, M):
    """slow falling flakes (snow, ash, dust) — mood, not noise"""
    dd = ImageDraw.Draw(img, 'RGBA'); r = random.Random(7); col = tuple(p.get('cor', [220, 220, 230])); t = u * d
    a = min(1, u * 6, (1 - u) * 6)
    for k in range(p.get('quantidade', 50)):
        x = (r.uniform(0, img.width) + 30 * math.sin(t * 0.7 + k)) % img.width; y = (r.uniform(0, img.height) + t * r.uniform(30, 80)) % img.height; s = r.choice([5, 7, 9])
        dd.rectangle([x, y, x + s, y + s], fill=col + (int(170 * a),))
    return img
v_neve.alvo = 'cam'
CARD_MIN = 80                                                                                  # legibility floor: below this a card is ~2 mm tall on a phone (QA P3-001 final review)
def v_card(img, u, d, p, M):
    a = min(1, u * d / 0.25, (1 - u) * d / 0.25); y = {'topo': 470, 'base': 1200}.get(p.get('posicao', 'base'), 1200)
    U.card(img, p.get('texto', '').upper(), y, col=tuple(p.get('cor', [255, 215, 30])), size=max(CARD_MIN, p.get('tamanho', 84)), a=max(0, a)); return img
v_card.alvo = 'tela'
def v_contador(img, u, d, p, M):
    """big number counting up to the value being revealed"""
    k = 1 - (1 - min(1, u * 1.6)) ** 3; v = p.get('de', 0) + (p.get('ate', 100) - p.get('de', 0)) * k
    txt = f"{v:,.{p.get('casas', 0)}f}".replace(',', 'X').replace('.', ',').replace('X', '.') + p.get('sufixo', '')
    dd = ImageDraw.Draw(img, 'RGBA'); f = U.F(p.get('tamanho', 150)); w = f.getlength(txt); x = img.width / 2 - w / 2; y = p.get('y', 560)
    al = int(255 * min(1, (1 - u) * d / 0.3))
    dd.text((x + 6, y + 8), txt, font=f, fill=(0, 0, 0, int(al * 0.6)), stroke_width=10, stroke_fill=(0, 0, 0, int(al * 0.6)))
    dd.text((x, y), txt, font=f, fill=tuple(p.get('cor', [255, 255, 255])) + (al,), stroke_width=10, stroke_fill=(20, 6, 30, al)); return img
v_contador.alvo = 'tela'

# ---------------------------------------------------------------- sound effects (each returns a stereo array placed at the event time)
def s_pop(p): return U.S1.pop(p.get('nota', 4), 0, p.get('pan', 0.0))
def s_whoosh(p): return U.S1.whoosh(p.get('dur', 0.42), p.get('direcao', 1))
def s_impacto(p): return U.S1.impact(p.get('peso', 1.0))
def s_brilho(p): return U.S1.sparkle(p.get('notas', 6), 5, 1)
def s_logo(p): return U.S1.logo()
def s_swell(p): return U.S1.swell(p.get('dur', 1.1))
def s_tique(p): return U.S1.tick(p.get('pan', 0.0))
def s_obturador(p): return U.S1.shutter()
def s_sonar(p): return U.S2.sonar()
def s_radio(p): return U.S2.radio()
def s_rangido(p): return U.S2.creak(p.get('intensidade', 0.8))
def s_coracao(p): return U.S2.heartbeat(p.get('batidas', 4))
def s_coro(p): return U.S2.choir(p.get('dur', 4.0), p.get('raiz', 64))
def s_magnetico(p): return U.S2.magnet(p.get('dur', 3.0))
def s_pedra(p): return U.S2.rock_hit()
def s_clang(p): return U.clang(p.get('altura', 1.0))
def s_splash(p): return U.noise_burst(0.9, 200, 4000, 0.25)
def s_interruptor(p): return U.noise_burst(0.05, 1500, 7000, 0.006) + U.tone(2200, 0.05, 0.01)
def s_bipe(p): return U.tone(p.get('freq', 2400), 0.18, 0.08, 'square')

# ---------------------------------------------------------------- motor 7 hooks
def _ativos(M, t, alvo):
    for ev in sb(M).get('eventos', []):
        fn = globals().get('v_' + ev['efeito'])
        if not fn or getattr(fn, 'alvo', 'cam') != alvo: continue
        t0 = _t0(M, ev); d = float(ev.get('dur', 1.0))
        if t0 <= t < t0 + d: yield fn, (t - t0) / d, d, ev.get('params', {})
def cam(img, t, M):
    for fn, u, d, p in _ativos(M, t, 'cam'): img = fn(img, u, d, p, M)
    return img
def overlay(img, t, M):
    ativos = list(_ativos(M, t, 'tela')); ultimo = {}
    for k, (fn, u, d, p) in enumerate(ativos):                                                 # two cards in the same slot never overlap: the newest (latest start) replaces the older one
        if fn is v_card:
            pos = p.get('posicao', 'base'); ini = t - u * d
            if pos not in ultimo or ini >= ultimo[pos][1]: ultimo[pos] = (k, ini)
    ultimo = {pos: k for pos, (k, _) in ultimo.items()}
    for k, (fn, u, d, p) in enumerate(ativos):
        if fn is v_card and ultimo.get(p.get('posicao', 'base')) != k: continue
        fn(img, u, d, p, M)
def sfx(buf, M):
    for ev in sb(M).get('sons', []):
        fn = globals().get('s_' + ev['som'])
        if fn: U.place(buf, _t0(M, ev), fn(ev.get('params', {})), float(ev.get('vol', 0.12)))
def music_gain(tt, M):
    g = np.ones(len(tt))
    for s in sb(M).get('silencios', []):
        e = M.main[min(s.get('fala', 0), len(M.main) - 1)]; g[(tt > e['a'] - float(s.get('antes', 0.5))) & (tt < e['a'] - 0.02)] = float(s.get('nivel', 0.0))
    from scipy.ndimage import uniform_filter1d; return uniform_filter1d(g, 1323)
