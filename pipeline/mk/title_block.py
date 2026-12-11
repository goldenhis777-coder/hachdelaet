"""Заголовок из нескольких строк ВРОВЕНЬ ПО КРАЯМ — для заставок глав и заставки канала «Рынков».

Правило владельца 11.12.2026: «в такие моменты всегда должно быть ровно — "БИТКОИН / НА ГРАНИ?" должны быть ровные,
в уровень по краям». Каждая строка подбирается кеглем под одну ширину блока (короткое слово — крупнее), остаток
добирается лёгким растяжением по ширине (≤ 4 %), левые и правые края строк совпадают до пикселя.

    from title_block import title_block
    im = title_block(["БИТКОИН", "НА ГРАНИ?"], [(255,255,255), (255,150,30)], width=900)   # RGBA
"""
from PIL import Image, ImageDraw, ImageFont

FONT = "assets/fonts/Montserrat-VF.ttf"


def _font(px, weight="Black"):
    f = ImageFont.truetype(FONT, px)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def _line(text, color, width, weight):
    """Строка ровно шириной width по реальным краям букв (без боковых полей шрифта)."""
    lo, hi = 8, 600
    while lo < hi:                                     # самый крупный кегль, при котором строка не шире width
        mid = (lo + hi + 1) // 2
        b = _font(mid, weight).getbbox(text)
        if b[2] - b[0] <= width:
            lo = mid
        else:
            hi = mid - 1
    f = _font(lo, weight)
    b = f.getbbox(text)
    cap = f.getbbox("Н")
    w, h = b[2] - b[0], cap[3] - cap[1]                # высота по заглавной: хвосты «?», «Щ» не сбивают интервалы
    pad = round(h * 0.35)
    im = Image.new("RGBA", (w + 2, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((-b[0] + 1, pad - cap[1]), text, font=f, fill=color)
    im = im.resize((width, im.height), Image.LANCZOS)  # добрать до точной ширины (растяжение ≤ нескольких %)
    return im, h, pad


def title_block(lines, colors, width=900, gap=0.22, weight="Black"):
    """lines — строки сверху вниз; colors — цвет каждой; gap — зазор между строками в долях высоты заглавной."""
    parts = [_line(t, c, width, weight) for t, c in zip(lines, colors)]
    H = sum(h for _, h, _ in parts) + round(gap * sum(h for _, h, _ in parts) / len(parts)) * (len(parts) - 1)
    top_pad = parts[0][2]
    bot_pad = parts[-1][2]
    out = Image.new("RGBA", (width, H + top_pad + bot_pad), (0, 0, 0, 0))
    y = top_pad
    for i, (im, h, pad) in enumerate(parts):
        out.alpha_composite(im, (0, y - pad))
        y += h + round(gap * sum(hh for _, hh, _ in parts) / len(parts))
    return out
