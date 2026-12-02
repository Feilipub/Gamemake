"""MAGOPIXEL 3.0 — FÁBRICA: fila de produção com etapas, recuperação de falhas, limites de recursos e registro.

Etapas de cada vídeo (dados/fila/<ID>.json):
  roteiro            AGENTE Storytelling Master escreve dados/roteiros/<ID>.json
  revisao_roteiro    AGENTE Viral Quality Analyst → dados/relatorios/<ID>_revisao_roteiro.json {veredito: aprovado|revisar}
  storyboard         AGENTES Animation Director + Audio Master → dados/storyboards/<ID>.json
  compilar           máquina: roteiro+storyboard → episódio do motor 7
  dublagem           máquina: Chatterbox com conferência por reconhecimento de voz e trava contra fala inventada
  render             máquina: motor 7 (1 render por vez)
  qa                 máquina: controle técnico + retenção + fala → dados/relatorios/<ID>_qa.json
  revisao_final      AGENTE Viral Quality Analyst assiste ao relatório e quadros → <ID>_revisao_final.json
  aguardando_aprovacao  HUMANO aprova (publicação automática desligada por padrão)
Regras: cada etapa de máquina tem tempo máximo e N tentativas; depois disso o trabalho fica 'falhou' com o erro registrado
(nada roda para sempre); só um executor por vez (trava de arquivo); antes de dublar/renderizar confere espaço em disco.
uso:
  python3 fabrica.py ciclo-novo "pedido"         -> cria dados/decisoes/CNNN/ (pesquisa e ideias vêm dos agentes)
  python3 fabrica.py consenso CNNN               -> decide (consenso.py) e mostra o que volta para revisão
  python3 fabrica.py enfileirar CNNN             -> cria um trabalho por ideia selecionada
  python3 fabrica.py rodar [--max N]             -> avança etapas de máquina e confere entregas dos agentes
  python3 fabrica.py status                      -> fila
  python3 fabrica.py refazer P3-NNN "motivo"     -> correção de motor: recompila e renderiza de novo (passa pelo QA outra vez)
  python3 fabrica.py aprovar P3-NNN | rejeitar P3-NNN "motivo"   (decisão humana)"""
import os, sys, json, glob, shutil, fcntl, subprocess, time
import nucleo as N, consenso as K, roteiro as RT
ETAPAS = ['roteiro', 'revisao_roteiro', 'storyboard', 'compilar', 'dublagem', 'render', 'qa', 'revisao_final', 'aguardando_aprovacao', 'aprovado']
AGENTE_DA_ETAPA = {'roteiro': 'narrativa', 'revisao_roteiro': 'analista', 'storyboard': 'animacao+audio', 'revisao_final': 'analista', 'aguardando_aprovacao': 'HUMANO'}
MAQUINA = {'compilar', 'dublagem', 'render', 'qa'}

def job_path(jid): return N.dados('fila', f'{jid}.json')
def jobs(): return [N.ler(p) for p in sorted(glob.glob(N.dados('fila', 'P3-*.json')))]
def salvar(j): j['atualizado'] = N.agora(); N.gravar(job_path(j['id']), j)
def evento(j, tipo, **kw): j['historico'].append(dict(quando=N.agora(), tipo=tipo, etapa=j['etapa'], **kw)); N.log('fabrica', id=j['id'], tipo=tipo, etapa=j['etapa'], **kw)
def avancar_para(j, etapa, motivo=''):
    evento(j, 'transicao', para=etapa, motivo=motivo); j['etapa'] = etapa; j.pop('pendencia', None)   # a pending item belongs to the stage being left
    j['estado'] = 'pronto' if etapa in MAQUINA else ('aguardando_humano' if etapa == 'aguardando_aprovacao' else ('concluido' if etapa == 'aprovado' else 'aguardando_agente'))

def ciclo_novo(pedido):
    N.garantir_pastas(); n = len(glob.glob(N.dados('decisoes', 'C*'))) + 1; cid = f'C{n:03d}'
    os.makedirs(K.pasta(cid), exist_ok=True)
    bib = N.biblioteca(); cat = N.ler(os.path.join(N.ESTUDIO, 'war_room', 'dados', 'catalogo.json'), {'videos': []})['videos']
    prod = [dict(titulo=j['titulo'], tema=j.get('ideia', '')) for j in jobs() if j]
    N.gravar(os.path.join(K.pasta(cid), 'contexto.json'), dict(ciclo=cid, pedido=pedido, criado=N.agora(), biblioteca=bib, catalogo=cat + prod,
             rubrica=N.cfg()['consenso']['rubrica'], regras=N.cfg()['consenso'], videos_por_ciclo=N.cfg()['producao']['videos_por_ciclo'],
             metricas_reais=_metricas_resumo(), limites=['formato automático: podcast do Mago com convidado da biblioteca', 'sem conteúdo de terceiros protegido', 'fatos conferíveis com fonte', 'até 60 s (Content ID)']))
    N.log('ciclo_novo', ciclo=cid); return cid
def _metricas_resumo():
    p = N.dados('analytics', 'metricas.csv')
    return 'nenhuma métrica real importada ainda — não presuma desempenho' if not os.path.exists(p) else f'ver {p}'

def enfileirar(cid):
    D = N.ler(os.path.join(K.pasta(cid), 'decisao.json'))
    if not D: raise SystemExit('rode o consenso antes')
    I = K.ideias_atuais(K.carregar(cid)); criados = []
    ja = {(j['ciclo'], j['ideia']) for j in jobs() if j}
    for iid in D['selecionadas']:
        if (cid, iid) in ja: continue                                                          # idempotent: re-running after a revision round never duplicates
        n = len(glob.glob(N.dados('fila', 'P3-*.json'))) + 1; jid = f'P3-{n:03d}'
        r = next(x for x in D['resultados'] if x['id'] == iid)
        j = dict(id=jid, ciclo=cid, ideia=iid, titulo=I[iid].get('titulo'), nota_consenso=r['media'], etapa='roteiro', estado='aguardando_agente', tentativas={}, revisoes={}, historico=[], criado=N.agora())
        evento(j, 'criado', ideia=iid); salvar(j); criados.append(jid)
    return criados

def espaco_livre_mb(p): return shutil.disk_usage(p).free / 1e6
def _sh(cmd, timeout, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env); return r.returncode, (r.stdout[-2000:] + r.stderr[-2000:])

def executar_etapa(j):
    c = N.cfg(); P = c['producao']; jid = j['id']; reels = c['pasta_reels']; mod = 'p3_' + jid.lower().replace('-', '_')
    if j['etapa'] in ('dublagem', 'render') and espaco_livre_mb(reels) < P['espaco_minimo_livre_mb']:
        raise RuntimeError(f'espaço em disco abaixo de {P["espaco_minimo_livre_mb"]} MB: etapa adiada')
    if j['etapa'] == 'compilar':
        import compilador as CP; r = CP.compilar(jid, ep=j.get('episodio')); j['modulo'] = r['modulo']; j['retencao_estimada'] = r['retencao']; j['avisos'] = r['avisos']; return
    if j['etapa'] == 'dublagem':
        env = dict(os.environ, HF_HOME=c['hf_home'], HF_HUB_OFFLINE='1')
        rc, out = _sh([c['python_dublagem'], os.path.join(reels, 'geracao2', 'dub2.py'), mod], P['tempo_maximo_etapa_s']['dublagem'], env)
        if rc: raise RuntimeError('dublagem falhou: ' + out[-400:])
        rc, out = _sh([c['python_dublagem'], os.path.join(reels, 'geracao2', 'dub2.py'), mod, 'limpar'], 600, env)
        if rc: raise RuntimeError('limpeza da dublagem falhou: ' + out[-400:])
        j['dublagem'] = [l for l in out.splitlines() if l.startswith(('cortado', 'DUR'))]; return
    if j['etapa'] == 'render':
        rc, out = _sh(['python3', os.path.join(reels, 'podcast', 'motor7.py'), mod], P['tempo_maximo_etapa_s']['render'], dict(os.environ, MEDIA_OFFLINE=os.environ.get('MEDIA_OFFLINE', '')))
        if rc: raise RuntimeError('render falhou: ' + out[-400:])
        dst = os.path.join(c['pasta_midia'], jid); os.makedirs(dst, exist_ok=True)
        shutil.move(os.path.join(reels, mod + '.mp4'), os.path.join(dst, f'{jid}.mp4'))
        j['video'] = os.path.join(dst, f'{jid}.mp4'); j['qa_audio'] = [l for l in out.splitlines() if l.startswith('QA')]; return
    if j['etapa'] == 'qa':
        import qa as Q; R = N.ler(N.dados('roteiros', f'{jid}.json'))
        rel = Q.avaliar(j['video'], ' '.join(f['texto'] for f in R['falas']), N.dados('relatorios', f'{jid}_qa.json'))
        j['qa'] = rel['veredito']
        if rel['veredito'] == Q.FALHA: raise RuntimeError('QA reprovou: ' + '; '.join(f"{i['item']}: {i['detalhe']}" for i in rel['itens'] if i['status'] == Q.FALHA))
        return

def _hash(p):
    import hashlib
    return hashlib.sha1(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
ENTREGA = {'roteiro': ('roteiros', '{}.json'), 'storyboard': ('storyboards', '{}.json')}
def _entrega(j, etapa): return N.dados(ENTREGA[etapa][0], ENTREGA[etapa][1].format(j['id']))
def _devolver(j, etapa, motivo):
    """send the job back to an agent stage and remember the current deliverable: only a NEW version advances it again"""
    if etapa in ENTREGA: j.setdefault('aguardando_nova_versao', {})[etapa] = _hash(_entrega(j, etapa))
    avancar_para(j, etapa, motivo)
def _nova_versao(j, etapa):
    h = _hash(_entrega(j, etapa)); antigo = (j.get('aguardando_nova_versao') or {}).get(etapa)
    if h is None: return False
    if antigo is not None and h == antigo: j['pendencia'] = [f'aguardando nova versão de {etapa} pedida na revisão']; return False
    j.get('aguardando_nova_versao', {}).pop(etapa, None); j.pop('pendencia', None); return True

def conferir_agentes(j):
    """etapas de agente avançam sozinhas quando a entrega existe e é válida"""
    jid = j['id']; max_rev = N.cfg()['consenso']['rodadas_maximas_de_revisao']
    if j['etapa'] == 'roteiro':
        R = N.ler(N.dados('roteiros', f'{jid}.json'))
        if R and _nova_versao(j, 'roteiro'):
            erros, avisos = RT.validar(R)
            if erros: evento(j, 'roteiro_invalido', erros=erros); j['pendencia'] = erros; return
            j['retencao_estimada'] = RT.analise_retencao(R); avancar_para(j, 'revisao_roteiro', 'roteiro válido')
    elif j['etapa'] in ('revisao_roteiro', 'revisao_final'):
        nome = 'revisao_roteiro' if j['etapa'] == 'revisao_roteiro' else 'revisao_final'
        rv = N.ler(N.dados('relatorios', f'{jid}_{nome}.json'))
        if not rv or rv.get('rodada', 1) <= j['revisoes'].get(nome, 0): return
        if rv.get('veredito') not in ('aprovado', 'revisar'):                                  # unknown verdict = NOT ASSESSED, never read as approval or as revision
            j['pendencia'] = [f'{nome}: veredito "{rv.get("veredito")}" inválido (use aprovado|revisar) — NÃO AVALIADO']; evento(j, 'veredito_invalido', valor=rv.get('veredito')); return
        if rv.get('veredito') == 'aprovado':
            nr = rv.get('notas_rubrica') or {}; rub = N.cfg()['consenso']['rubrica']; tot = sum(nr[k] for k in rub if isinstance(nr.get(k), (int, float))) if nr else None
            if nome == 'revisao_final' and tot is not None and tot < N.cfg()['consenso']['nota_minima']:
                j['ressalva'] = f'aprovado pelo Quality Analyst com nota {tot} (< {N.cfg()["consenso"]["nota_minima"]}): ' + str(rv.get('motivo', ''))[:400]   # shown to the human, never hidden
            avancar_para(j, 'storyboard' if nome == 'revisao_roteiro' else 'aguardando_aprovacao', 'Quality Analyst aprovou' + (' com ressalva' if j.get('ressalva') else ''))
        else:
            j['revisoes'][nome] = rv.get('rodada', 1)
            if j['revisoes'][nome] >= max_rev:                                                  # limit reached: final decision, documented, never an endless loop
                j['ressalva'] = rv.get('motivo')
                if nome == 'revisao_final': avancar_para(j, 'aguardando_aprovacao', f'limite de revisões: decisão final documentada ({rv.get("motivo", "")})')
                else: j['estado'] = 'falhou'; j['erro'] = f'roteiro reprovado {max_rev}× pelo Quality Analyst: {rv.get("motivo", "")}'; evento(j, 'reprovado_no_limite')
            else: _devolver(j, 'roteiro' if nome == 'revisao_roteiro' else rv.get('voltar_para', 'storyboard'), 'Quality Analyst pediu revisão: ' + str(rv.get('motivo', '')))
    elif j['etapa'] == 'storyboard':
        S = N.ler(N.dados('storyboards', f'{jid}.json'))
        if not S: return
        falta = [k for k, ag in (('eventos', 'Animation Director'), ('sons', 'Audio Master')) if not S.get(k)]
        if falta: j['pendencia'] = [f'storyboard sem "{k}"' for k in falta]; return                 # both halves (AD + AU) must be delivered
        if _nova_versao(j, 'storyboard'): avancar_para(j, 'compilar', 'storyboard entregue (visual + som)')

def rodar(max_jobs=99):
    N.garantir_pastas(); lock = open(N.dados('fila', '.lock'), 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: print('outro executor já está rodando — saindo'); return
    feitos = 0
    for jid in [x['id'] for x in jobs() if x]:
        if feitos >= max_jobs: break
        j = N.ler(job_path(jid))                                                               # fresh read: a human decision or 'refazer' made while an earlier job ran is never overwritten
        progresso = True
        while progresso and j['estado'] not in ('falhou', 'concluido', 'aguardando_humano'):
            progresso = False; antes = j['etapa']
            if j['etapa'] in MAQUINA:
                t0 = time.time(); evento(j, 'inicio'); j['estado'] = 'executando'; salvar(j)
                try:
                    executar_etapa(j); evento(j, 'ok', segundos=round(time.time() - t0, 1))
                    avancar_para(j, ETAPAS[ETAPAS.index(j['etapa']) + 1]); progresso = True
                except (Exception, SystemExit) as e:
                    n = j['tentativas'][j['etapa']] = j['tentativas'].get(j['etapa'], 0) + 1
                    evento(j, 'erro', tentativa=n, erro=str(e)[:500])
                    if 'QA reprovou' in str(e) or n >= N.cfg()['producao']['tentativas_por_etapa']: j['estado'] = 'falhou'; j['erro'] = str(e)[:500]
                    else: j['estado'] = 'pronto'; progresso = True
            else:
                conferir_agentes(j); progresso = j['etapa'] != antes
            salvar(j)
        feitos += 1
    return [dict(id=j['id'], etapa=j['etapa'], estado=j['estado']) for j in jobs()]

def refazer(jid, motivo):
    """orchestrator correction (engine/compiler fix): recompile and re-render with the SAME approved script and storyboard.
    Logged with the reason; never used to skip an agent review — the job goes through QA and final review again."""
    if not motivo or len(motivo) < 10: raise SystemExit('refazer exige motivo (≥ 10 caracteres)')
    j = N.ler(job_path(jid))
    if j['etapa'] in ('roteiro', 'revisao_roteiro', 'storyboard'): raise SystemExit(f'{jid} ainda não foi compilado ({j["etapa"]})')
    evento(j, 'refazer', motivo=motivo)
    for nome in ('revisao_final',):                                                            # an existing review judged the OLD render: mark it consumed so only a new one counts
        rv = N.ler(N.dados('relatorios', f'{jid}_{nome}.json'))
        if rv: j['revisoes'][nome] = max(j['revisoes'].get(nome, 0), rv.get('rodada', 1))
    avancar_para(j, 'compilar', 'correção do orquestrador: ' + motivo); j['tentativas'] = {}; j.pop('erro', None); salvar(j); return j

def decidir_humano(jid, aprovar, motivo=''):
    j = N.ler(job_path(jid))
    if j['etapa'] != 'aguardando_aprovacao': raise SystemExit(f'{jid} está em "{j["etapa"]}", não em aguardando_aprovacao')
    if aprovar: avancar_para(j, 'aprovado', 'aprovado por humano'); j['estado'] = 'concluido'
    else: evento(j, 'rejeitado_humano', motivo=motivo); j['estado'] = 'falhou'; j['erro'] = 'rejeitado por humano: ' + motivo
    salvar(j); return j

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    if a[0] == 'ciclo-novo': print(ciclo_novo(' '.join(a[1:])))
    elif a[0] == 'consenso':
        C = K.carregar(a[1]); er = K.validar(C)
        if er: print('ERROS:\n' + '\n'.join(er)); sys.exit(1)
        D = K.decidir(C); print(json.dumps({k: D[k] for k in ('status', 'faltas', 'selecionadas', 'a_revisar', 'decisao_final')}, ensure_ascii=False))
        for r in D['resultados']: print(f"{r['id']:4s} {r['status']:12s} {r.get('media', '—')!s:5s} {r['motivo']}")
    elif a[0] == 'enfileirar': print(enfileirar(a[1]))
    elif a[0] == 'rodar': print(json.dumps(rodar(int(a[a.index('--max') + 1]) if '--max' in a else 99), ensure_ascii=False, indent=1))
    elif a[0] == 'status':
        for j in jobs(): print(f"{j['id']}  {j['etapa']:22s} {j['estado']:18s} {j.get('titulo', '')[:60]}" + (f"  ERRO: {j['erro'][:80]}" if j.get('erro') else ''))
    elif a[0] == 'refazer': print(refazer(a[1], ' '.join(a[2:]))['etapa'])
    elif a[0] == 'aprovar': print(decidir_humano(a[1], True)['estado'])
    elif a[0] == 'rejeitar': print(decidir_humano(a[1], False, ' '.join(a[2:]))['estado'])
    else: print(__doc__)
