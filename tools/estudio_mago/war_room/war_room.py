"""VIRAL WAR ROOM — motor de debate e consenso da equipe de viralização do MagoPixel.

Este arquivo NÃO tem opinião sobre ideias: quem propõe, critica e vota são os 5 agentes
(.claude/agents/viral-*.md), conduzidos pela skill /viral-war-room. O motor:
  • cria a reunião e o CONTEXTO que todos os agentes leem (catálogo do canal, limites de produção, lições aprendidas,
    métricas reais disponíveis — ou a declaração explícita de que não há métricas);
  • valida cada arquivo de cada fase (formato, nota dentro da escala de cada critério, justificativa);
  • aplica as regras de integridade do debate:
      - ninguém pontua a própria ideia (a nota é descartada e registrada);
      - concordância sem análise: dois avaliadores com notas praticamente idênticas em todas as ideias são sinalizados;
      - justificativa vazia ou genérica invalida o voto;
      - ideia parecida com vídeo já publicado tem a ORIGINALIDADE limitada (não aprova "mais do mesmo");
  • calcula o consenso de cada ideia e decide se precisa de NOVA RODADA;
  • grava a memória (histórico de reuniões e previsões), gera o relatório e o painel VIRAL WAR ROOM;
  • aprende com métricas reais quando o usuário as registra (nunca inventa métricas).

uso:
  python3 war_room.py nova "pedido do planejamento"            -> cria dados/reunioes/RNNN/ e contexto.json
  python3 war_room.py validar RNNN                              -> confere os arquivos das fases
  python3 war_room.py revisadas RNNN                            -> propostas_revisadas.json (versão atual de cada ideia ativa)
  python3 war_room.py consenso RNNN                             -> calcula e grava consenso.json (diz se precisa nova rodada)
  python3 war_room.py relatorio RNNN                            -> relatorio.md
  python3 war_room.py painel                                    -> painel/index.html (VIRAL WAR ROOM)
  python3 war_room.py metricas <arquivo.csv>                    -> importa métricas reais publicadas
  python3 war_room.py calibrar                                  -> compara previsões x resultados, grava lições
"""
import csv, json, math, os, re, statistics, sys, datetime, html
HERE = os.path.dirname(os.path.abspath(__file__)); DADOS = os.path.join(HERE, 'dados'); REUNIOES = os.path.join(DADOS, 'reunioes')

AGENTES = {
    'trend':     dict(nome='Viral Trend Hunter', sigla='TH', arquivo='viral-trend-hunter', cor='#ff4fb3',
                      foco='Tendências emergentes, assuntos ganhando força, formatos virais antes da saturação.'),
    'retencao':  dict(nome='Psychology & Retention Expert', sigla='PR', arquivo='viral-retention-psychologist', cor='#ffd21e',
                      foco='Por que a pessoa para de deslizar: gancho de 1–2 s, curiosidade, pontos de abandono, final que faz reassistir.'),
    'algoritmo': dict(nome='YouTube Algorithm Specialist', sigla='AL', arquivo='viral-algorithm-specialist', cor='#46c8ff',
                      foco='Métricas do Shorts (viewed vs swiped away, retenção, compartilhamentos), duração, frequência — separa fato de hipótese.'),
    'criativo':  dict(nome='Viral Content Creative Director', sigla='CD', arquivo='viral-creative-director', cor='#8cff6a',
                      foco='Conceito, roteiro, som, trilha, animação e câmera; evita vídeo genérico; final memorável.'),
    'concorrencia': dict(nome='Competitive Intelligence Analyst', sigla='CI', arquivo='viral-competitive-analyst', cor='#ff8a3d',
                      foco='Engenharia reversa de virais, padrões de título/gancho/estrutura, lacunas de conteúdo.'),
}
CRITERIOS = {'gancho': 20, 'retencao': 20, 'compartilhamento': 15, 'originalidade': 15, 'interesse': 10, 'reassistir': 10, 'comentarios': 10}
NOME_CRIT = {'gancho': 'Força do gancho', 'retencao': 'Potencial de retenção', 'compartilhamento': 'Potencial de compartilhamento',
             'originalidade': 'Originalidade', 'interesse': 'Interesse do público', 'reassistir': 'Reassistibilidade', 'comentarios': 'Potencial de comentários'}
# regras de consenso (uma ideia só entra na lista prioritária se TODAS valerem)
NOTA_MINIMA = 80          # média dos avaliadores que não são o autor
APROVACOES_MIN = 0.75     # fração dos votos válidos (não-autores) que precisam aprovar
VETO = 60                 # alguma nota abaixo disto, com objeção, bloqueia o consenso
DISPERSAO_MAX = 12        # desvio-padrão acima disto = ainda há discordância de fundo -> nova rodada
DISPUTADA = 70            # média >= 70 sem consenso -> vai para nova rodada de debate
MAX_RODADAS = 3
PARECIDO = 0.34           # semelhança de palavras com um vídeo do catálogo a partir da qual a originalidade é limitada
TETO_ORIG_REPETIDA = 6    # teto de originalidade (de 15) para ideia que repete o catálogo
JUST_MIN = 60             # caracteres mínimos de justificativa por avaliação
FASES = ['r1_propostas', 'r2_avaliacoes', 'r3_revisoes', 'r4_votos']

STOP = set('a o os as de da do das dos e é em um uma no na nos nas que por pra para com se ele ela eu você mais mas como ao à já foi ser tem isso esse essa este esta muito quando quem qual porque sobre até sem seu sua'.split())
def palavras(s): return {w for w in re.findall(r'[a-zà-ú0-9]+', s.lower()) if w not in STOP and len(w) > 2}
def jaccard(a, b): a, b = palavras(a), palavras(b); return len(a & b) / max(1, len(a | b))
def ler(p, default=None):
    if not os.path.exists(p): return default
    with open(p, encoding='utf-8') as f: return json.load(f)
def gravar(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False, indent=1)
def txt(x):
    """agentes às vezes escrevem listas ou objetos onde o formato pede texto: normaliza para leitura"""
    if x is None: return ''
    if isinstance(x, (list, tuple)): return ' / '.join(txt(i) for i in x)
    if isinstance(x, dict): return '; '.join(f'{k}: {txt(v)}' for k, v in x.items())
    return str(x)
def dir_reuniao(rid): return os.path.join(REUNIOES, rid)

# ================================================================ CONTEXTO
def catalogo(): return ler(os.path.join(DADOS, 'catalogo.json'), {'videos': []})['videos']
def memoria(): return ler(os.path.join(DADOS, 'memoria.json'), {'licoes': [], 'previsoes': []})
def metricas():
    p = os.path.join(DADOS, 'metricas.csv')
    if not os.path.exists(p): return []
    with open(p, encoding='utf-8') as f: return [r for r in csv.DictReader(f)]
def nova(pedido, rid=None, base=None):
    base = base or REUNIOES; os.makedirs(base, exist_ok=True)
    if rid is None:
        n = len([d for d in os.listdir(base) if d.startswith('R')]) + 1; rid = f'R{n:03d}'
    m = metricas()
    ctx = dict(id=rid, data=datetime.date.today().isoformat(), pedido=pedido,
               canal=dict(nome='Mago Pixel', idioma='pt-BR', plataformas=['YouTube Shorts', 'TikTok'],
                          identidade='Pixel art, o Mago (personagem fixo), neon roxo e rosa, humor curioso, fatos conferidos, vozes Chatterbox, trilhas e efeitos originais',
                          formatos_existentes=['Podcast do Mago / Entrevistas Impossíveis (motor 3/7: convidado-personagem, ~35–45 s, loop)',
                                               'Portal do Mago (motor 8: viagem narrada em tela cheia, ~60 s, série)',
                                               'Shorts com fotos/vídeos reais da NASA + legendas cinéticas', 'micro-novela', 'jogo de blocos']),
               limites_de_producao=['Tudo gerado em CPU, sem orçamento; vozes sintéticas próprias (nada de clonar pessoas reais)',
                                    'Sem trechos de jogos, filmes, músicas ou marcas protegidas (ex.: GTA só com infográfico próprio)',
                                    'Fotos reais só com licença livre e crédito (NASA, CC0, CC BY)',
                                    'Personagens e cenários em pixel art; animação por poses + física + câmera (não é animação 3D realista)',
                                    'Fatos precisam ser conferíveis; estimativa é dita como estimativa'],
               catalogo=catalogo(), licoes_aprendidas=memoria()['licoes'],
               metricas_reais=('nenhuma métrica real foi fornecida até agora — não presuma desempenho de nenhum vídeo' if not m else m),
               rubrica={k: dict(max=v, nome=NOME_CRIT[k]) for k, v in CRITERIOS.items()},
               regras=dict(nota_minima=NOTA_MINIMA, aprovacoes_min=APROVACOES_MIN, veto=VETO, dispersao_max=DISPERSAO_MAX,
                           proibido='dar nota à própria ideia; aprovar sem justificativa específica; copiar a nota de outro agente; inventar métricas ou dados do algoritmo'),
               agentes={k: dict(nome=v['nome'], sigla=v['sigla'], foco=v['foco']) for k, v in AGENTES.items()},
               rodada=1)
    gravar(os.path.join(base, rid, 'contexto.json'), ctx); return rid

# ================================================================ CARREGAR E VALIDAR
def carregar(rid, base=None):
    d = os.path.join(base or REUNIOES, rid); R = dict(id=rid, dir=d, contexto=ler(os.path.join(d, 'contexto.json'), {}))
    for fase in FASES:
        R[fase] = {}
        for ag in AGENTES:
            for sufixo in ('', '_rodada2', '_rodada3'):
                obj = ler(os.path.join(d, f'{fase}{sufixo}_{ag}.json'))
                if obj is not None: R[fase].setdefault(ag, {})[sufixo or '_rodada1'] = obj
    return R
def propostas(R):
    """todas as propostas com a versão mais recente (revisões aplicadas)"""
    out = {}
    for ag, por_rodada in R['r1_propostas'].items():
        for p in por_rodada.get('_rodada1', {}).get('propostas', []):
            out[p['id']] = dict(p, autor=ag, historico=[], retirada=False)
    for ag, por_rodada in R['r3_revisoes'].items():
        for rodada in sorted(por_rodada):
            for rv in por_rodada[rodada].get('revisoes', []):
                pid = rv.get('proposta')
                if pid in out and out[pid]['autor'] == ag:
                    if rv.get('retirada'): out[pid]['retirada'] = True
                    out[pid]['historico'].append(dict(rodada=rodada, mudancas=txt(rv.get('mudancas', '')), resposta=txt(rv.get('resposta_objecoes', ''))))
                    out[pid].update({k: v for k, v in (rv.get('nova_versao') or {}).items() if k not in ('id', 'autor')})
    return out
def _check_notas(notas, onde, erros):
    tot = 0
    for c, mx in CRITERIOS.items():
        v = notas.get(c)
        if not isinstance(v, (int, float)): erros.append(f'{onde}: falta a nota de "{c}"'); continue
        if not 0 <= v <= mx: erros.append(f'{onde}: "{c}" = {v} fora da escala 0–{mx}')
        tot += v
    return tot
def validar(R):
    erros, avisos = [], []
    P = propostas(R)
    if len(R['r1_propostas']) < len(AGENTES): erros.append(f"fase 1: só {len(R['r1_propostas'])} de {len(AGENTES)} agentes propuseram")
    for pid, p in P.items():
        for campo in ('titulo', 'gancho_2s', 'roteiro_resumido', 'duracao_s'):
            if not p.get(campo): erros.append(f'proposta {pid}: falta "{campo}"')
        if len(str(txt(p.get('gancho_2s', ''))).split()) > 16: avisos.append(f'proposta {pid}: gancho com mais de 16 palavras não cabe em 2 s de fala')
        for ev in p.get('evidencias', []):
            if ev.get('tipo') not in ('fato', 'hipotese'): erros.append(f'proposta {pid}: evidência sem tipo fato/hipotese')
            if ev.get('tipo') == 'fato' and not ev.get('fonte'): avisos.append(f'proposta {pid}: "fato" sem fonte — tratado como hipótese')
    for fase in ('r2_avaliacoes', 'r4_votos'):
        for ag, por_rodada in R[fase].items():
            for rodada, obj in por_rodada.items():
                for av in obj.get('avaliacoes', obj.get('votos', [])):
                    onde = f'{fase}{rodada} {ag}→{av.get("proposta")}'
                    _check_notas(av.get('notas', {}), onde, erros)
                    if fase == 'r4_votos' and av.get('voto') not in ('aprovo', 'rejeito'): erros.append(f'{onde}: voto deve ser "aprovo" ou "rejeito"')
    return erros, avisos

# ================================================================ INTEGRIDADE DO DEBATE
def independencia(notas_por_agente):
    """notas_por_agente: {agente: {proposta: total}}. Sinaliza pares que dão notas praticamente iguais em tudo."""
    flags = []; ags = sorted(notas_por_agente)
    for i, a in enumerate(ags):
        for b in ags[i + 1:]:
            comuns = sorted(set(notas_por_agente[a]) & set(notas_por_agente[b]))
            if len(comuns) < 4: continue
            dif = [abs(notas_por_agente[a][p] - notas_por_agente[b][p]) for p in comuns]
            if statistics.mean(dif) < 1.0: flags.append(dict(agentes=[a, b], ideias=len(comuns), diferenca_media=round(statistics.mean(dif), 2),
                                                              alerta='notas quase idênticas em todas as ideias: possível concordância sem análise independente'))
    return flags
def semelhanca_catalogo(p, cat):
    alvo = f"{txt(p.get('titulo', ''))} {txt(p.get('gancho_2s', ''))} {txt(p.get('tema', ''))}"; best = (0.0, None)
    for v in cat:
        s = jaccard(alvo, f"{v.get('titulo', '')} {v.get('tema', '')}")
        if s > best[0]: best = (s, v.get('titulo'))
    return best
def justificativa_ok(av):
    j = (av.get('justificativa') or '').strip()
    genericas = ('boa ideia', 'concordo', 'gostei', 'muito bom', 'ótima ideia', 'ok')
    return len(j) >= JUST_MIN and j.lower().strip('.! ') not in genericas

# ================================================================ CONSENSO
def consenso(R, gravar_saida=True):
    P = propostas(R); cat = R['contexto'].get('catalogo', []); rodada_final = {}
    ocorrencias = []                                                                                  # descartes e penalidades, para o relatório
    votos = {}                                                                                        # pid -> {agente: (total, voto, justificativa)}
    for ag, por_rodada in R['r4_votos'].items():
        for rodada in sorted(por_rodada):                                                             # a rodada mais recente sobrescreve
            for v in por_rodada[rodada].get('votos', []):
                pid = v.get('proposta')
                if pid not in P: continue
                if P[pid]['autor'] == ag: ocorrencias.append(f'{AGENTES[ag]["sigla"]} tentou votar na própria ideia {pid}: voto descartado'); continue
                if not justificativa_ok(v): ocorrencias.append(f'{AGENTES[ag]["sigla"]}→{pid}: justificativa vazia ou genérica — voto invalidado'); continue
                notas = dict(v['notas'])
                sim, titulo = semelhanca_catalogo(P[pid], cat)
                if sim >= PARECIDO and notas['originalidade'] > TETO_ORIG_REPETIDA:
                    ocorrencias.append(f'{pid} parece o vídeo já feito "{titulo}" (semelhança {sim:.2f}): originalidade de {AGENTES[ag]["sigla"]} limitada a {TETO_ORIG_REPETIDA}')
                    notas['originalidade'] = TETO_ORIG_REPETIDA
                votos.setdefault(pid, {})[ag] = dict(total=sum(notas.values()), notas=notas, voto=v['voto'], justificativa=v['justificativa'], objecao=v.get('objecao', ''), rodada=rodada)
                rodada_final[pid] = max(rodada_final.get(pid, '_rodada1'), rodada)
    resultados = []
    for pid, p in P.items():
        vs = votos.get(pid, {})
        if p['retirada']: resultados.append(dict(id=pid, status='retirada', motivo='retirada pelo autor após o debate', autor=p['autor'], titulo=p.get('titulo'))); continue
        if len(vs) < 3: resultados.append(dict(id=pid, status='sem_votos', motivo=f'só {len(vs)} votos válidos', autor=p['autor'], titulo=p.get('titulo'))); continue
        tots = [x['total'] for x in vs.values()]; media = statistics.mean(tots); dp = statistics.pstdev(tots)
        aprov = sum(1 for x in vs.values() if x['voto'] == 'aprovo') / len(vs)
        vetos = [ag for ag, x in vs.items() if x['total'] < VETO and x['voto'] == 'rejeito']
        crit = {c: round(statistics.mean(x['notas'][c] for x in vs.values()), 1) for c in CRITERIOS}
        motivos = []
        if media < NOTA_MINIMA: motivos.append(f'média {media:.1f} < {NOTA_MINIMA}')
        if aprov < APROVACOES_MIN: motivos.append(f'aprovação {aprov * 100:.0f}% < {APROVACOES_MIN * 100:.0f}%')
        if vetos: motivos.append('veto de ' + ', '.join(AGENTES[a]['sigla'] for a in vetos))
        if dp > DISPERSAO_MAX: motivos.append(f'discordância alta (desvio {dp:.1f} > {DISPERSAO_MAX})')
        status = 'consenso' if not motivos else ('disputada' if media >= DISPUTADA else 'rejeitada')
        resultados.append(dict(id=pid, autor=p['autor'], titulo=p.get('titulo'), media=round(media, 1), desvio=round(dp, 1), aprovacao=round(aprov, 2),
                               criterios=crit, status=status, motivo='; '.join(motivos) or 'todas as regras de consenso atendidas',
                               votos={ag: dict(total=x['total'], voto=x['voto'], justificativa=x['justificativa'], objecao=x['objecao']) for ag, x in vs.items()},
                               rodada=rodada_final.get(pid, '_rodada1')))
    resultados.sort(key=lambda r: (r['status'] != 'consenso', -(r.get('media') or 0)))
    aprovadas = [r for r in resultados if r['status'] == 'consenso'][:5]
    disputadas = [r['id'] for r in resultados if r['status'] == 'disputada']
    rodadas_feitas = 1 + max([int(k[-1]) - 1 for por in R['r4_votos'].values() for k in por] + [0])
    nova_rodada = len(aprovadas) < 5 and bool(disputadas) and rodadas_feitas < MAX_RODADAS
    notas_av = {}
    for ag, por in R['r2_avaliacoes'].items():
        for rodada, obj in por.items():
            for av in obj.get('avaliacoes', []):
                if av.get('proposta') in P and P[av['proposta']]['autor'] != ag: notas_av.setdefault(ag, {})[av['proposta']] = sum(av['notas'].values())
            for av in obj.get('avaliacoes', []):
                if av.get('proposta') in P and P[av['proposta']]['autor'] == ag: ocorrencias.append(f'{AGENTES[ag]["sigla"]} avaliou a própria ideia {av["proposta"]}: nota ignorada')
    faltas = [f'{fase}: {AGENTES[ag]["sigla"]} não entregou' for fase in FASES for ag in AGENTES if ag not in R[fase]]
    status_reuniao = 'NÃO AVALIADA' if faltas else 'COMPLETA'                                    # nunca parece completa se alguém não participou
    out = dict(id=R['id'], status_reuniao=status_reuniao, faltas=faltas, rodadas=rodadas_feitas, resultados=resultados, aprovadas=[r['id'] for r in aprovadas], disputadas=disputadas,
               nova_rodada=nova_rodada, independencia=independencia(notas_av), ocorrencias=ocorrencias,
               regras=dict(nota_minima=NOTA_MINIMA, aprovacoes_min=APROVACOES_MIN, veto=VETO, dispersao_max=DISPERSAO_MAX))
    if gravar_saida:
        gravar(os.path.join(R['dir'], 'consenso.json'), out)
        mem = memoria(); ja = {p['proposta'] for p in mem['previsoes']}
        for r in aprovadas:
            if f"{R['id']}:{r['id']}" not in ja:
                mem['previsoes'].append(dict(proposta=f"{R['id']}:{r['id']}", titulo=r['titulo'], nota=r['media'], criterios=r['criterios'],
                                             por_agente={ag: v['total'] for ag, v in r['votos'].items()}, video_id=None))
        gravar(os.path.join(DADOS, 'memoria.json'), mem)
    return out

# ================================================================ RELATÓRIO
def relatorio(R, C=None):
    C = C or consenso(R, gravar_saida=False); P = propostas(R); L = []
    ctx = R['contexto']; L += [f"# VIRAL WAR ROOM — reunião {R['id']} ({ctx.get('data', '')})", '', f"**Pedido:** {ctx.get('pedido', '')}", '',
          '> A pontuação é uma estimativa estratégica da equipe, não uma previsão garantida de visualizações.',
          f"> Métricas reais usadas nesta reunião: {'nenhuma (o canal ainda não forneceu dados)' if isinstance(ctx.get('metricas_reais'), str) else len(ctx['metricas_reais'])}.", '']
    L += ['## 1. Ideias discutidas', '', '| ID | Autor | Ideia | Status final | Média |', '|---|---|---|---|---|']
    for r in C['resultados']: L.append(f"| {r['id']} | {AGENTES[r['autor']]['sigla']} | {r.get('titulo', '')} | {r['status']} | {r.get('media', '—')} |")
    L += ['', '## 2. Argumentos de cada agente', '']
    for ag, info in AGENTES.items():
        L.append(f"### {info['sigla']} — {info['nome']}")
        for por in R['r1_propostas'].get(ag, {}).values():
            for p in por.get('propostas', []): L.append(f"- **Propôs {p['id']} — {p.get('titulo')}:** {txt(p.get('por_que_viraliza', ''))}")
        for por in R['r2_avaliacoes'].get(ag, {}).values():
            for av in por.get('avaliacoes', []):
                if av.get('objecoes'): L.append(f"- **Objeção a {av['proposta']}:** {txt(av['objecoes'])}")
        L.append('')
    L += ['## 3. Discordâncias encontradas', '']
    for r in C['resultados']:
        if r.get('desvio') is not None and (r['desvio'] > 6 or r['status'] != 'consenso'):
            L.append(f"- **{r['id']}** (desvio {r['desvio']}): {r['motivo']}")
    for x in C['independencia']: L.append(f"- ⚠️ {x['alerta']} ({', '.join(AGENTES[a]['sigla'] for a in x['agentes'])})")
    for o in C['ocorrencias']: L.append(f'- Regra aplicada: {o}')
    L += ['', '## 4. Resultado da votação', '', '| Ideia | ' + ' | '.join(i['sigla'] for i in AGENTES.values()) + ' | Média | Aprovação | Status |', '|---' * (len(AGENTES) + 4) + '|']
    for r in C['resultados']:
        if 'votos' not in r: continue
        cel = []
        for ag in AGENTES:
            v = r['votos'].get(ag); cel.append('autor' if ag == r['autor'] else (f"{v['total']} {'✅' if v['voto'] == 'aprovo' else '❌'}" if v else '—'))
        L.append(f"| {r['id']} | " + ' | '.join(cel) + f" | {r['media']} | {r['aprovacao'] * 100:.0f}% | {r['status']} |")
    L += ['', f"## 5. Consenso final ({C['rodadas']} rodada(s) de debate) — reunião {C.get('status_reuniao', '?')}", '']
    for x in C.get('faltas', []): L.append(f'- ⛔ NÃO AVALIADO: {x}')
    L.append(f"Aprovadas por consenso: {', '.join(C['aprovadas']) or 'nenhuma'}." + (f" Ainda disputadas: {', '.join(C['disputadas'])}." if C['disputadas'] else ''))
    if C['nova_rodada']: L.append('**Consenso incompleto → o protocolo exige nova rodada de debate para as disputadas.**')
    L += ['', '## 6–13. Próximos vídeos recomendados', '']
    for k, pid in enumerate(C['aprovadas'], 1):
        p = P[pid]; r = next(x for x in C['resultados'] if x['id'] == pid)
        L += [f"### {k}. {p.get('titulo')} — {pid} (nota {r['media']}/100)", '',
              f"- **Justificativa (7):** {txt(p.get('por_que_viraliza', ''))}",
              f"- **Potencial estimado (8):** {r['media']}/100 — " + ', '.join(f"{NOME_CRIT[c]} {v}/{CRITERIOS[c]}" for c, v in r['criterios'].items()),
              f"- **Gancho dos 2 primeiros segundos (9):** \"{txt(p.get('gancho_2s', ''))}\"", f"- **Roteiro resumido (10):** {txt(p.get('roteiro_resumido', ''))}",
              f"- **Duração recomendada (11):** {txt(p.get('duracao_s', ''))} s", f"- **Áudio e efeitos (12):** {txt(p.get('audio', ''))}",
              f"- **Título (13):** {txt(p.get('titulo_publicacao', p.get('titulo')))}", f"- **Descrição (13):** {txt(p.get('descricao', ''))}"]
        if p.get('historico'): L.append('- **O que mudou no debate:** ' + ' | '.join(h['mudancas'] for h in p['historico'] if h['mudancas']))
        fatos = [e for e in p.get('evidencias', []) if e.get('tipo') == 'fato' and e.get('fonte')]; hip = [e for e in p.get('evidencias', []) if e.get('tipo') != 'fato' or not e.get('fonte')]
        if fatos: L.append('- **Fatos com fonte:** ' + ' | '.join(f"{txt(e.get('texto'))} ({txt(e.get('fonte'))})" for e in fatos))
        if hip: L.append('- **Hipóteses (não comprovadas):** ' + ' | '.join(txt(e.get('texto')) for e in hip))
        L.append('')
    texto = '\n'.join(L)
    with open(os.path.join(R['dir'], 'relatorio.md'), 'w', encoding='utf-8') as fh: fh.write(texto)
    return texto

# ================================================================ MÉTRICAS E APRENDIZADO (nunca inventa números)
CAMPOS_MET = ['video_id', 'proposta', 'publicado_em', 'views_1h', 'views_24h', 'views_7d', 'retencao_pct', 'viewed_vs_swiped_pct', 'compartilhamentos', 'comentarios', 'inscritos']
def importar_metricas(arq):
    novas = list(csv.DictReader(open(arq, encoding='utf-8'))); faltam = [c for c in CAMPOS_MET if novas and c not in novas[0]]
    if faltam: raise SystemExit(f'colunas faltando no CSV: {faltam}')
    p = os.path.join(DADOS, 'metricas.csv'); antigas = metricas(); chave = {r['video_id'] for r in novas}
    rows = [r for r in antigas if r['video_id'] not in chave] + novas
    with open(p, 'w', encoding='utf-8', newline='') as f: w = csv.DictWriter(f, CAMPOS_MET); w.writeheader(); [w.writerow({c: r.get(c, '') for c in CAMPOS_MET}) for r in rows]
    return len(novas)
def spearman(x, y):
    def rk(v): s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, k) for k, i in enumerate(s)]; return r
    if len(x) < 3: return None
    a, b = rk(x), rk(y); n = len(x); return 1 - 6 * sum((i - j) ** 2 for i, j in zip(a, b)) / (n * (n * n - 1))
def calibrar(min_videos=5):
    mem = memoria(); met = {r['proposta']: r for r in metricas() if r.get('proposta')}
    pares = [(pv, met[pv['proposta']]) for pv in mem['previsoes'] if pv['proposta'] in met]
    if len(pares) < min_videos:
        lic = f'calibração adiada: só {len(pares)} vídeo(s) com previsão e métrica real (mínimo {min_videos}). Nenhuma lição numérica foi tirada.'
        return dict(ok=False, mensagem=lic, pares=len(pares))
    def f(v): return float(str(v).replace(',', '.') or 0)
    views = [f(m['views_7d']) for _, m in pares]; out = dict(ok=True, pares=len(pares), por_agente={}, por_criterio={})
    for ag in AGENTES:
        xs = [(pv['por_agente'].get(ag), v) for (pv, _), v in zip(pares, views) if pv['por_agente'].get(ag) is not None]
        if len(xs) >= 3: out['por_agente'][ag] = round(spearman([a for a, _ in xs], [b for _, b in xs]), 2)
    alvo = {'gancho': 'viewed_vs_swiped_pct', 'retencao': 'retencao_pct', 'compartilhamento': 'compartilhamentos', 'comentarios': 'comentarios'}
    for c, col in alvo.items(): out['por_criterio'][c] = round(spearman([pv['criterios'][c] for pv, _ in pares], [f(m[col]) for _, m in pares]), 2)
    out['previsao_geral'] = round(spearman([pv['nota'] for pv, _ in pares], views), 2)
    lic = [f"[{datetime.date.today()}] Com {len(pares)} vídeos: nota da equipe x views em 7 dias, correlação de postos {out['previsao_geral']}."]
    for ag, r in sorted(out['por_agente'].items(), key=lambda kv: -kv[1]): lic.append(f"{AGENTES[ag]['sigla']} acerta a ordem de desempenho com correlação {r} (quanto mais perto de 1, mais confiável).")
    for c, r in out['por_criterio'].items(): lic.append(f"Critério '{NOME_CRIT[c]}' x {alvo[c]}: correlação {r}.")
    mem['licoes'] += lic; gravar(os.path.join(DADOS, 'memoria.json'), mem); out['licoes'] = lic
    return out

# ================================================================ PAINEL
def painel(saida=None):
    saida = saida or os.path.join(HERE, 'painel', 'index.html'); os.makedirs(os.path.dirname(saida), exist_ok=True)
    reus = sorted(d for d in os.listdir(REUNIOES) if d.startswith('R')) if os.path.isdir(REUNIOES) else []
    dados = []
    for rid in reus:
        R = carregar(rid); C = ler(os.path.join(R['dir'], 'consenso.json')) or (consenso(R, False) if R['r4_votos'] else None)
        dados.append(dict(R=R, C=C, P=propostas(R)))
    e = html.escape
    def card_ag(ag, i):
        return f"<div class=ag style='--c:{i['cor']}'><b>{e(i['sigla'])}</b><div><h3>{e(i['nome'])}</h3><p>{e(i['foco'])}</p></div></div>"
    def cor_nota(v):
        if v is None: return '#2a2440'
        return '#1f7a4a' if v >= 80 else ('#8a6d12' if v >= 70 else '#7a2a3a')
    secs = []
    for d in reversed(dados):
        R, C, P = d['R'], d['C'], d['P']
        if not C: secs.append(f"<section><h2>{R['id']} — em andamento</h2><p>{e(R['contexto'].get('pedido', ''))}</p></section>"); continue
        linhas = []
        for r in C['resultados']:
            cells = ''
            for ag in AGENTES:
                v = (r.get('votos') or {}).get(ag)
                if ag == r['autor']: cells += "<td class=autor>autor</td>"
                elif v: cells += f"<td style='background:{cor_nota(v['total'])}' title='{e(v['justificativa'])}'>{v['total']}{' ✓' if v['voto'] == 'aprovo' else ' ✗'}</td>"
                else: cells += '<td>—</td>'
            st = {'consenso': '🟢 consenso', 'disputada': '🟡 disputada', 'rejeitada': '🔴 rejeitada', 'retirada': '⚪ retirada', 'sem_votos': '⚪ sem votos'}[r['status']]
            linhas.append(f"<tr><td><b>{r['id']}</b></td><td>{e(r.get('titulo') or '')}</td>{cells}<td style='background:{cor_nota(r.get('media'))}'><b>{r.get('media', '—')}</b></td><td>{st}</td></tr>")
        objs = []
        for ag, por in R['r2_avaliacoes'].items():
            for obj in por.values():
                for av in obj.get('avaliacoes', []):
                    for o in (av.get('objecoes') or []): o = txt(o); objs.append(f"<li><span class=tag style='--c:{AGENTES[ag]['cor']}'>{AGENTES[ag]['sigla']}</span> sobre <b>{e(av['proposta'])}</b>: {e(o)}</li>")
        resp = []
        for pid, p in P.items():
            for h in p['historico']:
                if h['mudancas'] or h['resposta']: resp.append(f"<li><b>{e(pid)}</b> ({AGENTES[p['autor']]['sigla']}): {e(h['mudancas'])} <i>{e(h['resposta'])}</i></li>")
        aprov = []
        for k, pid in enumerate(C['aprovadas'], 1):
            p = P[pid]; r = next(x for x in C['resultados'] if x['id'] == pid)
            aprov.append(f"<div class=vid><div class=n>{k}</div><div><h3>{e(p.get('titulo_publicacao', txt(p.get('titulo', ''))))}</h3><p class=hook>“{e(txt(p.get('gancho_2s', '')))}”</p>"
                         f"<details><summary>Roteiro, áudio, título e descrição</summary><p>{e(txt(p.get('roteiro_resumido', '')))}</p><p><b>Áudio:</b> {e(txt(p.get('audio', '')))}</p><p><b>Descrição:</b> {e(txt(p.get('descricao', '')))}</p></details><p class=meta>{txt(p.get('duracao_s', ''))} s · nota {r['media']}/100 · aprovação {r['aprovacao'] * 100:.0f}% · {AGENTES[p['autor']]['sigla']}</p></div></div>")
        flags = ''.join(f"<li>⚠️ {e(x['alerta'])}</li>" for x in C['independencia']) + ''.join(f"<li>{e(o)}</li>" for o in C['ocorrencias'])
        secs.append(f"""<section><h2>Reunião {R['id']} <small>{e(R['contexto'].get('data', ''))} · {C['rodadas']} rodada(s) · {e(C.get('status_reuniao', '?'))}</small></h2>{''.join(f'<p class=note>⛔ NÃO AVALIADO: {e(x)}</p>' for x in C.get('faltas', []))}<p class=pedido>{e(R['contexto'].get('pedido', ''))}</p>
<h3>✅ Consenso: próximos vídeos aprovados</h3><div class=vids>{''.join(aprov) or '<p>Nenhuma ideia atingiu consenso.</p>'}</div>
<h3>🗳️ Votação final (nota 0–100 de cada agente; o autor não vota na própria ideia)</h3><div class=scroll><table><tr><th>ID</th><th>Ideia</th>{''.join(f"<th style='color:{i['cor']}'>{i['sigla']}</th>" for i in AGENTES.values())}<th>Média</th><th>Status</th></tr>{''.join(linhas)}</table></div>
<details><summary>⚔️ Objeções levantadas ({len(objs)})</summary><ul class=obj>{''.join(objs) or '<li>—</li>'}</ul></details><details><summary>🔁 Revisões após o debate ({len(resp)})</summary><ul class=obj>{''.join(resp) or '<li>—</li>'}</ul></details>
<h3>🛡️ Regras de integridade aplicadas</h3><ul class=obj>{flags or '<li>Nenhuma infração detectada.</li>'}</ul></section>""")
    met = metricas(); mem = memoria()
    hist = ('<p>Nenhuma métrica real foi registrada ainda. Use <code>war_room.py metricas arquivo.csv</code> depois de publicar; a equipe só aprende com dados fornecidos.</p>'
            if not met else '<div class=scroll><table><tr>' + ''.join(f'<th>{c}</th>' for c in CAMPOS_MET) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{e(r.get(c, ""))}</td>' for c in CAMPOS_MET) + '</tr>' for r in met) + '</table></div>')
    prev = ''.join(f"<li><b>{e(p['proposta'])}</b> {e(p['titulo'] or '')} — previsão {p['nota']}/100</li>" for p in mem['previsoes'][-20:]) or '<li>—</li>'
    lic = ''.join(f'<li>{e(l)}</li>' for l in mem['licoes'][-12:]) or '<li>Sem lições ainda (nenhum dado real).</li>'
    page = f"""<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Viral War Room</title><style>
:root{{--bg:#0d0a18;--card:#181330;--line:#2c2550;--tx:#ece8ff;--mut:#a79fd0}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 system-ui,sans-serif;padding:16px}}
h1{{font-size:28px;letter-spacing:2px;margin:4px 0}}h1 span{{color:#ff4fb3}}h2{{border-bottom:2px solid var(--line);padding-bottom:6px}}h2 small{{color:var(--mut);font-weight:400;font-size:14px}}
.sub{{color:var(--mut);margin:0 0 16px}}.ags{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}}.ag{{display:flex;gap:12px;background:var(--card);border:1px solid var(--line);border-left:5px solid var(--c);border-radius:12px;padding:12px}}
.ag b{{font-size:22px;color:var(--c);min-width:38px}}.ag h3{{margin:0;font-size:15px}}.ag p{{margin:4px 0 0;color:var(--mut);font-size:13px}}section{{background:#120e24;border:1px solid var(--line);border-radius:14px;padding:14px;margin:18px 0}}
.pedido{{color:var(--mut)}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border:1px solid var(--line);padding:6px 8px;text-align:center}}td:nth-child(2){{text-align:left;min-width:180px}}
td.autor{{color:var(--mut);font-style:italic}}.vids{{display:grid;gap:10px}}.vid{{display:flex;gap:12px;background:var(--card);border-radius:12px;padding:12px;border:1px solid #1f7a4a}}.vid .n{{font-size:30px;font-weight:800;color:#8cff6a;min-width:28px}}
.vid h3{{margin:0}}.hook{{color:#ffd21e;font-weight:700;margin:4px 0}}.meta{{color:var(--mut);font-size:12px}}.obj{{padding-left:18px}}.obj li{{margin:4px 0}}.tag{{background:var(--c);color:#000;border-radius:6px;padding:0 6px;font-weight:700;font-size:12px}}
details{{background:#181330;border:1px solid var(--line);border-radius:10px;padding:8px 12px;margin:8px 0}}summary{{cursor:pointer;font-weight:700}}.note{{background:#1d1638;border-radius:10px;padding:10px;color:var(--mut);font-size:13px}}</style></head><body>
<h1>VIRAL <span>WAR ROOM</span></h1><p class=sub>Equipe de viralização do Mago Pixel · {len(dados)} reunião(ões) · gerado em {datetime.datetime.now():%d/%m/%Y %H:%M}</p>
<p class=note>Notas são estimativas estratégicas dos agentes, não previsões garantidas de visualizações. Regras de consenso: média ≥ {NOTA_MINIMA}, ≥ {APROVACOES_MIN * 100:.0f}% de aprovação, nenhum veto (&lt; {VETO}), desvio ≤ {DISPERSAO_MAX}.</p>
<h2>Os 5 agentes</h2><div class=ags>{''.join(card_ag(k, i) for k, i in AGENTES.items())}</div>
{''.join(secs) or '<section><p>Nenhuma reunião ainda.</p></section>'}
<section><h2>📈 Histórico de desempenho</h2>{hist}<h3>Previsões registradas</h3><ul class=obj>{prev}</ul><h3>Lições aprendidas (só de dados reais)</h3><ul class=obj>{lic}</ul></section>
</body></html>"""
    with open(saida, 'w', encoding='utf-8') as fh: fh.write(page)
    return saida

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    cmd = a[0]
    if cmd == 'nova': print(nova(' '.join(a[1:]) or 'planejamento dos próximos vídeos'))
    elif cmd == 'validar':
        er, av = validar(carregar(a[1])); [print('ERRO', x) for x in er]; [print('AVISO', x) for x in av]; print('OK' if not er else f'{len(er)} erro(s)')
    elif cmd == 'consenso':
        C = consenso(carregar(a[1])); print(json.dumps({k: C[k] for k in ('status_reuniao', 'faltas', 'aprovadas', 'disputadas', 'nova_rodada', 'rodadas')}, ensure_ascii=False))
        for r in C['resultados']: print(f"{r['id']:6s} {r['status']:10s} {r.get('media', '—')!s:5s} {r['motivo']}")
    elif cmd == 'revisadas':                                                             # versão atual de cada ideia ativa, para a fase de voto
        P = propostas(carregar(a[1])); ativas = {k: v for k, v in P.items() if not v['retirada']}
        gravar(os.path.join(dir_reuniao(a[1]), 'propostas_revisadas.json'), dict(ativas=ativas, retiradas=[k for k, v in P.items() if v['retirada']]))
        print('ativas:', ', '.join(ativas), '| retiradas:', ', '.join(k for k, v in P.items() if v['retirada']) or '—')
    elif cmd == 'relatorio': relatorio(carregar(a[1])); print(os.path.join(dir_reuniao(a[1]), 'relatorio.md'))
    elif cmd == 'painel': print(painel())
    elif cmd == 'metricas': print(importar_metricas(a[1]), 'linhas importadas')
    elif cmd == 'calibrar': print(json.dumps(calibrar(), ensure_ascii=False, indent=1))
    else: print(__doc__)
