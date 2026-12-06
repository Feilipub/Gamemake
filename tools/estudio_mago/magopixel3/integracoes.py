"""MAGOPIXEL 3.0 — integrações externas: ESTADO REAL de cada uma (nunca finge que funciona).
  • Agentes de IA: rodam como subagentes do Claude Code (skill /magopixel-studio). Rodar sem sessão aberta exigiria a
    Anthropic API (ANTHROPIC_API_KEY) — preparado, desligado.
  • YouTube Data API v3 (publicação): exige OAuth do dono do canal (client_secret + token com escopo youtube.upload).
    Publicação automática DESLIGADA por padrão; todo vídeo para em 'aguardando_aprovacao'.
  • YouTube Analytics API: exige o mesmo OAuth (escopo yt-analytics.readonly). Sem ele, importar CSV (analytics.py).
  • Rede: neste ambiente youtube.com e support.google.com estão bloqueados (verificado nas reuniões R001)."""
import os, json, importlib.util
import nucleo as N

def estado():
    c = N.cfg()['integracoes']; out = []
    k = bool(os.environ.get(c['anthropic_api']['variavel']))
    out.append(dict(nome='Anthropic API (agentes sem sessão aberta)', status='configurada (não testada)' if k else 'não configurada', detalhe=f'variável {c["anthropic_api"]["variavel"]} ' + ('presente' if k else 'ausente') + '; hoje os agentes rodam pelo Claude Code'))
    sec = os.path.join(N.HERE, c['youtube_data_api']['arquivo_credenciais']); tok = os.path.join(N.HERE, c['youtube_analytics_api']['arquivo_token'])
    lib = importlib.util.find_spec('googleapiclient') is not None
    out.append(dict(nome='YouTube Data API (publicação)', status='não configurada' if not (os.path.exists(sec) and lib) else 'credenciais presentes (não testada)',
                    detalhe=f"client_secret {'presente' if os.path.exists(sec) else 'ausente'}; biblioteca google-api-python-client {'instalada' if lib else 'ausente'}; publicação automática: {'LIGADA' if N.cfg()['automacao']['publicacao_automatica'] else 'desligada'}"))
    out.append(dict(nome='YouTube Analytics API (métricas)', status='não configurada' if not os.path.exists(tok) else 'token presente (não testado)', detalhe='sem token OAuth; use a importação de CSV'))
    out.append(dict(nome='Pesquisa na web (tendências)', status='disponível via agente Viral Strategist', detalhe='busca pelas ferramentas do Claude Code; youtube.com bloqueado neste ambiente'))
    out.append(dict(nome='Dublagem (Chatterbox) e reconhecimento de voz', status='disponível' if os.path.exists(N.cfg()['python_dublagem']) else 'indisponível', detalhe=N.cfg()['python_dublagem']))
    return out

def publicar(video_id):
    """publicação opcional — só com credenciais e com a chave automacao.publicacao_automatica ligada; caso contrário, recusa"""
    if not N.cfg()['automacao']['publicacao_automatica']: raise SystemExit('publicação automática desligada (config.automacao). O vídeo fica para aprovação e envio manual.')
    if not any(e['nome'].startswith('YouTube Data') and e['status'] != 'não configurada' for e in estado()): raise SystemExit('YouTube Data API não configurada: faltam credenciais OAuth do canal.')
    raise SystemExit('envio via API ainda não implementado: precisa de credenciais reais para ser escrito e testado (não vou fingir).')
if __name__ == '__main__': print(json.dumps(estado(), ensure_ascii=False, indent=1))
