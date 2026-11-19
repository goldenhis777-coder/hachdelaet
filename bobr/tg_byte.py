"""Бобр с Уолл-стрит: кадр ТГ-байта — бобр слева, справа лесная доска объявлений, на ней скотчем карточка
настоящего TG-канала (assets/bobr_tg_card.png) и крафт-стикер «ссылка — первой строкой в описании».
    python3 bobr/tg_byte.py card            — пересобрать карточку из bobr/ref/tg_screenshot.png
    python3 bobr/tg_byte.py frame out.jpg   — кадр байта"""
import os, sys, math, importlib.util
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
CARD = os.path.join(ROOT, "assets", "bobr_tg_card.png"); SHOT = os.path.join(HERE, "ref", "tg_screenshot.png")


def build_card():
    """скрин владельца → карточка: аватар, название, подписчики, описание; без кнопок и крестика"""
    src = Image.open(SHOT).convert("RGB")
    top = src.crop((0, 0, 482, 202)).copy(); ImageDraw.Draw(top).rectangle([420, 10, 476, 62], fill=(35, 46, 60))
    bot = src.crop((0, 292, 482, 458))
    card = Image.new("RGB", (482, top.height + bot.height + 14), (23, 33, 43)); card.paste(top, (0, 0)); card.paste(bot, (0, top.height))
    card = card.resize((card.width * 2, card.height * 2), Image.LANCZOS)
    m = Image.new("L", card.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 40, fill=255)
    out = card.convert("RGBA"); out.putalpha(m); out.save(CARD, optimize=True); return out


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def tape(im, cx, cy, ang, w=150, h=44):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2 + 5, -h / 6), (w / 2 - 2, h / 6), (w / 2 + 4, h / 2), (-w / 2, h / 2), (-w / 2 + 4, h / 6), (-w / 2 - 4, -h / 6)]
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    q = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]
    d.polygon(q, fill=(246, 238, 212, 175)); d.line(q + [q[0]], fill=(190, 176, 140, 255), width=2)
    im.alpha_composite(lay)


CARD_C = (1370, 470); STICKER_XY = (1225, 706)


def board_bg():
    """лесной фон с доской объявлений (без карточки, стикера и бобра)"""
    bg = _mod("bg_draw"); W, H, S = bg.W, bg.H, bg.S
    v = bg.Cv(); v.im = bg.forest().resize((W * S, H * S), Image.LANCZOS); v.d = ImageDraw.Draw(v.im)
    for px in (1080, 1660):                                        # столбы доски объявлений
        v.rect(px - 22, 560, px + 22, 1010, bg.C["bark"], True, bg.LW, 6); v.line([(px - 6, 600), (px - 4, 990)], bg.C["bark_d"], 3)
    x0, y0, x1, y1 = 960, 150, 1780, 820
    v.rect(x0 + 12, y0 + 16, x1 + 12, y1 + 16, (60, 40, 20), False, 0, 14)
    v.rect(x0, y0, x1, y1, bg.C["wood"], True, bg.LW, 14)
    for k in range(1, 5):
        yy = y0 + (y1 - y0) * k / 5; v.line([(x0 + 4, yy), (x1 - 4, yy)], bg.C["wood_d"], 4)
    for yy in range(y0 + 40, y1, 134):
        v.line([(x0 + 40, yy), (x0 + 300, yy + 4), (x1 - 60, yy - 3)], bg.C["wood_ring"], 2.5)
    for nx, ny in ((x0 + 26, y0 + 26), (x1 - 26, y0 + 26), (x0 + 26, y1 - 26), (x1 - 26, y1 - 26)):
        v.ell(nx, ny, 8, 8, (120, 120, 118), True, 3); v.ell(nx - 2, ny - 2, 3, 3, (210, 210, 206), False)
    return v.done()


def card_sprite(width=600):
    """карточка канала с тенью и скотчем; рисовать с центром в CARD_C (крупный план — width≈960)"""
    card = Image.open(CARD).convert("RGBA"); k = width / card.width; card = card.resize((width, int(card.height * k)), Image.LANCZOS).rotate(1.6, Image.BICUBIC, expand=True)
    pad = 60; out = Image.new("RGBA", (card.width + 2 * pad, card.height + 2 * pad), (40, 24, 10, 0))
    a = Image.new("L", out.size, 0); a.paste(card.getchannel("A").point(lambda v: v * .45), (pad + 10, pad + 14))
    out.putalpha(a.filter(ImageFilter.GaussianBlur(10))); out.alpha_composite(card, (pad, pad))
    tw = 150 * width / 600; th = 44 * width / 600
    tape(out, pad + 30 * width / 600, pad + 14, -34, tw, th); tape(out, pad + card.width - 30 * width / 600, pad + 10, 32, tw, th)
    return out


def close_bg():
    """крупный план доски объявлений (байт): доски с гвоздиками на весь кадр"""
    bg = _mod("bg_draw"); W, H, S = bg.W, bg.H, bg.S; v = bg.Cv(bg.C["wood"])
    for k in range(7):
        y0 = -20 + k * 160; col = bg.mix(bg.C["wood"], bg.C["wood_l"], .12 * (k % 3))
        v.rect(-30, y0, W + 30, y0 + 156, col, True, bg.LW, 8)
        for gy in (y0 + 40, y0 + 92): v.line([(40 + 90 * k, gy), (700, gy + 4), (W - 60, gy - 3)], bg.C["wood_ring"], 3)
        for nx in (60, W - 60): v.ell(nx, y0 + 78, 10, 10, (120, 120, 118), True, 3); v.ell(nx - 3, y0 + 75, 4, 4, (210, 210, 206), False)
    with v.layer(): v.d.rectangle([0, 0, W * S, H * S], fill=(40, 24, 12, 50))
    return v.done()


def sticker_sprite(k=1.):
    """крафт-стикер «ссылка — первой строкой в описании»; левый верх — STICKER_XY"""
    st = Image.new("RGBA", (540, 128), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    d.rectangle([0, 0, 539, 127], fill=(214, 178, 124, 255), outline=(150, 112, 70, 255), width=3)
    f = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Caveat.ttf"), 46)
    try: f.set_variation_by_axes([700])
    except Exception: pass
    d.text((270, 62), "ссылка — первой строкой\nв описании", font=f, fill=(28, 22, 20, 255), anchor="mm", align="center", spacing=-6)
    st = st.rotate(-3, Image.BICUBIC, expand=True); out = Image.new("RGBA", (st.width, st.height + 20), (0, 0, 0, 0)); out.alpha_composite(st, (0, 20))
    tape(out, 270, 30, -6, 120, 36)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if abs(k - 1) > .01 else out


def frame(out):
    bg = _mod("bg_draw")
    im = board_bg().convert("RGBA"); c = card_sprite()
    im.alpha_composite(c, (CARD_C[0] - c.width // 2, CARD_C[1] - c.height // 2))
    im.alpha_composite(sticker_sprite(), (STICKER_XY[0], STICKER_XY[1] - 20))
    bg.with_bobr(im.convert("RGB")).save(out, quality=92); return out


if __name__ == "__main__":
    if sys.argv[1] == "card": build_card(); print(CARD)
    else: print(frame(sys.argv[2]))
