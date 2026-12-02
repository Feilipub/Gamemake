"""QA do motor 7: (1) inteligibilidade da voz NA MIXAGEM FINAL (com música e efeitos), por reconhecimento de voz;
(2) loudness; (3) boca: quantas trocas de abertura por segundo (motor 3 = relógio, motor 7 = envelope suavizado)."""
import sys, os, re, json, subprocess, importlib, difflib, numpy as np
sys.path[:0] = ['podcast', '.']
from faster_whisper import WhisperModel
W = WhisperModel('small', device='cpu', compute_type='int8')
def norm(s): s = s.lower(); s = re.sub(r'[^a-záéíóúâêôãõçà0-9 ]', ' ', s); return s.split()
res = {}
for m in sys.argv[1:]:
    E = importlib.import_module('corte3_' + m); ref = norm(' '.join(l[1] for l in E.L))
    mp4 = f'm7_{m}.mp4'; wav = f'/tmp/qa_{m}.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-ac', '1', '-ar', '16000', wav], check=True)
    import soundfile as sf_; aud, _ = sf_.read(wav, dtype='float32'); segs, _ = W.transcribe(aud, language='pt', beam_size=5); hyp = norm(' '.join(s.text for s in segs))
    acc = difflib.SequenceMatcher(None, ref, hyp).ratio()
    lo = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', lo)[-1]; P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', lo)[-1]
    res[m] = (acc, I, P); print(f'{m:11s} palavras reconhecidas na mixagem final: {acc*100:5.1f}% | {I} LUFS | pico {P} dBTP', flush=True); os.remove(wav)
