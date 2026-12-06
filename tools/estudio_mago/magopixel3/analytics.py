"""MAGOPIXEL 3.0 — INTELIGÊNCIA DE DESEMPENHO. Nunca inventa métricas.
Fontes: (1) importação manual de CSV exportado do YouTube Studio / preenchido à mão; (2) YouTube Analytics API, PREPARADA
mas desligada: só funciona com credenciais OAuth do dono do canal (ver integracoes.py) — sem elas, status 'não configurado'.
CSV (dados/analytics/metricas.csv), uma linha por vídeo:
  video_id, publicado_em, views_1h, views_24h, views_7d, tempo_medio_s, pct_medio_assistido, retencao_pct,
  viewed_vs_swiped_pct, compartilhamentos, comentarios, inscritos, origem_trafego
Análises: previsão (nota do consenso) x resultado (correlação de postos), padrões por formato/duração/convidado — só com
n ≥ 5 vídeos; abaixo disso devolve 'dados insuficientes'. Não avalia vídeo só por views: usa taxas por mil views."""
import csv, os, sys, glob, statistics
import nucleo as N
CAMPOS = ['video_id', 'publicado_em', 'views_1h', 'views_24h', 'views_7d', 'tempo_medio_s', 'pct_medio_assistido', 'retencao_pct',
          'viewed_vs_swiped_pct', 'compartilhamentos', 'comentarios', 'inscritos', 'origem_trafego']
MIN_N = 5
def num(x):
    try: return float(str(x).replace(',', '.')) if str(x).strip() != '' else None
    except ValueError: return None
def metricas():
    p = N.dados('analytics', 'metricas.csv')
    if not os.path.exists(p): return []
    with open(p, encoding='utf-8') as f: return list(csv.DictReader(f))
def importar(arquivo):
    with open(arquivo, encoding='utf-8') as f: novas = list(csv.DictReader(f))
    faltam = [c for c in ('video_id', 'views_7d') if novas and c not in novas[0]]
    if faltam: raise SystemExit(f'colunas obrigatórias ausentes: {faltam}')
    atuais = {r['video_id']: r for r in metricas()}
    for r in novas: atuais[r['video_id']] = r
    os.makedirs(N.dados('analytics'), exist_ok=True)
    with open(N.dados('analytics', 'metricas.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS); w.writeheader(); [w.writerow({c: r.get(c, '') for c in CAMPOS}) for r in atuais.values()]
    N.log('metricas_importadas', n=len(novas)); return len(novas)
def por_mil(r, campo):
    v, n = num(r.get(campo)), num(r.get('views_7d')); return None if v is None or not n else v / n * 1000
def spearman(x, y):
    if len(x) < 3: return None
    def rk(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, k) for k, i in enumerate(o)]; return r
    a, b = rk(x), rk(y); n = len(x); return round(1 - 6 * sum((i - j) ** 2 for i, j in zip(a, b)) / (n * (n * n - 1)), 2)
def relatorio():
    m = {r['video_id']: r for r in metricas()}; jobs = [N.ler(p) for p in glob.glob(N.dados('fila', 'P3-*.json'))]
    pares = [(j, m[j['id']]) for j in jobs if j and j['id'] in m]
    out = dict(videos_com_metricas=len(m), producoes_3_0_com_metricas=len(pares), gerado=N.agora())
    if len(pares) < MIN_N:
        out['conclusao'] = f'dados insuficientes: {len(pares)} vídeo(s) do 3.0 com métricas (mínimo {MIN_N}). Nenhum padrão foi tirado.'; return out
    out['previsao_x_views7d'] = spearman([j['nota_consenso'] for j, _ in pares], [num(r['views_7d']) or 0 for _, r in pares])
    out['previsao_x_viewed_vs_swiped'] = spearman([j['nota_consenso'] for j, _ in pares], [num(r.get('viewed_vs_swiped_pct')) or 0 for _, r in pares])
    grupos = {}
    for j, r in pares:
        R = N.ler(N.dados('roteiros', f"{j['id']}.json")) or {}
        grupos.setdefault(R.get('convidado', '?'), []).append(por_mil(r, 'compartilhamentos') or 0)
    out['compartilhamentos_por_mil_por_convidado'] = {k: round(statistics.mean(v), 2) for k, v in grupos.items() if len(v) >= 2}
    out['conclusao'] = 'padrões calculados só com dados reais importados'; return out
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'importar': print(importar(a[1]), 'linhas')
    else: import json; print(json.dumps(relatorio(), ensure_ascii=False, indent=1))
