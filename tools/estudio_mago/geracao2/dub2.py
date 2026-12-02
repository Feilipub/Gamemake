"""Dublagem da geração 2: igual ao podcast/dublagem.py (Chatterbox + conferência por reconhecimento de voz),
mas aplica o dicionário de pronúncia SAY do roteiro (ex.: 'Kármán' -> 'Cármã') só no que vai para a voz.
uso (cbenv): python geracao2/dub2.py <roteiro>"""
import os, sys, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'podcast'), os.path.join(HERE, '..')]
import dublagem as DB, voz as VZ
E = importlib.import_module(sys.argv[1]); SAY = getattr(E, 'SAY', {})
def corta_alucinacao(y, sr, gap=1.0, thr=0.012):
    """o TTS às vezes inventa fala depois de um silêncio longo (e o reconhecimento de voz não pega): uma fala do roteiro
    nunca tem pausa interna >= 1 s, então tudo depois do primeiro silêncio desse tamanho é descartado"""
    import numpy as np
    hop = sr // 50; e = np.array([np.sqrt((y[i:i + hop] ** 2).mean()) for i in range(0, len(y), hop)]); voz = e > thr
    run = 0; seen = False
    for k, v in enumerate(voz):
        if v: seen = True; run = 0
        elif seen:
            run += 1
            if run * hop / sr >= gap: return y[:max(0, (k - run + 1) * hop + int(0.12 * sr))]
    return y
def tts(text, who, emo):
    for a, b in SAY.items(): text = text.replace(a, b)
    return DB.tts(text, who, emo)
def process(x, sr, who, tmp):
    return corta_alucinacao(DB.process(x, sr, who, tmp), VZ.SR)
VZ.tts = tts; VZ.process = process
if len(sys.argv) > 2 and sys.argv[2] == 'limpar':                                                 # fix clips already in the cache, then rebuild timeline
    import numpy as np, glob
    d = os.path.join(HERE, '..', E.VOZ, 'cache'); n = 0
    for p in glob.glob(os.path.join(d, '*.npy')):
        y = np.load(p); z = corta_alucinacao(y.astype(np.float32), VZ.SR)
        if len(z) < len(y): np.save(p, z.astype(y.dtype)); n += 1; print('cortado', os.path.basename(p), round(len(y) / VZ.SR, 1), '->', round(len(z) / VZ.SR, 1), 's')
    print(n, 'fala(s) corrigida(s)')
VZ.build(sys.argv[1])
