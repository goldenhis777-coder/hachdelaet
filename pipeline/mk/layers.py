"""Слои поверх кадра: тезисы, субтитры, карточки. Каждый слой = (x, y, RGBA uint8) — только свой прямоугольник."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "assets/fonts/Montserrat-VF.ttf"
W, H = 1920, 1080
YEL, RED, WHITE, INK = (255, 210, 31), (225, 29, 46), (255, 255, 255), (11, 11, 11)


def font(size, weight=700):
    f = ImageFont.truetype(FONT, int(size))
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f


def crop(im):
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3])
    if len(xs) == 0: return (0, 0, a[:1, :1])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return (int(x0), int(y0), a[y0:y1, x0:x1].copy())


def thesis(lines, x=110, y=None, size=104, shadow=True, max_w=None):
    """lines: [(текст, цвет)] — крупный тезис слева, как у Deepak. max_w — не шире (кегль уменьшается)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    while max_w and size > 40 and max(d.textlength(t, font=font(size, 900)) for t, _ in lines) > max_w: size -= 4
    f = font(size, 900)
    lh = int(size * 1.06); y = y if y is not None else (H - lh * len(lines)) // 2 - 60
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        for i, (t, c) in enumerate(lines): ds.text((x + 4, y + i * lh + 6), t, font=f, fill=(0, 0, 0, 200))
        im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), im); d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(lines): d.text((x, y + i * lh), t, font=f, fill=c)
    return crop(im)


def chart_heading(text, sub=None):
    """Жирный чёрный заголовок сверху слева на светлом графике."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font(64, 900); fs = font(30, 600)
    tw = max(d.textlength(text, font=f), d.textlength(sub, font=fs) if sub else 0)
    d.rounded_rectangle([40, 64, 60 + tw + 24, 140 + (54 if sub else 0)], 10, fill=(255, 255, 255, 232))
    d.text((60, 70), text, font=f, fill=INK)
    if sub: d.text((62, 150), sub, font=fs, fill=(90, 90, 90))
    return crop(im)


def subtitle(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font(44, 600)
    words, rows, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) > 1500 and cur: rows.append(cur); cur = w_
        else: cur = t
    rows.append(cur)
    y = H - 64 - 64 * len(rows)
    for r in rows:
        tw = d.textlength(r, font=f); x = (W - tw) / 2
        d.rectangle([x - 16, y - 6, x + tw + 16, y + 56], fill=(0, 0, 0, 220))
        d.text((x, y - 2), r, font=f, fill=WHITE); y += 64
    return crop(im)


def tag(text="Telegram · ссылка в описании"):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font(28, 800)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([W - 48 - tw - 32, 36, W - 48, 36 + 50], 6, fill=RED + (255,))
    d.text((W - 48 - tw - 16, 43), text, font=f, fill=WHITE)
    return crop(im)


def small(text, x, y, bg=(19, 23, 34, 230), fg=WHITE, size=22):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font(size, 600)
    tw = d.textlength(text, font=f)
    if x < 0: x = W + x - tw - 20
    d.rounded_rectangle([x, y, x + tw + 20, y + size + 16], 5, fill=bg); d.text((x + 10, y + 6), text, font=f, fill=fg)
    return crop(im)


def number_card(label, number, sub=None, color=RED, rot=0):
    cw, ch = 1100, 460
    im = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([46, 56, cw + 46, ch + 56], 26, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), im); d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, cw + 40, ch + 40], 26, fill=WHITE)
    f1, f2, f3 = font(34, 700), font(150 if len(number) < 9 else 116, 900), font(38, 600)
    def ctr(t, f, y, c):
        tw = d.textlength(t, font=f); d.text((40 + (cw - tw) / 2, y), t, font=f, fill=c)
    ctr(label.upper(), f1, 90, (107, 107, 107)); ctr(number, f2, 150, color)
    if sub: ctr(sub, f3, 360, INK)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    big = Image.new("RGBA", (W, H), (0, 0, 0, 0)); big.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2 - 40))
    return crop(big)


def news_card(source, date, headline, highlight_words=8):
    cw = 1240
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f_h = font(64, 800); words = headline.split(); rows, cur = [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f_h) > cw - 120 and cur: rows.append(cur); cur = w_
        else: cur = t
    rows.append(cur)
    ch = 170 + len(rows) * 84 + 150; x0, y0 = (W - cw) // 2, (H - ch) // 2 - 40
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([x0 + 8, y0 + 20, x0 + cw + 8, y0 + ch + 20], 16, fill=(0, 0, 0, 120))
    im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)), im); d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 16, fill=WHITE)
    d.text((x0 + 60, y0 + 46), source.upper(), font=font(30, 900), fill=INK)
    d.text((x0 + 60 + d.textlength(source.upper(), font=font(30, 900)) + 30, y0 + 50), "Экономика · Рынки · Крипто", font=font(24, 500), fill=(120, 120, 120))
    d.line([(x0 + 60, y0 + 110), (x0 + cw - 60, y0 + 110)], fill=(229, 229, 229), width=2)
    y = y0 + 150; left = highlight_words
    for r in rows:
        rw = r.split(); hl = " ".join(rw[:max(0, left)]); left -= len(rw)
        if hl:
            tw = d.textlength(hl, font=f_h); d.rectangle([x0 + 52, y + 6, x0 + 68 + tw, y + 78], fill=(255, 228, 77))
        d.text((x0 + 60, y), r, font=f_h, fill=INK); y += 84
    for k, wdt in enumerate((0.92, 0.84, 0.6)):
        d.rectangle([x0 + 60, y + 34 + k * 30, x0 + 60 + (cw - 120) * wdt, y + 46 + k * 30], fill=(231, 231, 231))
    b = small(f"{source} · {date}", 30, H - 70)
    im.alpha_composite(Image.fromarray(b[2]), (b[0], b[1]))
    return crop(im)


def chat(msgs, x=None, y=300, width=760):
    """msgs: [(имя, цвет_аватара, текст, время)] — как сообщения Telegram-чата."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = x if x is not None else W - width - 110
    d.text((x, y - 50), "ВОПРОСЫ ИЗ НАШЕГО ЧАТА", font=font(26, 700), fill=(255, 255, 255, 200))
    for i, (name, col, text, tm) in enumerate(msgs):
        bx = x + i * 60; f = font(38, 500)
        d.ellipse([bx, y, bx + 70, y + 70], fill=col)
        d.text((bx + 22, y + 12), name[0], font=font(36, 800), fill=WHITE)
        tw = min(width - 100, d.textlength(text, font=f) + 40)
        d.rounded_rectangle([bx + 86, y, bx + 86 + tw + 20, y + 150], 22, fill=WHITE)
        d.text((bx + 108, y + 14), name, font=font(26, 800), fill=col)
        d.text((bx + 108, y + 52), text, font=f, fill=INK)
        d.text((bx + 86 + tw - 60, y + 112), tm, font=font(20, 500), fill=(150, 150, 150))
        y += 190
    return crop(im)


def list_card(title, items, upto, x=110, y=250):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    if title:
        ds.text((x + 3, y + 5), title, font=font(70, 900), fill=(0, 0, 0, 200))
    for i, it in enumerate(items[:upto]):
        ds.text((x + 3, y + 125 + i * 110 + 5), f"{i + 1}. {it}", font=font(56, 800), fill=(0, 0, 0, 200))
    im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), im); d = ImageDraw.Draw(im)
    if title: d.text((x, y), title, font=font(70, 900), fill=YEL)
    for i, it in enumerate(items[:upto]):
        d.text((x, y + 125 + i * 110), f"{i + 1}. {it}", font=font(56, 800), fill=WHITE)
    return crop(im)


def leverage_card(step):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((140, 170), "У ВАС 100 000 ₽", font=font(80, 900), fill=WHITE)
    rows = [("×5", "позиция 500 000 ₽", "сгорает при −20%", 0.95), ("×50", "позиция 5 000 000 ₽", "сгорает при −2%", 0.35),
            ("×100", "позиция 10 000 000 ₽", "сгорает при −1%", 0.18)]
    for i, (lev, pos, burn, frac) in enumerate(rows[:step]):
        y = 340 + i * 190
        d.text((140, y), lev, font=font(84, 900), fill=YEL)
        d.rounded_rectangle([400, y + 10, 400 + 1300, y + 90], 12, fill=(60, 60, 60))
        d.rounded_rectangle([400, y + 10, 400 + int(1300 * frac), y + 90], 12, fill=RED)
        d.text((430, y + 24), burn, font=font(44, 800), fill=WHITE)
        d.text((400, y + 100), pos, font=font(30, 600), fill=(200, 200, 200))
    return crop(im)


def scenario_cards(show_a, show_b):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 80
    def card(y, head, col, body):
        d.rounded_rectangle([x, y, x + 500, y + 200], 16, fill=(255, 255, 255, 245), outline=col, width=4)
        d.text((x + 28, y + 22), head, font=font(30, 900), fill=col)
        yy = y + 72
        for line in body: d.text((x + 28, yy), line, font=font(34, 700), fill=INK); yy += 44
    if show_a: card(480, "СЦЕНАРИЙ A · ДЕРЖАТ", (8, 153, 129), ["55–56 тыс. удержали →", "цели 64 500 и 75 451"])
    if show_b: card(705, "СЦЕНАРИЙ Б · ПРОБОЙ", (242, 54, 69), ["закрепились ниже 55 →", "53 000, затем 50 000"])
    return crop(im)


def tg_card(x0=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0, cw, ch = (W - 820 if x0 is None else x0), 300, 700, 330
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 24, fill=(34, 158, 217, 250))
    d.text((x0 + 50, y0 + 46), "TELEGRAM", font=font(44, 900), fill=WHITE)
    d.text((x0 + 50, y0 + 120), "Сценарии на неделю", font=font(40, 700), fill=WHITE)
    d.text((x0 + 50, y0 + 172), "Разборы, если линию пробьют", font=font(40, 700), fill=WHITE)
    d.text((x0 + 50, y0 + 250), "Ссылка — в описании", font=font(34, 800), fill=(255, 236, 120))
    return crop(im)
