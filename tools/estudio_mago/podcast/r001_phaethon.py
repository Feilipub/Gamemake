"""R001 · TH-1 (consenso, 81,5) — Entrevista Impossível: o asteroide Phaethon, origem das Geminídeas. Motor 7 + efeitos fx_phaethon."""
GUEST = 'f'; GUEST_FN = 'phaethon'; OUT = 'r001_phaethon'; VOZ = 'dub_r001_phaethon'; MUSIC = 'tr:orbita'; HALF = True; TIGHT = True
EP = 25; NEXT = 'A LULA DO OLHO GIGANTE (ÀS CEGAS)'
HOOK = ['ESSA PEDRA A 750 °C', 'FAZ CHOVER ESTRELAS']
CAM_DX = 0; CAM_DY = 10; FX = 'fx_phaethon'
SAY = {'Faetonte': 'Faetônte'}
IMG = {}
L = []
L.append(('M', 'Essa pedra a setecentos e cinquenta graus é quem faz chover estrelas cadentes.', 'wide', 'point', {'cap': 'Essa pedra a 750 graus é quem faz chover estrelas cadentes.'}))
L.append((GUEST, 'Quase toda chuva de meteoros vem de cometa. A minha vem de uma pedra. Prazer, Faetonte.', 'happy', 'chest', {'cap': 'Quase toda chuva de meteoros vem de cometa. A minha vem de uma pedra. Prazer, Phaethon.'}))
L.append((GUEST, 'Atchim!', 'wide', 'rest', {'espirro': True}))
L.append((GUEST, 'Todo mês de dezembro, a Terra atravessa a poeira que eu deixo pelo caminho. Quase toda estrela cadente dessas noites é um grão meu queimando no ar.', 'happy', 'cast', {}))
L.append((GUEST, 'Eu passo tão perto do Sol que chego a uns setecentos e cinquenta graus.', 'serious', 'hand', {'cap': 'Eu passo tão perto do Sol que chego a uns 750 graus.', 'pause': 0.3}))
L.append(('M', 'Ai! Tá quente mesmo!', 'wide', 'slap', {'laugh': 'M'}))
L.append((GUEST, 'O pico é na noite de treze para quatorze de dezembro. Daqui do Brasil dá pra ver menos, mas dá. Depois da meia-noite, longe das luzes da cidade.', 'happy', 'point', {'cap': 'O pico é na noite de 13 para 14 de dezembro. Daqui do Brasil dá pra ver menos, mas dá. Depois da meia-noite, longe das luzes da cidade.'}))
L.append((GUEST, 'Faz um pedido.', 'mystic', 'rest', {}))
L.append(('M', 'Quero que você pare de pegar fogo.', 'happy', 'cast', {}))
L.append((GUEST, 'Pedido negado.', 'happy', 'shrug', {'laugh': 'both'}))
