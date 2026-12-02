"""MAGOPIXEL STUDIO — painel gerado só a partir dos arquivos reais de dados/ (nenhum número escrito à mão).
Abas: Dashboard · Agentes · Ideias · Produção · Analytics · Configurações.
  python3 studio.py                 -> dados/studio.html (estático: sem botões; mostra o comando de cada ação)
  python3 studio_server.py [porta]  -> o mesmo painel servido localmente COM ações reais (aprovar, rejeitar, importar CSV)
Toda seção sem dado diz isso explicitamente ("sem dados" / "não avaliado") — ausência nunca vira zero."""
import os, glob, json, html, collections
import nucleo as N, consenso as K, fabrica as F, analytics as AN, lab as LB, integracoes as IG

def e(x): return html.escape(str(x if x is not None else '—'))
def vazio(msg): return f'<p class="vazio">{e(msg)}</p>'
def tabela(cab, linhas):
    if not linhas: return vazio('sem dados')
    return '<div class="tw"><table><thead><tr>' + ''.join(f'<th>{e(c)}</th>' for c in cab) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in l) + '</tr>' for l in linhas) + '</tbody></table></div>'
def selo(s):
    cls = {'aprovada': 'ok', 'aprovado': 'ok', 'APROVADO': 'ok', 'concluido': 'ok', 'revisar': 'warn', 'aguardando_humano': 'warn', 'aguardando_agente': 'info', 'confirmada': 'ok', 'hipotese': 'warn', 'experimental': 'info', 'pronto': 'info', 'executando': 'info',
           'rejeitada': 'bad', 'falhou': 'bad', 'REPROVADO': 'bad', 'retirada': 'mut', 'nao_avaliada': 'na', 'NÃO AVALIADO': 'na', 'NÃO AVALIADA': 'na'}.get(str(s), 'mut')
    return f'<span class="selo {cls}">{e(s)}</span>'

def ciclos():
    out = []
    for d in sorted(glob.glob(N.dados('decisoes', 'C*'))):
        cid = os.path.basename(d); C = K.carregar(cid); D = N.ler(os.path.join(d, 'decisao.json')); X = N.ler(os.path.join(d, 'contexto.json'), {})
        out.append(dict(id=cid, C=C, D=D, X=X))
    return out

def coletar():
    J = [j for j in F.jobs() if j]; CI = ciclos()
    logs = []
    for p in sorted(glob.glob(N.dados('logs', '*.jsonl')))[-3:]:
        with open(p, encoding='utf-8') as f: logs += [json.loads(l) for l in f if l.strip()]
    return dict(jobs=J, ciclos=CI, logs=logs[-40:], metricas=AN.metricas(), rel=AN.relatorio(), exps=LB.todos(), integ=IG.estado(), cfg=N.cfg(), bib=N.biblioteca())

def aba_dashboard(D, acoes):
    J = D['jobs']; por = collections.Counter(j['etapa'] for j in J); est = collections.Counter(j['estado'] for j in J)
    cards = [('Ciclos de decisão', len(D['ciclos'])), ('Ideias avaliadas', sum(len(c['D']['resultados']) for c in D['ciclos'] if c['D'])),
             ('Vídeos na fila', len(J)), ('Aguardando sua aprovação', est.get('aguardando_humano', 0)), ('Aprovados', por.get('aprovado', 0)), ('Falhas', est.get('falhou', 0)),
             ('Vídeos com métricas reais', D['rel']['videos_com_metricas'])]
    h = '<div class="cards">' + ''.join(f'<div class="card"><b>{v}</b><span>{e(k)}</span></div>' for k, v in cards) + '</div>'
    pend = [j for j in J if j['estado'] == 'aguardando_humano']
    h += '<h3>Aguardando aprovação humana</h3>' + (tabela(['ID', 'Título', 'QA', 'Revisão final', 'Vídeo', 'Ação'], [[e(j['id']), e(j.get('titulo')), selo(j.get('qa', 'NÃO AVALIADO')), e((N.ler(N.dados('relatorios', f"{j['id']}_revisao_final.json")) or {}).get('motivo', '—'))[:240],
        f'<a href="{e(acoes["video"](j))}">{e(os.path.basename(j.get("video", "")))}</a>' if j.get('video') else '—', acoes['aprovar'](j)] for j in pend]) if pend else vazio('nenhum vídeo aguardando'))
    h += '<h3>Atividade recente (logs)</h3>' + tabela(['Quando', 'Evento', 'Detalhe'], [[e(l.get('quando', '')[:19]), e(l.get('evento')), e(json.dumps({k: v for k, v in l.items() if k not in ('quando', 'evento')}, ensure_ascii=False))[:180]] for l in reversed(D['logs'][-15:])])
    return h

def aba_agentes(D):
    h = '<div class="ag">' + ''.join(f'<div class="agc" style="border-color:{a["cor"]};border-left-width:6px"><b>{e(a["sigla"])} · {e(a["nome"])}</b><p>{e(a["papel"])}</p><code>.claude/agents/{e(a["arquivo"])}.md</code></div>' for a in K.AGENTES.values()) + '</div>'
    for c in D['ciclos']:
        if not c['D']: h += f'<h3>{e(c["id"])}</h3>' + vazio('consenso ainda não rodou neste ciclo'); continue
        linhas = []
        for r in c['D']['resultados']:
            linhas.append([e(r['id'])] + [(f"{v['total']} {'✓' if v['voto'] == 'aprovo' else '✗'}" if (v := r.get('votos', {}).get(ag)) else '<span class="na">não avaliou</span>') + (' <small>(autor, fora da média)</small>' if ag == K.AUTOR and v else '') for ag in K.AGENTES])
        h += f'<h3>{e(c["id"])} — votos da última rodada de cada ideia</h3>' + tabela(['Ideia'] + [a['sigla'] for a in K.AGENTES.values()], linhas)
        ind = c['D'].get('independencia') or []; oc = c['D'].get('ocorrencias') or []
        h += '<p><b>Independência:</b> ' + (e('; '.join(map(str, ind))) if ind else 'nenhum par de agentes com notas praticamente iguais') + '</p>'
        h += '<p><b>Ocorrências:</b> ' + (e('; '.join(oc)) if oc else 'nenhuma') + '</p>'
        for r in c['D']['resultados']:
            for ag, v in r.get('votos', {}).items():
                if v.get('pontos_fracos'): h += f'<details><summary>{e(r["id"])} · {e(K.AGENTES[ag]["sigla"])} — pontos fracos e justificativa</summary><p>{e(v["justificativa"])}</p><ul>' + ''.join(f'<li>{e(p)}</li>' for p in v['pontos_fracos']) + '</ul></details>'
    return h

def aba_ideias(D):
    h = ''
    for c in reversed(D['ciclos']):
        X = c['X']; h += f'<h3>{e(c["id"])} — {e(X.get("pedido", ""))}</h3>'
        P = c['C']['pesquisa']
        if P: h += '<h4>Pesquisa</h4>' + tabela(['Tema', 'Classe', 'Evidência', 'Fonte'], [[e(a.get('tema')), selo(a.get('classe')), e(a.get('evidencia'))[:220], ' '.join(f'<a href="{e(u)}">{e(u.split("/")[2] if "//" in u else u)}</a>' for u in a.get('fontes', []))] for a in P.get('achados', [])])
        else: h += vazio('pesquisa ainda não entregue')
        if not c['D']: h += vazio('ideias ainda não decididas'); continue
        I = K.ideias_atuais(c['C'])
        h += f'<p>Status da reunião: {selo(c["D"]["status"])} · rodadas: {c["D"]["rodadas"]} · decisão final: {e(c["D"]["decisao_final"])}</p>'
        h += tabela(['ID', 'Título', 'Convidado', 'Status', 'Média', 'Aprov.', 'Desvio', 'Critérios', 'Motivo', 'Revisões'],
                    [[e(r['id']), e(r.get('titulo')), e(I.get(r['id'], {}).get('convidado')), selo(r['status']), e(r.get('media')), e(r.get('aprovacao')), e(r.get('desvio')),
                      e(', '.join(f'{k[:5]} {v}' for k, v in (r.get('criterios') or {}).items())), e(r['motivo']), e(r.get('revisoes', 0))] for r in c['D']['resultados']])
    return h or vazio('nenhum ciclo aberto')

def aba_producao(D, acoes):
    if not D['jobs']: return vazio('fila vazia')
    h = tabela(['ID', 'Título', 'Etapa', 'Estado', 'Nota consenso', 'QA técnico', 'Erro / ressalva', 'Ação'],
               [[e(j['id']), e(j.get('titulo')), e(j['etapa']), selo(j['estado']), e(j.get('nota_consenso')), selo(j.get('qa', 'NÃO AVALIADO')), e(j.get('erro') or j.get('ressalva') or '')[:200], acoes['aprovar'](j) if j['estado'] == 'aguardando_humano' else ''] for j in D['jobs']])
    for j in D['jobs']:
        Q = N.ler(N.dados('relatorios', f"{j['id']}_qa.json")); R = j.get('retencao_estimada') or {}
        h += f'<details><summary><b>{e(j["id"])}</b> — {e(j.get("titulo"))}</summary>'
        h += '<h4>Pipeline</h4><div class="pipe">' + ''.join(f'<span class="{"feito" if F.ETAPAS.index(s) < F.ETAPAS.index(j["etapa"]) or j["etapa"] == "aprovado" else ("atual" if s == j["etapa"] else "")}">{e(s)}</span>' for s in F.ETAPAS) + '</div>'
        if R: h += f'<h4>Retenção estimada (roteiro)</h4><p>~{e(R.get("duracao_estimada_s"))} s · hook {e(R.get("hook_s"))} s · {e(R.get("falas"))} falas</p>' + (('<ul>' + ''.join(f'<li>{e(a["tipo"])} @ {e(round(a["em"], 1))} s — {e(a["detalhe"])}</li>' for a in R.get('achados', [])) + '</ul>') if R.get('achados') else '<p>sem alertas estáticos</p>')
        if Q:
            h += f'<h4>QA do render — {selo(Q["veredito"])}</h4>' + tabela(['Item', 'Status', 'Detalhe'], [[e(i['item']), selo(i['status']), e(i['detalhe'])] for i in Q['itens']])
        else: h += vazio('render ainda não passou pelo QA')
        if j.get('video'): h += f'<p>🎬 <a href="{e(acoes["video"](j))}">{e(j["video"])}</a></p>'
        h += '<h4>Histórico</h4>' + tabela(['Quando', 'Tipo', 'Etapa', 'Detalhe'], [[e(x['quando'][:19]), e(x['tipo']), e(x['etapa']), e(json.dumps({k: v for k, v in x.items() if k not in ('quando', 'tipo', 'etapa')}, ensure_ascii=False))[:200]] for x in j['historico']]) + '</details>'
    return h

def aba_analytics(D, acoes):
    M = D['metricas']; r = D['rel']
    h = f'<p class="aviso">Fonte das métricas: importação manual de CSV (YouTube Analytics API não configurada). Nenhum número desta aba é estimado.</p>' + acoes['importar']
    h += '<h3>Métricas importadas</h3>' + (tabela(AN.CAMPOS, [[e(x.get(c, '')) for c in AN.CAMPOS] for x in M]) if M else vazio('nenhuma métrica importada ainda — sem dados, sem conclusões'))
    h += '<h3>Previsão × resultado</h3>' + f'<p>{e(r["conclusao"])}</p>' + (f'<pre>{e(json.dumps({k: v for k, v in r.items() if k not in ("conclusao",)}, ensure_ascii=False, indent=1))}</pre>' if 'previsao_x_views7d' in r else '')
    h += '<h3>Laboratório de testes A/B</h3>' + (tabela(['ID', 'Hipótese', 'Variável', 'Métrica', 'Variantes', 'Resultado'], [[e(x['id']), e(x['hipotese']), e(x['variavel']), e(x['metrica']), e(', '.join(f'{k}: {v["video_id"]}' for k, v in x['variantes'].items())), e((x.get('resultado') or {}).get('decisao', 'não avaliado'))] for x in D['exps']]) if D['exps'] else vazio('nenhum experimento criado'))
    return h

def aba_config(D):
    c = D['cfg']; b = D['bib']
    h = '<h3>Integrações</h3>' + tabela(['Integração', 'Status', 'Detalhe'], [[e(i['nome']), selo(i['status']), e(i['detalhe'])] for i in D['integ']])
    h += '<h3>Consenso</h3>' + tabela(['Regra', 'Valor'], [[e(k), e(v)] for k, v in c['consenso'].items()])
    h += '<h3>Produção e limites</h3>' + tabela(['Chave', 'Valor'], [[e(k), e(v)] for k, v in {**c['producao'], **c['shorts'], **c['automacao']}.items()])
    h += f'<h3>Biblioteca (derivada do código)</h3><p><b>{len(b["personagens"])} personagens:</b> ' + e(', '.join(f'{k} ({v["nome"]})' for k, v in b['personagens'].items())) + '</p>'
    h += f'<p><b>Trilhas originais:</b> {e(", ".join(b["trilhas"]))} · <b>Mundos do Portal:</b> {e(", ".join(b["mundos_portal"]))}</p>'
    h += f'<p><b>Efeitos visuais:</b> {e(", ".join(b["efeitos_visuais"]))}</p><p><b>Efeitos sonoros:</b> {e(", ".join(b["efeitos_sonoros"]))}</p>'
    return h + '<p class="mut">Editar: <code>tools/estudio_mago/magopixel3/config.json</code></p>'

CSS = """:root{--bg:#120a1f;--p:#1d1230;--t:#efe6ff;--m:#a89bc2;--a:#ffd21e;--l:#33224d}
@media (prefers-color-scheme: light){:root:not([data-theme=dark]){--bg:#f6f2fb;--p:#fff;--t:#1d1230;--m:#5e5375;--a:#8a5a00;--l:#ddd2ee}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t);font:15px/1.45 system-ui,sans-serif}
header{padding:18px 16px 0}h1{margin:0;font-size:22px;letter-spacing:.06em}h1 span{color:var(--a)}header p{margin:4px 0 0;color:var(--m);font-size:13px}
nav{display:flex;gap:4px;flex-wrap:wrap;padding:12px 16px;position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--l);z-index:2}
nav label{padding:7px 12px;border-radius:8px;cursor:pointer;color:var(--m);font-weight:600}input[name=t]{display:none}
main{padding:0 16px 40px;max-width:1200px}section{display:none}
#t1:checked~nav label[for=t1],#t2:checked~nav label[for=t2],#t3:checked~nav label[for=t3],#t4:checked~nav label[for=t4],#t5:checked~nav label[for=t5],#t6:checked~nav label[for=t6]{background:var(--p);color:var(--a)}
#t1:checked~main #s1,#t2:checked~main #s2,#t3:checked~main #s3,#t4:checked~main #s4,#t5:checked~main #s5,#t6:checked~main #s6{display:block}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:16px}.card{background:var(--p);border:1px solid var(--l);border-radius:10px;padding:12px}.card b{display:block;font-size:28px;color:var(--a)}.card span{color:var(--m);font-size:13px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px;margin:6px 0 14px}th,td{border-bottom:1px solid var(--l);padding:6px 8px;text-align:left;vertical-align:top}th{color:var(--m);font-weight:600}
.selo{padding:2px 7px;border-radius:99px;font-size:12px;font-weight:700;white-space:nowrap}.ok{background:#1f7a3a;color:#fff}.bad{background:#a3243b;color:#fff}.warn{background:#b8860b;color:#fff}.info{background:#2c5ea8;color:#fff}.na{background:#555;color:#fff}.mut{color:var(--m)}
.vazio{color:var(--m);font-style:italic}.aviso{background:var(--p);border-left:3px solid var(--a);padding:8px 10px}
.ag{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;margin:14px 0}.agc{background:var(--p);border:1px solid;border-radius:10px;padding:10px}.agc p{margin:6px 0;font-size:13px;color:var(--m)}code{font-size:12px}
details{background:var(--p);border:1px solid var(--l);border-radius:8px;padding:8px 10px;margin:8px 0}summary{cursor:pointer}
.pipe{display:flex;flex-wrap:wrap;gap:4px}.pipe span{font-size:12px;padding:3px 7px;border-radius:6px;border:1px solid var(--l);color:var(--m)}.pipe .feito{background:#1f7a3a;color:#fff;border-color:#1f7a3a}.pipe .atual{background:var(--a);color:#120a1f;font-weight:700}
button{background:var(--a);color:#120a1f;border:0;border-radius:7px;padding:6px 10px;font-weight:700;cursor:pointer}button.r{background:#a3243b;color:#fff}form{display:inline}pre{white-space:pre-wrap;font-size:12px}a{color:var(--a)}"""

def acoes_estaticas():
    return dict(aprovar=lambda j: f'<code>python3 fabrica.py aprovar {e(j["id"])}</code>', video=lambda j: 'file://' + j['video'],
                importar='<p>Importar: <code>python3 analytics.py importar arquivo.csv</code> (colunas: ' + e(', '.join(AN.CAMPOS)) + ')</p>')

def gerar(acoes=None, saida=None):
    D = coletar(); A = acoes or acoes_estaticas()
    abas = [('Dashboard', aba_dashboard(D, A)), ('Agentes', aba_agentes(D)), ('Ideias', aba_ideias(D)), ('Produção', aba_producao(D, A)), ('Analytics', aba_analytics(D, A)), ('Configurações', aba_config(D))]
    doc = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MAGOPIXEL STUDIO</title><style>{CSS}</style></head><body>'
           f'<header><h1>MAGOPIXEL <span>STUDIO</span></h1><p>Gerado em {e(N.agora())} a partir de tools/estudio_mago/magopixel3/dados — nenhum valor escrito à mão</p></header>'
           + ''.join(f'<input type="radio" name="t" id="t{i + 1}"{" checked" if i == 0 else ""}>' for i in range(6))
           + '<nav>' + ''.join(f'<label for="t{i + 1}">{n}</label>' for i, (n, _) in enumerate(abas)) + '</nav><main>'
           + ''.join(f'<section id="s{i + 1}"><h2>{n}</h2>{c}</section>' for i, (n, c) in enumerate(abas)) + '</main></body></html>')
    if saida is not False:
        p = saida or N.dados('studio.html')
        with open(p, 'w', encoding='utf-8') as f: f.write(doc)
    return doc
if __name__ == '__main__': gerar(); print(N.dados('studio.html'))
