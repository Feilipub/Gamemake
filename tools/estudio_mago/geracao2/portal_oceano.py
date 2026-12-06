"""PORTAL DO MAGO #1 — descendo 11 km até o fundo da Fossa das Marianas. Narrado pelo Mago."""
SERIE = 'PORTAL DO MAGO'; EP = 1; KIND = 'oceano'; OUT = 'oceano/portal1_oceano'; VOZ = 'geracao2/oceano/dub'; HALF = True; TIGHT = True
HOOK = ['DESCI 11 KM', 'NO FUNDO DO MAR']; UNIT = 'm'; SIGN = -1
NEXT = 'PRÓXIMO PORTAL: SUBINDO ATÉ O ESPAÇO'
IMG = {}   # sem foto: não achei foto real confiável e com licença livre para estas paradas
L = []   # (quem, fala, emoção, gesto, {v: profundidade alcançada na fala, cap: legenda com números, obj: objeto, img, pause})
L.append(('M', 'Eu vou abrir um portal e descer até o ponto mais fundo do oceano. Onze quilômetros pra baixo.', 'wide', 'cast', {'v': 0, 'pause': 0.9}))
L.append(('M', 'Duzentos metros. Aqui a luz do Sol praticamente acaba.', 'mystic', 'point', {'v': 200, 'cap': '200 metros. Aqui a luz do Sol praticamente acaba.', 'pause': 0.7}))
L.append(('M', 'Mil metros. Escuridão total. A única luz agora vem dos próprios bichos.', 'mystic', 'hand', {'v': 1000, 'cap': '1.000 metros. Escuridão total. A única luz agora vem dos próprios bichos.', 'pause': 0.3}))
L.append(('M', 'Olha ali: um peixe-diabo, com uma lanterna pendurada na cabeça pra atrair comida.', 'wide', 'point', {'v': 1500, 'obj': 'angler', 'pause': 0.8}))
L.append(('M', 'Três mil e oitocentos metros. É aqui que está o Titanic.', 'serious', 'hand', {'v': 3800, 'cap': '3.800 metros. É aqui que está o Titanic.', 'obj': 'titanic', 'pause': 0.8}))
L.append(('M', 'Oito mil e trezentos. O peixe mais fundo que alguém já filmou estava mais ou menos aqui.', 'curious', 'think', {'v': 8300, 'cap': '8.300 metros. O peixe mais fundo que alguém já filmou estava mais ou menos aqui.', 'obj': 'snail', 'pause': 0.9}))
L.append(('M', 'E chegamos: quase onze mil metros. A pressão aqui é mais de mil vezes maior que na superfície.', 'scared', 'chest', {'v': 10935, 'cap': 'E chegamos: quase 11.000 metros. A pressão aqui é mais de 1.000 vezes maior que na superfície.', 'obj': 'floor', 'pause': 0.4}))
L.append(('M', 'Se o Everest estivesse aqui embaixo, o pico ainda ficaria a uns dois quilômetros da superfície.', 'wide', 'cast', {'v': 10935, 'cap': 'Se o Everest estivesse aqui embaixo, o pico ainda ficaria a uns 2 km da superfície.', 'obj': 'everest', 'pause': 0.4}))
L.append(('M', 'Pouquíssima gente já esteve aqui. Bem menos do que já foi ao espaço. E é pra lá que eu vou no próximo portal.', 'happy', 'point', {'v': 10935, 'obj': 'end'}))
