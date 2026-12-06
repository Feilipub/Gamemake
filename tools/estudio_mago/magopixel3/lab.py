"""MAGOPIXEL 3.0 — LABORATÓRIO DE TESTES (A/B). Só se cria um experimento com HIPÓTESE clara e só se declara vencedor com
dados suficientes. Experimento (dados/experimentos/<EXP>.json): {id, hipotese, variavel (gancho|estrutura|duracao|edicao|final),
metrica (viewed_vs_swiped_pct | retencao_pct | pct_medio_assistido | compartilhamentos_por_mil | inscritos_por_mil),
variantes:{A:{video_id, descricao}, B:{...}}, minimo_views_por_variante, resultado}
Decisão: as duas variantes precisam ter ≥ mínimo de views (métricas reais importadas). Para métricas em porcentagem usa
teste z de duas proporções sobre as views (aproximação: a % aplicada às views); vencedor só com p < 0,05. Caso contrário:
'SEM DADOS SUFICIENTES' ou 'EMPATE (diferença não significativa)'."""
import math, os, sys, glob
import nucleo as N, analytics as AN

def criar(eid, hipotese, variavel, metrica, variantes, minimo=1000):
    if not hipotese or len(hipotese) < 20: raise SystemExit('experimento precisa de uma hipótese clara (≥ 20 caracteres)')
    if len(variantes) != 2: raise SystemExit('A/B: exatamente 2 variantes')
    e = dict(id=eid, hipotese=hipotese, variavel=variavel, metrica=metrica, variantes=variantes, minimo_views_por_variante=minimo, criado=N.agora(), resultado=None)
    N.gravar(N.dados('experimentos', f'{eid}.json'), e); N.log('experimento_criado', id=eid); return e

def z_duas_proporcoes(p1, n1, p2, n2):
    p = (p1 * n1 + p2 * n2) / (n1 + n2); se = math.sqrt(max(1e-12, p * (1 - p) * (1 / n1 + 1 / n2))); z = (p1 - p2) / se
    pval = math.erfc(abs(z) / math.sqrt(2)); return z, pval

def avaliar(eid, metricas=None):
    e = N.ler(N.dados('experimentos', f'{eid}.json')); m = metricas if metricas is not None else {r['video_id']: r for r in AN.metricas()}
    lados = {}
    for k, v in e['variantes'].items():
        r = m.get(v['video_id'])
        if not r: e['resultado'] = dict(decisao='SEM DADOS SUFICIENTES', motivo=f'variante {k} ({v["video_id"]}) sem métricas importadas'); break
        views = AN.num(r.get('views_7d')); val = AN.num(r.get(e['metrica']))
        if views is None or val is None: e['resultado'] = dict(decisao='SEM DADOS SUFICIENTES', motivo=f'variante {k} sem views_7d ou {e["metrica"]}'); break
        lados[k] = (val, views)
    else:
        (a, na), (b, nb) = lados['A'], lados['B']
        if min(na, nb) < e['minimo_views_por_variante']:
            e['resultado'] = dict(decisao='SEM DADOS SUFICIENTES', motivo=f'views A={na:.0f}, B={nb:.0f}; mínimo {e["minimo_views_por_variante"]} cada')
        elif e['metrica'].endswith('_pct'):
            z, p = z_duas_proporcoes(a / 100, na, b / 100, nb)
            e['resultado'] = dict(decisao=(('VENCEDOR: A' if a > b else 'VENCEDOR: B') if p < 0.05 else 'EMPATE (diferença não significativa)'), A=a, B=b, z=round(z, 2), p=round(p, 4))
        else:
            e['resultado'] = dict(decisao='SEM TESTE ESTATÍSTICO para esta métrica: comparação apenas descritiva', A=a, B=b)
    e['avaliado_em'] = N.agora(); N.gravar(N.dados('experimentos', f'{eid}.json'), e); return e['resultado']

def todos(): return [N.ler(p) for p in sorted(glob.glob(N.dados('experimentos', '*.json')))]
