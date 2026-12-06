"""Capa da série PORTAL DO MAGO a partir de um quadro real do motor 8.
uso: python3 geracao2/capa.py <roteiro> <tempo> "LINHA 1" "LINHA 2" saida.jpg"""
import sys, os
roteiro, t, l1, l2, out = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
sys.argv = ['jornada.py', roteiro, 'none']
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jornada as J
from PIL import Image, ImageDraw, ImageFilter
J.header = lambda img, t: None; J.caption = lambda img, t: None; J.end_card = lambda img, t: None; J.photo = lambda img, t: None
img = J.render(t, int(t * J.FPS)).convert('RGBA'); W, H = img.size
sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh); d.rectangle([0, 0, W, 620], fill=(8, 4, 20, 200)); d.rectangle([0, 1500, W, H], fill=(8, 4, 20, 170))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(50))); img = img.convert('RGB'); d = ImageDraw.Draw(img, 'RGBA')
f = J.F(J.BEBAS, 60); tx = f'{J.E.SERIE} #{J.E.EP}'; w = f.getlength(tx)
d.rounded_rectangle([W / 2 - w / 2 - 44, 60, W / 2 + w / 2 + 44, 140], radius=40, fill=(255, 70, 190)); d.text((W / 2 - w / 2, 66), tx, font=f, fill=(255, 255, 255))
for k, (line, col) in enumerate(((l1, (255, 255, 255)), (l2, (255, 215, 30)))):
    fs = J.F(J.BEBAS, 220)
    while fs.getlength(line) > W - 60: fs = J.F(J.BEBAS, fs.size - 6)
    x = W / 2 - fs.getlength(line) / 2; y = 170 + k * 215
    d.text((x + 10, y + 12), line, font=fs, fill=(0, 0, 0, 200), stroke_width=16, stroke_fill=(0, 0, 0, 200)); d.text((x, y), line, font=fs, fill=col, stroke_width=16, stroke_fill=(15, 5, 25))
img.save(out, quality=93); print('capa', out)
