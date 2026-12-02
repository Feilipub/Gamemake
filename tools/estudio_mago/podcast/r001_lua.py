"""R001 · CD-2 (consenso, 81,2; fusão com AL-1) — Entrevista Impossível: a Lua fez as malas. Motor 7 + efeitos fx_lua."""
GUEST = 'u'; GUEST_FN = 'lua'; OUT = 'r001_lua'; VOZ = 'dub_r001_lua'; MUSIC = 'tr:abismo'; HALF = True; TIGHT = True
EP = 26; NEXT = 'O METEORITO QUE SOBREVIVEU AO FOGO'
HOOK = ['ELA TÁ INDO EMBORA:', '3,8 CM POR ANO']
CAM_DX = 0; CAM_DY = 8; FX = 'fx_lua'
SAY = {}
IMG = {'espelho': ('NASA:as11-37-5551', 'Apollo 11, 1969: o espelho de laser (retrorrefletor) no solo da Lua (NASA)')}
L = []
L.append((GUEST, 'Terra, a gente precisa conversar. Eu tô indo embora.', 'sad', 'chest', {}))
L.append(('M', 'Como assim?!', 'wide', 'point', {}))
L.append((GUEST, 'Três vírgula oito centímetros por ano. Mais ou menos o que a sua unha cresce.', 'serious', 'hand', {'cap': '3,8 centímetros por ano. Mais ou menos o que a sua unha cresce.'}))
L.append(('M', 'E como vocês sabem disso?', 'curious', 'think', {}))
L.append((GUEST, 'Os astronautas deixaram espelhos aqui em mil novecentos e sessenta e nove. Vocês atiram laser em mim até hoje.', 'happy', 'cast', {'img': 'espelho', 'cap': 'Os astronautas deixaram espelhos aqui em 1969. Vocês atiram laser em mim até hoje.'}))
L.append(('M', 'Mas de quem é a culpa?', 'curious', 'point', {}))
L.append((GUEST, 'Das marés de vocês. Elas me empurram, e de troco o seu dia fica mais comprido.', 'serious', 'hand', {'trex': True}))
L.append((GUEST, 'Aproveita. Hoje eu ainda cubro o Sol certinho. Um dia, longe demais, não vou cobrir mais.', 'sad', 'rest', {'eclipse': True, 'pause': 0.6}))
L.append(('M', 'Ela vai voltar, né?', 'sad', 'rest', {}))
