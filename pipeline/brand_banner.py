#!/usr/bin/env python3
"""Баннер канала 2560×1440 и аватарка — в стиле Кокорева: светлый студийный фон с тонкой сеткой линий,
крупное имя капсом (Oswald Bold) с тенью, подпись разрядкой, ведущий справа.

    python3 pipeline/brand_banner.py banner <портрет.jpg> out.jpg ["ДЯДЯ ВАНЯ"] ["ДЕНЬГИ ПО-ПРОСТОМУ"]
    python3 pipeline/brand_banner.py avatar <портрет.jpg> out.jpg      # 800×800, лицо по центру (YouTube режет в круг)
Зона, видная везде (TV/десктоп/телефон): центр 1546×423; на десктопе видна полоса 2560×423 (y 508–931).
"""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 2560, 1440
SAFE = (507, 508, 2053, 931)        # 1546×423 — видно на любом устройстве
FONT = "assets/fonts/Oswald-VF.ttf"


def font(size, var="Bold"):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


def background():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.5
    d = np.sqrt(((x - cx) / (W * 0.62)) ** 2 + ((y - cy) / (H * 0.62)) ** 2)
    v = 236 - 52 * np.clip(d, 0, 1.4) ** 1.6                       # светлый центр → серые края
    img = np.stack([v, v, v + 1.5], -1)
    noise = np.random.default_rng(7).normal(0, 2.2, (H, W, 1))      # «бумажное» зерно, как у образца
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    bg = Image.fromarray(img, "RGB")
    # тонкая сеть линий — плотнее слева и справа, в центре почти нет
    lay = Image.new("L", (W, H), 0)
    d2 = ImageDraw.Draw(lay)
    rnd = random.Random(11)
    for side in (0, 1):
        pts = []
        for _ in range(70):
            px = rnd.uniform(0, W * 0.27) if side == 0 else rnd.uniform(W * 0.73, W)
            pts.append((px, rnd.uniform(H * 0.2, H * 0.8)))
        for i, a in enumerate(pts):
            near = sorted(pts, key=lambda b: (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)[1:4]
            for b in near:
                d2.line([a, b], fill=rnd.randint(60, 120), width=2)
        for _ in range(9):                                       # длинные плавные дуги, как справа у образца
            r = rnd.uniform(500, 1400)
            ox = (W * 0.98 if side else W * 0.02) + rnd.uniform(-300, 300)
            oy = H * 0.5 + rnd.uniform(-500, 500)
            box = [ox - r, oy - r, ox + r, oy + r]
            st = rnd.uniform(0, 360)
            d2.arc(box, st, st + rnd.uniform(40, 120), fill=rnd.randint(50, 100), width=2)
    lay = lay.filter(ImageFilter.GaussianBlur(0.6))
    white = Image.new("RGB", (W, H), (252, 252, 254))
    bg = Image.composite(white, bg, lay.point(lambda p: int(p * 0.55)))
    return bg


def person_mask(por):
    """Маска ведущего на светлом нейтральном фоне: фон = светлый и почти бесцветный; дыры заливаются."""
    from scipy import ndimage
    a = np.asarray(por.convert("RGB")).astype(np.float32)
    lum = a.mean(-1)
    sat = (a.max(-1) - a.min(-1)) / (a.max(-1) + 1)
    bgm = (lum > 150) & (sat < 0.10)
    person = ~bgm
    person = ndimage.binary_opening(person, iterations=3)
    lab, n = ndimage.label(person)
    if n:
        sizes = ndimage.sum(person, lab, range(1, n + 1))
        person = lab == (1 + int(np.argmax(sizes)))          # самый большой кусок — человек
    person = ndimage.binary_fill_holes(person)
    person = ndimage.binary_closing(person, iterations=4)
    person = ndimage.binary_fill_holes(person)
    m = Image.fromarray((person * 255).astype(np.uint8), "L")
    return m.filter(ImageFilter.GaussianBlur(1.8))


def banner(portrait, out, title="ДЯДЯ ВАНЯ", sub="ДЕНЬГИ ПО-ПРОСТОМУ"):
    bg = background()
    por = Image.open(portrait).convert("RGB")
    mask = person_mask(por)
    bb = mask.getbbox()
    # ведущий: макушка у верха полосы, плечи уходят за низ полосы; справа, как у образца (~68–84 % ширины)
    head_top = bb[1]
    sc = 255 / (por.height * 0.26)                     # голова ≈ 0,26 высоты портрета → ≈255 px: голова и плечи целиком в полосе
    por = por.resize((int(por.width * sc), int(por.height * sc)), Image.LANCZOS)
    mask = mask.resize(por.size, Image.LANCZOS)
    bb = mask.getbbox()
    ft0 = font(230, "Bold")
    tw0 = ImageDraw.Draw(bg).textlength(title, font=ft0)
    pw = bb[2] - bb[0]
    group = tw0 + 60 + pw * 0.8                         # плечо может уходить за край группы
    gx = (W - group) / 2
    x = int(gx + tw0 + 60 - bb[0])
    y = SAFE[1] + 14 - bb[1]
    sh = Image.new("L", bg.size, 0)
    sh.paste(mask, (x + 22, y + 10))
    bg = Image.composite(Image.new("RGB", bg.size, (70, 70, 74)), bg, sh.filter(ImageFilter.GaussianBlur(30)).point(lambda p: int(p * 0.22)))
    bg.paste(por, (x, y), mask)
    # низ ведущего плавно уходит в фон ниже полосы (на ТВ виден весь баннер)
    fade = Image.new("L", bg.size, 0)
    fd = ImageDraw.Draw(fade)
    f0, f1 = SAFE[3] + 40, SAFE[3] + 300
    for yy in range(f0, H):
        fd.line([(0, yy), (W, yy)], fill=int(255 * min(1, ((yy - f0) / (f1 - f0))) ** 1.3))
    bg = Image.composite(background(), bg, fade)

    person_left = x + bb[0]
    d = ImageDraw.Draw(bg)
    ft, fs = font(230, "Bold"), font(50, "Medium")
    tw = d.textlength(title, font=ft)
    right = person_left - 60                          # надпись кончается до плеча ведущего
    tx = right - tw
    tb = d.textbbox((0, 0), title, font=ft)
    cap_h = tb[3] - tb[1]
    ty = SAFE[1] + (SAFE[3] - SAFE[1]) // 2 - cap_h // 2 - tb[1] - 40
    tl = Image.new("L", bg.size, 0)
    ImageDraw.Draw(tl).text((tx, ty), title, font=ft, fill=255)
    shadow = Image.fromarray(np.roll(np.asarray(tl.filter(ImageFilter.GaussianBlur(9))), (12, 8), (0, 1))).point(lambda p: int(p * 0.42))
    bg = Image.composite(Image.new("RGB", bg.size, (0, 0, 0)), bg, shadow)
    y0, y1 = tl.getbbox()[1], tl.getbbox()[3]
    grad = np.zeros((H, W, 3), np.uint8)
    for yy in range(y0, y1 + 1):
        k = (yy - y0) / max(1, y1 - y0)
        c = int(16 + 46 * max(0.0, 1 - abs(k - 0.32) * 1.7))
        grad[yy] = (c, c, c + 2)
    bg = Image.composite(Image.fromarray(grad), bg, tl)
    d = ImageDraw.Draw(bg)
    sp = 9
    widths = [d.textlength(ch, font=fs) for ch in sub]
    sw = sum(widths) + sp * (len(sub) - 1)
    sx, sy = tx + tw - sw, y1 + 30
    for ch, wch in zip(sub, widths):
        d.text((sx, sy), ch, font=fs, fill=(40, 40, 44))
        sx += wch + sp
    bg.save(out, quality=95, subsampling=0)
    bg.crop((0, 508, W, 932)).resize((1280, 212)).save(out.rsplit(".", 1)[0] + "_desktop_preview.jpg", quality=90)
    print(out, "надпись x", int(tx), "–", int(tx + tw), "· ведущий x", person_left, "–", x + bb[2])


def avatar(portrait, out, side=800):
    """Аватарка 800×800 как у образца: ведущий по плечи на светлом студийном фоне, голова ≈ половина круга."""
    por = Image.open(portrait).convert("RGB")
    m = person_mask(por)
    a = np.asarray(m) > 128
    bb = m.getbbox()
    top = bb[1]
    # ширина головы: самая широкая строка в верхних 30 % силуэта
    rows = [a[y].nonzero()[0] for y in range(top, top + int((bb[3] - top) * 0.30))]
    head_w = max((r[-1] - r[0]) for r in rows if len(r)) if rows else por.width * 0.4
    head_cx = int(np.mean([(r[0] + r[-1]) / 2 for r in rows if len(r)]))
    S = int(head_w / 0.40)                                # голова ≈ 40 % ширины кадра → в круге смотрится как у образца
    y0 = top - int(S * 0.13)
    x0 = head_cx - S // 2
    # светлый студийный фон на весь квадрат (собственный фон портрета не используем — края не видно)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.sqrt(((xx - S * 0.5) / S) ** 2 + ((yy - S * 0.38) / S) ** 2)
    v = np.clip(246 - 120 * d ** 1.5, 170, 250)
    canvas = Image.fromarray(np.stack([v, v, v + 1], -1).astype(np.uint8), "RGB")
    canvas.paste(por, (-x0, -y0), m)
    canvas = canvas.resize((side, side), Image.LANCZOS)
    canvas.save(out, quality=95, subsampling=0)
    circ = Image.new("L", (side, side), 0)
    ImageDraw.Draw(circ).ellipse((0, 0, side - 1, side - 1), fill=255)
    pv = Image.new("RGB", (side, side), (15, 15, 15))
    pv.paste(canvas, (0, 0), circ)
    pv.save(out.rsplit(".", 1)[0] + "_circle_preview.jpg", quality=90)
    print(out, "голова", head_w, "кадр", S)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "banner":
        banner(sys.argv[2], sys.argv[3], *(sys.argv[4:6]))
    elif cmd == "avatar":
        avatar(sys.argv[2], sys.argv[3])
