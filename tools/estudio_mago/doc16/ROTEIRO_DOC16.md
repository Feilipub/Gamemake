# Motor 9: DOCUMENTÁRIO 16:9 do Mago Pixel (1920x1080, vídeo longo)

O roteiro é um JSON escrito pelo Storytelling Master. O motor renderiza cada fala sobre uma **cena**, que pode ser:
- o **estúdio** (Mago e convidado à mesa, a mesma arte do podcast); ou
- um **mundo** em pixel art animado e em tela cheia. Nos mundos, o Mago narra numa bolha mágica no canto.

Várias falas seguidas com a mesma cena formam **uma tomada contínua**. A animação dessa cena (gelo crescendo, mar baixando etc.) progride ao longo de todas essas falas.

## Formato (`dados/roteiros/<ID>.json`)

```json
{"id":"DOC-001","formato":"doc16","titulo":"...","titulo_publicacao":"...","descricao":"...","fontes":["https://..."],
 "convidado":"mamute","trilha":"gelo","duracao_alvo_s":270,
 "falas":[
  {"quem":"M","texto":"fala dita (números POR EXTENSO)","legenda":"opcional, com algarismos",
   "emocao":"happy|wide|curious|serious|sad|mystic|scared|angry","gesto":"rest|point|hand|cast|chest|shrug|think|count|slap|clap|facepalm",
   "capitulo":"opcional: título de capítulo que ABRE nesta fala (vira cartela de 2 s)",
   "cena":{"tipo":"cidade","gelo_de":0.0,"gelo_ate":0.6},
   "card":"opcional: ≤ 5 palavras na tela",
   "numero":{"de":0,"ate":3000,"sufixo":" M DE GELO"},
   "pausa":0.0}
 ]}
```

- **`quem`**: `"M"` é o Mago. `"convidado"` é o MANECO, o mamute-lanoso da biblioteca. O MANECO só fala em cenas `estudio` ou nas cenas de mundo em que aparece (`estepe`).
- **`numero`**: contador grande que vai de `de` até `ate` durante a fala. Para anos, use `card`, porque o contador põe ponto de milhar.

## Cenas disponíveis

| tipo | o que mostra | parâmetros |
|---|---|---|
| `estudio` | Mago e MANECO à mesa do Podcast do Mago (16:9) | (nenhum) |
| `cidade` | Cidade moderna anoitecendo: neve, rio e telhados congelando, céu cinza | `gelo_de`, `gelo_ate` (0 a 1) |
| `orbita` | Sol, Terra na órbita: a órbita se alonga e o eixo balança (ciclos de Milankovitch) | `ciclo`: `"excentricidade"`, `"inclinacao"` ou `"precessao"` |
| `globo` | Terra girando, capa de gelo descendo do polo; com `albedo`, mostra raios de sol refletidos | `gelo_de`, `gelo_ate`, `albedo`: true/false |
| `geleira` | Muralha de gelo com régua de altura; opcionalmente um prédio real em escala verdadeira | `altura_m`; `predio_m` e `predio_nome` (só com fonte) |
| `mar` | Corte do litoral: o mar desce e expõe a costa; píer e barcos no seco | `metros` (ex.: 120) |
| `beringia` | Mapa estilizado de ÁSIA e AMÉRICA: a água baixa e surge a ponte de terra; humanos e mamutes atravessam | (nenhum) |
| `estepe` | Estepe gelada com manada de mamutes, neve e aurora | `maneco`: true (o MANECO em primeiro plano, falando) |
| `megafauna_br` | Brasil na era do gelo: preguiça-gigante e gliptodonte numa savana fria | (nenhum) |
| `floresta` | Floresta tropical recuando: a savana avança e sobram ilhas de mata | `recuo_de`, `recuo_ate` (0 a 1) |
| `linha_tempo` | Curva esquemática de temperatura (glaciações e interglaciais) com marcador andando | `marca`: `"passado"`, `"agora"` ou `"futuro"` |
| `titulo` | Cartela cinematográfica em tela cheia | `texto` |

## Regras do Storytelling Master

1. **Hook nos primeiros 5 s**: uma cena forte, como a cidade congelando, e uma frase que crie uma pergunta.
2. **Estrutura**: abertura → como começa → a última vez → como seria hoje no mundo e no **Brasil** → sobreviveríamos? → reviravolta final → convite a comentar e se inscrever.
3. **Ritmo da cena**: troque de cena a cada 2–4 falas e alterne mundo e estúdio, com o MANECO como "testemunha ocular".
4. **Tamanho**: falas de até ~25 palavras. Total de 45 a 70 falas, para durar 4 a 5 min na voz (cerca de 14,5 caracteres por segundo).
5. **Fatos**:
   - Todo fato precisa estar na pesquisa (`dados/research/eragelo_pesquisa.json`), com fonte.
   - Se a pesquisa classifica algo como hipótese, a fala diz "cientistas acham", "uma hipótese é".
   - Números falados vão **por extenso**.
