"""MAGOPIXEL 3.0 — compilador: roteiro + storyboard (JSON escritos pelos agentes) → episódio do motor 7.
Gera reels/podcast/p3_<id>.py (formato idêntico aos episódios feitos à mão) apontando para FX='fx_storyboard' e para o
storyboard; nada nos motores é alterado. Valida tudo contra a BIBLIOTECA derivada do código antes de escrever."""
import os, re, json
import nucleo as N, roteiro as RT

def slug(s): return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')
def validar_storyboard(S, R, bib):
    E = []; n = len(R['falas'])
    for k, ev in enumerate(S.get('eventos', [])):
        if ev.get('efeito') not in bib['efeitos_visuais']: E.append(f'evento {k}: efeito visual "{ev.get("efeito")}" não existe na biblioteca')
        if not 0 <= int(ev.get('fala', -1)) < n: E.append(f'evento {k}: fala {ev.get("fala")} fora do roteiro')
    for k, s in enumerate(S.get('sons', [])):
        if s.get('som') not in bib['efeitos_sonoros']: E.append(f'som {k}: "{s.get("som")}" não existe na biblioteca')
        if not 0 <= int(s.get('fala', -1)) < n: E.append(f'som {k}: fala {s.get("fala")} fora do roteiro')
    return E

def proximo_episodio(pid, pasta):
    """episode number = last hand-made episode (EP in podcast scripts other than p3_*) + this job's sequence number"""
    import glob
    eps = [int(m) for f in glob.glob(os.path.join(pasta, '*.py')) if not os.path.basename(f).startswith('p3_')
           for m in re.findall(r'^EP = (\d+)', open(f, encoding='utf-8').read(), re.M)]
    return (max(eps) if eps else 0) + int(re.findall(r'(\d+)$', pid)[0] if re.findall(r'(\d+)$', pid) else 1)

def compilar(pid, ep=None):
    c = N.cfg(); bib = N.biblioteca()
    R = N.ler(N.dados('roteiros', f'{pid}.json')); S = N.ler(N.dados('storyboards', f'{pid}.json'), {'eventos': [], 'sons': [], 'silencios': []})
    if R is None: raise SystemExit(f'roteiro {pid} não encontrado')
    erros, avisos = RT.validar(R, bib); erros += validar_storyboard(S, R, bib)
    if erros: raise SystemExit('não compilado:\n- ' + '\n- '.join(erros))
    p = bib['personagens'][R['convidado']]; mod = 'p3_' + slug(pid)
    sb_path = os.path.join(c['pasta_reels'], 'podcast', f'{mod}_storyboard.json')
    with open(sb_path, 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False, indent=1)
    img = {k: (v['fonte'], v['legenda']) for k, v in (R.get('fotos') or {}).items()}
    L = []
    for f in R['falas']:
        fl = {}
        if f.get('legenda'): fl['cap'] = f['legenda']
        if f.get('pausa'): fl['pause'] = float(f['pausa'])
        if f.get('risada'): fl['laugh'] = f['risada']
        if f.get('foto'): fl['img'] = f['foto']
        quem = 'M' if f['quem'] == 'M' else p['letra']
        L.append((quem, f['texto'], f['emocao'], f['gesto'], fl))
    ep = ep or R.get('episodio') or proximo_episodio(pid, os.path.join(c['pasta_reels'], 'podcast'))
    src = [f'"""MAGOPIXEL 3.0 · {pid} — gerado pelo compilador a partir de dados/roteiros/{pid}.json e dados/storyboards/{pid}.json. NÃO edite à mão: edite o roteiro/storyboard e recompile."""',
           f"GUEST = {p['letra']!r}; GUEST_FN = {R['convidado']!r}; OUT = {mod!r}; OUT7 = {mod!r}; VOZ = {'dub_' + mod!r}; MUSIC = {'tr:' + R.get('trilha', 'orbita')!r}; HALF = True; TIGHT = True",
           f"EP = {int(ep)}; NEXT = {R.get('proximo', 'COMENTA QUEM VOCÊ QUER AQUI!').upper()!r}",
           f"HOOK = {[x.upper() for x in R['gancho_tela']]!r}",
           f"CAM_DX = 0; CAM_DY = {int(S.get('camera', {}).get('CAM_DY', 10))}; FX = 'fx_storyboard'; STORYBOARD = {sb_path!r}",
           f"SAY = {R.get('pronuncia', {})!r}", f"IMG = {img!r}", "L = []"]
    src += [f"L.append({x!r})" for x in L]
    out = os.path.join(c['pasta_reels'], 'podcast', mod + '.py')
    with open(out, 'w', encoding='utf-8') as f: f.write('\n'.join(src) + '\n')
    N.log('compilado', id=pid, modulo=mod, avisos=avisos)
    return dict(modulo=mod, arquivo=out, storyboard=sb_path, avisos=avisos, retencao=RT.analise_retencao(R))
