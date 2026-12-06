"""Capa 1080x1920 a partir de um quadro real do vídeo final: recorta a janela da câmera, amplia, escurece topo/base e escreve o gancho.
uso: python3 capa_de_video.py video.mp4 tempo "LINHA 1" "LINHA 2" saida.jpg [selo] [centro_x 0..1, padrão 0.5] [desce_px, padrão 0: empurra a imagem para baixo — convidado alto com a cabeça sob o título]"""
import sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
mp4, t, l1, l2, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]; selo = sys.argv[6] if len(sys.argv) > 6 else 'PODCAST DO MAGO'
cx = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5; dy = int(sys.argv[8]) if len(sys.argv) > 8 else 0                                         # horizontal center of the crop (guest on the right ≈ 0.65)
tmp = out + '.png'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', mp4, '-frames:v', '1', tmp], check=True)
fr = Image.open(tmp).convert('RGB'); os.remove(tmp); W, H = 1080, 1920
cam = fr.crop((0, 430, 1080, 1330)) if fr.height == 1920 and selo != 'PORTAL DO MAGO' else fr.crop((0, 380, 1080, 1500))
s = H / cam.height; big = cam.resize((int(cam.width * s), H), Image.LANCZOS); x0 = int(min(max(0, big.width * cx - W / 2), big.width - W)); img = Image.new('RGBA', (W, H), (8, 4, 20, 255)); img.paste(big.crop((x0, 0, x0 + W, H - dy)).convert('RGBA'), (0, dy))
sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh); d.rectangle([0, 0, W, 640], fill=(8, 4, 20, 210)); d.rectangle([0, 1560, W, H], fill=(8, 4, 20, 170))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(50))); img = img.convert('RGB'); d = ImageDraw.Draw(img, 'RGBA')
B = '/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf'; F = lambda n: ImageFont.truetype(B, n)
f = F(64); w = f.getlength(selo); d.rounded_rectangle([W / 2 - w / 2 - 40, 60, W / 2 + w / 2 + 40, 142], radius=40, fill=(255, 70, 190)); d.text((W / 2 - w / 2, 66), selo, font=f, fill=(255, 255, 255))
for k, (line, col) in enumerate(((l1, (255, 255, 255)), (l2, (255, 215, 30)))):
    fs = F(220)
    while fs.getlength(line) > W - 60: fs = F(fs.size - 6)
    x = W / 2 - fs.getlength(line) / 2; y = 170 + k * 215
    d.text((x + 10, y + 12), line, font=fs, fill=(0, 0, 0, 200), stroke_width=16, stroke_fill=(0, 0, 0, 200)); d.text((x, y), line, font=fs, fill=col, stroke_width=16, stroke_fill=(15, 5, 25))
img.save(out, quality=93); print('capa', out)
