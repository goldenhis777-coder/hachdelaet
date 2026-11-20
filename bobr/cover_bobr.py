"""Бобр с Уолл-стрит: макет обложки (1280×720) по схеме, утверждённой владельцем 20.11.2026 (как у Nick Invests):
  • бобр СЛЕВА крупно, по пояс, с яркой эмоцией;
  • текст СПРАВА СВЕРХУ блоком: 2–3 слова к зрителю, каждая строка подогнана под одну ширину (ровный блок, строки по центру);
  • ПОД ТЕКСТОМ справа — предмет-суть, который ДОПОЛНЯЕТ название (ответ, механика, контраст), а не повторяет его.
Финальную картинку владелец делает в Nano Banana по промпту; этот скрипт — макет композиции на исходном бобре
(bobr/ref/bobr_original.png) и наложение ровного текста на готовую картинку (--art).
    python3 bobr/cover_bobr.py out.jpg "СКОЛЬКО|ПРОДЕРЖИШЬСЯ?" [--prop hourglass|ladder|phone] [--art картинка.png] [--red 1]"""
import os, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, "..", "assets", "fonts")
W, H = 1280, 720; INK = (14, 14, 16); RED = (218, 28, 28); GREEN = (46, 160, 70)
TEXT_BOX = (560, 26, 1250, 290)                                     # блок текста: справа сверху
PROP_BOX = (560, 300, 1250, 705)                                    # предмет-суть: под текстом


def _f(sz, wgt=900):
    f = ImageFont.truetype(os.path.join(FD, "Montserrat-VF.ttf"), int(sz))
    try: f.set_variation_by_axes([wgt])
    except Exception: pass
    return f


def cond(text, size, col=INK, squeeze=.8):
    """жирный узкий гротеск капсом: Montserrat Black, сжатый по ширине"""
    f = _f(size); l, t, r, b = f.getbbox(text); im = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.text((10 - l, 10 - t), text, font=f, fill=col + (255,), stroke_width=max(1, size // 80), stroke_fill=col + (255,))
    im = im.resize((int(im.width * squeeze), im.height), Image.LANCZOS); return im.crop(im.getbbox())


def text_block(lines, box=TEXT_BOX, gap=.12, colors=None):
    """ровный блок: каждая строка растянута на одну ширину блока, строки по центру; если по высоте не влезает — сжимается"""
    x0, y0, x1, y1 = box; bw = x1 - x0; sprs = []
    for i, ln in enumerate(lines):
        s = cond(ln, 200, (colors or {}).get(i, INK)); k = bw / s.width; sprs.append(s.resize((bw, max(1, int(s.height * k))), Image.LANCZOS))
    total = sum(s.height for s in sprs) + gap * sprs[0].height * (len(sprs) - 1)
    if total > y1 - y0:
        k = (y1 - y0) / total; sprs = [s.resize((int(s.width * k), int(s.height * k)), Image.LANCZOS) for s in sprs]
    out = Image.new("RGBA", (bw, y1 - y0), (0, 0, 0, 0)); y = 0
    for s in sprs: out.alpha_composite(s, ((bw - s.width) // 2, int(y))); y += s.height + gap * sprs[0].height
    return out


def beaver_cut():
    """бобр с исходной картинки владельца без белого фона"""
    src = Image.open(os.path.join(HERE, "ref", "bobr_original.png")).convert("RGB"); src = src.crop((22, 22, src.width - 22, src.height - 22))
    a = np.asarray(src).astype(int); bg = (a.min(axis=2) > 228); from scipy import ndimage
    lab, _ = ndimage.label(bg); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    m = ndimage.binary_opening(~np.isin(lab, list(edge)), iterations=1)
    al = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    out = src.convert("RGBA"); out.putalpha(al); return out.crop(out.getbbox())


def beaver_pose(ra=-90, head=-4, talk=.2, h=700):
    """бобр из рига в полный рост с жестом правой лапы (ra<0 — лапа вверх-вправо, к предмету); холст расширен под руку"""
    sys.path.insert(0, HERE); import film; bd = film.mod("bobr_draw"); bd.head_layer()
    w0 = bd.W0; bd.W0 = 1150
    try: im = bd.draw(0, talk, 0, head, 0, ra, 0, scale=h / bd.H0)
    finally: bd.W0 = w0
    return im.crop(im.getbbox())


def arrow(d, pts, w=12, col=INK):
    d.line(pts, fill=col, width=w, joint="curve")
    (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.atan2(y1 - y0, x1 - x0); L = 34
    for s in (-1, 1): d.line([(x1, y1), (x1 - L * math.cos(a + s * .5), y1 - L * math.sin(a + s * .5))], fill=col, width=w)


def bundle(d, x, y, w=110, h=44):
    d.rounded_rectangle([x, y, x + w, y + h], 7, fill=(180, 214, 160), outline=INK, width=4 if h > 34 else 3)
    d.rectangle([x + w / 2 - w * .12, y + 3, x + w / 2 + w * .1, y + h - 3], fill=(214, 236, 196))
    d.text((x + w * .2, y + h / 2), "₽", font=_f(h * .6), fill=(70, 120, 70), anchor="mm")


def prop_hourglass(img, box):
    """песочные часы, в которых вместо песка деньги: сверху почти пусто, внизу горка — «время кончается»"""
    d = ImageDraw.Draw(img); x0, y0, x1, y1 = box; cx = (x0 + x1) / 2; top, bot = y0 + 20, y1 - 20; hw = 150
    mid = (top + bot) / 2; glass = [(cx - hw, top + 18), (cx + hw, top + 18), (cx + 16, mid), (cx + hw, bot - 18), (cx - hw, bot - 18), (cx - 16, mid)]
    d.polygon(glass, fill=(228, 242, 250)); d.polygon([(cx - 70, mid - 70), (cx + 70, mid - 70), (cx + 12, mid - 6), (cx - 12, mid - 6)], fill=(180, 214, 160))
    d.line([(cx, mid), (cx, bot - 70)], fill=(140, 190, 120), width=8)
    for r, n in ((0, 4), (1, 3), (2, 2), (3, 1)):
        for k in range(n): bundle(d, cx - n * 34 + k * 68 + 2, bot - 18 - (r + 1) * 30, 64, 28)
    d.line(glass + [glass[0]], fill=INK, width=6)
    for yy in (top, bot): d.rounded_rectangle([cx - hw - 30, yy - 18, cx + hw + 30, yy + 18], 10, fill=(150, 98, 58), outline=INK, width=5)


def prop_ladder(img, box):
    """лестница плотины: 4 ступени из пачек денег «1 / 3 / 6 / 12 МЕС», стрелка вверх"""
    d = ImageDraw.Draw(img); x0, y0, x1, y1 = box; sw = (x1 - x0 - 40) / 4
    for i, lab in enumerate(("1 МЕС", "3 МЕС", "6 МЕС", "12 МЕС")):
        x = x0 + 20 + i * sw; n = i + 1
        for r in range(n): bundle(d, x + 8, y1 - 20 - (r + 1) * 48, sw - 18, 44)
        d.text((x + sw / 2, y1 - 30 - n * 48 - 32), lab, font=_f(44), fill=RED if i == 3 else INK, anchor="mm")


def prop_phone(img, box):
    sys.path.insert(0, HERE); import film
    sp = film.phone_sprite("Начальник", "Зайди ко мне в 10:00"); k = (box[3] - box[1]) / sp.height; sp = sp.resize((int(sp.width * k), int(sp.height * k)), Image.LANCZOS)
    img.alpha_composite(sp, (int((box[0] + box[2]) / 2 - sp.width / 2), box[1]))


PROPS = dict(hourglass=prop_hourglass, ladder=prop_ladder, phone=prop_phone)


def build(out, lines, art=None, prop=None, red_line=None, pose=None, box=None):
    if art:                                                                          # готовая картинка: в её родном размере
        img = Image.open(art).convert("RGBA"); k = img.width / W
        bx = [int(v * k) for v in (box or TEXT_BOX)]
        img.alpha_composite(text_block(lines, tuple(bx), colors={red_line: RED} if red_line is not None else None), tuple(bx[:2]))
        img.convert("RGB").save(out, quality=95); return out
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    if not art and pose is not None:                                                 # бобр в полный рост с жестом
        b = beaver_pose(ra=pose, h=700); img.alpha_composite(b, (6, H - b.height - 8))               # в полный рост, ботинки в кадре
        if prop: PROPS[prop](img, (470, 290, 1262, 712))
    elif not art:
        b = beaver_cut(); b = b.crop((0, 0, b.width, int(b.height * .78)))           # по пояс
        k = 690 / b.height; b = b.resize((int(b.width * k), 690), Image.LANCZOS); img.alpha_composite(b, (0, H - 660))
        if prop: PROPS[prop](img, PROP_BOX)
    img.alpha_composite(text_block(lines, colors={red_line: RED} if red_line is not None else None), TEXT_BOX[:2])
    img.convert("RGB").save(out, quality=94); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("text"); ap.add_argument("--art"); ap.add_argument("--prop", choices=list(PROPS))
    ap.add_argument("--red", type=int, help="номер строки красным (0, 1…)")
    ap.add_argument("--pose", type=float, help="бобр в полный рост из рига, угол лапы (−90 — показывает вправо)")
    ap.add_argument("--box", help="блок текста x0,y0,x1,y1 в координатах 1280×720 (по умолчанию справа сверху)"); a = ap.parse_args()
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None
    print(build(a.out, a.text.split("|"), a.art, a.prop, a.red, a.pose, box))
