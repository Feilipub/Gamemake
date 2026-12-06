"""PORTAL DO MAGO #2 — subindo do chão até a Estação Espacial. Narrado pelo Mago."""
SERIE = 'PORTAL DO MAGO'; EP = 2; KIND = 'espaco'; OUT = 'espaco/portal2_espaco'; VOZ = 'geracao2/espaco/dub'; HALF = True; TIGHT = True
HOOK = ['SUBI DO CHÃO', 'ATÉ O ESPAÇO']; UNIT = 'km'; SIGN = 1
NEXT = 'PRÓXIMO PORTAL: O CENTRO DA TERRA'
SAY = {'Kármán': 'Cármã', 'Burj Khalifa': 'Burj Califa'}
IMG = {'iss': ('NASA:s114e7235', 'Estação Espacial vista por astronautas (NASA)'), 'evr': ('NASA:sts066-208-025', 'Região do Everest vista do ônibus espacial (NASA)')}
L = []
L.append(('M', 'Hoje o portal vai pra cima. Eu vou subir do chão até o espaço.', 'wide', 'cast', {'v': 0, 'pause': 0.8}))
L.append(('M', 'Oitocentos e vinte e oito metros: o topo do prédio mais alto do mundo, o Burj Khalifa.', 'happy', 'point', {'v': 828, 'cap': '828 metros: o topo do prédio mais alto do mundo, o Burj Khalifa.', 'obj': 'burj', 'pause': 0.7}))
L.append(('M', 'Oito mil oitocentos e quarenta e nove metros: o pico do Everest. O ar aqui já é bem mais rarefeito.', 'serious', 'hand', {'v': 8849, 'cap': '8.849 metros: o pico do Everest. O ar aqui já é bem mais rarefeito.', 'obj': 'everest', 'img': 'evr', 'pause': 0.6}))
L.append(('M', 'Onze quilômetros. É mais ou menos aqui que os aviões voam. Lá fora faz uns cinquenta graus negativos.', 'curious', 'think', {'v': 11000, 'cap': '11 km. É mais ou menos aqui que os aviões voam. Lá fora faz uns -50 °C.', 'obj': 'plane', 'pause': 0.6}))
L.append(('M', 'Vinte e cinco quilômetros: a camada de ozônio, o filtro solar da Terra.', 'mystic', 'hand', {'v': 25000, 'cap': '25 km: a camada de ozônio, o filtro solar da Terra.', 'obj': 'ozone', 'pause': 0.6}))
L.append(('M', 'Trinta e nove quilômetros. Em dois mil e doze, um paraquedista pulou daqui e passou da velocidade do som em queda livre.', 'wide', 'point', {'v': 39000, 'cap': '39 km. Em 2012, um paraquedista pulou daqui e passou da velocidade do som em queda livre.', 'obj': 'balloon', 'pause': 0.7}))
L.append(('M', 'Cem quilômetros: a linha de Kármán. A partir daqui, oficialmente, é espaço.', 'wide', 'cast', {'v': 100000, 'cap': '100 km: a linha de Kármán. A partir daqui, oficialmente, é espaço.', 'obj': 'karman', 'pause': 0.8}))
L.append(('M', 'Quatrocentos quilômetros: a Estação Espacial. Ela dá uma volta na Terra a cada noventa minutos.', 'happy', 'point', {'v': 400000, 'cap': '400 km: a Estação Espacial. Ela dá uma volta na Terra a cada 90 minutos.', 'obj': 'iss', 'img': 'iss', 'pause': 0.3}))
L.append(('M', 'Quem mora lá vê uns dezesseis nasceres do sol por dia. E no próximo portal, eu vou pro lado contrário: o centro da Terra.', 'happy', 'shrug', {'v': 400000, 'cap': 'Quem mora lá vê uns 16 nasceres do sol por dia. E no próximo portal, eu vou pro lado contrário: o centro da Terra.', 'obj': 'end'}))
