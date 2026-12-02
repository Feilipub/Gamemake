"""Corte do Podcast do Mago (motor 3.0, loop) — lontra-marinha."""
GUEST = 'L'; GUEST_FN = 'lontra'; OUT = 'corte8_lontra'; VOZ = 'dub_lontra'; MUSIC = 'mk:one_more_dance'; HALF = True; TIGHT = True
MUSIC2 = 'mk:summer_s_here'
EP = 23; NEXT = 'COMENTA QUEM VOCÊ QUER AQUI!'
HOOK = ['ELAS DORMEM', 'DE MÃOS DADAS']
CAM_DX = 0; CAM_DY = 10
IMG = {'lontra': ('OV:sea otters holding hands#0', 'Lontras-marinhas de mãos dadas'), 'lontra2': ('OV:sea otter floating#0', 'Grupo de lontras-marinhas boiando')}
L = []
L.append((GUEST, 'Quando eu durmo na água, eu seguro a mão de outra lontra, pra correnteza não separar a gente.', 'happy', 'chest', {}))
L.append(('M', 'Pera, pera, pera. Vocês dormem de mãos dadas?', 'wide', 'point', {}))
L.append((GUEST, 'Às vezes, sim. E também me enrolo na alga, que funciona como uma âncora.', 'happy', 'cast', {'img': 'lontra'}))
L.append(('M', 'E essa pedra aí na sua mão?', 'curious', 'point', {}))
L.append((GUEST, 'É a minha pedra favorita. Eu guardo num bolsinho de pele debaixo do braço, e uso pra quebrar concha.', 'happy', 'hand', {'laugh': 'M'}))
L.append(('M', 'E você não sente frio no mar gelado?', 'curious', 'think', {}))
L.append((GUEST, 'Não. Eu tenho o pelo mais denso de todos os bichos: mais de cem mil fios em cada centímetro quadrado.', 'wide', 'count', {'img': 'lontra2'}))
L.append(('M', 'Então conta de novo pra quem chegou agora: como vocês dormem?', 'curious', 'point', {}))
