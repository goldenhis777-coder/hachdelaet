"""Плашка Telegram для «Рынков» (формат с 11.12.2026, как у Артемьева, правки владельца).

Слева сверху на кадрах с ведущим: «ПОДПИСЫВАЙТЕСЬ / НА МОЙ TELEGRAM» БЕЛЫМ + белый самолётик Telegram (как у Артемьева,
без круга; владелец 11.12: «оставь тг значок как у Артемьева» — отменяет синий значок),
под ними «ССЫЛКА В ОПИСАНИИ» ЖЁЛТЫМ, вровень с текстом над ней, без разрядки (буквы не вразброс). Ника нет.
Владелец 11.12.2026: «ник телеграм не пишем… значок ТГ синего цвета»; «подписывайтесь на мой телеграм белым,
а снизу ссылка в описании жёлтым, и они вровень должны быть, а не вразброс».
ВЫБРАН вариант B (владелец 11.12.2026: «2 вар б»): нижняя строка меньше (~62 % кегля), вровень по левому краю.
--fit — запасной вариант A: нижняя строка по ширине текста над ней.

    python3 pipeline/mk/tg_plate.py out.png [--w 1920] [--bg кадр.png]   → PNG с прозрачностью (или поверх кадра)
"""
import argparse
import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "assets/fonts/Montserrat-VF.ttf"
YELLOW = (255, 210, 31)
WHITE = (255, 255, 255)


def font(px, weight="ExtraBold"):
    f = ImageFont.truetype(FONT, px)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def tg_icon(d):
    """Белый бумажный самолётик Telegram без круга (как в плашке Артемьева). d — высота в px."""
    ss = 4
    D = d * ss
    Wd = round(D * 1.12)
    im = Image.new("RGBA", (Wd, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    P = lambda pts: [(x * Wd, y * D) for x, y in pts]
    g.polygon(P([(0.0, 0.50), (1.0, 0.04), (0.80, 0.96), (0.50, 0.74), (0.34, 0.92), (0.36, 0.66)]), fill=(255, 255, 255, 255))
    g.polygon(P([(0.36, 0.66), (0.50, 0.74), (0.34, 0.92)]), fill=(205, 205, 210, 255))   # складка
    g.line(P([(0.36, 0.66), (0.86, 0.20)]), fill=(205, 205, 210, 255), width=max(1, round(D * 0.025)))
    return im.resize((round(Wd / ss), d), Image.LANCZOS)


def plate(W=1920, fit=False):
    s = W / 1920
    big = font(round(30 * s))
    l1, l2, l3 = "ПОДПИСЫВАЙТЕСЬ", "НА МОЙ TELEGRAM", "ССЫЛКА В ОПИСАНИИ"
    asc = big.getbbox("ПН")[3] - big.getbbox("ПН")[1]
    gap = round(9 * s)
    w_txt = max(big.getlength(l1), big.getlength(l2))
    ic = round(asc * 2 + gap)                     # значок высотой в две строки
    pad_icon = round(16 * s)
    icon = tg_icon(ic)
    block_w = w_txt + pad_icon + icon.width
    # нижняя строка без разрядки: --fit — кегль, при котором она ровно по ширине текста над ней; иначе ~62 % кегля
    if fit:
        px = 10
        while font(px + 1, "Bold").getlength(l3) <= w_txt:
            px += 1
    else:
        px = round(30 * s * 0.62)
    small = font(px, "Bold")
    # нижняя строка — ровно по ширине блока: разрядка между буквами
    small_h = small.getbbox("СН")[3] - small.getbbox("СН")[1]
    H = asc * 2 + gap + round(12 * s) + small_h
    m = round(20 * s)
    im = Image.new("RGBA", (math.ceil(block_w) + 2 * m, H + 2 * m), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    y1 = m - big.getbbox("П")[1]
    g.text((m, y1), l1, font=big, fill=WHITE)
    g.text((m, y1 + asc + gap), l2, font=big, fill=WHITE)
    im.alpha_composite(icon, (round(m + w_txt + pad_icon), m))
    y3 = m + asc * 2 + gap + round(12 * s) - small.getbbox("С")[1]
    g.text((m - small.getbbox("С")[0] + big.getbbox("П")[0], y3), l3, font=small, fill=YELLOW)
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
    ap.add_argument("--fit", action="store_true", help="вариант A: нижняя строка по ширине строк над ней")
    a = ap.parse_args()
    p = plate(a.w, fit=a.fit)
    if a.bg:
        bg = Image.open(a.bg).convert("RGBA").resize((a.w, round(a.w * 9 / 16)))
        off = round(36 * a.w / 1920) - round(20 * a.w / 1920)
        bg.alpha_composite(p, (off, off))
        bg.convert("RGB").save(a.out, quality=92)
    else:
        p.save(a.out)


if __name__ == "__main__":
    main()
