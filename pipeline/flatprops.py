"""Простые плоские иконки для бежевого формата (свой дизайн, без чужих логотипов).
Все функции возвращают RGBA-спрайт; рисуются с 2× сглаживанием."""
import math
from PIL import Image, ImageDraw, ImageFont
from noir import _C

INK = (26, 24, 22)
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"


def _ss(key, w, h, fn, s=2):
    if key in _C: return _C[key]
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fn(im, d, s)
    out = im.resize((w, h), Image.LANCZOS); _C[key] = out
    return out


def _font(z): return ImageFont.truetype(FONT, z)


def painting(seed=1):
    """Картина в золотой раме: абстракция (пятна и полосы)."""
    import random
    def fn(im, d, s):
        rnd = random.Random(seed)
        W, H = 420 * s, 520 * s
        d.rectangle([0, 0, W, H], fill=(176, 128, 52), outline=INK, width=6 * s)
        d.rectangle([24 * s, 24 * s, W - 24 * s, H - 24 * s], fill=(214, 168, 80), outline=INK, width=4 * s)
        d.rectangle([48 * s, 48 * s, W - 48 * s, H - 48 * s], fill=(246, 214, 70), outline=INK, width=4 * s)
        for _ in range(4):
            cx, cy, r = rnd.randint(110, 310) * s, rnd.randint(110, 410) * s, rnd.randint(30, 60) * s
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(20, 18, 16))
            for k in range(7):
                a = rnd.random() * 6.28; L = r + rnd.randint(10, 40) * s
                d.line([cx, cy, cx + L * math.cos(a), cy + L * math.sin(a)], fill=(20, 18, 16), width=6 * s)
        d.rectangle([250 * s, 70 * s, 350 * s, 170 * s], fill=(240, 160, 170))
        d.line([(80 * s, 400 * s), (160 * s, 360 * s), (240 * s, 420 * s), (330 * s, 380 * s)], fill=(60, 170, 90), width=10 * s, joint="curve")
    return _ss(("painting", seed), 420, 520, fn)


def crate(label="ХРАНЕНИЕ"):
    """Деревянный ящик для перевозки картин."""
    def fn(im, d, s):
        W, H = 460 * s, 340 * s
        d.rectangle([0, 0, W, H], fill=(196, 150, 96), outline=INK, width=6 * s)
        for y in range(1, 4):
            d.line([(0, y * H // 4), (W, y * H // 4)], fill=(150, 108, 64), width=4 * s)
        d.line([(0, 0), (W, H)], fill=(150, 108, 64), width=10 * s); d.line([(W, 0), (0, H)], fill=(150, 108, 64), width=10 * s)
        f = _font(40 * s); tw = d.textlength(label, font=f)
        d.rectangle([W / 2 - tw / 2 - 18 * s, H / 2 - 34 * s, W / 2 + tw / 2 + 18 * s, H / 2 + 34 * s], fill=(236, 226, 200), outline=INK, width=4 * s)
        d.text((W / 2, H / 2), label, font=f, fill=INK, anchor="mm")
    return _ss(("crate", label), 460, 340, fn)


def passport(title="ДИПЛОМАТИЧЕСКИЙ", sub="ПАСПОРТ", col=(150, 30, 40)):
    def fn(im, d, s):
        W, H = 300 * s, 420 * s
        d.rounded_rectangle([0, 0, W, H], 22 * s, fill=col, outline=INK, width=6 * s)
        cx, cy, r = W / 2, 180 * s, 62 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(236, 196, 96), width=8 * s)
        d.polygon([(cx, cy - 40 * s), (cx + 36 * s, cy + 26 * s), (cx - 36 * s, cy + 26 * s)], outline=(236, 196, 96), width=6 * s)
        f = _font(22 * s)
        d.text((W / 2, 300 * s), title, font=f, fill=(236, 196, 96), anchor="mm")
        d.text((W / 2, 340 * s), sub, font=_font(30 * s), fill=(236, 196, 96), anchor="mm")
    return _ss(("passport", title, sub, col), 300, 420, fn)


def yacht():
    def fn(im, d, s):
        W, H = 620 * s, 300 * s
        d.polygon([(20 * s, 170 * s), (600 * s, 170 * s), (520 * s, 260 * s), (90 * s, 260 * s)], fill=(250, 250, 252), outline=INK, width=6 * s)
        d.rectangle([90 * s, 236 * s, 520 * s, 252 * s], fill=(40, 90, 170))
        d.polygon([(150 * s, 170 * s), (180 * s, 110 * s), (470 * s, 110 * s), (520 * s, 170 * s)], fill=(250, 250, 252), outline=INK, width=6 * s)
        d.polygon([(220 * s, 110 * s), (250 * s, 60 * s), (400 * s, 60 * s), (430 * s, 110 * s)], fill=(250, 250, 252), outline=INK, width=6 * s)
        for x in range(200, 460, 46):
            d.rounded_rectangle([x * s, 126 * s, (x + 30) * s, 150 * s], 6 * s, fill=(60, 70, 90))
        d.line([(30 * s, 280 * s), (590 * s, 280 * s)], fill=(90, 150, 210), width=8 * s)
    return _ss(("yacht",), 620, 300, fn)


def football():
    def fn(im, d, s):
        R = 160 * s; c = R + 6 * s
        d.ellipse([6 * s, 6 * s, 6 * s + 2 * R, 6 * s + 2 * R], fill=(252, 252, 252), outline=INK, width=8 * s)
        def pent(cx, cy, r, rot):
            return [(cx + r * math.cos(rot + k * 2 * math.pi / 5), cy + r * math.sin(rot + k * 2 * math.pi / 5)) for k in range(5)]
        d.polygon(pent(c, c, 46 * s, -math.pi / 2), fill=INK)
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5
            px, py = c + 112 * s * math.cos(a), c + 112 * s * math.sin(a)
            d.polygon(pent(px, py, 38 * s, a + math.pi), fill=INK)
            d.line([(c + 46 * s * math.cos(a), c + 46 * s * math.sin(a)), (px - 38 * s * math.cos(a), py - 38 * s * math.sin(a))], fill=INK, width=5 * s)
    return _ss(("football",), 332, 332, fn)


def banknote(text="100 000 000 000 000", col=(120, 160, 200), unit="ДОЛЛАРОВ"):
    def fn(im, d, s):
        W, H = 640 * s, 300 * s
        d.rounded_rectangle([0, 0, W, H], 18 * s, fill=col, outline=INK, width=6 * s)
        d.rounded_rectangle([20 * s, 20 * s, W - 20 * s, H - 20 * s], 12 * s, outline=(255, 255, 255), width=4 * s)
        d.ellipse([W - 220 * s, 60 * s, W - 50 * s, 230 * s], fill=tuple(max(0, c - 30) for c in col), outline=INK, width=4 * s)
        d.text((40 * s, 70 * s), text, font=_font(44 * s), fill=INK)
        d.text((40 * s, 150 * s), unit, font=_font(34 * s), fill=INK)
    return _ss(("banknote", text, col, unit), 640, 300, fn)


def vault():
    def fn(im, d, s):
        W = 420 * s; c = W / 2
        d.rounded_rectangle([0, 0, W, W], 30 * s, fill=(170, 176, 186), outline=INK, width=6 * s)
        d.ellipse([60 * s, 60 * s, W - 60 * s, W - 60 * s], fill=(140, 146, 158), outline=INK, width=6 * s)
        for k in range(6):
            a = k * math.pi / 3
            d.line([(c, c), (c + 120 * s * math.cos(a), c + 120 * s * math.sin(a))], fill=INK, width=12 * s)
        d.ellipse([c - 40 * s, c - 40 * s, c + 40 * s, c + 40 * s], fill=(110, 116, 128), outline=INK, width=6 * s)
    return _ss(("vault",), 420, 420, fn)


def map_pin(label="МОНАКО", col=(210, 46, 34)):
    def fn(im, d, s):
        W, H = 360 * s, 420 * s; c = W / 2
        d.ellipse([c - 110 * s, 10 * s, c + 110 * s, 230 * s], fill=col, outline=INK, width=6 * s)
        d.polygon([(c - 80 * s, 190 * s), (c + 80 * s, 190 * s), (c, 330 * s)], fill=col, outline=INK)
        d.ellipse([c - 44 * s, 76 * s, c + 44 * s, 164 * s], fill=(252, 252, 252), outline=INK, width=5 * s)
        d.text((c, 385 * s), label, font=_font(44 * s), fill=INK, anchor="mm")
    return _ss(("pin", label, col), 360, 420, fn)


def trophy():
    def fn(im, d, s):
        W, H = 320 * s, 380 * s; c = W / 2; gold = (236, 186, 60)
        d.pieslice([40 * s, -40 * s, 280 * s, 220 * s], 0, 180, fill=gold, outline=INK, width=6 * s)
        d.arc([0, 30 * s, 90 * s, 150 * s], 90, 270, fill=INK, width=10 * s); d.arc([230 * s, 30 * s, 320 * s, 150 * s], 270, 90, fill=INK, width=10 * s)
        d.rectangle([c - 22 * s, 210 * s, c + 22 * s, 290 * s], fill=gold, outline=INK, width=5 * s)
        d.rounded_rectangle([60 * s, 290 * s, 260 * s, 360 * s], 10 * s, fill=(90, 60, 40), outline=INK, width=5 * s)
    return _ss(("trophy",), 320, 380, fn)


def gold_bars():
    def fn(im, d, s):
        gold, edge = (240, 196, 70), (196, 150, 40)
        def bar(x, y):
            d.polygon([(x, y + 60 * s), (x + 40 * s, y), (x + 220 * s, y), (x + 260 * s, y + 60 * s)], fill=gold, outline=INK)
            d.polygon([(x + 40 * s, y), (x + 220 * s, y), (x + 200 * s, y + 18 * s), (x + 60 * s, y + 18 * s)], fill=(255, 226, 120))
            d.line([(x, y + 60 * s), (x + 260 * s, y + 60 * s)], fill=INK, width=5 * s)
            d.polygon([(x, y + 60 * s), (x + 40 * s, y), (x + 220 * s, y), (x + 260 * s, y + 60 * s)], outline=INK, width=5 * s)
        bar(20 * s, 150 * s); bar(290 * s, 150 * s); bar(155 * s, 86 * s)
    return _ss(("goldbars",), 580, 230, fn)


PROPS = dict(painting=painting, crate=crate, passport=passport, yacht=yacht, football=football,
             banknote=banknote, vault=vault, map_pin=map_pin, trophy=trophy, gold_bars=gold_bars)
