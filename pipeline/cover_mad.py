"""Обложки Мэда в стиле канала: белый фон, крупный Мэд (риг канала) с эмоцией, 1–2 строки чёрного плотного текста,
один предмет-символ, жёлтая бирка с красной суммой.
    python3 pipeline/cover_mad.py episodes/<ep> outdir"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm_cars as C

W, H = 1920, 1080
FONT = os.path.join(os.path.dirname(HERE), "assets", "fonts", "Montserrat-VF.ttf")
INK, RED, YEL = (12, 12, 14), (214, 30, 30), (255, 206, 40)


def cond(text, size, col=INK, sx=.78, track=.02, thick=.012):
    """ШРИФТ КАНАЛА (закреплён владельцем 20.11.2026): плотный узкий гротеск капсом, как «ВСЕГО СТОЛЬКО?» —
    Montserrat Black, сжатый по ширине ×0.78. Возвращает RGBA-картинку строки (обрезанную по буквам)."""
    f = font(size); widths = [f.getlength(c) for c in text]; asc, desc = f.getmetrics(); sw = max(1, int(size * thick))
    im = Image.new("RGBA", (int(sum(widths) + track * size * len(text)) + 40, asc + desc + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
    for c, wd in zip(text, widths):
        d.text((x, 20), c, font=f, fill=tuple(col) + (255,), stroke_width=sw, stroke_fill=tuple(col) + (255,)); x += wd + track * size
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * sx), im.height), Image.LANCZOS)


def font(sz):
    f = ImageFont.truetype(FONT, sz)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    return f


def mad_art(x, y, h, flip=False, art="mad_full.jpg", lean=0.):
    """Мэд с рисунка владельца (assets/mad_full.jpg) — для обложек: руки ровные, без суставов рига.
    Белый фон вырезается заливкой от краёв. x — центр, y — верх головы, h — высота всей фигуры."""
    import cv2
    src = np.array(Image.open(os.path.join(os.path.dirname(HERE), "assets", art)).convert("RGB"))
    ff = (src.min(axis=2) > 232).astype(np.uint8); hh, ww = ff.shape; m = np.zeros((hh + 2, ww + 2), np.uint8)
    for p in ((0, 0), (ww - 1, 0), (0, hh - 1), (ww - 1, hh - 1)): cv2.floodFill(ff, m, p, 2)
    al = cv2.GaussianBlur(np.where(ff == 2, 0, 255).astype(np.uint8), (3, 3), 0)
    im = Image.fromarray(np.dstack([src, al]), "RGBA").crop((360, 80, 1320, 2330))
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if lean: im = im.rotate(lean, Image.BICUBIC, expand=True)          # наклон к предмету
    k = h / im.height; im = im.resize((int(im.width * k), int(h)), Image.LANCZOS)
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255)); c.alpha_composite(im, (int(x - im.width / 2), int(y))); return c


def mad(ep, seq, expr, cx, floor, h):
    dst = np.full((H, W, 3), 255, np.float32)
    C.draw_mad(dst, ep, 3.0, cx, floor, h, seq, expr, talk=False)          # t=3: поза уже установилась
    return Image.fromarray(np.clip(dst, 0, 255).astype(np.uint8)).convert("RGBA")


def text_block(img, lines, x0, x1, y0, size, gap=1.0, squash=.84):
    y = y0
    for s in lines:
        f = font(size); lay = Image.new("RGBA", (int(f.getlength(s) + 20), int(size * 1.05 + 20)), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((10, 8), s, font=f, fill=INK)
        k = min(squash, (x1 - x0) / lay.width); lay = lay.resize((int(lay.width * k), lay.height), Image.LANCZOS)
        img.alpha_composite(lay, (int((x0 + x1) / 2 - lay.width / 2), int(y))); y += size * gap


def tag(img, x, y, s, sz, rot=-6):
    f = font(sz); lay = Image.new("RGBA", (int(f.getlength(s) + sz * 1.1), int(sz * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([4, 4, lay.width - 4, lay.height - 4], int(sz * .25), fill=YEL, outline=(150, 100, 0), width=5)
    d.text((lay.width / 2, lay.height / 2), s, font=f, fill=RED, anchor="mm")
    lay = lay.rotate(rot, Image.BICUBIC, expand=True); img.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))


def note(w, rot=0):
    h = int(w * .48); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 2, h - 2], 12, fill=(226, 132, 88), outline=(110, 54, 34), width=4)
    d.rounded_rectangle([12, 12, w - 12, h - 12], 8, outline=(255, 226, 196), width=3)
    d.text((w / 2, h / 2), "5000", font=font(int(h * .4)), fill=(255, 246, 232), anchor="mm")
    return im.rotate(rot, Image.BICUBIC, expand=True)


def jar(img, cx, by, w=430, h=520, fill=.78, seed=3):
    """стеклянная банка с рублями — «накопленное»."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, x1, y0 = cx - w / 2, cx + w / 2, by - h
    rng = np.random.default_rng(seed); top = by - 30 - (h - 90) * fill
    notes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = by - 40
    while y > top:
        for k in range(3):
            n = note(int(w * .5), rng.uniform(-14, 14)); notes.alpha_composite(n, (int(x0 + 20 + k * w * .26 + rng.uniform(-14, 14)), int(y - n.height / 2)))
        y -= 46
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([x0 + 14, y0 + 70, x1 - 14, by - 14], 50, fill=255)
    notes.putalpha(Image.fromarray(np.minimum(np.asarray(notes.getchannel("A")), np.asarray(m))))
    d.rounded_rectangle([x0, y0 + 50, x1, by], 64, fill=(214, 236, 246, 120), outline=(60, 90, 110, 255), width=8)
    lay.alpha_composite(notes)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0 + 50, x1, by], 64, outline=(60, 90, 110, 255), width=8)
    d.rounded_rectangle([x0 + 30, y0, x1 - 30, y0 + 64], 18, fill=(200, 60, 50, 255), outline=(90, 30, 25, 255), width=6)
    d.rounded_rectangle([x0 + 40, y0 + 110, x0 + 70, by - 80], 14, fill=(255, 255, 255, 150))           # блик
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([x0 - 20, by - 26, x1 + 20, by + 26], fill=(0, 0, 0, 70))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(lay)


def payslip(img, cx, cy, rot=8):
    """расчётный лист «зарплата» — перечёркнутый."""
    w, h = 420, 520; lay = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([20, 20, w + 20, h + 20], fill=(255, 255, 255, 255), outline=(40, 40, 46, 255), width=6)
    d.text((w / 2 + 20, 90), "ЗАРПЛАТА", font=font(56), fill=INK, anchor="mm")
    for k in range(5): d.rectangle([60, 160 + k * 52, w - 20, 172 + k * 52], fill=(190, 194, 204, 255))
    d.text((w / 2 + 20, 470), "120 000 ₽", font=font(60), fill=(30, 130, 70), anchor="mm")
    lay = lay.rotate(rot, Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").point(lambda v: int(v * .35)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (int(cx - lay.width / 2 + 14), int(cy - lay.height / 2 + 18)))
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
    d = ImageDraw.Draw(img)
    for a, b in (((cx - 250, cy - 290), (cx + 250, cy + 290)), ((cx + 250, cy - 290), (cx - 250, cy + 290))):
        d.line([a, b], fill=RED, width=40)


def main(ep_dir, out):
    ep = F.Ep(ep_dir); os.makedirs(out, exist_ok=True)
    # A «ВСЕГО СТОЛЬКО?» — название спрашивает «сколько», обложка дразнит: сумма меньше, чем думаешь
    a = mad_art(500, 50, 1470, art="mad_surprised.jpg", lean=-4)
    text_block(a, ["ВСЕГО", "СТОЛЬКО?"], 900, 1880, 60, 230)
    jar(a, 1400, 1050, 420, 470)
    tag(a, 1600, 760, "1 4?? ??? ₽", 80, rot=-8)
    a.convert("RGB").save(os.path.join(out, "cover_A_vsego_stolko.jpg"), quality=93)
    # B «НЕ ЗАРПЛАТА!» — главный поворот ролика: богаче не тот, кто больше получает
    b = mad_art(500, 50, 1470)
    text_block(b, ["НЕ", "ЗАРПЛАТА!"], 1000, 1890, 50, 220)
    payslip(b, 1470, 840, rot=8)
    b.convert("RGB").save(os.path.join(out, "cover_B_ne_zarplata.jpg"), quality=93)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"), sys.argv[2])
