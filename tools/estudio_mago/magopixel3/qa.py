"""MAGOPIXEL 3.0 — controle de qualidade automático de um vídeo final (nenhum vídeo é 'concluído' sem isto).
Cada verificação devolve APROVADO, REPROVADO ou NÃO AVALIADO (com o motivo). Veredito geral: REPROVADO se qualquer item
reprovar; NÃO AVALIADO se algum não pôde ser checado; APROVADO só com tudo checado e aprovado.
Técnico: resolução/proporção (9:16), codec, pixel format, fps, duração (limite do Shorts), áudio presente, arquivo íntegro
(decodificação completa sem erro), quadros pretos, loudness (-14 LUFS) e pico, sincronia de durações áudio/vídeo.
Conteúdo: fala reconhecida na mixagem final x roteiro (faster-whisper); RETENÇÃO NO RENDER: mudança visual por segundo
(trechos 'parados' ≥ 3 s), silêncios longos, tempo até a primeira fala."""
import os, re, json, subprocess, difflib
import numpy as np
import nucleo as N
OK, FALHA, NA = 'APROVADO', 'REPROVADO', 'NÃO AVALIADO'

def _run(cmd, timeout=900): return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
def probe(mp4):
    r = _run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,duration:format=duration', '-of', 'json', mp4])
    return json.loads(r.stdout) if r.returncode == 0 else None
def item(nome, status, detalhe, valor=None): return dict(item=nome, status=status, detalhe=detalhe, valor=valor)

def tecnico(mp4, perfil='shorts'):
    S = N.cfg()[perfil]; out = []
    if not os.path.exists(mp4): return [item('arquivo', FALHA, 'arquivo não existe')]
    p = probe(mp4)
    if not p: return [item('arquivo', FALHA, 'ffprobe não conseguiu ler o arquivo')]
    v = next((s for s in p['streams'] if s['codec_type'] == 'video'), None); a = next((s for s in p['streams'] if s['codec_type'] == 'audio'), None)
    dur = float(p['format']['duration'])
    out.append(item('resolucao', OK if v and (v['width'], v['height']) == (S['largura'], S['altura']) else FALHA, f"{v and v['width']}x{v and v['height']} (esperado {S['largura']}x{S['altura']}, {'9:16' if S['altura'] > S['largura'] else '16:9'})"))
    out.append(item('codec', OK if v and v['codec_name'] == 'h264' and v.get('pix_fmt') == 'yuv420p' else FALHA, f"{v and v['codec_name']} / {v and v.get('pix_fmt')}"))
    fps = eval(v['r_frame_rate']) if v else 0
    out.append(item('fps', OK if 23.9 <= fps <= 60 else FALHA, f'{fps:.2f} fps', round(fps, 2)))
    if S['duracao_maxima_s'] is None: out.append(item('duracao', OK, f'{dur:.1f} s ({S["fonte_duracao"]})', round(dur, 2)))
    else: out.append(item('duracao', OK if dur <= S['duracao_maxima_s'] else FALHA, f'{dur:.1f} s (máximo do Shorts {S["duracao_maxima_s"]} s; {S["fonte_duracao"]})', round(dur, 2)))
    if S['duracao_alerta_content_id_s'] is not None and dur > S['duracao_alerta_content_id_s']: out.append(item('duracao_content_id', FALHA, f'{dur:.1f} s > {S["duracao_alerta_content_id_s"]} s: com qualquer reivindicação do Content ID o Short é bloqueado'))
    out.append(item('audio', OK if a and a['codec_name'] == 'aac' else FALHA, f"{a and a['codec_name']}"))
    if a and v and a.get('duration') and v.get('duration'):
        dd = abs(float(a['duration']) - float(v['duration'])); out.append(item('sincronia_duracoes', OK if dd < 0.25 else FALHA, f'diferença áudio/vídeo {dd:.2f} s', round(dd, 3)))
    r = _run(['ffmpeg', '-v', 'error', '-i', mp4, '-f', 'null', '-'], timeout=1800)
    out.append(item('integridade', OK if r.returncode == 0 and not r.stderr.strip() else FALHA, 'decodificação completa sem erros' if not r.stderr.strip() else r.stderr.strip()[:300]))
    r = _run(['ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'blackdetect=d=0.3:pix_th=0.06', '-an', '-f', 'null', '-'], timeout=1800)
    pretos = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)
    out.append(item('quadros_pretos', OK if not pretos else FALHA, f'{len(pretos)} trecho(s) preto(s) ≥ 0,3 s' + (f': {pretos[:3]}' if pretos else ''), len(pretos)))
    r = _run(['ffmpeg', '-hide_banner', '-i', mp4, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr); P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r.stderr)
    if I and P:
        I, P = float(I[-1]), float(P[-1])
        out.append(item('loudness', OK if abs(I - S['loudness_alvo_lufs']) <= 1.0 else FALHA, f'{I:.1f} LUFS (alvo {S["loudness_alvo_lufs"]})', I))
        out.append(item('pico', OK if P <= S['pico_maximo_dbtp'] + 0.05 else FALHA, f'{P:.1f} dBTP (máx {S["pico_maximo_dbtp"]})', P))
    else: out.append(item('loudness', NA, 'medição ebur128 falhou'))
    return out

def retencao_render(mp4):
    """mudança visual por segundo (diferença média entre quadros a 4 fps, 90x160) e silêncio no áudio final"""
    out = []
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', 'fps=4,scale=90:160,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(np.float32)
    if len(fr) < 8: return [item('retencao_visual', NA, 'quadros insuficientes')], {}
    dif = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)); seg = [dif[i:i + 4].mean() for i in range(0, len(dif), 4)]
    parados = []; ini = None
    for k, v in enumerate(seg + [99]):
        if v < 0.6 and ini is None: ini = k
        elif v >= 0.6 and ini is not None:
            if k - ini >= 3: parados.append((ini, k))
            ini = None
    out.append(item('trechos_parados', OK if not parados else FALHA, f'{len(parados)} trecho(s) ≥ 3 s quase sem mudança visual' + (f': {parados}' if parados else ''), parados))
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True).stdout
    au = np.frombuffer(pcm, '<i2').astype(np.float32) / 32768; rms = np.array([np.sqrt((au[i:i + 800] ** 2).mean()) for i in range(0, len(au), 800)])
    sil = rms < 0.003; run = mx = 0
    for s in sil: run = run + 1 if s else 0; mx = max(mx, run)
    out.append(item('silencio_total', OK if mx / 10 < 1.5 else FALHA, f'maior silêncio total: {mx / 10:.1f} s (pausas dramáticas de até 1,5 s são intencionais)', mx / 10))
    return out, dict(mudanca_por_segundo=[round(float(x), 2) for x in seg])

def fala(mp4, texto_roteiro):
    c = N.cfg()
    if not os.path.exists(c['python_dublagem']): return item('fala_reconhecida', NA, 'ambiente com reconhecimento de voz indisponível')
    code = ("import sys,re,difflib,subprocess,soundfile as sf\nfrom faster_whisper import WhisperModel\nfrom num2words import num2words\n"
            "def n(s):\n s=s.lower(); s=re.sub(r'(\\d)\\.(\\d{3})',r'\\1\\2',s); s=re.sub(r'\\d+',lambda m: num2words(int(m.group()),lang='pt_BR'),s)\n"
            " [s:=s.replace(a,b) for a,b in (('pra ','para '),('tá ','está '),('tô ','estou '))]\n return re.sub(r'[^a-záéíóúâêôãõçà ]',' ',s).split()\n"
            "subprocess.run(['ffmpeg','-loglevel','error','-y','-i',sys.argv[1],'-ac','1','-ar','16000',sys.argv[1]+'.qa.wav'],check=True)\n"
            "a,_=sf.read(sys.argv[1]+'.qa.wav',dtype='float32'); W=WhisperModel('small',device='cpu',compute_type='int8')\n"
            "h=' '.join(s.text for s in W.transcribe(a,language='pt',beam_size=5)[0]); print(difflib.SequenceMatcher(None,n(open(sys.argv[2]).read()),n(h)).ratio())\n")
    tmp = mp4 + '.roteiro.txt'
    with open(tmp, 'w', encoding='utf-8') as f: f.write(texto_roteiro)
    env = dict(os.environ, HF_HOME=c['hf_home'], HF_HUB_OFFLINE='1')
    try:
        r = subprocess.run([c['python_dublagem'], '-c', code, mp4, tmp], capture_output=True, text=True, timeout=1200, env=env)
        val = float(r.stdout.strip().splitlines()[-1])
    except Exception as e: return item('fala_reconhecida', NA, f'reconhecimento falhou: {str(e)[:120]}')
    finally:
        for x in (tmp, mp4 + '.qa.wav'):
            if os.path.exists(x): os.remove(x)
    mn = c['shorts']['fala_minima_reconhecida']
    return item('fala_reconhecida', OK if val >= mn else FALHA, f'{val * 100:.1f}% das palavras do roteiro reconhecidas na mixagem final (mínimo {mn * 100:.0f}%)', round(val, 3))

def avaliar(mp4, texto_roteiro=None, saida=None, perfil='shorts'):
    itens = tecnico(mp4, perfil); ret, extra = retencao_render(mp4) if os.path.exists(mp4) else ([], {})
    itens += ret
    if texto_roteiro is not None: itens.append(fala(mp4, texto_roteiro))
    else: itens.append(item('fala_reconhecida', NA, 'roteiro não informado'))
    st = [i['status'] for i in itens]; geral = FALHA if FALHA in st else (NA if NA in st else OK)
    rel = dict(video=mp4, veredito=geral, itens=itens, extra=extra, avaliado_em=N.agora())
    if saida: N.gravar(saida, rel)
    return rel
