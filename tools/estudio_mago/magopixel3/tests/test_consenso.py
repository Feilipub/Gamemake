"""Testes do consenso do MAGOPIXEL 3.0 (dados SINTÉTICOS, só para exercitar as regras)."""
import os, sys, json, shutil, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import nucleo as N, consenso as K
RUB = {"viralizacao": 25, "gancho": 20, "retencao": 20, "originalidade": 15, "execucao": 10, "compartilhamento": 10}
JUST = 'Justificativa sintética longa o bastante para passar na regra de tamanho mínimo e citar algo específico.'
def notas(total):
    out = {k: min(mx, round(total * mx / 100)) for k, mx in RUB.items()}; dif = total - sum(out.values())
    for k, mx in RUB.items():
        while dif and 0 <= out[k] + (1 if dif > 0 else -1) <= mx: out[k] += 1 if dif > 0 else -1; dif += -1 if dif > 0 else 1
    return out
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.old = N.DADOS; N.DADOS = self.tmp; self.c = 'C900'; os.makedirs(K.pasta(self.c))
        N.gravar(os.path.join(K.pasta(self.c), 'ideias.json'), dict(ideias=[dict(id='I1', titulo='Ideia sintética de polvo voador'), dict(id='I2', titulo='Esse mel tem 3 mil anos e não estraga')]))
    def tearDown(self): shutil.rmtree(self.tmp); N.DADOS = self.old
    def rodada(self, n, tab):
        """tab: {agente: {ideia: (total, voto)}}"""
        for ag, d in tab.items(): N.gravar(os.path.join(K.pasta(self.c), f'rodada{n}_{ag}.json'), dict(avaliacoes=[dict(ideia=i, notas=notas(t), voto=v, justificativa=JUST) for i, (t, v) in d.items()]))
    def todos(self, ideia, totais, votos=None, autor_nota=100):
        ags = ['narrativa', 'animacao', 'audio', 'analista']; votos = votos or ['aprovo'] * 4
        t = {ag: {ideia: (tt, vv)} for ag, tt, vv in zip(ags, totais, votos)}; t['estrategista'] = {ideia: (autor_nota, 'aprovo')}; return t
class T(Base):
    def test_rubrica_soma_100_na_config(self): self.assertEqual(sum(N.cfg()['consenso']['rubrica'].values()), 100)
    def test_aprova_quando_todas_as_regras_valem(self):
        self.rodada(1, self.todos('I1', [84, 86, 82, 88])); D = K.decidir(K.carregar(self.c), catalogo=[])
        self.assertEqual(D['resultados'][0]['status'], 'aprovada'); self.assertIn('I1', D['selecionadas'])
    def test_nota_do_autor_nao_entra_na_media(self):
        self.rodada(1, self.todos('I1', [70, 70, 70, 70], autor_nota=100)); r = next(x for x in K.decidir(K.carregar(self.c), catalogo=[])['resultados'] if x['id'] == 'I1')
        self.assertEqual(r['media'], 70.0)
    def test_abaixo_de_80_volta_para_revisao(self):
        self.rodada(1, self.todos('I1', [78, 76, 79, 77])); r = next(x for x in K.decidir(K.carregar(self.c), catalogo=[])['resultados'] if x['id'] == 'I1')
        self.assertEqual(r['status'], 'revisar')
    def test_analista_tem_veto(self):
        self.rodada(1, self.todos('I1', [95, 95, 95, 70], ['aprovo', 'aprovo', 'aprovo', 'rejeito'])); r = next(x for x in K.decidir(K.carregar(self.c), catalogo=[])['resultados'] if x['id'] == 'I1')
        self.assertNotEqual(r['status'], 'aprovada'); self.assertIn('Quality Analyst', r['motivo'])
    def test_limite_de_revisoes_gera_decisao_final(self):
        self.rodada(1, self.todos('I1', [70, 70, 70, 70]))
        for n in (1, 2): N.gravar(os.path.join(K.pasta(self.c), f'revisao{n}.json'), dict(revisoes=[dict(ideia='I1', mudancas='tentativa', nova_versao={})]))
        self.rodada(3, self.todos('I1', [72, 72, 72, 72])); r = next(x for x in K.decidir(K.carregar(self.c), catalogo=[])['resultados'] if x['id'] == 'I1')
        self.assertEqual(r['status'], 'rejeitada'); self.assertIn('decisão final', r['motivo'])
    def test_revisao_aplica_nova_versao(self):
        N.gravar(os.path.join(K.pasta(self.c), 'revisao1.json'), dict(revisoes=[dict(ideia='I1', mudancas='gancho novo', nova_versao=dict(gancho='Novo gancho'))]))
        self.assertEqual(K.ideias_atuais(K.carregar(self.c))['I1']['gancho'], 'Novo gancho')
    def test_ideia_repetida_tem_originalidade_limitada(self):
        self.rodada(1, self.todos('I2', [90, 90, 90, 90])); cat = [dict(titulo='Esse mel tem 3 mil anos', tema='mel egito não estraga')]
        r = next(x for x in K.decidir(K.carregar(self.c), catalogo=cat)['resultados'] if x['id'] == 'I2')
        self.assertLessEqual(r['criterios']['originalidade'], 6)
    def test_agente_faltando_marca_nao_avaliada(self):
        t = self.todos('I1', [84, 86, 82, 88]); del t['audio']; self.rodada(1, t)
        D = K.decidir(K.carregar(self.c), catalogo=[]); self.assertEqual(D['status'], 'NÃO AVALIADA')
    def test_seleciona_no_maximo_o_configurado(self):
        self.rodada(1, self.todos('I1', [84, 86, 82, 88])); D = K.decidir(K.carregar(self.c), catalogo=[])
        self.assertLessEqual(len(D['selecionadas']), N.cfg()['producao']['videos_por_ciclo'])
if __name__ == '__main__': unittest.main()
class Retirada(Base):
    def test_ideia_retirada_mantem_os_votos_dados_antes(self):
        self.rodada(1, self.todos('I1', [70, 70, 70, 70]))
        N.gravar(os.path.join(K.pasta(self.c), 'revisao1.json'), dict(revisoes=[dict(ideia='I1', retirada=True, mudancas='sem fonte primária')]))
        r = next(x for x in K.decidir(K.carregar(self.c), catalogo=[])['resultados'] if x['id'] == 'I1')
        self.assertEqual(r['status'], 'retirada'); self.assertEqual(len(r['votos']), 5); self.assertIn('sem fonte', r['motivo'])

