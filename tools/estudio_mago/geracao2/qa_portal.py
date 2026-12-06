import sys, re, subprocess, importlib, difflib, soundfile as sf
sys.path[:0] = ['geracao2', 'podcast', '.']
from faster_whisper import WhisperModel
from num2words import num2words
M = WhisperModel('small', device='cpu', compute_type='int8')
def norm(s):
    s = s.lower(); s = re.sub(r'(\d)\.(\d{3})', r'\1\2', s); s = re.sub(r'\d+', lambda m: num2words(int(m.group()), lang='pt_BR'), s)
    s = s.replace('pra ', 'para '); return re.sub(r'[^a-záéíóúâêôãõçà ]', ' ', s).split()
for mod, mp4 in (('portal_oceano', 'geracao2/oceano/portal1_oceano.mp4'), ('portal_espaco', 'geracao2/espaco/portal2_espaco.mp4'), ('portal_centro', 'geracao2/centro_terra/portal3_centro.mp4')):
    E = importlib.import_module(mod); ref = norm(' '.join(l[1] for l in E.L))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-ac', '1', '-ar', '16000', '/tmp/qa.wav'], check=True)
    a, _ = sf.read('/tmp/qa.wav', dtype='float32'); hyp = norm(' '.join(s.text for s in M.transcribe(a, language='pt', beam_size=5)[0]))
    print(f'{mod:14s} palavras reconhecidas na mixagem final: {difflib.SequenceMatcher(None, ref, hyp).ratio() * 100:.1f}%', flush=True)
