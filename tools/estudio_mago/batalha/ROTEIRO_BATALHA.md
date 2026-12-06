# Motor 10 — BATALHA DE MONSTRINHOS do Mago Pixel (Short vertical 1080x1920)

Gênero: batalha em turnos de criaturas. **Tudo é original**: criaturas, nomes, golpes e interface.

- Nada de Pokémon nem de qualquer outra franquia: nomes, visual, frases-marca ("é super efetivo", "eu escolho você"), sons e layout são proibidos.
- Cada golpe é um **fato real** do animal que inspirou a criatura, com fonte.

## Arena

- Vista lateral, num ringue mágico.
- **SOCARÃO** fica à esquerda e é comandado pelo Mago. É inspirado no camarão-louva-a-deus (tamarutaca).
- **TARDIGRAU** fica à direita e fala em 1ª pessoa, com voz própria. É inspirado no tardígrado.
- Barras de vida (100 cada) ficam acima das criaturas.
- Bolhas de quem fala aparecem embaixo; legenda palavra a palavra.

## Formato do roteiro (`dados/roteiros/BAT-NNN.json`)

```json
{"id":"BAT-001","formato":"batalha","titulo":"...","titulo_publicacao":"... #shorts","descricao":"...","fontes":["https://..."],
 "gancho_tela":["LINHA 1","LINHA 2"],"trilha":"magma",
 "falas":[
  {"quem":"M | tardigrau","texto":"fala dita (números POR EXTENSO)","legenda":"opcional, com algarismos",
   "emocao":"happy|wide|curious|serious|sad|mystic|scared|angry","gesto":"rest|point|hand|cast|chest|shrug|think|count|slap|clap|facepalm",
   "acao":{"tipo":"...","...":"..."},
   "card":"opcional, ≤ 4 palavras"}
 ]}
```

## Ações (`acao.tipo`) — o motor anima cada uma na fala

| tipo | parâmetros | o que aparece |
|---|---|---|
| `entrada` | `quem`: `socarao` ou `tardigrau` | A criatura entra na arena com nome e barra de vida |
| `ataque` | `de`, `golpe` (nome do golpe, ≤ 3 palavras), `dano` (0–100), `fx`: `soco`, `bolha` ou `investida` | Avanço, impacto, tremor, número de dano, a barra desce |
| `bolha_cavitacao` | `de` | Clarão e bolha que estoura (o soco é tão rápido que ferve a água) |
| `forma_barril` | `quem`: `tardigrau` | Encolhe, vira barrilzinho blindado (criptobiose), escudo brilhante |
| `sai_barril` | `quem`: `tardigrau` | Volta ao normal |
| `cura` | `quem`, `valor` | Barra sobe, brilho verde |
| `desmaio` | `quem` | Cai e esmaece |
| `empate` | (nenhum) | Os dois exaustos, cartela "EMPATE?" |
| `escala_real` | `quem` | Encolhe ao tamanho real relativo (pontinho com holofote e rótulo) até o fim |
| `nenhuma` | (nenhum) | Só fala, com as criaturas em pose de espera |

## Regras do Storytelling Master

1. **Duração e hook:** 45–60 s; hook ≤ 2 s com a pergunta da luta, ex.: "Quem ganha: o soco mais rápido do mar ou o bicho indestrutível?".
2. **Golpes:** cada golpe ensina **um fato real com fonte**, com o número por extenso na fala e em algarismos na legenda.
3. **Arco:** entrada → primeiro golpe forte → defesa surpreendente → contra-ataque → reviravolta → final com pergunta para comentar ("quem ganha a revanche?").
4. **Falas:** ≤ 20 palavras; alterne Mago e TARDIGRAU; humor.
5. **Vida:** a soma dos danos precisa fazer sentido com as barras (100 cada).
