"""Corte do Podcast do Mago (motor 3.0, loop) — o mel de 3 mil anos."""
GUEST = 'A'; GUEST_FN = 'mel'; OUT = 'corte8_mel'; VOZ = 'dub_mel'; MUSIC = 'mk:happy_times'; HALF = True; TIGHT = True
MUSIC2 = 'mk:feeling_happy'
EP = 21; NEXT = 'O PLANETA ONDE O DIA DURA MAIS QUE O ANO'
HOOK = ['ESSE MEL TEM', '3 MIL ANOS']
CAM_DX = 0; CAM_DY = 10
IMG = {'mel': ('OV:honey#0', 'Mel no favo: quase sem água e ácido, por isso não estraga'), 'abelha': ('OV:honeybee honeycomb#0', 'Favo de mel')}
L = []
L.append((GUEST, 'Me acharam numa tumba no Egito. Eu tenho uns três mil anos, e continuo bom.', 'happy', 'chest', {}))
L.append(('M', 'Pera, pera, pera. Três mil anos e não estragou?', 'wide', 'point', {}))
L.append((GUEST, 'Mel quase não tem água, e ainda é ácido. Bactéria nenhuma consegue viver dentro de mim.', 'happy', 'cast', {'img': 'mel'}))
L.append(('M', 'E se eu deixar o meu pote aberto na cozinha?', 'curious', 'think', {}))
L.append((GUEST, 'Aí eu puxo a umidade do ar e posso estragar. Fecha a tampa, querido.', 'serious', 'shrug', {'laugh': 'M'}))
L.append(('M', 'E dá muito trabalho fazer um pote de mel?', 'curious', 'hand', {}))
L.append((GUEST, 'Uma abelha faz, na vida inteira, menos de uma colher de chá. Um pote é o trabalho de milhares delas.', 'wide', 'count', {'img': 'abelha'}))
L.append(('M', 'Então conta de novo pra quem chegou agora: quantos anos você tem?', 'curious', 'point', {}))
