"""MAGOPIXEL 3.0 — núcleo: caminhos, configuração, leitura/escrita, registro de execução e a BIBLIOTECA (personagens,
mundos, trilhas, efeitos) DERIVADA do código existente — nunca uma lista escrita à mão que envelhece."""
import os, re, json, glob, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ESTUDIO = os.path.dirname(HERE)
DADOS = os.path.join(HERE, 'dados')
PASTAS = ['research', 'ideias', 'decisoes', 'roteiros', 'storyboards', 'audio', 'producoes', 'analytics', 'experimentos', 'relatorios', 'fila', 'logs']

def cfg():
    with open(os.path.join(HERE, 'config.json'), encoding='utf-8') as f: c = json.load(f)
    c['pasta_reels'] = os.path.expandvars(c['pasta_reels']); c['pasta_midia'] = os.path.expandvars(c['pasta_midia'])
    return c
def dados(*p): return os.path.join(DADOS, *p)
def ler(p, padrao=None):
    if not os.path.exists(p): return padrao
    with open(p, encoding='utf-8') as f: return json.load(f)
def gravar(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)                                                                         # atomic: a crash never leaves half a file
def agora(): return datetime.datetime.now().isoformat(timespec='seconds')
def log(evento, **kw):
    os.makedirs(dados('logs'), exist_ok=True)
    linha = dict(quando=agora(), evento=evento, **kw)
    with open(dados('logs', datetime.date.today().isoformat() + '.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(linha, ensure_ascii=False) + '\n')
    return linha
def garantir_pastas():
    for p in PASTAS: os.makedirs(dados(p), exist_ok=True)

def biblioteca(pasta_podcast=None):
    """Personagens = pares (GUEST, GUEST_FN) dos roteiros já produzidos + nome (biblia.CAST) + voz (dublagem.VOICES).
    Mundos do Portal = chaves de PAL em geracao2/jornada.py. Trilhas = STYLE de trilha.py. Derivado do código a cada chamada."""
    c = cfg(); pod = pasta_podcast or os.path.join(c['pasta_reels'], 'podcast')
    pares = {}
    for f in sorted(glob.glob(os.path.join(pod, 'corte*_*.py')) + glob.glob(os.path.join(pod, 'r0*_*.py')) + glob.glob(os.path.join(pod, 'p3_*.py'))):
        m = re.search(r"GUEST = '([^']+)'; GUEST_FN = '([^']+)'", open(f, encoding='utf-8').read())
        if m: pares.setdefault(m.group(2), m.group(1))
    biblia = open(os.path.join(pod, 'biblia.py'), encoding='utf-8').read(); dub = open(os.path.join(pod, 'dublagem.py'), encoding='utf-8').read()
    personagens = {}
    for fn, letra in sorted(pares.items()):
        nome = re.search(r"'%s': dict\(name='([^']*)'" % re.escape(letra), biblia); voz = re.search(r"'%s': \('([^']+)', ([\d.]+)\)" % re.escape(letra), dub)
        personagens[fn] = dict(letra=letra, nome=nome.group(1) if nome else '?', voz=voz.group(1) if voz else None, temperamento=float(voz.group(2)) if voz else None)
    jor = open(os.path.join(c['pasta_reels'], 'geracao2', 'jornada.py'), encoding='utf-8').read()
    pal = jor[jor.index('PAL = {'):jor.index('def palette')]
    mundos = re.findall(r"^\s*'([a-z]+)': \[\(0\.0,", pal, re.M)
    tri = open(os.path.join(c['pasta_reels'], 'geracao2', 'trilha.py'), encoding='utf-8').read()
    trilhas = re.findall(r"^    '([a-z]+)':\s*dict\(bpm=", tri, re.M)
    fx = open(os.path.join(c['pasta_reels'], 'podcast', 'fx_storyboard.py'), encoding='utf-8').read() if os.path.exists(os.path.join(c['pasta_reels'], 'podcast', 'fx_storyboard.py')) else ''
    efeitos_visuais = re.findall(r"^def v_([a-z_]+)\(", fx, re.M); efeitos_sonoros = re.findall(r"^def s_([a-z_]+)\(", fx, re.M)
    return dict(personagens=personagens, mundos_portal=mundos, trilhas=trilhas, efeitos_visuais=efeitos_visuais, efeitos_sonoros=efeitos_sonoros,
                apresentador=dict(letra='M', nome='MAGO'), derivado_em=agora())
