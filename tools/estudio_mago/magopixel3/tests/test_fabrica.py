"""Testes do roteiro, storyboard, laboratório, analytics, fábrica (etapas de agente) e painel — dados SINTÉTICOS em pasta temporária."""
import os, sys, json, shutil, tempfile, unittest, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import nucleo as N, roteiro as RT, compilador as CP, lab as LB, analytics as AN, fabrica as F, studio as S
BIB = dict(personagens={'polvo': dict(letra='O', nome='Polvo', voz='x', temperamento=0.5)}, trilhas=['abismo', 'orbita'], mundos_portal=[],
           efeitos_visuais=['zoom', 'card'], efeitos_sonoros=['whoosh', 'pop'], apresentador={}, derivado_em=[])
def fala(quem, texto, bloco): return dict(quem=quem, texto=texto, emocao='happy', gesto='rest', bloco=bloco)
def roteiro_valido():
    return dict(id='P3-001', formato='podcast', convidado='polvo', trilha='abismo', gancho_tela=['EU TENHO', 'TRÊS CORAÇÕES'], proximo='LULA', falas=[
        fala('convidado', 'Eu tenho três corações e sangue azul.', 'hook'), fala('M', 'Como assim, três?', 'desenvolvimento'),
        fala('convidado', 'Dois para as guelras e um para o corpo.', 'progressao'), fala('M', 'E o sangue azul?', 'progressao'),
        fala('convidado', 'É cobre, não ferro. E quando eu nado, o coração principal para!', 'climax'), fala('M', 'Você nadaria ou andaria? Comenta!', 'recompensa')])
class Tmp(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.mkdtemp(); self.old = N.DADOS; N.DADOS = self.tmp; N.garantir_pastas()
    def tearDown(self): shutil.rmtree(self.tmp); N.DADOS = self.old

class Roteiro(unittest.TestCase):
    def test_roteiro_valido_nao_tem_erros(self): self.assertEqual(RT.validar(roteiro_valido(), BIB)[0], [])
    def test_convidado_fora_da_biblioteca_bloqueia(self):
        R = roteiro_valido(); R['convidado'] = 'dragao'; self.assertTrue(any('biblioteca' in e for e in RT.validar(R, BIB)[0]))
    def test_sem_climax_bloqueia(self):
        R = roteiro_valido(); R['falas'][4]['bloco'] = 'progressao'; self.assertTrue(any('clímax' in e for e in RT.validar(R, BIB)[0]))
    def test_primeira_fala_precisa_ser_hook(self):
        R = roteiro_valido(); R['falas'][0]['bloco'] = 'desenvolvimento'; self.assertTrue(any('hook' in e for e in RT.validar(R, BIB)[0]))
    def test_algarismo_falado_gera_aviso(self):
        R = roteiro_valido(); R['falas'][1]['texto'] = 'Como assim, 3?'; self.assertTrue(any('algarismos' in a for a in RT.validar(R, BIB)[1]))
    def test_retencao_aponta_monologo_e_falta_de_gatilho(self):
        R = roteiro_valido(); R['falas'] = [fala('convidado', 'Frase curta número um aqui.', 'hook')] * 3 + [fala('convidado', 'Fim sem pergunta.', 'recompensa')]
        tipos = {a['tipo'] for a in RT.analise_retencao(R)['achados']}; self.assertIn('monologo', tipos); self.assertIn('sem_gatilho_de_comentario', tipos)
    def test_retencao_aponta_mais_de_60_segundos(self):
        R = roteiro_valido(); R['falas'] = R['falas'] + [fala('M', 'x' * 120, 'recompensa')] * 7
        self.assertIn('duracao', {a['tipo'] for a in RT.analise_retencao(R)['achados']})

class Storyboard(unittest.TestCase):
    def test_efeito_inexistente_e_fala_fora_do_roteiro_sao_erros(self):
        S_ = dict(eventos=[dict(fala=0, efeito='explosao_3d')], sons=[dict(fala=99, som='whoosh')])
        E = CP.validar_storyboard(S_, roteiro_valido(), BIB); self.assertEqual(len(E), 2)
    def test_storyboard_valido(self): self.assertEqual(CP.validar_storyboard(dict(eventos=[dict(fala=4, efeito='zoom')], sons=[dict(fala=0, som='pop')]), roteiro_valido(), BIB), [])

class Episodio(unittest.TestCase):
    def test_numero_continua_a_serie_feita_a_mao(self):
        d = tempfile.mkdtemp()
        try:
            open(os.path.join(d, 'r001_x.py'), 'w').write('EP = 27\n'); open(os.path.join(d, 'p3_p3_001.py'), 'w').write('EP = 100\n')
            self.assertEqual(CP.proximo_episodio('P3-001', d), 28); self.assertEqual(CP.proximo_episodio('P3-003', d), 30)
        finally: shutil.rmtree(d)

class Lab(Tmp):
    def criar(self): return LB.criar('X1', 'Hook com número por extenso segura mais que pergunta', 'gancho', 'viewed_vs_swiped_pct', {'A': dict(video_id='a'), 'B': dict(video_id='b')}, minimo=1000)
    def test_sem_metricas_nao_declara_vencedor(self): self.criar(); self.assertEqual(LB.avaliar('X1', {})['decisao'], 'SEM DADOS SUFICIENTES')
    def test_poucas_views_nao_declara_vencedor(self):
        self.criar(); m = {'a': dict(views_7d='500', viewed_vs_swiped_pct='80'), 'b': dict(views_7d='5000', viewed_vs_swiped_pct='60')}
        self.assertEqual(LB.avaliar('X1', m)['decisao'], 'SEM DADOS SUFICIENTES')
    def test_diferenca_significativa_declara_vencedor(self):
        self.criar(); m = {'a': dict(views_7d='5000', viewed_vs_swiped_pct='70'), 'b': dict(views_7d='5000', viewed_vs_swiped_pct='60')}
        self.assertEqual(LB.avaliar('X1', m)['decisao'], 'VENCEDOR: A')
    def test_diferenca_pequena_e_empate(self):
        self.criar(); m = {'a': dict(views_7d='1200', viewed_vs_swiped_pct='61'), 'b': dict(views_7d='1200', viewed_vs_swiped_pct='60')}
        self.assertTrue(LB.avaliar('X1', m)['decisao'].startswith('EMPATE'))
    def test_hipotese_vaga_e_recusada(self):
        with self.assertRaises(SystemExit): LB.criar('X2', 'testar', 'gancho', 'retencao_pct', {'A': {}, 'B': {}})

class Analytics(Tmp):
    def test_sem_dados_nao_tira_padrao(self):
        r = AN.relatorio(); self.assertIn('dados insuficientes', r['conclusao']); self.assertNotIn('previsao_x_views7d', r)
    def test_importar_csv_e_ler_de_volta(self):
        p = os.path.join(self.tmp, 'm.csv'); open(p, 'w').write('video_id,views_7d,retencao_pct\nP3-001,1234,71.5\n')
        AN.importar(p); self.assertEqual(AN.metricas()[0]['views_7d'], '1234')
    def test_csv_sem_coluna_obrigatoria_e_recusado(self):
        p = os.path.join(self.tmp, 'm.csv'); open(p, 'w').write('video_id,views\nP3-001,1\n')
        with self.assertRaises(SystemExit): AN.importar(p)

class Fabrica(Tmp):
    def job(self, etapa):
        j = dict(id='P3-001', ciclo='C1', ideia='I1', titulo='t', nota_consenso=85, etapa=etapa, estado='aguardando_agente', tentativas={}, revisoes={}, historico=[], criado='x'); F.salvar(j); return j
    def test_roteiro_invalido_nao_avanca(self):
        j = self.job('roteiro'); R = roteiro_valido(); R['convidado'] = 'dragao'; N.gravar(N.dados('roteiros', 'P3-001.json'), R)
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'roteiro'); self.assertTrue(j['pendencia'])
    def test_revisao_pedida_volta_ao_roteiro_e_limite_encerra(self):
        j = self.job('revisao_roteiro'); N.gravar(N.dados('relatorios', 'P3-001_revisao_roteiro.json'), dict(veredito='revisar', rodada=1, motivo='hook fraco'))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'roteiro')
        j['etapa'] = 'revisao_roteiro'; N.gravar(N.dados('relatorios', 'P3-001_revisao_roteiro.json'), dict(veredito='revisar', rodada=2, motivo='ainda fraco'))
        F.conferir_agentes(j); self.assertEqual(j['revisoes']['revisao_roteiro'], 2); self.assertEqual(j['estado'], 'falhou'); self.assertIn('reprovado 2×', j['erro'])
    def test_revisao_espera_nova_versao_do_roteiro(self):
        j = self.job('roteiro'); N.gravar(N.dados('roteiros', 'P3-001.json'), roteiro_valido())
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'revisao_roteiro')
        N.gravar(N.dados('relatorios', 'P3-001_revisao_roteiro.json'), dict(veredito='revisar', rodada=1, motivo='hook'))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'roteiro')
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'roteiro')                      # same script: must keep waiting
        R = roteiro_valido(); R['falas'][0]['texto'] = 'Três corações. Sangue azul.'; N.gravar(N.dados('roteiros', 'P3-001.json'), R)
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'revisao_roteiro')
    def test_revisao_final_espera_novo_storyboard(self):
        j = self.job('revisao_final'); N.gravar(N.dados('storyboards', 'P3-001.json'), dict(eventos=[]))
        N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='revisar', rodada=1, motivo='parado', voltar_para='storyboard'))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'storyboard')
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'storyboard')
        N.gravar(N.dados('storyboards', 'P3-001.json'), dict(eventos=[dict(fala=0, efeito='zoom')])); F.conferir_agentes(j); self.assertEqual(j['etapa'], 'storyboard')   # AD only: waits for AU
        N.gravar(N.dados('storyboards', 'P3-001.json'), dict(eventos=[dict(fala=0, efeito='zoom')], sons=[dict(fala=0, som='pop')])); F.conferir_agentes(j); self.assertEqual(j['etapa'], 'compilar')
    def test_revisao_final_aprovada_vai_para_humano_nunca_publica(self):
        j = self.job('revisao_final'); N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='aprovado', rodada=1))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'aguardando_aprovacao'); self.assertEqual(j['estado'], 'aguardando_humano')
    def test_refazer_volta_para_compilar_e_registra_motivo(self):
        self.job('revisao_final'); j = F.refazer('P3-001', 'número do episódio corrigido no compilador')
        self.assertEqual(j['etapa'], 'compilar'); self.assertEqual(j['historico'][-2]['tipo'], 'refazer')
    def test_refazer_nao_reaproveita_revisao_do_render_antigo(self):
        j = self.job('revisao_final'); N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='revisar', rodada=1, motivo='antigo', voltar_para='storyboard'))
        j = F.refazer('P3-001', 'correção do motor de efeitos'); j['etapa'] = 'revisao_final'; j['estado'] = 'aguardando_agente'
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'revisao_final')                   # waits for a NEW review
    def test_refazer_sem_motivo_ou_antes_de_compilar_e_recusado(self):
        self.job('revisao_final')
        with self.assertRaises(SystemExit): F.refazer('P3-001', '')
        self.job('storyboard')
        with self.assertRaises(SystemExit): F.refazer('P3-001', 'motivo suficiente aqui')
    def test_aprovado_abaixo_da_nota_minima_chega_ao_humano_com_ressalva(self):
        j = self.job('revisao_final'); N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='aprovado', rodada=1, motivo='ciência contestada', notas_rubrica=dict(viralizacao=19, gancho=16, retencao=16, originalidade=12, execucao=8, compartilhamento=8)))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'aguardando_aprovacao'); self.assertIn('nota 79', j['ressalva'])
    def test_veredito_desconhecido_nao_avanca_nem_conta_revisao(self):
        j = self.job('revisao_final'); N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='aprovar', rodada=1))
        F.conferir_agentes(j); self.assertEqual(j['etapa'], 'revisao_final'); self.assertIn('NÃO AVALIADO', j['pendencia'][0]); self.assertNotIn('revisao_final', j['revisoes'])
        N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='aprovado', rodada=1)); F.conferir_agentes(j)
        self.assertEqual(j['etapa'], 'aguardando_aprovacao'); self.assertNotIn('pendencia', j)
    def test_soma_da_rubrica_ignora_campo_total(self):
        j = self.job('revisao_final'); N.gravar(N.dados('relatorios', 'P3-001_revisao_final.json'), dict(veredito='aprovado', rodada=1, notas_rubrica=dict(viralizacao=20, gancho=15, retencao=15, originalidade=12, execucao=7, compartilhamento=8, total=77)))
        F.conferir_agentes(j); self.assertIn('nota 77', j['ressalva'])
    def test_aprovar_fora_da_etapa_e_recusado(self):
        self.job('render')
        with self.assertRaises(SystemExit): F.decidir_humano('P3-001', True)
    def test_falha_de_maquina_para_apos_tentativas(self):
        j = self.job('compilar'); j['estado'] = 'pronto'; F.salvar(j)
        F.rodar(); j = N.ler(F.job_path('P3-001'))                                             # no script → compile fails every try
        self.assertEqual(j['estado'], 'falhou'); self.assertEqual(j['tentativas']['compilar'], N.cfg()['producao']['tentativas_por_etapa'])
    def test_mudanca_externa_durante_execucao_nao_e_sobrescrita(self):
        a = self.job('compilar'); a['estado'] = 'pronto'; F.salvar(a)
        b = dict(a, id='P3-002', etapa='revisao_final', estado='aguardando_agente', historico=[]); F.salvar(b)   # stale copy would be re-saved
        old = F.executar_etapa
        def etapa(j):
            if j['id'] == 'P3-001' and j['etapa'] == 'compilar': F.refazer('P3-002', 'correção feita enquanto P3-001 rodava')
        F.executar_etapa = etapa
        try: F.rodar(max_jobs=2)
        finally: F.executar_etapa = old
        self.assertIn('refazer', [h['tipo'] for h in N.ler(F.job_path('P3-002'))['historico']])
    def test_disco_cheio_adia_dublagem(self):
        j = self.job('dublagem'); old = F.espaco_livre_mb; F.espaco_livre_mb = lambda p: 10
        try:
            with self.assertRaises(RuntimeError): F.executar_etapa(j)
        finally: F.espaco_livre_mb = old

    def test_enfileirar_duas_vezes_nao_duplica(self):
        import consenso as K
        os.makedirs(K.pasta('C1')); N.gravar(os.path.join(K.pasta('C1'), 'ideias.json'), dict(ideias=[dict(id='I1', titulo='x')]))
        N.gravar(os.path.join(K.pasta('C1'), 'decisao.json'), dict(selecionadas=['I1'], resultados=[dict(id='I1', media=85)]))
        self.assertEqual(len(F.enfileirar('C1')), 1); self.assertEqual(F.enfileirar('C1'), [])

class Painel(Tmp):
    def test_painel_vazio_diz_sem_dados_e_tem_6_abas(self):
        h = S.gerar(saida=False)
        for aba in ('Dashboard', 'Agentes', 'Ideias', 'Produção', 'Analytics', 'Configurações'): self.assertIn(f'<h2>{aba}</h2>', h)
        self.assertIn('fila vazia', h); self.assertIn('nenhuma métrica importada', h)
    def test_painel_estatico_nao_tem_botao(self):
        F.salvar(dict(id='P3-001', titulo='t', etapa='aguardando_aprovacao', estado='aguardando_humano', tentativas={}, revisoes={}, historico=[], criado='x'))
        h = S.gerar(saida=False); self.assertNotIn('<button', h); self.assertIn('python3 fabrica.py aprovar P3-001', h)

class EfeitosStoryboard(unittest.TestCase):
    """os ganchos do fx_storyboard leem o tempo da fala real (M.main) — nada aleatório"""
    def setUp(self):
        sys.path.insert(0, os.path.join(N.ESTUDIO, 'podcast')); import fx_storyboard as FX; self.FX = FX
        self.tmp = tempfile.mkdtemp(); p = os.path.join(self.tmp, 'sb.json')
        json.dump(dict(eventos=[dict(fala=1, efeito='zoom', dur=1.0)], sons=[], silencios=[dict(fala=1, antes=0.5)]), open(p, 'w'))
        self.M = types.SimpleNamespace(E=types.SimpleNamespace(STORYBOARD=p), main=[dict(a=0.0, b=2.0), dict(a=3.0, b=5.0)])
    def tearDown(self): shutil.rmtree(self.tmp)
    def test_efeito_ativo_so_na_janela_da_fala(self):
        from PIL import Image
        img = Image.new('RGB', (40, 40)); img.putpixel((0, 0), (255, 0, 0))
        self.assertEqual(self.FX.cam(img, 2.9, self.M).getpixel((0, 0)), (255, 0, 0))       # before: untouched
        self.assertNotEqual(self.FX.cam(img, 3.1, self.M).getpixel((0, 0)), (255, 0, 0))    # during: zoomed
    def test_silencio_abaixa_a_trilha_antes_da_fala(self):
        import numpy as np
        tt = np.arange(0, 6, 1 / 44100); g = self.FX.music_gain(tt, self.M)
        self.assertLess(g[int(2.75 * 44100)], 0.2); self.assertGreater(g[int(1.0 * 44100)], 0.99)
if __name__ == '__main__': unittest.main()

class CardsSemSobreposicao(unittest.TestCase):
    def test_card_mais_novo_substitui_o_antigo_na_mesma_posicao(self):
        sys.path.insert(0, os.path.join(N.ESTUDIO, 'podcast')); import fx_storyboard as FX
        d = tempfile.mkdtemp(); p = os.path.join(d, 'sb.json')
        try:
            json.dump(dict(eventos=[dict(fala=1, efeito='card', dur=3.0, params=dict(texto='NOVO')), dict(fala=0, efeito='card', dur=3.0, params=dict(texto='ANTIGO'))]), open(p, 'w'))
            M = types.SimpleNamespace(E=types.SimpleNamespace(STORYBOARD=p), main=[dict(a=0.0, b=1.0), dict(a=1.0, b=2.0)])
            vistos = []; old = FX.v_card
            def espiao(img, u, dd, prm, MM): vistos.append(prm['texto'])
            espiao.alvo = 'tela'; FX.v_card = espiao
            try: FX.overlay(None, 1.5, M)
            finally: FX.v_card = old
            self.assertEqual(vistos, ['NOVO'])
        finally: shutil.rmtree(d)


class PerfilQA(unittest.TestCase):
    """the same 16:9 file passes the 'longo' profile and fails the Shorts profile (resolution is checked against the profile)"""
    def test_perfil_longo_aceita_16x9_e_shorts_recusa(self):
        import qa as Q, subprocess
        d = tempfile.mkdtemp(); p = os.path.join(d, 'v.mp4')
        try:
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=1920x1080:rate=30:d=1', '-f', 'lavfi', '-i', 'sine=d=1', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', p], check=True)
            res = lambda perfil: next(i['status'] for i in Q.tecnico(p, perfil) if i['item'] == 'resolucao')
            self.assertEqual(res('longo'), Q.OK); self.assertEqual(res('shorts'), Q.FALHA)
        finally: shutil.rmtree(d)
