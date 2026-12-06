"""R001 · PR-2 (aprovado por consenso, 82,8) — Entrevista Impossível às cegas: a lula-colossal. Motor 7 + efeitos fx_lula."""
GUEST = 'q'; GUEST_FN = 'lula'; OUT = 'r001_lula'; VOZ = 'dub_r001_lula'; MUSIC = 'tr:abismo'; HALF = True; TIGHT = True
EP = 24; NEXT = 'A LUA, QUE TÁ INDO EMBORA'
HOOK = ['ADIVINHA QUEM', 'É O CONVIDADO']
CAM_DX = 0; CAM_DY = 16; ECO_CONVIDADO = True; FX = 'fx_lula'
SAY = {'cachalote': 'cachalóte'}
IMG = {}
L = []
L.append((GUEST, 'Meu olho é maior que uma bola de futebol. Adivinha quem sou.', 'mystic', 'rest', {}))
L.append(('M', 'Alguém acende a luz?', 'curious', 'hand', {}))
L.append((GUEST, 'Ainda não.', 'mystic', 'rest', {}))
L.append((GUEST, 'Me descobriram em mil novecentos e vinte e cinco, em pedaços, dentro do estômago de uma baleia cachalote.', 'mystic', 'rest', {'cap': 'Me descobriram em 1925, em pedaços, dentro do estômago de uma baleia cachalote.'}))
L.append(('M', 'Então você é... comida de baleia?', 'wide', 'point', {'laugh': 'M'}))
L.append((GUEST, 'Faz cem anos que sabem que eu existo. E só me filmaram vivo pela primeira vez em dois mil e vinte e cinco.', 'mystic', 'rest', {'cap': 'Faz 100 anos que sabem que eu existo. E só me filmaram vivo pela primeira vez em 2025.'}))
L.append((GUEST, 'E antes que você comente: eu não sou a lula-gigante.', 'serious', 'rest', {'pause': 1.0}))
L.append((GUEST, 'Pode acender. Naquela filmagem, eu era assim.', 'happy', 'rest', {}))
L.append(('M', 'Você é um bebê?!', 'wide', 'point', {'laugh': 'both'}))
L.append((GUEST, 'Lula-colossal. A adulta é a mais pesada de todas, uns quinhentos quilos. A gigante é a mais comprida.', 'happy', 'cast', {'cap': 'Lula-colossal. A adulta é a mais pesada de todas: ~500 kg. A gigante é a mais comprida.'}))
L.append(('M', 'Manda pra quem chutou lula-gigante.', 'happy', 'point', {}))
L.append((GUEST, 'Agora você nunca mais esquece meu olho.', 'mystic', 'rest', {}))
