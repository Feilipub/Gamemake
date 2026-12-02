"""MAGOPIXEL 3.0 — motor de roteiros: formato, validação e ANÁLISE DE RETENÇÃO ANTES de produzir.

Estrutura de referência (não é regra rígida; a análise mede, não impõe):
  hook (0–2 s) → desenvolvimento (2–6 s) → progressão (6–20 s) → clímax (20–35 s) → recompensa (final)
Formato do roteiro (dados/roteiros/<ID>.json):
  {id, ideia, formato:'podcast', convidado:<chave da biblioteca>, titulo, gancho_tela:[l1,l2], proximo, trilha,
   falas:[{quem:'M'|'convidado', texto (números POR EXTENSO para a voz), legenda (opcional, com algarismos), emocao, gesto,
           pausa, bloco:'hook'|'desenvolvimento'|'progressao'|'climax'|'recompensa', risada:'M'|'both', foto:<chave>}],
   fotos:{chave:{fonte:'NASA:id'|'OV:busca#n', legenda}}, fontes:[...], titulo_publicacao, descricao}"""
import re
import nucleo as N
EMOCOES = {'happy', 'wide', 'curious', 'serious', 'sad', 'mystic', 'scared', 'angry'}
GESTOS = {'rest', 'point', 'hand', 'cast', 'chest', 'shrug', 'think', 'count', 'slap', 'clap', 'facepalm'}
BLOCOS = ['hook', 'desenvolvimento', 'progressao', 'climax', 'recompensa']
CPS = 14.5                                                                                     # measured Chatterbox PT pace ~14–15 characters/s

def duracao_estimada(texto): return max(0.6, len(texto) / CPS)
def linha_do_tempo(R):
    t = 0.05; out = []
    for i, f in enumerate(R['falas']):
        d = duracao_estimada(f['texto']); out.append(dict(i=i, a=round(t, 2), b=round(t + d, 2), quem=f['quem'], bloco=f.get('bloco')))
        t += d + 0.25 + f.get('pausa', 0) + (0.45 if f.get('risada') else 0)
    return out, round(t, 1)

def validar(R, bib=None):
    """erros bloqueiam a produção; avisos vão para o relatório"""
    bib = bib or N.biblioteca(); E, A = [], []
    if R.get('formato') != 'podcast': E.append(f'formato "{R.get("formato")}" ainda não tem compilador automático (só "podcast")')
    if R.get('convidado') not in bib['personagens']: E.append(f'convidado "{R.get("convidado")}" não está na biblioteca ({len(bib["personagens"])} personagens)')
    if R.get('trilha') and R['trilha'] not in bib['trilhas']: E.append(f'trilha "{R["trilha"]}" não existe (opções: {bib["trilhas"]})')
    if not R.get('falas'): E.append('sem falas'); return E, A
    for i, f in enumerate(R['falas']):
        if f.get('quem') not in ('M', 'convidado'): E.append(f'fala {i}: quem deve ser "M" ou "convidado"')
        if f.get('emocao') not in EMOCOES: E.append(f'fala {i}: emoção "{f.get("emocao")}" inválida')
        if f.get('gesto') not in GESTOS: E.append(f'fala {i}: gesto "{f.get("gesto")}" inválido')
        if f.get('bloco') not in BLOCOS: E.append(f'fala {i}: bloco "{f.get("bloco")}" inválido')
        if re.search(r'\d', f.get('texto', '')): A.append(f'fala {i}: algarismos no texto falado (a voz pode ler errado) — escreva por extenso e use "legenda"')
        if f.get('foto') and f['foto'] not in (R.get('fotos') or {}): E.append(f'fala {i}: foto "{f["foto"]}" não declarada em fotos')
        if len(f.get('texto', '').split()) > 28: A.append(f'fala {i}: {len(f["texto"].split())} palavras numa fala só (risco de abandono)')
    if R['falas'][0].get('bloco') != 'hook': E.append('a primeira fala precisa ser o hook')
    if len(R['falas'][0].get('texto', '').split()) > 14: A.append('hook com mais de 14 palavras: passa dos 2 primeiros segundos')
    if not any(f.get('bloco') == 'climax' for f in R['falas']): E.append('roteiro sem clímax (nenhuma revelação)')
    if R['falas'][-1].get('bloco') != 'recompensa': A.append('a última fala não está marcada como recompensa')
    ordem = [BLOCOS.index(f['bloco']) for f in R['falas'] if f.get('bloco') in BLOCOS]
    if any(b < a for a, b in zip(ordem, ordem[1:])): A.append('blocos fora de ordem (ex.: volta para desenvolvimento depois do clímax)')
    if not (R.get('gancho_tela') and len(R['gancho_tela']) == 2): E.append('gancho_tela precisa de 2 linhas')
    return E, A

def analise_retencao(R):
    """análise ESTÁTICA (antes de gravar): onde a atenção pode cair. Valores medidos, sem veredito de gosto."""
    tl, dur = linha_do_tempo(R); achados = []
    hook = tl[0]['b']
    if hook > 2.5: achados.append(dict(tipo='hook_longo', em=0, detalhe=f'o hook leva ~{hook:.1f} s para ser dito'))
    for x, f in zip(tl, R['falas']):
        d = x['b'] - x['a']
        if d > 7.0: achados.append(dict(tipo='fala_longa', em=x['a'], detalhe=f'fala {x["i"]} dura ~{d:.1f} s sem troca de voz'))
    seq = 1
    for a, b in zip(tl, tl[1:]):
        seq = seq + 1 if a['quem'] == b['quem'] else 1
        if seq == 3: achados.append(dict(tipo='monologo', em=b['a'], detalhe='3 falas seguidas da mesma voz: precisa de acontecimento visual'))
    clim = [x for x in tl if x['bloco'] == 'climax']
    if clim and clim[0]['a'] / max(1, dur) > 0.8: achados.append(dict(tipo='clímax_tardio', em=clim[0]['a'], detalhe=f'a revelação começa a {clim[0]["a"] / dur * 100:.0f}% do vídeo'))
    fim = R['falas'][-1]['texto'].strip()
    gatilho_comentario = fim.endswith('?') or any('coment' in f['texto'].lower() for f in R['falas'])
    if not gatilho_comentario: achados.append(dict(tipo='sem_gatilho_de_comentario', em=dur, detalhe='nenhuma pergunta ou convite a comentar'))
    if dur > 60: achados.append(dict(tipo='duracao', em=dur, detalhe=f'~{dur:.0f} s: acima de 60 s, uma reivindicação do Content ID bloqueia o Short (Ajuda do YouTube)'))
    return dict(duracao_estimada_s=dur, hook_s=round(hook, 1), falas=len(tl), achados=achados, linha_do_tempo=tl)
