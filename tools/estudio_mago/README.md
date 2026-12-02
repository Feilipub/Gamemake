# Estúdio do Mago: repositório de animação e dublagem

O sistema que produz o **Podcast do Mago** e os cortes "Entrevistas Impossíveis" para YouTube e TikTok.
Tudo roda **em CPU, de graça**, com modelos de código aberto. Nenhuma voz ou rosto de pessoa real é usado.

## Visão geral (motor 4.0)

```
roteiro (podcast/corte4_*.py)
   │
   ├─► dublagem.py ──► vozes expressivas (Chatterbox Multilingual, PT-BR)
   │                   conferidas por reconhecimento de voz (faster-whisper), com até 4 tentativas
   │                   ──► dub_x/cache/*.npy + conversa.wav + timeline.json (falas, tempos, risadas, reações)
   │
   ├─► elenco/*.png + elenco/*.json ──► rig.py  (retrato ilustrado → personagem vivo em pixel art)
   │
   └─► corte4.py ──► vídeo vertical 1080x1920 com gancho, câmeras, legendas, fotos reais, figurinhas, CTA e loop
```

### 1. Arte: `ai/char_gen.py` e `ai/repaint.py`
- **Modelo:** LCM Dreamshaper v7 (difusão rápida, cerca de 45 s por imagem em CPU).
- **`repaint.py` (img2img):** é o segredo da consistência. Ele usa o boneco antigo do estúdio como **esboço** e a IA
  repinta por cima com detalhe profissional, mas mantendo a forma e a identidade (força 0,6).
  Funciona até para animais, que o texto sozinho não acerta.
- Todo personagem é gerado no mesmo estúdio (escuro, neon roxo e rosa), então os planos combinam entre si.

### 2. Rig: `podcast/rig.py`
A partir de **um único retrato**, o rig anima o personagem:

| Movimento | Como funciona |
|---|---|
| Boca | **Queixo que desce** (a barba ou o bico desce e abre uma fresta escura), na medida do volume real da voz |
| Piscar | A pálpebra é pintada com a cor da pele, com piscadas duplas de vez em quando |
| Respiração | O corpo sobe e desce num ciclo de 3,6 s |
| Cabeça | Leve balanço, aceno quando escuta, sacudida quando ri, inclinação quando se empolga |
| Luz | Pontos de luz (neon e vela) pulsando sobre o personagem |
| Poeira | Partículas brilhando no ar |

A animação acontece na imagem em alta resolução, e **cada quadro é pixelizado com a paleta fixa do personagem**
(270x338 pixels de arte, ampliados 4 vezes ou 5 vezes no close). Assim o movimento fica "preso" na grade de pixels, como em pixel art feita à mão.

#### Como cadastrar um personagem novo
1. Gere ou repinte o retrato (512x640) e salve em `podcast/elenco/<nome>.png`.
2. Crie `podcast/elenco/<nome>.json` com as coordenadas na imagem 512x640:
```json
{"img": "nome.png",
 "frame": [x0, y0, x1, y1],
 "eyes": [[x, y, raio_x, raio_y]],
 "mouth": [x, y, largura, altura],
 "jaw": 0.55,
 "head": [x0, y0, x1, y1],
 "neck": y,
 "lights": [[x, y, raio, "#cor"]]}
```
- `frame` é opcional e reenquadra (dá zoom).
- `eyes` pode ser uma lista vazia, por exemplo para quem usa óculos escuros.
- `jaw` é quanto o queixo desce.

### 3. Dublagem: `podcast/dublagem.py`
- **Chatterbox Multilingual** (Resemble AI, **licença MIT**), em português, com controle de emoção.
  A variação de entonação medida foi de **5,5 a 7,7 semitons**, contra 2,6 da voz antiga (Kokoro), que soava monótona.
- Cada personagem clona uma **referência sintética** da pasta `tts/refs/` (gerada por TTS, nunca de uma pessoa real).
- **Controle de qualidade automático:** cada fala é transcrita. Se as palavras não batem, ela é refeita com outra
  semente e com a emoção um pouco mais calma, e fica a melhor tentativa.
- A emoção do roteiro (`wide`, `happy`, `serious`...) vira intensidade de interpretação.
- O áudio gerado leva a marca d'água inaudível do Chatterbox (uso responsável de IA).

### 4. Vídeo: `podcast/corte4.py`
Herda tudo do motor 3.0, que é focado em retenção e inscritos:
- quadro 0 já com gancho e legenda;
- sem tempo morto;
- final em loop;
- série numerada;
- chamada para seguir específica;
- aviso do próximo convidado.

E acrescenta:
- **câmeras individuais**, como em podcast real: plano aberto e close 5x de quem fala, contraplano de reação nas falas longas e tela dividida nas risadas;
- tremor de impacto;
- figurinhas de reação ("?!", "KKKK");
- fotos reais com brilho passando;
- legenda palavra a palavra com números em destaque.


## Motor 5.0: animação solta (`podcast/rig2.py` + `podcast/corte5.py`)
- **Boneco de recorte em camadas:** o mapa de profundidade (Depth Anything V2) separa o personagem do cenário.
  - O fundo é limpo (o personagem é apagado e o buraco preenchido).
  - Corpo, cabeça e ponta do chapéu ou crista viram camadas, e a mesa fica na frente.
  - Cada camada gira e se move sozinha, então dá para fazer movimentos grandes sem entortar o cenário.
- **Molas físicas (massa-mola-amortecedor):** dão atraso, exagero e acomodação, que é o que deixa o movimento solto.
  - **Batidas da fala:** a cabeça marca as sílabas fortes, detectadas pela subida do volume da voz.
  - **Emoção:** a cabeça inclina na curiosidade e na pergunta do outro, baixa na tristeza, e o corpo se assusta e se ergue na surpresa.
  - **Quem escuta:** acena e reage.
  - **Movimento secundário:** a ponta do chapéu ou a crista balança atrasada.
  - **Risada:** o corpo pula e achata (squash).
- **Câmera:** zoom suave na imagem em alta antes de pixelizar, empurrão em cada corte e chicote (whip-pan) entre planos.
- **Personagem novo:** além do rig antigo, informe `neck`, `hip`, `tip_y`, `desk_y` e `seed`, e gere `<nome>_depth.npy` com o Depth Anything.


## Motor 6.0: animação 3D no Blender (`blender/`)
Personagens 3D estilizados, com esqueleto, animados em **todos os quadros** (24 fps) e renderizados com Eevee (luz, sombra, bloom do neon e profundidade de campo).
- `base3d.py`: materiais, estúdio 3D (parede acústica, neon, mesa, microfone, poções), luzes de cinema e câmera.
- `mago3d.py` e `flamingo3d.py`: modelam cada personagem e o esqueleto. Os dois usam os mesmos nomes de ossos (cabeça, mandíbula, pálpebras, sobrancelhas, braços, ponta do chapéu ou crista).
- `canais.py`: transforma dublagem e roteiro em curvas de animação por osso, com física de molas:
  - boca pelo volume da voz;
  - cabeça marcando as sílabas fortes;
  - sobrancelhas na ênfase;
  - piscadas naturais;
  - respiração;
  - gestos do roteiro (apontar, abrir os braços, dar de ombros, mão no peito);
  - quem escuta vira e acena;
  - a ponta do chapéu atrasa (movimento secundário);
  - a risada sacode.
- `animar.py`: aplica as curvas ao esqueleto (keyframe em cada quadro), cuida da câmera (empurrão, close e leve câmera na mão) e renderiza só os quadros em que o personagem está no ar.
- `podcast/corte6.py`: planeja os planos e monta o Short (legendas, gancho, fotos, figurinhas, CTA, loop e áudio).

```bash
python3 podcast/corte6.py corte6_gta6 plan          # quais quadros de cada personagem
python3 blender/canais.py corte6_gta6 M blender/ch_M.json; python3 blender/canais.py corte6_gta6 Y blender/ch_Y.json
blender/render_all.sh                               # cerca de 15 s por quadro em CPU (4 núcleos)
python3 podcast/corte6.py corte6_gta6               # vídeo final
```

## Motor 7.0: acabamento de pós-produção (`podcast/motor7.py` + `podcast/sons.py`)
Usa os mesmos roteiros (`corte3_*.py`), a mesma dublagem e os mesmos personagens. Só muda o acabamento.
```bash
python3 podcast/motor7.py corte3_preguica            # vídeo final -> m7_preguica.mp4
python3 podcast/motor7.py corte3_preguica test 0.2 5.7 10.2   # quadros de teste
python3 podcast/motor7.py corte3_preguica audio      # só a mixagem (imprime o QA de áudio)
python3 podcast/sons.py vitrine                      # ouve todos os efeitos da identidade sonora
```
**Imagem**
- Boca guiada pelo envelope da voz, com ataque e soltura, adiantada 1 quadro e com histerese.
  - Mínimo de 2 quadros em cada abertura, então acabou o tremido de 1 quadro.
  - A boca troca de forma cerca de 6 vezes por segundo, no ritmo das sílabas.
- Profundidade por parallax: personagens e mesa numa camada, parede e cenário em outra, que se move menos. Há também um travelling lateral lento.
- Desfoque de fundo nos closes.
- Whip-pan com motion blur direcional quando a câmera muda de quem fala.
- Tremor de impacto com ruído suave que decai.
- Bloom nos neons.
- Correção de cor leve.
- Estouro de partículas em pixel quando a foto real entra.
- Traços de impacto nas figurinhas.
- O nome do personagem entra deslizando.

**Som** (`sons.py`: identidade sonora 100% sintetizada, em lá maior pentatônica)
- Motivo do Mago (harpa A-C#-E-A + sino) no quadro 0.
- Whoosh com filtro varrendo e posição andando no estéreo, com o pico exatamente no corte.
- Swell que termina no quadro da revelação, seguido de obturador, impacto em 3 camadas e brilho.
- Pops afinados nas figurinhas.
- Tique quando o nome do personagem entra.
- Ar do estúdio com zumbido de neon que cai junto com a piscada do neon na tela.
- Mesma "sala" (reverb) para todos os efeitos.

**Mixagem**
- Voz com deesser, corte de embolado, presença e compressão suave.
- Mago levemente à esquerda e convidado à direita, como na tela.
- Música:
  - duas trilhas licenciadas (`MUSIC` e `MUSIC2`), com a troca escondida na pausa antes da primeira revelação;
  - crescendo ao longo do vídeo;
  - filtro abafado nas perguntas;
  - pausa estratégica antes de cada foto;
  - ducking por envelope (15 ms / 350 ms) e recorte de médios enquanto alguém fala;
  - ganho automático que deixa a música 14 dB abaixo da voz.
- Master com limitador e loudness em 2 passagens: -14 LUFS, pico -1,5 dBTP.
- QA: `qa_m7.py` transcreve a mixagem final (com música e efeitos) e compara com o roteiro.

## Como rodar
```bash
# 1) dublagem (ambiente com torch + chatterbox)
cbenv/bin/python podcast/dublagem.py corte4_gta6
# 2) vídeo
python3 podcast/corte5.py corte4_gta6            # motor 5.0 (teste de quadros: ... test 0 5 10)
```

## Dependências e dados (não versionados)
| Item | Onde |
|---|---|
| `torch`, `chatterbox-tts`, `faster-whisper`, `num2words` | ambiente `cbenv` |
| Pesos do Chatterbox multilíngue e LCM Dreamshaper | cache do Hugging Face (`ai/hf`) |
| Fontes Bebas Neue e DejaVu | sistema |
| Trilhas (Mixkit, licença livre) e efeitos sonoros | `music_lib/`, `sfx/` |
| Fotos reais (Openverse: CC0, domínio público, CC BY e CC BY-SA, com crédito automático) | `media/` |

## Regras de conteúdo
- Fatos conferidos em fontes, e o que for estimativa é dito como estimativa.
- Sem imagens, logos ou trilhas de terceiros com direitos autorais (exemplo: GTA 6 usa só infográficos próprios e fotos reais de Miami).
- Sem clonar voz ou rosto de pessoas reais.
