"""Corte do Podcast do Mago (motor 3.0, loop) — Vênus, onde o dia dura mais que o ano."""
GUEST = 'E'; GUEST_FN = 'venus'; OUT = 'corte8_venus'; VOZ = 'dub_venus'; MUSIC = 'mk:uplifting_bass'; HALF = True; TIGHT = True
MUSIC2 = 'mk:trap_electro_vibes'
EP = 22; NEXT = 'O BICHO QUE DORME DE MÃOS DADAS'
HOOK = ['UM DIA AQUI', 'DURA MAIS QUE UM ANO']
CAM_DX = 0; CAM_DY = 10
IMG = {'venus': ('OV:Venus Mariner 10#0', 'Vênus fotografado pela sonda Mariner 10 (NASA)'), 'venus2': ('OV:Venus surface Magellan#0', 'Superfície de Vênus por radar (NASA): cerca de 460 °C')}
L = []
L.append((GUEST, 'Aqui em mim, um dia dura mais do que um ano inteiro.', 'wide', 'chest', {}))
L.append(('M', 'Pera, pera, pera. Como assim?', 'wide', 'point', {}))
L.append((GUEST, 'Eu giro devagar demais. Uma volta em mim mesma leva duzentos e quarenta e três dias. E uma volta no Sol, só duzentos e vinte e cinco.', 'happy', 'cast', {'img': 'venus'}))
L.append(('M', 'E o Sol nasce do mesmo lado que na Terra?', 'curious', 'think', {}))
L.append((GUEST, 'Não. Eu giro ao contrário, então aqui o Sol nasce no oeste.', 'happy', 'shrug', {'laugh': 'M'}))
L.append(('M', 'E dá pra morar aí?', 'curious', 'hand', {}))
L.append((GUEST, 'Nem pensar. Aqui faz uns quatrocentos e sessenta graus. Sou o planeta mais quente, mais até que Mercúrio.', 'angry', 'point', {'img': 'venus2'}))
L.append(('M', 'Então explica de novo pra quem chegou agora: quanto dura um dia aí?', 'curious', 'point', {}))
