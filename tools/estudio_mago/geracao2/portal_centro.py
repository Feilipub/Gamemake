"""PORTAL DO MAGO #3 — cavando até o centro da Terra. Narrado pelo Mago."""
SERIE = 'PORTAL DO MAGO'; EP = 3; KIND = 'centro'; OUT = 'centro_terra/portal3_centro'; VOZ = 'geracao2/centro_terra/dub'; HALF = True; TIGHT = True
HOOK = ['CAVEI ATÉ O', 'CENTRO DA TERRA']; UNIT = 'km'; SIGN = -1
NEXT = 'COMENTA: PRA ONDE VAI O PRÓXIMO PORTAL?'
IMG = {}   # sem foto: não achei foto real confiável e com licença livre para estas paradas
L = []
L.append(('M', 'Desta vez o portal vai pra baixo da terra. Eu vou cavar até o centro do planeta.', 'wide', 'cast', {'v': 0, 'pause': 0.8}))
L.append(('M', 'Quatro quilômetros: a mina mais funda do mundo, na África do Sul. A rocha aqui passa dos cinquenta graus.', 'serious', 'hand', {'v': 4000, 'cap': '4 km: a mina mais funda do mundo, na África do Sul. A rocha aqui passa dos 50 °C.', 'obj': 'mine', 'pause': 0.6}))
L.append(('M', 'Doze quilômetros: o buraco mais fundo que a humanidade já cavou. Levaram uns vinte anos pra chegar aqui.', 'curious', 'think', {'v': 12262, 'cap': '12 km: o buraco mais fundo que a humanidade já cavou. Levaram uns 20 anos pra chegar aqui.', 'obj': 'kola', 'pause': 0.6}))
L.append(('M', 'Uns trinta e cinco quilômetros: acabou a crosta. A gente vive numa casquinha fina assim.', 'mystic', 'hand', {'v': 35000, 'cap': 'Uns 35 km: acabou a crosta. A gente vive numa casquinha fina assim.', 'obj': 'moho', 'pause': 0.7}))
L.append(('M', 'Agora é o manto: quase três mil quilômetros de rocha tão quente que flui, bem devagar, como massinha.', 'mystic', 'cast', {'v': 1400000, 'cap': 'Agora é o manto: quase 3.000 km de rocha tão quente que flui, bem devagar, como massinha.', 'obj': 'mantle', 'pause': 0.7}))
L.append(('M', 'Dois mil e novecentos quilômetros: o núcleo externo. Um oceano de ferro derretido.', 'wide', 'point', {'v': 2900000, 'cap': '2.900 km: o núcleo externo. Um oceano de ferro derretido.', 'obj': 'outer', 'pause': 0.3}))
L.append(('M', 'É esse ferro girando que cria o campo magnético, o escudo que protege a Terra.', 'serious', 'chest', {'v': 4000000, 'obj': 'magnet', 'pause': 0.7}))
L.append(('M', 'E aqui, a seis mil trezentos e setenta e um quilômetros: o núcleo interno. Uma bola de ferro sólido, quase tão quente quanto a superfície do Sol.', 'wide', 'cast', {'v': 6371000, 'cap': 'E aqui, a 6.371 km: o núcleo interno. Uma bola de ferro sólido, quase tão quente quanto a superfície do Sol.', 'obj': 'core', 'pause': 0.4}))
L.append(('M', 'Fim da trilogia do portal. Comenta aí: pra onde o Mago deve abrir o próximo?', 'happy', 'point', {'v': 6371000, 'obj': 'end'}))
