"""Dublagem da geração 2: igual ao podcast/dublagem.py (Chatterbox + conferência por reconhecimento de voz),
mas aplica o dicionário de pronúncia SAY do roteiro (ex.: 'Kármán' -> 'Cármã') só no que vai para a voz.
uso (cbenv): python geracao2/dub2.py <roteiro>"""
import os, sys, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'podcast'), os.path.join(HERE, '..')]
import dublagem as DB, voz as VZ
E = importlib.import_module(sys.argv[1]); SAY = getattr(E, 'SAY', {})
def tts(text, who, emo):
    for a, b in SAY.items(): text = text.replace(a, b)
    return DB.tts(text, who, emo)
VZ.tts = tts; VZ.process = DB.process
VZ.build(sys.argv[1])
