"""Testes do motor da VIRAL WAR ROOM (unittest; sem dependências externas).
Os dados aqui são SINTÉTICOS, feitos só para exercitar as regras — não são métricas nem opiniões reais.
rodar: python3 -m unittest discover -s tools/estudio_mago/war_room/tests -v"""
import os, sys, json, csv, shutil, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import war_room as WR

AGS = list(WR.AGENTES)
def notas(total_alvo):
    """distribui um total 0..100 pelos critérios, respeitando o máximo de cada um"""
    out = {}; resto = total_alvo
    for c, mx in WR.CRITERIOS.items():
        v = min(mx, round(total_alvo * mx / 100)); out[c] = v
    dif = total_alvo - sum(out.values())
    for c, mx in WR.CRITERIOS.items():
        if dif == 0: break
        passo = 1 if dif > 0 else -1
        while dif != 0 and 0 <= out[c] + passo <= mx: out[c] += passo; dif -= passo
    return out
JUST = 'Justificativa sintética longa o bastante para passar na regra de tamanho mínimo e citar um ponto específico.'

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.old = (WR.DADOS, WR.REUNIOES)
        WR.DADOS = self.tmp; WR.REUNIOES = os.path.join(self.tmp, 'reunioes')
        json.dump({'videos': [{'titulo': 'Esse mel tem 3 mil anos', 'tema': 'mel egito não estraga'}]}, open(os.path.join(self.tmp, 'catalogo.json'), 'w'))
        self.rid = WR.nova('teste sintético'); self.d = os.path.join(WR.REUNIOES, self.rid)
    def tearDown(self): shutil.rmtree(self.tmp); WR.DADOS, WR.REUNIOES = self.old
    def put(self, nome, obj): json.dump(obj, open(os.path.join(self.d, nome), 'w'), ensure_ascii=False)
    def propor(self, extra=None):
        for k, ag in enumerate(AGS):
            ps = [dict(id=f'{WR.AGENTES[ag]["sigla"]}-1', titulo=f'Ideia original número {k} sobre polvos voadores {k}', gancho_2s='Isto voa?', roteiro_resumido='x', duracao_s=40,
                       evidencias=[dict(tipo='hipotese', texto='h')])]
            if extra and ag in extra: ps.append(extra[ag])
            self.put(f'r1_propostas_{ag}.json', dict(agente=ag, propostas=ps))
    def votar(self, tabela, sufixo=''):
        """tabela: {pid: {agente: (total, voto)}}"""
        por = {ag: [] for ag in AGS}
        for pid, vs in tabela.items():
            for ag, (tot, voto) in vs.items(): por[ag].append(dict(proposta=pid, notas=notas(tot), voto=voto, justificativa=JUST))
        for ag, vs in por.items(): self.put(f'r4_votos{sufixo}_{ag}.json', dict(agente=ag, votos=vs))
    def tabela(self, pid, autor, totais, votos=None):
        outros = [a for a in AGS if a != autor]; votos = votos or ['aprovo'] * 4
        return {pid: {a: (t, v) for a, t, v in zip(outros, totais, votos)}}

class TestEscala(Base):
    def test_notas_helper_respeita_maximos(self):
        for t in (0, 37, 80, 100):
            n = notas(t); self.assertEqual(sum(n.values()), t)
            for c, mx in WR.CRITERIOS.items(): self.assertLessEqual(n[c], mx)
    def test_nota_fora_da_escala_e_erro(self):
        self.propor(); n = notas(90); n['gancho'] = 25
        self.put('r4_votos_trend.json', dict(votos=[dict(proposta='PR-1', notas=n, voto='aprovo', justificativa=JUST)]))
        erros, _ = WR.validar(WR.carregar(self.rid)); self.assertTrue(any('fora da escala' in e for e in erros))
    def test_rubrica_soma_100(self): self.assertEqual(sum(WR.CRITERIOS.values()), 100)

class TestConsenso(Base):
    def test_consenso_quando_todas_as_regras_valem(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [84, 86, 82, 88]))
        C = WR.consenso(WR.carregar(self.rid)); r = next(x for x in C['resultados'] if x['id'] == 'TH-1')
        self.assertEqual(r['status'], 'consenso'); self.assertIn('TH-1', C['aprovadas'])
    def test_media_abaixo_de_80_nao_entra(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [78, 79, 80, 77]))
        r = next(x for x in WR.consenso(WR.carregar(self.rid))['resultados'] if x['id'] == 'TH-1'); self.assertEqual(r['status'], 'disputada')
    def test_veto_bloqueia_mesmo_com_media_alta(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [98, 99, 97, 55], ['aprovo', 'aprovo', 'aprovo', 'rejeito']))
        r = next(x for x in WR.consenso(WR.carregar(self.rid))['resultados'] if x['id'] == 'TH-1')
        self.assertNotEqual(r['status'], 'consenso'); self.assertIn('veto', r['motivo'])
    def test_discordancia_alta_bloqueia(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [100, 100, 66, 66]))
        r = next(x for x in WR.consenso(WR.carregar(self.rid))['resultados'] if x['id'] == 'TH-1'); self.assertIn('discordância', r['motivo'])
    def test_autor_nao_vota_na_propria_ideia(self):
        self.propor(); t = self.tabela('TH-1', 'trend', [84, 86, 82, 88]); t['TH-1']['trend'] = (100, 'aprovo'); self.votar(t)
        C = WR.consenso(WR.carregar(self.rid)); r = next(x for x in C['resultados'] if x['id'] == 'TH-1')
        self.assertNotIn('trend', r['votos']); self.assertTrue(any('própria ideia' in o for o in C['ocorrencias']))
    def test_justificativa_generica_invalida_voto(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [90, 90, 90, 90]))
        p = os.path.join(self.d, 'r4_votos_retencao.json'); o = json.load(open(p)); o['votos'][0]['justificativa'] = 'Concordo'; json.dump(o, open(p, 'w'))
        C = WR.consenso(WR.carregar(self.rid)); r = next(x for x in C['resultados'] if x['id'] == 'TH-1')
        self.assertNotIn('retencao', r['votos']); self.assertTrue(any('genérica' in o for o in C['ocorrencias']))
    def test_ideia_repetida_tem_originalidade_limitada(self):
        extra = {'trend': dict(id='TH-2', titulo='Esse mel tem 3 mil anos e não estraga', gancho_2s='Mel do Egito', roteiro_resumido='x', duracao_s=40)}
        self.propor(extra); self.votar(self.tabela('TH-2', 'trend', [86, 86, 86, 86]))
        C = WR.consenso(WR.carregar(self.rid)); r = next(x for x in C['resultados'] if x['id'] == 'TH-2')
        self.assertLessEqual(r['criterios']['originalidade'], WR.TETO_ORIG_REPETIDA); self.assertNotEqual(r['status'], 'consenso')
    def test_nova_rodada_quando_faltam_aprovadas_e_ha_disputa(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [76, 78, 75, 74]))
        C = WR.consenso(WR.carregar(self.rid)); self.assertTrue(C['nova_rodada']); self.assertIn('TH-1', C['disputadas'])
    def test_segunda_rodada_sobrescreve_e_pode_gerar_consenso(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [76, 78, 75, 74]))
        self.put('r3_revisoes_rodada2_trend.json', dict(revisoes=[dict(proposta='TH-1', mudancas='gancho mais forte', resposta_objecoes='ok', nova_versao=dict(gancho_2s='Polvo voando?'))]))
        self.votar(self.tabela('TH-1', 'trend', [84, 85, 83, 86]), '_rodada2')
        C = WR.consenso(WR.carregar(self.rid)); self.assertIn('TH-1', C['aprovadas']); self.assertEqual(C['rodadas'], 2)
        self.assertEqual(WR.propostas(WR.carregar(self.rid))['TH-1']['gancho_2s'], 'Polvo voando?')
    def test_revisao_de_outro_agente_nao_altera_ideia(self):
        self.propor(); self.put('r3_revisoes_retencao.json', dict(revisoes=[dict(proposta='TH-1', nova_versao=dict(titulo='sequestro'))]))
        self.assertNotEqual(WR.propostas(WR.carregar(self.rid))['TH-1']['titulo'], 'sequestro')

class TestParticipacao(Base):
    def test_agente_que_nao_entregou_fase_marca_reuniao_nao_avaliada(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [84, 86, 82, 88])); os.remove(os.path.join(self.d, 'r4_votos_criativo.json'))
        C = WR.consenso(WR.carregar(self.rid))
        self.assertEqual(C['status_reuniao'], 'NÃO AVALIADA'); self.assertTrue(any('CD' in f and 'r4_votos' in f for f in C['faltas']))
    def test_reuniao_completa(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [84, 86, 82, 88]))
        for ag in AGS: self.put(f'r2_avaliacoes_{ag}.json', dict(avaliacoes=[])); self.put(f'r3_revisoes_{ag}.json', dict(revisoes=[]))
        self.assertEqual(WR.consenso(WR.carregar(self.rid))['status_reuniao'], 'COMPLETA')

class TestIndependencia(Base):
    def test_notas_identicas_sao_sinalizadas(self):
        flags = WR.independencia({'a': {'p1': 80, 'p2': 70, 'p3': 90, 'p4': 60}, 'b': {'p1': 80, 'p2': 70, 'p3': 90, 'p4': 61}, 'c': {'p1': 50, 'p2': 95, 'p3': 70, 'p4': 88}})
        self.assertEqual(len(flags), 1); self.assertEqual(sorted(flags[0]['agentes']), ['a', 'b'])

class TestAprendizado(Base):
    def test_calibracao_nao_inventa_com_poucos_dados(self):
        r = WR.calibrar(); self.assertFalse(r['ok']); self.assertIn('adiada', r['mensagem'])
    def test_calibracao_com_dados_sinteticos(self):
        mem = dict(licoes=[], previsoes=[])
        for i in range(6):
            mem['previsoes'].append(dict(proposta=f'R9:X{i}', titulo=f't{i}', nota=70 + i * 5, criterios=notas(70 + i * 5), por_agente={ag: 70 + i * 5 for ag in AGS}))
        json.dump(mem, open(os.path.join(WR.DADOS, 'memoria.json'), 'w'))
        with open(os.path.join(WR.DADOS, 'metricas.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, WR.CAMPOS_MET); w.writeheader()
            for i in range(6): w.writerow(dict(video_id=f'v{i}', proposta=f'R9:X{i}', publicado_em='2026-01-01', views_1h=10 * i, views_24h=100 * i, views_7d=1000 * (i + 1),
                                               retencao_pct=50 + i, viewed_vs_swiped_pct=60 + i, compartilhamentos=i, comentarios=i, inscritos=i))
        r = WR.calibrar(); self.assertTrue(r['ok']); self.assertAlmostEqual(r['previsao_geral'], 1.0)
        self.assertTrue(json.load(open(os.path.join(WR.DADOS, 'memoria.json')))['licoes'])

class TestSaidas(Base):
    def test_campos_em_lista_nao_quebram_relatorio_nem_painel(self):
        # regressão: agentes reais escreveram 'mudancas' e 'resposta_objecoes' como listas (R001)
        self.propor(); self.put('r3_revisoes_trend.json', dict(revisoes=[dict(proposta='TH-1', mudancas=['gancho novo', 'cortei 4 s'], resposta_objecoes=['aceito A', 'rebato B'], nova_versao=dict(roteiro_resumido=['0-2 s: gancho', '2-8 s: virada']))]))
        self.votar(self.tabela('TH-1', 'trend', [84, 86, 82, 88])); R = WR.carregar(self.rid); WR.consenso(R)
        txt = WR.relatorio(R); self.assertIn('gancho novo', txt); self.assertIn('2-8 s: virada', txt)
        self.assertIn('rebato B', open(WR.painel(os.path.join(self.tmp, 'p2.html'))).read())

    def test_relatorio_e_painel(self):
        self.propor(); self.votar(self.tabela('TH-1', 'trend', [84, 86, 82, 88])); R = WR.carregar(self.rid); WR.consenso(R)
        txt = WR.relatorio(R); self.assertIn('VIRAL WAR ROOM', txt); self.assertIn('Gancho dos 2 primeiros segundos', txt)
        out = WR.painel(os.path.join(self.tmp, 'p.html')); h = open(out).read(); self.assertIn('WAR ROOM', h); self.assertIn('TH-1', h)

if __name__ == '__main__': unittest.main()
