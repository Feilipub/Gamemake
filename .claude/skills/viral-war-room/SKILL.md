---
name: viral-war-room
description: "Reunião da equipe de viralização do Mago Pixel: 5 agentes propõem ideias de Shorts, avaliam as dos outros, levantam objeções, revisam, votam e chegam a consenso; gera relatório e o painel VIRAL WAR ROOM. Use quando pedirem os próximos vídeos, planejamento de Shorts virais, ou para registrar métricas reais e recalibrar a equipe."
argument-hint: "[pedido do planejamento] | metricas <arquivo.csv> | calibrar | painel"
user-invocable: true
allowed-tools: Read, Glob, Grep, Agent, Bash(python3 tools/estudio_mago/war_room/war_room.py *), Bash(python3 -m unittest discover -s tools/estudio_mago/war_room/tests*)
---
# VIRAL WAR ROOM

Esta reunião é conduzida por cinco agentes reais, cada um com o próprio arquivo em `.claude/agents/`:

| Chave | Sigla | Agente | Arquivo |
|---|---|---|---|
| `trend` | TH | Viral Trend Hunter | `viral-trend-hunter` |
| `retencao` | PR | Psychology & Retention Expert | `viral-retention-psychologist` |
| `algoritmo` | AL | YouTube Algorithm Specialist | `viral-algorithm-specialist` |
| `criativo` | CD | Viral Content Creative Director | `viral-creative-director` |
| `concorrencia` | CI | Competitive Intelligence Analyst | `viral-competitive-analyst` |

O motor `tools/estudio_mago/war_room/war_room.py` não tem opinião sobre as ideias. Ele faz quatro coisas:
- valida os arquivos de cada fase;
- aplica as regras de integridade:
  - o autor não vota na própria ideia;
  - justificativa genérica invalida o voto;
  - notas copiadas são sinalizadas;
  - originalidade é limitada quando a ideia repete o catálogo;
- calcula o consenso;
- grava a memória, o relatório e o painel.

Você, o orquestrador, **não opina** sobre as ideias. Você só conduz as fases e repassa os arquivos.

## Comandos rápidos (sem reunião)

| Pedido | Comando |
|---|---|
| `metricas <csv>` | `python3 tools/estudio_mago/war_room/war_room.py metricas <csv>` |
| `calibrar` | `python3 tools/estudio_mago/war_room/war_room.py calibrar` |
| `painel` | `python3 tools/estudio_mago/war_room/war_room.py painel` |

- **`metricas`:** o CSV traz uma linha por vídeo publicado, com estas colunas: `video_id, proposta, publicado_em, views_1h, views_24h, views_7d, retencao_pct, viewed_vs_swiped_pct, compartilhamentos, comentarios, inscritos`. Na coluna `proposta` vai o ID registrado na reunião, por exemplo `R001:TH-1`.
- **`calibrar`:** compara as previsões com os resultados reais e grava as lições na memória. Abaixo de 5 vídeos com métrica, o motor se recusa a tirar lições, e isso está correto.
- **Regra para os três comandos:** nunca escreva números de métricas que o usuário não forneceu.

## Reunião (fluxo obrigatório)

**Como chamar cada agente:** use `subagent_type` igual ao nome do arquivo, por exemplo `viral-trend-hunter`. Se o tipo não aparecer na lista de agentes da sessão (agentes criados depois do início da sessão só carregam na sessão seguinte), use `general-purpose` com o prompt `Leia .claude/agents/<arquivo>.md e assuma integralmente esse papel e essas regras.` seguido da fase.

**Em todas as fases, o prompt de cada agente diz:** a fase, o caminho de `contexto.json`, os caminhos dos arquivos que ele deve ler e o caminho exato do arquivo que ele deve escrever. Não passe ao agente o seu resumo do que os outros acharam: ele lê os arquivos.

**Fases que rodam em paralelo:** dentro de cada fase, os 5 agentes são independentes. Chame os 5 `Agent` na mesma mensagem e espere todos antes da fase seguinte. Se algum falhar ou ficar bloqueado, informe isso na hora e repita só esse agente.

0. **Abrir:** `python3 tools/estudio_mago/war_room/war_room.py nova "<pedido>"` imprime o ID (`RNNN`). A pasta é `tools/estudio_mago/war_room/dados/reunioes/RNNN/`.
1. **Propostas:** cada agente lê `contexto.json` e escreve `r1_propostas_<chave>.json` com 2 ideias, fazendo a pesquisa da sua especialidade.
2. **Avaliação cruzada:** cada agente lê os 5 `r1_propostas_*.json` e escreve `r2_avaliacoes_<chave>.json`, com notas, justificativa e objeções para cada ideia que não é dele.
3. **Revisão:** cada agente lê as avaliações das **próprias** ideias e escreve `r3_revisoes_<chave>.json`. Nesse arquivo ele aceita ou rebate cada objeção, melhora a ideia ou a retira.
4. **Voto final:** cada agente lê as propostas, as avaliações e as revisões, e escreve `r4_votos_<chave>.json`, votando na **versão revisada**.
5. **Validar:** rode `war_room.py validar RNNN`. Se houver erro, devolva ao agente que errou, com a mensagem exata, para corrigir o arquivo dele.
6. **Consenso:** rode `war_room.py consenso RNNN`.
   - Se o resultado tiver `"nova_rodada": true`, faça uma **nova rodada só com as ideias disputadas**:
     - os autores revisam, gravando `r3_revisoes_rodada2_<chave>.json`;
     - todos votam de novo, gravando `r4_votos_rodada2_<chave>.json`;
     - na rodada seguinte, o sufixo é `rodada3`.
   - Repita até ter 5 aprovadas, não sobrar disputa, ou chegar a 3 rodadas.
   - Se mesmo assim faltarem aprovadas, **não force**: o relatório mostra menos de 5, e isso é um resultado válido.
7. **Relatório e painel:** rode `war_room.py relatorio RNNN` e `war_room.py painel`. Leia `relatorio.md` e apresente ao usuário:
   - as ideias;
   - as discordâncias reais;
   - a tabela de votos;
   - o consenso;
   - os vídeos aprovados, com gancho, roteiro, duração, áudio, título e descrição.

   Diga sempre que as notas são estimativas, não previsões de visualizações.
8. **Testes do motor:** se `war_room.py` foi alterado, rode `python3 -m unittest discover -s tools/estudio_mago/war_room/tests`.

## Limites

- Não refaça vídeos já existentes, nem mude a identidade do canal.
- A reunião produz **plano**. A produção dos vídeos aprovados é um pedido separado, feito com os motores do estúdio.
- Não aprove nada por cima do motor: só entram na lista prioritária as ideias que ele marcou como `consenso`.
