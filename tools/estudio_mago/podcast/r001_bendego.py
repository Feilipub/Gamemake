"""R001 · CI-2 (consenso, 80,2) — Entrevista Impossível: o meteorito Bendegó. Motor 7 + efeitos fx_bendego (tom respeitoso sobre o incêndio)."""
GUEST = 'g'; GUEST_FN = 'bendego'; OUT = 'r001_bendego'; VOZ = 'dub_r001_bendego'; MUSIC = 'tr:magma'; HALF = True; TIGHT = True
EP = 27; NEXT = 'COMENTA QUEM VOCÊ QUER AQUI!'
HOOK = ['CAIU DO ESPAÇO E', 'SOBREVIVEU AO INCÊNDIO']
CAM_DX = 0; CAM_DY = 10; FX = 'fx_bendego'
SAY = {'Bendegó': 'Bendegó'}
IMG = {}
L = []
L.append((GUEST, 'Caí do espaço. O museu queimou. Eu continuei inteiro.', 'serious', 'rest', {}))
L.append(('M', 'Dois de setembro de dois mil e dezoito, Museu Nacional. Como você aguentou?', 'serious', 'hand', {'cap': '2 de setembro de 2018, Museu Nacional. Como você aguentou?'}))
L.append((GUEST, 'Ferro e níquel só derretem perto de mil e quinhentos graus.', 'serious', 'chest', {'cap': 'Ferro e níquel só derretem perto de 1.500 graus.', 'pause': 1.0, 'nota': 'Especialistas dizem que ele pode ter sofrido pequenas alterações.'}))
L.append((GUEST, 'E eu já passei por coisa pior. Me acharam em mil setecentos e oitenta e quatro, no sertão da Bahia. Mais de cinco toneladas.', 'mystic', 'cast', {'cap': 'E eu já passei por coisa pior. Me acharam em 1784, no sertão da Bahia. Mais de 5 toneladas.', 'cena': 'queda'}))
L.append((GUEST, 'Tentaram me levar numa carreta puxada por bois. A carreta desembestou ladeira abaixo.', 'happy', 'shrug', {'cena': 'carreta'}))
L.append((GUEST, 'E eu caí no riacho Bendegó. Fiquei lá mais de cem anos.', 'sad', 'rest', {'cena': 'riacho', 'cap': 'E eu caí no riacho Bendegó. Fiquei lá mais de 100 anos.'}))
L.append(('M', 'Mais de cem anos?!', 'wide', 'point', {'laugh': 'M', 'cap': 'Mais de 100 anos?!'}))
L.append((GUEST, 'Até Dom Pedro Segundo mandar me buscar e me levar pro Rio de Janeiro.', 'happy', 'hand', {'cena': 'mapa', 'cap': 'Até Dom Pedro II mandar me buscar e me levar pro Rio de Janeiro.'}))
L.append(('M', 'Quem aí já te tocou no museu?', 'curious', 'point', {}))
L.append((GUEST, 'Comenta. Mas de onde eu vim, antes de cair... nem eu sei.', 'mystic', 'rest', {'ceu': True}))
