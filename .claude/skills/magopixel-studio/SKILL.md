---
name: magopixel-studio
description: "MAGOPIXEL 3.0 — fábrica autônoma de Shorts do Mago Pixel: 5 agentes (Viral Strategist, Storytelling Master, Animation Director, Audio Master, Quality Analyst) pesquisam, debatem por rubrica até consenso ≥ 80, escrevem roteiro e storyboard; a fábrica dubla, renderiza e faz QA; o vídeo para aguardando aprovação humana. Use para produzir novos vídeos do ciclo 3.0, ver o painel MAGOPIXEL STUDIO, importar métricas ou aprovar/rejeitar vídeos."
argument-hint: "[pedido do ciclo] | painel | status | metricas <arquivo.csv> | aprovar P3-NNN | rejeitar P3-NNN motivo"
user-invocable: true
allowed-tools: Read, Glob, Grep, Agent, Bash(python3 tools/estudio_mago/magopixel3/*), Bash(python3 -m unittest discover -s tools/estudio_mago/magopixel3/tests*), Bash(ffmpeg *)
---
# MAGOPIXEL STUDIO: orquestração do ciclo 3.0

Pasta: `tools/estudio_mago/magopixel3/`. Protocolo dos agentes: `PROTOCOLO.md`. Configuração: `config.json`.

Os agentes são `mp3-viral-strategist` (VS, chave `estrategista`), `mp3-storytelling-master` (SM, `narrativa`), `mp3-animation-director` (AD, `animacao`), `mp3-audio-master` (AU, `audio`) e `mp3-quality-analyst` (QA, `analista`).

Se um tipo de agente ainda não carregou na sessão, use `general-purpose` com o pedido *"Leia .claude/agents/<arquivo>.md e assuma esse papel."*

Todos os comandos rodam a partir de `tools/estudio_mago/magopixel3/`.

## Atalhos

- **`painel`**: `python3 studio.py`, que gera `dados/studio.html` e informa o caminho.
- **`status`**: `python3 fabrica.py status`.
- **`metricas <csv>`**: `python3 analytics.py importar <csv>`, depois `python3 studio.py`.
- **Correção de motor:** `python3 fabrica.py refazer P3-NNN "motivo"` recompila e renderiza de novo com o mesmo roteiro e storyboard (o vídeo passa pelo QA e pela revisão final de novo). Use só para bug de motor/compilador, nunca para pular revisão.
- **`aprovar` / `rejeitar`**: são decisões do **usuário**. Rode `python3 fabrica.py aprovar|rejeitar ...` só quando ele pedir com essas palavras.

## Ciclo completo

1. **Abrir o ciclo.** Rode `python3 fabrica.py ciclo-novo "<pedido>"`, que devolve `CNNN` e grava `dados/decisoes/CNNN/contexto.json`.
2. **Pesquisa e ideias.** Chame o VS com o caminho do contexto e de `pesquisa.json`; depois, de novo, com o caminho de `ideias.json`. Também dá para pedir os dois arquivos numa chamada.
3. **Rodada 1.** Chame os 5 agentes **em paralelo**, cada um gravando `rodada1_<chave>.json`. Nenhum deles lê os votos dos outros na mesma rodada.
4. **Consenso.** Rode `python3 fabrica.py consenso CNNN`.
   - Se houver ideias em `revisar` e o número de rodadas for menor que `rodadas_maximas_de_revisao`, o VS e o SM gravam `revisao<N>.json`, respondendo aos `pontos_fracos` registrados em `decisao.json`.
   - Em seguida os 5 agentes avaliam de novo as ideias revistas (`rodada<N+1>_<chave>.json`) e o consenso roda outra vez.
   - Depois do limite, a decisão é final e cada motivo fica documentado.
5. **Enfileirar.** Rode `python3 fabrica.py enfileirar CNNN`, que cria um trabalho `P3-NNN` por ideia selecionada.
6. **Produzir cada trabalho.** Trabalhos diferentes podem andar em paralelo nas etapas de agente.
   - **Roteiro:** o SM grava `dados/roteiros/P3-NNN.json` a partir da ideia, que está em `ideias.json` com as revisões.
   - **Validação:** rode `python3 fabrica.py rodar`, que valida o roteiro. Se houver erro, o SM corrige.
   - **Revisão do roteiro:** o QA grava `dados/relatorios/P3-NNN_revisao_roteiro.json`. Entregue a ele a análise de retenção, que está em `dados/fila/P3-NNN.json` → `retencao_estimada`.
   - **Storyboard:** rode `python3 fabrica.py rodar` de novo. Depois o AD grava `eventos` e `camera`, e o AU completa `sons` e `silencios` no mesmo `dados/storyboards/P3-NNN.json`. O AD grava primeiro e o AU lê e acrescenta.
7. **Máquina.** Rode `python3 fabrica.py rodar` em segundo plano. Ele compila, dubla (Chatterbox com conferência por reconhecimento de voz), renderiza e roda o QA técnico.
   - Há um render por vez, com tempo máximo e tentativas limitadas.
   - Se um trabalho falhar, o erro fica em `dados/fila/P3-NNN.json`. Mostre o erro e não esconda.
8. **Revisão final.** Extraia 6 quadros com `ffmpeg` para `dados/relatorios/P3-NNN_quadros/`. O QA lê esses quadros, o `P3-NNN_qa.json` e o roteiro, e grava `P3-NNN_revisao_final.json`.
   - Se pedir revisão, volte à etapa indicada.
   - Ao aprovar, rode `python3 fabrica.py rodar`; o trabalho vai para `aguardando_aprovacao`.
9. **Painel e relatório.**
   - Rode `python3 studio.py` e informe o painel.
   - Liste os vídeos e o caminho de cada `.mp4`.
   - Liste o que **não** foi avaliado (por exemplo, métricas reais) e as integrações não configuradas.
   - Termine perguntando ao usuário quais vídeos ele aprova.

## Regras

- **Publicação automática fica desligada.** Nada é publicado; o usuário aprova e posta.
- **Nunca preencha um arquivo de agente por ele.** Se um agente falhar, chame-o de novo (no máximo 2 vezes). Se ainda faltar, o consenso marca NÃO AVALIADA. Registre isso e siga com o que existe.
- **Não invente métricas nem resultados.** A seção de desempenho fica "sem dados" até haver CSV importado.
- **Rode os testes depois de mudar código:** `python3 -m unittest discover -s tools/estudio_mago/magopixel3/tests`.
