"""MAGOPIXEL 3.0 — deliberação dos 5 agentes (o motor não opina; ele aplica regras e documenta a decisão).

Fluxo de um ciclo (pasta dados/decisoes/<CICLO>/):
  pesquisa.json            Viral Strategist: tendências classificadas (confirmada / hipótese / experimental) com fontes
  ideias.json              Viral Strategist: oportunidades propostas (autor de todas)
  rodada<N>_<agente>.json  os 5 agentes avaliam: notas na rubrica, voto, justificativa e pontos fracos
  revisao<N>.json          ideias abaixo da régua voltam para revisão (Strategist + Storytelling Master)
  decisao.json             gerado aqui: status de cada ideia, motivos, selecionadas, decisão final documentada
Regras: média dos 4 avaliadores que NÃO são o autor ≥ nota mínima; aprovação ≥ fração mínima; nenhum veto (nota baixa
com rejeição); desvio dentro do limite; o Viral Quality Analyst tem veto (impede conteúdo fraco); no máximo N rodadas de
revisão — depois disso a ideia é rejeitada com o motivo registrado (nada de discussão infinita). Notas copiadas,
justificativas genéricas e ideias que repetem o catálogo são tratadas pelas mesmas regras da War Room."""
import os, sys, statistics
import nucleo as N
sys.path.insert(0, os.path.join(N.ESTUDIO, 'war_room'))
import war_room as WR

AGENTES = {
    'estrategista': dict(nome='Viral Strategist', sigla='VS', arquivo='mp3-viral-strategist', cor='#ff4fb3', papel='Descobre O QUE produzir: tendências, oportunidades, formatos e temas compartilháveis.'),
    'narrativa':    dict(nome='Storytelling Master', sigla='SM', arquivo='mp3-storytelling-master', cor='#ffd21e', papel='Roteiros, ganchos, suspense, reviravoltas, ritmo e finais memoráveis.'),
    'animacao':     dict(nome='Animation Director', sigla='AD', arquivo='mp3-animation-director', cor='#8cff6a', papel='Storyboard, cenas, expressões, câmera, efeitos e consistência visual.'),
    'audio':        dict(nome='Audio & Sound Design Master', sigla='AU', arquivo='mp3-audio-master', cor='#46c8ff', papel='Trilha, efeitos sincronizados, ambiência, vozes e dinâmica sonora.'),
    'analista':     dict(nome='Viral Quality Analyst', sigla='QA', arquivo='mp3-quality-analyst', cor='#ff8a3d', papel='Critica e barra conteúdo fraco: primeiros segundos, ritmo, abandono, técnica.'),
}
AUTOR = 'estrategista'

def regras():
    c = N.cfg()['consenso']; return c
def pasta(ciclo): return N.dados('decisoes', ciclo)
def carregar(ciclo):
    d = pasta(ciclo); C = dict(ciclo=ciclo, pesquisa=N.ler(os.path.join(d, 'pesquisa.json')), ideias=N.ler(os.path.join(d, 'ideias.json'), {}).get('ideias', []), rodadas={}, revisoes={})
    for n in range(1, 10):
        r = {ag: N.ler(os.path.join(d, f'rodada{n}_{ag}.json')) for ag in AGENTES}
        r = {k: v for k, v in r.items() if v is not None}
        if r: C['rodadas'][n] = r
        rv = N.ler(os.path.join(d, f'revisao{n}.json'))
        if rv: C['revisoes'][n] = rv
    return C
def ideias_atuais(C):
    """versão mais recente de cada ideia (revisões aplicadas em ordem)"""
    out = {i['id']: dict(i, historico=[], retirada=False) for i in C['ideias']}
    for n in sorted(C['revisoes']):
        for rv in C['revisoes'][n].get('revisoes', []):
            if rv.get('ideia') in out:
                o = out[rv['ideia']]
                if rv.get('retirada'): o['retirada'] = True
                o['historico'].append(dict(rodada=n, mudancas=WR.txt(rv.get('mudancas')), resposta=WR.txt(rv.get('resposta_pontos_fracos'))))
                o.update({k: v for k, v in (rv.get('nova_versao') or {}).items() if k not in ('id',)})
    return out

def validar(C):
    R = regras()['rubrica']; erros = []
    if not C['ideias']: erros.append('ideias.json ausente ou vazio')
    for n, r in C['rodadas'].items():
        for ag, obj in r.items():
            for av in obj.get('avaliacoes', []):
                for k, mx in R.items():
                    v = (av.get('notas') or {}).get(k)
                    if not isinstance(v, (int, float)) or not 0 <= v <= mx: erros.append(f'rodada {n} {ag}→{av.get("ideia")}: nota "{k}"={v} fora de 0–{mx}')
                if av.get('voto') not in ('aprovo', 'rejeito'): erros.append(f'rodada {n} {ag}→{av.get("ideia")}: voto inválido')
    return erros

def decidir(C, gravar=True, catalogo=None):
    RG = regras(); RUB = RG['rubrica']; I = ideias_atuais(C)
    cat = catalogo if catalogo is not None else (WR.ler(os.path.join(N.ESTUDIO, 'war_room', 'dados', 'catalogo.json'), {'videos': []})['videos'])
    rodadas = sorted(C['rodadas']); ult = rodadas[-1] if rodadas else 0
    faltas = [f'rodada {ult}: {AGENTES[ag]["sigla"]} não avaliou' for ag in AGENTES if ult and ag not in C['rodadas'][ult]]
    ocorr = []; res = []
    for iid, idea in I.items():
        votos = {}; ultima = None
        for n in rodadas:                                                                     # most recent round that scored this idea wins
            for ag, obj in C['rodadas'][n].items():
                for av in obj.get('avaliacoes', []):
                    if av.get('ideia') != iid: continue
                    if not WR.justificativa_ok(av): ocorr.append(f'{AGENTES[ag]["sigla"]}→{iid} (rodada {n}): justificativa vazia ou genérica — voto invalidado'); continue
                    notas = dict(av['notas']); sim, tit = WR.semelhanca_catalogo(idea, cat)
                    teto = round(RUB['originalidade'] * 0.4)
                    if sim >= WR.PARECIDO and notas['originalidade'] > teto:
                        ocorr.append(f'{iid} parece "{tit}" (semelhança {sim:.2f}): originalidade de {AGENTES[ag]["sigla"]} limitada a {teto}'); notas['originalidade'] = teto
                    votos[ag] = dict(total=sum(notas.values()), notas=notas, voto=av['voto'], justificativa=av.get('justificativa', ''), pontos_fracos=av.get('pontos_fracos', []), rodada=n); ultima = n
        if idea['retirada']:                                                                   # votes cast before the withdrawal stay on record
            h = idea.get('historico') or [{}]; res.append(dict(id=iid, titulo=idea.get('titulo'), status='retirada', motivo='retirada na revisão: ' + (h[-1].get('mudancas') or h[-1].get('resposta') or '')[:300], votos=votos, ultima_rodada=ultima)); continue
        validos = {ag: v for ag, v in votos.items() if ag != AUTOR}
        if len(validos) < 3: res.append(dict(id=iid, titulo=idea.get('titulo'), status='nao_avaliada', motivo=f'só {len(validos)} avaliações válidas', votos=votos)); continue
        tots = [v['total'] for v in validos.values()]; media = statistics.mean(tots); dp = statistics.pstdev(tots)
        aprov = sum(v['voto'] == 'aprovo' for v in validos.values()) / len(validos)
        vetos = [ag for ag, v in validos.items() if v['total'] < RG['veto_abaixo_de'] and v['voto'] == 'rejeito']
        motivos = []
        if media < RG['nota_minima']: motivos.append(f'média {media:.1f} < {RG["nota_minima"]}')
        if aprov < RG['aprovacao_minima']: motivos.append(f'aprovação {aprov * 100:.0f}%')
        if vetos: motivos.append('veto de ' + ', '.join(AGENTES[a]['sigla'] for a in vetos))
        if dp > RG['desvio_maximo']: motivos.append(f'discordância alta (desvio {dp:.1f})')
        if RG.get('analista_tem_veto') and 'analista' in validos and validos['analista']['voto'] == 'rejeito': motivos.append('Quality Analyst rejeitou (veto de qualidade)')
        revisoes_feitas = len([n for n in C['revisoes'] if any(rv.get('ideia') == iid for rv in C['revisoes'][n].get('revisoes', []))])
        if not motivos: st = 'aprovada'
        elif revisoes_feitas >= RG['rodadas_maximas_de_revisao']: st = 'rejeitada'; motivos.append(f'limite de {RG["rodadas_maximas_de_revisao"]} revisões atingido: decisão final')
        else: st = 'revisar'
        crit = {k: round(statistics.mean(v['notas'][k] for v in validos.values()), 1) for k in RUB}
        res.append(dict(id=iid, titulo=idea.get('titulo'), status=st, media=round(media, 1), desvio=round(dp, 1), aprovacao=round(aprov, 2), criterios=crit,
                        motivo='; '.join(motivos) or 'todas as regras atendidas', votos=votos, revisoes=revisoes_feitas, ultima_rodada=ultima))
    res.sort(key=lambda r: (r['status'] != 'aprovada', -(r.get('media') or 0)))
    n_sel = N.cfg()['producao']['videos_por_ciclo']
    sel = [r['id'] for r in res if r['status'] == 'aprovada'][:n_sel]
    notas_ag = {}
    for ag in AGENTES:
        for r in res:
            if ag in r.get('votos', {}) and ag != AUTOR: notas_ag.setdefault(ag, {})[r['id']] = r['votos'][ag]['total']
    out = dict(ciclo=C['ciclo'], status='NÃO AVALIADA' if faltas else 'COMPLETA', faltas=faltas, rodadas=len(rodadas), resultados=res, selecionadas=sel,
               a_revisar=[r['id'] for r in res if r['status'] == 'revisar'], independencia=WR.independencia(notas_ag), ocorrencias=ocorr,
               regras=RG, decidido_em=N.agora(),
               decisao_final=('em revisão' if any(r['status'] == 'revisar' for r in res) else f'{len(sel)} selecionada(s) para produção; demais rejeitadas ou retiradas com motivo registrado'))
    if gravar: N.gravar(os.path.join(pasta(C['ciclo']), 'decisao.json'), out); N.log('consenso', ciclo=C['ciclo'], selecionadas=sel, status=out['status'])
    return out
