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


def money_dam(w=560, h=300):
    """плотина из пачек денег, за ней вода; на плотине календарь «12 МЕС»"""
    im = Image.new("RGBA", (w, h + 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 150, w, h + 140], 30, fill=(112, 176, 220, 255), outline=INK + (255,), width=6)
    for k in range(5): d.arc([40 + k * 100, 175, 120 + k * 100, 215], 200, 340, fill=(220, 240, 250, 255), width=5)
    bw, bh = 128, 52
    for r in range(4):
        y = h + 140 - (r + 1) * (bh - 4) - 6; off = 0 if r % 2 == 0 else bw // 2
        for c in range(-1, w // bw + 1):
            x = c * bw + off + 4
            if x + bw < 0 or x > w: continue
            d.rounded_rectangle([x, y, x + bw - 6, y + bh - 6], 8, fill=(180, 214, 160, 255), outline=INK + (255,), width=4)
            d.rectangle([x + bw / 2 - 16, y + 2, x + bw / 2 + 10, y + bh - 8], fill=(214, 236, 196, 255)); d.line([(x + bw / 2 - 3, y + 4), (x + bw / 2 - 3, y + bh - 10)], fill=(120, 160, 110, 255), width=3)
            d.text((x + 24, y + bh / 2 - 3), "₽", font=_f(30), fill=(70, 120, 70, 255), anchor="mm")
    cx = w - 150; cy = h + 140 - 4 * (bh - 4) - 130
    d.rounded_rectangle([cx, cy, cx + 130, cy + 130], 12, fill=(255, 255, 255, 255), outline=INK + (255,), width=5)
    d.rounded_rectangle([cx, cy, cx + 130, cy + 40], 12, fill=RED + (255,), outline=INK + (255,), width=5)
    d.text((cx + 65, cy + 88), "12", font=_f(56), fill=INK + (255,), anchor="mm"); d.text((cx + 65, cy + 20), "МЕС", font=_f(26), fill=(255, 255, 255, 255), anchor="mm")
    return im


def _f(sz):
    f = ImageFont.truetype(os.path.join(FD, "Montserrat-VF.ttf"), sz)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    return f


def phone(text="Зайди ко мне в 10:00", sender="Начальник"):
    sys.path.insert(0, HERE); import film; sp = film.phone_sprite(sender, text); return sp.resize((int(sp.width * 420 / sp.height), 420), Image.LANCZOS)


def build(out, lines, num=None, sub=None, art=None, do_arrow=False, prop=None):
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
    props = (prop or "").split(",") if prop else []
    if "dam" in props:
        dm = money_dam(); k = min(1., (free + 20) / dm.width); dm = dm.resize((int(dm.width * k), int(dm.height * k)), Image.LANCZOS)
        img.alpha_composite(dm, (40, H - dm.height - 24))
    if "phone" in props:
        ph = phone().rotate(8, Image.BICUBIC, expand=True); x = 140 if "dam" not in props else free - ph.width + 60
        img.alpha_composite(ph, (x, H - ph.height - 16))
    if do_arrow: arrow(d, [(420, 560), (520, 610), (640, 600), (700, 560)])
    img.convert("RGB").save(out, quality=94); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("text"); ap.add_argument("--num"); ap.add_argument("--sub")
    ap.add_argument("--art"); ap.add_argument("--arrow", action="store_true"); ap.add_argument("--prop", help="dam,phone — картинка-суть под текстом (макет)")
    a = ap.parse_args(); print(build(a.out, a.text.split("|"), a.num, a.sub, a.art, a.arrow, a.prop))
