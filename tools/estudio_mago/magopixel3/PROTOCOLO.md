# MAGOPIXEL 3.0: protocolo dos 5 agentes

Este é o protocolo comum dos 5 agentes:

| Sigla | Chave | Agente |
|---|---|---|
| VS | `estrategista` | Viral Strategist |
| SM | `narrativa` | Storytelling Master |
| AD | `animacao` | Animation Director |
| AU | `audio` | Audio & Sound Design Master |
| QA | `analista` | Viral Quality Analyst |

O orquestrador é a skill `/magopixel-studio`. Em cada chamada ele informa três coisas: a **fase**, o **caminho do `contexto.json`** do ciclo e o **caminho exato** do arquivo que você deve escrever.

O motor (`consenso.py`, `fabrica.py`) **não opina**: ele aplica as regras de `config.json` e documenta a decisão. O pensamento é de vocês.

## Regras que valem para todos

1. **Não invente dados.** Isso inclui números de views, retenção, "viralizou", datas e estatísticas.
   - Todo fato que for para o vídeo precisa de uma fonte conferível (URL) em `fontes`.
   - Sem métricas reais importadas, desempenho é **hipótese** e deve ser chamado assim.
2. **Classifique cada achado de pesquisa** como `confirmada`, `hipotese` ou `experimental`:
   - `confirmada`: fonte com data mostrando que o assunto está em alta **agora**.
   - `hipotese`: raciocínio plausível, sem medição.
   - `experimental`: aposta deliberada para aprender.
3. **Seja independente.** Não copie notas de outro agente. Notas iguais em tudo são sinalizadas.
   - Justificativas genéricas ("boa ideia", "concordo") anulam o voto.
4. **Use só o que a fábrica produz.** A biblioteca é derivada do código e vem no `contexto.json` (`biblioteca`): personagens, trilhas, efeitos visuais e efeitos sonoros.
   - O formato automático é o **podcast do Mago** (Mago entrevista um convidado da biblioteca).
   - Ideias que exigem outro formato vão para `formato_futuro` e **não** entram no ciclo.
5. **Nada de terceiros protegido.** Nada de personagens, músicas ou gameplay de jogos e filmes. Nada de voz ou rosto de pessoa real. Toda música e todo som é original da casa.
6. **Escreva só o arquivo pedido**, em JSON UTF-8 válido. Não edite arquivos de outro agente.

## Fase 1: pesquisa (só o VS)

Arquivo `pesquisa.json`:

```json
{"feita_em":"AAAA-MM-DD","achados":[{"tema":"...","classe":"confirmada|hipotese|experimental","evidencia":"o que a fonte diz","fontes":["https://..."],"data_da_fonte":"AAAA-MM-DD","por_que_agora":"...","risco":"..."}],"observacoes":"o que não deu para medir"}
```

## Fase 2: ideias (só o VS)

Arquivo `ideias.json`. O VS propõe a quantidade `ideias_por_pesquisa` do contexto.

```json
{"ideias":[{"id":"I1","titulo":"...","tema":"...","convidado":"<chave da biblioteca>","gancho_2s":"frase que prende em 2 s","promessa":"o que o espectador ganha","reviravolta":"...","final":"...","por_que_compartilha":"...","achado_base":"tema da pesquisa","classe":"confirmada|hipotese|experimental","fontes":["https://..."],"riscos":["..."]}]}
```

## Fase 3: avaliação (os 5 agentes, cada um sozinho)

Arquivo `rodada<N>_<chave>.json`. O VS também avalia, mas **a nota do autor não entra na média**.

```json
{"agente":"<chave>","rodada":N,"avaliacoes":[{"ideia":"I1","notas":{"viralizacao":0-25,"gancho":0-20,"retencao":0-20,"originalidade":0-15,"execucao":0-10,"compartilhamento":0-10},"voto":"aprovo|rejeito","justificativa":"≥ 40 caracteres, específica da ideia","pontos_fracos":["..."],"sugestoes":["..."]}]}
```

**Regras de aprovação.** Uma ideia é aprovada quando todas as condições abaixo valem:
- média dos 4 não-autores ≥ 80;
- pelo menos 75% de votos "aprovo";
- nenhum veto (nota < 60 com "rejeito");
- desvio ≤ 12;
- o QA não rejeitou: o voto "rejeito" do QA é **veto de qualidade**.

**Revisões.** No máximo 2 rodadas de revisão; depois disso, decisão final. Discordar é permitido e registrado.

## Fase 4: revisão (VS + SM, juntos num arquivo)

Arquivo `revisao<N>.json`. Use `retirada: true` para abandonar a ideia.

```json
{"revisoes":[{"ideia":"I2","mudancas":"o que mudou","resposta_pontos_fracos":"resposta a cada crítica","nova_versao":{"titulo":"...","gancho_2s":"..."},"retirada":false}]}
```

## Fase 5: produção (por vídeo, `P3-NNN`)

### Roteiro (SM): `dados/roteiros/P3-NNN.json`

O esquema está em `roteiro.py`. Pontos obrigatórios:
- `formato`: `"podcast"`.
- `convidado`: uma chave da biblioteca.
- `trilha`: uma das trilhas da biblioteca.
- `gancho_tela`: exatamente 2 linhas curtas.
- `falas`: lista de objetos.

Cada item de `falas` tem estes campos:

| Campo | Valores |
|---|---|
| `quem` | `"M"` ou `"convidado"` |
| `texto` | O que é **falado**. Números por extenso. |
| `legenda` | Opcional, pode ter algarismos. |
| `emocao` | `happy`, `wide`, `curious`, `serious`, `sad`, `mystic`, `scared` ou `angry` |
| `gesto` | `rest`, `point`, `hand`, `cast`, `chest`, `shrug`, `think`, `count`, `slap`, `clap` ou `facepalm` |
| `bloco` | `hook`, `desenvolvimento`, `progressao`, `climax` ou `recompensa`, em ordem |
| `pausa` | Opcional. |
| `risada` | Opcional: `"M"` ou `"both"`. |

Campos de topo também obrigatórios: `proximo` (próximo convidado), `titulo_publicacao`, `descricao` e `fontes` (URLs).

Regras de forma:
- **A primeira fala é o hook:** ≤ 14 palavras, prende antes de 2 s.
- Falas de até ~20 palavras. Alterne vozes.
- Clímax antes de 80% do vídeo. Termine com pergunta ou convite a comentar.
- Alvo de **35–50 s**. Passar de 60 s arrisca bloqueio por Content ID.
- O personagem fala em 1ª pessoa, com humor, e todo fato é verdadeiro e tem fonte.
- **Fotos:** deixe `fotos` vazio, a menos que o orquestrador forneça IDs da NASA já conferidos.

### Revisão do roteiro (QA): `dados/relatorios/P3-NNN_revisao_roteiro.json`

```json
{"veredito":"aprovado|revisar","rodada":1,"motivo":"...","itens":[{"criterio":"hook 0–2s|ritmo|clareza|fatos|final|...","ok":true,"nota":"..."}]}
```

### Storyboard (AD + AU): `dados/storyboards/P3-NNN.json`

O AD escreve `eventos` e `camera`; o AU escreve `sons` e `silencios`. O índice `fala` é a posição em `falas`, começando em 0. Use **só** efeitos de `biblioteca.efeitos_visuais` e `biblioteca.efeitos_sonoros`.

```json
{"camera":{"CAM_DY":10},
 "eventos":[{"fala":0,"efeito":"zoom","ancora":"inicio|fim","offset":0.0,"dur":0.6,"params":{"forca":0.12},"motivo":"..."}],
 "sons":[{"fala":0,"som":"whoosh","ancora":"inicio","offset":0.0,"vol":0.06,"params":{},"motivo":"..."}],
 "silencios":[{"fala":5,"antes":0.6,"motivo":"respiro antes da revelação"}]}
```

Parâmetros úteis de cada efeito:

| Efeito | Parâmetros |
|---|---|
| `card` | `texto`, `posicao` (`topo` ou `base`), `cor` RGB, `tamanho` |
| `contador` | `de`, `ate`, `casas`, `sufixo`, `cor`, `tamanho`, `y` |
| `holofote` | `intensidade`, `raio` |
| `tremor` | `forca` |
| `flash` | `cor` |
| `meteoro` | `trajeto` [x0, y0, x1, y1] |
| `particulas` | `semente` |
| `neve` | `cor` |
| `brilho` | `raio`, `cor`, `dy` |
| `tinta` | `cor`, `intensidade` |

Regras de legibilidade (aprendidas na revisão final do P3-001):
- `card` com `tamanho` entre 80 e 96 — a biblioteca impõe mínimo de 80 (abaixo disso o texto fica com ~2 mm no celular).
- Prefira `posicao: "base"`; no "topo", cards grandes cobrem olhos e boca do convidado.
- Um card **não repete a legenda** do mesmo instante: ele acrescenta (o número, o nome, a virada).
- Mínimo de ~1,8 s na tela por card de até 4 palavras.

Regras de ritmo:
- Pelo menos um acontecimento visual **a cada 3 s**: os blocos estáticos de 3 s ou mais são medidos no QA.
- Som sempre **a serviço** da fala: volume de 0,03 a 0,12 (escala do mixer; 0,06 é um whoosh normal) e nada encobrindo a voz.
- A trilha abaixa nos `silencios`.

### Revisão final (QA): `dados/relatorios/P3-NNN_revisao_final.json`

Escrita depois de ler `P3-NNN_qa.json` (técnico, retenção medida, fala reconhecida) e os quadros extraídos.

```json
{"veredito":"aprovado|revisar","rodada":1,"motivo":"...","voltar_para":"storyboard|roteiro","notas_rubrica":{...},"previsao":"hipótese de desempenho, sem número inventado"}
```
