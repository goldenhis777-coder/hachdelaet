"""Бобр с Уолл-стрит: макет обложки в стиле канала (1280×720).
Стиль канала (разобран 20.11.2026 по 9 обложкам): нарисованная сцена с бобром в клетчатой рубашке и красной шапке; 2–3 слова
чёрным жирным узким капсом сверху (понятие, а не повтор названия); один предмет-метафора; иногда рисованная чёрная стрелка
и цифра с маленькой красной подписью. Финальную картинку владелец делает в Nano Banana по промпту; этот скрипт —
макет композиции на исходной картинке бобра (bobr/ref/bobr_original.png) и наложение текста на готовую картинку.
    python3 bobr/cover_bobr.py out.jpg "СКОЛЬКО|ПРОДЕРЖИШЬСЯ?" [--art картинка.png] [--arrow]   (текст 2–3 слова к зрителю, без цифр-итогов)"""
import os, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, "..", "assets", "fonts")
W, H = 1280, 720; INK = (14, 14, 16); RED = (218, 28, 28)


def cond(text, size, col=INK, squeeze=.8):
    """жирный узкий гротеск капсом: Montserrat Black, сжатый по ширине"""
    f = ImageFont.truetype(os.path.join(FD, "Montserrat-VF.ttf"), size)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    l, t, r, b = f.getbbox(text); im = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.text((10 - l, 10 - t), text, font=f, fill=col + (255,), stroke_width=max(1, size // 80), stroke_fill=col + (255,))
    return im.resize((int(im.width * squeeze), im.height), Image.LANCZOS)


def beaver_cut():
    """бобр с исходной картинки владельца без белого фона"""
    src = Image.open(os.path.join(HERE, "ref", "bobr_original.png")).convert("RGB"); src = src.crop((22, 22, src.width - 22, src.height - 22)); a = np.asarray(src).astype(int)
    bg = (a.min(axis=2) > 228); from scipy import ndimage
    lab, _ = ndimage.label(bg); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    m = ~np.isin(lab, list(edge)); m = ndimage.binary_opening(m, iterations=1)
    al = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    out = src.convert("RGBA"); out.putalpha(al); return out.crop(out.getbbox())


def arrow(d, pts, w=12):
    """рисованная чёрная стрелка по кривой pts (конец — наконечник)"""
    d.line(pts, fill=INK, width=w, joint="curve")
    (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.atan2(y1 - y0, x1 - x0); L = 34
    for s in (-1, 1): d.line([(x1, y1), (x1 - L * math.cos(a + s * .5), y1 - L * math.sin(a + s * .5))], fill=INK, width=w)


def build(out, lines, num=None, sub=None, art=None, do_arrow=False):
    img = Image.open(art).convert("RGBA").resize((W, H)) if art else Image.new("RGBA", (W, H), (255, 255, 255, 255))
    free = W - 90
    if not art:
        b = beaver_cut(); k = 690 / b.height; b = b.resize((int(b.width * k), 690), Image.LANCZOS); bx = W - b.width - 40
        img.alpha_composite(b, (bx, H - b.height + 30)); free = bx - 70
    else: free = int(W * .62)
    size = 170                                                     # один кегль на все строки: крупно, но в свободную часть
    while size > 60 and max(cond(ln, size).width for ln in lines) > free: size -= 4
    y = 34
    for ln in lines:
        spr = cond(ln, size); x = 46; img.alpha_composite(spr, (x, y)); y += int(spr.height * .9)
    d = ImageDraw.Draw(img)
    if num:
        spr = cond(num, 104); img.alpha_composite(spr, (46, y + 40)); y2 = y + 40 + spr.height
        if sub: img.alpha_composite(cond(sub, 46, RED), (52, y2 - 4))
    if do_arrow: arrow(d, [(420, 560), (520, 610), (640, 600), (700, 560)])
    img.convert("RGB").save(out, quality=94); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("text"); ap.add_argument("--num"); ap.add_argument("--sub")
    ap.add_argument("--art"); ap.add_argument("--arrow", action="store_true"); a = ap.parse_args()
    print(build(a.out, a.text.split("|"), a.num, a.sub, a.art, a.arrow))
