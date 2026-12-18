"""Обложка статьи в стиле блога teyes-yar.ru: 1000x750, плашка «ЗВУК НА ВОЛГЕ · ЯРОСЛАВЛЬ», заголовок снизу, шрифт сайта Onest.
Запуск: python3 sayt/oblozhka.py <фото.png> "<строка 1>|<строка 2>" <выход.webp|.jpg>"""
import sys, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
src, title, out = sys.argv[1], sys.argv[2], sys.argv[3]
FONTS = {}
for nm in ("cyrillic", "latin"):  # на сайте шрифт разбит на кириллицу и латиницу
    fp = Path(tempfile.gettempdir()) / f"onest-zv-{nm}.woff2"
    if not fp.exists():
        subprocess.run(["curl", "-sS", "-o", str(fp), f"https://teyes-yar.ru/fonts/onest-{nm}.woff2"], check=True)
    FONTS[nm] = fp
class font:
    def __init__(self, size, w=b"Bold"):
        self.f = {}
        for nm, fp in FONTS.items():
            f = ImageFont.truetype(str(fp), size); f.set_variation_by_name(w); self.f[nm] = f
    def kusok(self, text):  # куски текста по шрифту
        out = []
        for ch in text:
            nm = "cyrillic" if ("\u0400" <= ch <= "\u04ff" or ch in " «»–") else "latin"
            if out and out[-1][0] == nm: out[-1][1] += ch
            else: out.append([nm, ch])
        return out
def dlina(d, text, f): return sum(d.textlength(t, font=f.f[nm]) for nm, t in f.kusok(text))
def pisat(d, xy, text, f, anchor="la", fill="white"):
    x, y = xy
    for nm, t in f.kusok(text):
        d.text((x, y), t, font=f.f[nm], fill=fill, anchor=anchor); x += d.textlength(t, font=f.f[nm])
W, H = 1000, 750
im = Image.open(src).convert("RGB")
k = max(W / im.width, H / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
l, t = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((l, t, l + W, t + H))
im = ImageEnhance.Brightness(im).enhance(0.72)
grad = Image.new("L", (1, H)); 
for y in range(H): grad.putpixel((0, y), int(200 * max(0, (y - H * 0.45) / (H * 0.55)) ** 1.3))
im = Image.composite(Image.new("RGB", (W, H), (8, 10, 14)), im, grad.resize((W, H)))
d = ImageDraw.Draw(im)
bf = font(19); badge = "ЗВУК НА ВОЛГЕ · ЯРОСЛАВЛЬ"
bw = dlina(d, badge, bf); x0, y0 = 65, 125
d.rounded_rectangle((x0, y0, x0 + bw + 36, y0 + 40), radius=20, fill=(214, 31, 48))
pisat(d, (x0 + 18, y0 + 20), badge, bf, anchor="lm")
MAXW = W - 65 * 2  # заголовок не шире кадра: переносим по словам, длинный – мельче
def perenos(size):
    f = font(size, b"SemiBold"); out = []
    for chast in title.split("|"):
        cur = ""
        for w in chast.split():
            t = (cur + " " + w).strip()
            if cur and dlina(d, t, f) > MAXW: out.append(cur); cur = w
            else: cur = t
        if cur: out.append(cur)
    return f, out
for size in (60, 54, 48, 44):
    tf, lines = perenos(size)
    if len(lines) <= 3 and all(dlina(d, ln, tf) <= MAXW for ln in lines): break
lh = round(size * 1.2); y = 624 - len(lines) * lh
for ln in lines:
    pisat(d, (65, y), ln, tf); y += lh
ext = Path(out).suffix.lower()
im.save(out, "WEBP" if ext == ".webp" else "JPEG", quality=84)
print("обложка:", out)
