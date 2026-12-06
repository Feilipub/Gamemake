"""R001 · CD-1 (consenso, 81,0; fusão com PR-1) — PORTAL DO MAGO #4: encolhi 17 bilhões de vezes dentro de um dedo. Motor 8, mundo 'micro'.
v = tamanho do Mago em metros (cai de 1,7 m até 0,1 nm)."""
SERIE = 'PORTAL DO MAGO'; EP = 4; KIND = 'micro'; OUT = 'micro/portal4_micro'; VOZ = 'geracao2/micro/dub'; HALF = True; TIGHT = True
HOOK = ['ISSO NÃO É', 'UM DESERTO']; UNIT = 'tamanho'; SIGN = -1
NEXT = 'SE VOCÊ É QUASE SÓ VAZIO, POR QUE NÃO ATRAVESSA A PAREDE?'
SAY = {}
IMG = {}
L = []
L.append(('M', 'Isso não é um deserto. É um dedo.', 'wide', 'point', {'v': 1.7, 'pause': 0.3}))
L.append(('M', 'Vou encolher dezessete bilhões de vezes. Segura.', 'wide', 'cast', {'v': 1.7, 'cap': 'Vou encolher 17 bilhões de vezes. Segura.', 'pause': 0.6}))
L.append(('M', 'Esse tremor? É o coração do dono desse dedo.', 'scared', 'chest', {'v': 1e-4, 'pause': 0.3}))
L.append(('M', 'Um poro. Esse dedo tá suando agora.', 'wide', 'point', {'v': 1e-4, 'obj': 'poro', 'pause': 0.6}))
L.append(('M', 'Pele morta. Ele troca essa camada o tempo todo.', 'curious', 'hand', {'v': 3e-5, 'obj': 'escama', 'pause': 0.6}))
L.append(('M', 'Bactérias. Moram na pele. Em todo dedo... inclusive nesse.', 'wide', 'point', {'v': 1e-6, 'obj': 'bacterias', 'pause': 0.9}))
L.append(('M', 'Daqui pra baixo, nenhum microscópio de luz enxerga.', 'mystic', 'rest', {'v': 1e-6, 'pause': 0.7}))
L.append(('M', 'Um vírus que só caça bactéria.', 'scared', 'point', {'v': 1e-7, 'obj': 'fago', 'pause': 1.6}))
L.append(('M', 'Isso é um átomo. Se ele fosse um estádio, o núcleo seria uma formiga no meio do campo.', 'mystic', 'cast', {'v': 1e-10, 'obj': 'atomo', 'pause': 0.5}))
L.append(('M', 'Esse dedo é quase só vazio. E sabe de quem ele é?', 'mystic', 'hand', {'v': 1e-10, 'obj': 'end'}))
