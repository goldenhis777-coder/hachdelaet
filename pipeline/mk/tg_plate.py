"""Плашка Telegram для «Рынков» (формат с 11.12.2026, как у Артемьева, правки владельца).

Слева сверху на кадрах с ведущим: «ПОДПИСЫВАЙТЕСЬ / НА МОЙ TELEGRAM» + синий значок Telegram,
под ними мелко «ССЫЛКА В ОПИСАНИИ» ровно по ширине блока. Весь текст жёлтый, ника нет
(владелец 11.12.2026: «ник телеграм не пишем… снизу маленьким текстом, чтобы ровно было… ссылка в описании
жёлтым шрифтом, и всё жёлтым, и значок ТГ сделай синего цвета»).

    python3 pipeline/mk/tg_plate.py out.png [--w 1920] [--bg кадр.png]   → PNG с прозрачностью (или поверх кадра)
"""
import argparse
import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "assets/fonts/Montserrat-VF.ttf"
YELLOW = (255, 210, 31)
TG_BLUE = (42, 171, 238)


def font(px, weight="ExtraBold"):
    f = ImageFont.truetype(FONT, px)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def tg_icon(d):
    """Значок Telegram: синий круг, белый бумажный самолётик. d — диаметр в px."""
    ss = 4
    D = d * ss
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.ellipse((0, 0, D - 1, D - 1), fill=TG_BLUE + (255,))
    # самолётик (координаты в долях диаметра, по официальному значку)
    pts = [(0.225, 0.495), (0.735, 0.295), (0.655, 0.715), (0.505, 0.605), (0.435, 0.675), (0.42, 0.565)]
    g.polygon([(x * D, y * D) for x, y in pts], fill=(255, 255, 255, 255))
    g.polygon([(x * D, y * D) for x, y in [(0.42, 0.565), (0.505, 0.605), (0.435, 0.675)]], fill=(200, 218, 234, 255))
    return im.resize((d, d), Image.LANCZOS)


def plate(W=1920):
    s = W / 1920
    big = font(round(30 * s))
    l1, l2, l3 = "ПОДПИСЫВАЙТЕСЬ", "НА МОЙ TELEGRAM", "ССЫЛКА В ОПИСАНИИ"
    asc = big.getbbox("ПН")[3] - big.getbbox("ПН")[1]
    gap = round(9 * s)
    w_txt = max(big.getlength(l1), big.getlength(l2))
    ic = round(asc * 2 + gap)                     # значок высотой в две строки
    pad_icon = round(14 * s)
    block_w = w_txt + pad_icon + ic
    # мелкая строка — ровно по ширине текста над ней (без значка): кегль ~75 % ширины, остальное — ровная разрядка
    px = 10
    while font(px + 1, "SemiBold").getlength(l3) <= 0.75 * w_txt:
        px += 1
    small = font(px, "SemiBold")
    # нижняя строка — ровно по ширине блока: разрядка между буквами
    base_w = small.getlength(l3)
    track = (w_txt - base_w) / (len(l3) - 1)
    small_h = small.getbbox("СН")[3] - small.getbbox("СН")[1]
    H = asc * 2 + gap + round(12 * s) + small_h
    m = round(20 * s)
    im = Image.new("RGBA", (math.ceil(block_w) + 2 * m, H + 2 * m), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    y1 = m - big.getbbox("П")[1]
    g.text((m, y1), l1, font=big, fill=YELLOW)
    g.text((m, y1 + asc + gap), l2, font=big, fill=YELLOW)
    im.alpha_composite(tg_icon(ic), (round(m + w_txt + pad_icon), m))
    y3 = m + asc * 2 + gap + round(12 * s) - small.getbbox("С")[1]
    x = m
    for ch in l3:
        g.text((x, y3), ch, font=small, fill=YELLOW)
        x += small.getlength(ch) + track
    # мягкая тень, чтобы читалось на светлом фоне
    a = im.split()[3]
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(4 * s)).point(lambda v: int(v * 0.55)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, round(2 * s)))
    out.alpha_composite(im)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--w", type=int, default=1920)
    ap.add_argument("--bg")
    a = ap.parse_args()
    p = plate(a.w)
    if a.bg:
        bg = Image.open(a.bg).convert("RGBA").resize((a.w, round(a.w * 9 / 16)))
        off = round(36 * a.w / 1920) - round(20 * a.w / 1920)
        bg.alpha_composite(p, (off, off))
        bg.convert("RGB").save(a.out, quality=92)
    else:
        p.save(a.out)


if __name__ == "__main__":
    main()
