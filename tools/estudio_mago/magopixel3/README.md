# MAGOPIXEL 3.0: fábrica autônoma de conteúdo viral

Um sistema novo, ao lado do que já existia. Os motores 7 (podcast) e 8 (Portal), a War Room e os vídeos antigos não foram alterados.
Os ganchos opcionais dos motores foram conferidos pixel a pixel e os vídeos antigos saem idênticos (0 pixels diferentes).

## 1. Auditoria (fase 1)

| Área | O que existia | O que o 3.0 faz |
|---|---|---|
| Ideias | War Room (5 agentes, consenso) | 5 agentes novos com papéis de produção, rubrica 25/20/20/15/10/10, veto do Quality Analyst e no máximo 2 revisões |
| Roteiro | Escrito à mão em `.py` | JSON com blocos hook → desenvolvimento → progressão → clímax → recompensa, validação e análise de retenção **antes** de gravar |
| Animação | Um módulo de efeitos (`fx_*.py`) escrito à mão por vídeo | `podcast/fx_storyboard.py`: efeitos e sons da casa acionados por um storyboard JSON, cronometrados pela fala dublada real |
| Biblioteca | Personagens espalhados em scripts | `nucleo.biblioteca()` **deriva** personagens, trilhas, mundos e efeitos do código; nada é mantido à mão |
| Produção | Comandos manuais | `fabrica.py`: fila, etapas, tentativas, tempo máximo, trava de execução única, checagem de disco e logs |
| QA | Conferência de fala na dublagem e loudness | `qa.py`: resolução, codec, fps, duração e Content ID, sincronia, decodificação integral, telas pretas, loudness e pico, trechos parados, silêncio, fala reconhecida × roteiro |
| Métricas | Nenhuma real | `analytics.py` com importação de CSV; padrões só com 5 vídeos ou mais |
| Testes A/B | Nenhum | `lab.py`: exige hipótese e mínimo de views, e só declara vencedor com p < 0,05 |
| Painel | VIRAL WAR ROOM | **MAGOPIXEL STUDIO** (`studio.py` / `studio_server.py`), com 6 abas e só dados reais |

## 2. Fluxo

```
pesquisa (VS, com fontes) → ideias (VS) → avaliação dos 5 → consenso.py ──(revisar, até 2×)──┐
                                                         └─ aprovadas → enfileirar → P3-NNN
P3-NNN: roteiro (SM) → revisão (QA) → storyboard (AD + AU) → compilar → dublagem → render → QA técnico
        → revisão final (QA) → aguardando_aprovacao (HUMANO) → aprovado
```

Os papéis de cada agente:
- **VS** (Viral Strategist): pesquisa e propõe as ideias.
- **SM** (Storytelling Master): escreve o roteiro.
- **AD** (Animation Director): faz os eventos visuais do storyboard.
- **AU** (Audio & Sound Design Master): faz os sons e silêncios do storyboard.
- **QA** (Viral Quality Analyst): revisa roteiro e vídeo e tem veto.

Os agentes estão em `.claude/agents/mp3-*.md`, o protocolo e os formatos em `PROTOCOLO.md`, e a orquestração na skill `/magopixel-studio`.

## 3. Como usar

```bash
cd tools/estudio_mago/magopixel3
python3 fabrica.py ciclo-novo "pedido"     # depois: /magopixel-studio conduz os agentes
python3 fabrica.py consenso C001
python3 fabrica.py enfileirar C001
python3 fabrica.py rodar                   # máquina: compilar, dublar, renderizar, QA
python3 fabrica.py status
python3 fabrica.py aprovar P3-001          # decisão humana
python3 studio.py                          # painel estático: dados/studio.html
python3 studio_server.py 8765              # painel com botões reais (127.0.0.1)
python3 analytics.py importar metricas.csv
python3 -m unittest discover -s tests      # 37 testes
```

O vídeo final de cada trabalho fica em `<pasta_midia>/P3-NNN/P3-NNN.mp4`. Os relatórios ficam em `dados/relatorios/`.

## 4. Organização (`dados/`)

| Pasta | Conteúdo |
|---|---|
| `decisoes/CNNN/` | Contexto, pesquisa, ideias, rodadas, revisões e decisão final documentada |
| `roteiros/`, `storyboards/` | Entregas dos agentes, uma por vídeo |
| `fila/` | Estado e histórico completo de cada vídeo |
| `relatorios/` | Revisões do QA, QA técnico e quadros |
| `analytics/`, `experimentos/` | Somente dados reais importados |
| `logs/` | Um arquivo JSONL por dia |

## 5. Dependências externas (estado real)

| Integração | Estado | O que falta |
|---|---|---|
| YouTube Data API (publicação) | **Não configurada** | OAuth do dono do canal (escopo `youtube.upload`) e `google-api-python-client`. A publicação automática fica **desligada** por padrão |
| YouTube Analytics API | **Não configurada** | Mesmo OAuth (escopo `yt-analytics.readonly`). Até lá, use a importação de CSV |
| Anthropic API | **Não configurada** | Só é necessária para rodar os agentes sem uma sessão do Claude Code aberta |
| Rede do ambiente | youtube.com e support.google.com bloqueados | Por isso não há leitura direta de tendências do YouTube; a pesquisa usa fontes na web com data |

`python3 integracoes.py` mostra o estado atual. Nenhuma integração finge funcionar: `publicar()` recusa e explica o motivo.

## 6. Limites conhecidos

- O formato automático hoje é o **podcast do Mago com um convidado da biblioteca**. Outros formatos (Portal, por exemplo) ficam como `formato_futuro`.
- Os efeitos são os que estão na biblioteca. Um efeito novo entra como função `v_*` ou `s_*` em `fx_storyboard.py` e aparece sozinho na biblioteca.
- O desempenho previsto é **hipótese** até existirem métricas reais importadas.
