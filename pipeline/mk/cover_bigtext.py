"""Обложка «как у топовых крипто-каналов»: 2 строки огромного узкого жирного шрифта (Oswald Bold) внизу справа —
верхняя белая, нижняя красная, с чёрной обводкой и тенью. Основа — картинка без текста (Nano Banana).

    python3 pipeline/mk/cover_bigtext.py <основа.jpg|png> <out.jpg> "ВЕРХ" "НИЗ" [--cx 0.70] [--w 0.56] [--bottom 0.97]"""
import sys, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RED = (226, 30, 40); WHITE = (255, 255, 255)


def font(size, wght=700):
    f = ImageFont.truetype("assets/fonts/Oswald-VF.ttf", size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f


def line_img(text, size, color):
    f = font(size); sw = max(4, int(size * 0.045))
    bb = ImageDraw.Draw(Image.new("RGBA", (4, 4))).textbbox((0, 0), text, font=f, stroke_width=sw)
    w, h = bb[2] - bb[0], bb[3] - bb[1]; pad = int(size * 0.12)
    L = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(L).text((pad - bb[0], pad - bb[1]), text, font=f, fill=color + (255,), stroke_width=sw, stroke_fill=(10, 10, 14, 255))
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0)); sh.putalpha(L.getchannel("A").point(lambda a: int(a * 0.85)))
    sh = sh.filter(ImageFilter.GaussianBlur(size * 0.06))
    out = Image.new("RGBA", (L.width + int(size * 0.05), L.height + int(size * 0.07)), (0, 0, 0, 0))
    out.alpha_composite(sh, (int(size * 0.05), int(size * 0.07))); out.alpha_composite(L, (0, 0))
    return out


def juicy_line(text, size, kind, sq=0.86):
    """«Сочная» строка как у топовых обложек: Montserrat Black, сжатый по ширине, градиентная заливка,
    объём (тёмный «бортик» вниз-вправо), тонкая тёмная обводка и мягкая густая тень."""
    f = ImageFont.truetype("assets/fonts/Montserrat-Black.ttf", size)
    bb = ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), text, font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]; pad = int(size * 0.25)
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255)
    m = m.resize((int(m.width * sq), m.height), Image.LANCZOS)            # уже по ширине — как у конкурентов
    if sq < 0.84:                                                         # после сжатия штрихи тоньше — чуть утолщаем
        k = max(3, int(size * 0.018) | 1); m = m.filter(ImageFilter.MaxFilter(k))
    W_, H_ = m.size
    top, bot, edge = ((255, 255, 255), (220, 225, 235), (110, 118, 138)) if kind == "white" else ((255, 58, 52), (200, 10, 24), (110, 0, 12))
    grad = Image.new("RGB", (1, H_)); y0, y1 = pad, H_ - pad
    for y in range(H_):
        u = min(1, max(0, (y - y0) / max(1, y1 - y0))); grad.putpixel((0, y), tuple(int(t + (b_ - t) * u) for t, b_ in zip(top, bot)))
    grad = grad.resize((W_, H_))
    out = Image.new("RGBA", (W_ + int(size * 0.2), H_ + int(size * 0.2)), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); a_ = Image.new("L", out.size, 0); a_.paste(m, (int(size * 0.07), int(size * 0.1)))
    sh.putalpha(a_.filter(ImageFilter.GaussianBlur(size * 0.07)).point(lambda v: int(v * 0.95))); out.alpha_composite(sh)
    depth = max(3, int(size * 0.03))                                      # объём
    for k in range(depth, 0, -1):
        L = Image.new("RGBA", m.size, edge + (255,)); L.putalpha(m); out.alpha_composite(L, (k // 2, k))
    ol = m.filter(ImageFilter.MaxFilter(3 if size < 200 else 5))           # тонкая тёмная обводка
    L = Image.new("RGBA", m.size, (12, 12, 20, 255)); L.putalpha(ol); out.alpha_composite(L, (0, 0))
    F_ = grad.convert("RGBA"); F_.putalpha(m); out.alpha_composite(F_, (0, 0))
    hl = Image.new("RGBA", m.size, (255, 255, 255, 0)); ha = m.point(lambda v: int(v * 0.0))   # (блик — выключен)
    return out


def fit(text, max_w, start):
    s = start
    while s > 20 and juicy_line(text, s, "white").width > max_w: s = int(s * 0.96)
    return s


def darken(im, W, H, k_=0.75):
    g = Image.new("L", (W, H), 0); d = ImageDraw.Draw(g)
    for k in range(60):
        d.ellipse((W * 0.30 - k * 6, H * 0.50 - k * 4, W * 1.25 + k * 6, H * 1.35 + k * 4), fill=int(2.2 * k))
    g = g.filter(ImageFilter.GaussianBlur(60)); dark = Image.new("RGBA", (W, H), (8, 16, 44, 255)); dark.putalpha(g.point(lambda v: int(v * k_)))
    im.alpha_composite(dark)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("out"); ap.add_argument("top"); ap.add_argument("bottom")
    ap.add_argument("--cx", type=float, default=0.70); ap.add_argument("--w", type=float, default=0.56); ap.add_argument("--bottom_y", type=float, default=0.975)
    ap.add_argument("--size", type=int, default=2560); ap.add_argument("--cap", type=float, default=0.23); ap.add_argument("--dark", type=float, default=0.0); ap.add_argument("--rot", type=float, default=4.0)
    for k in ("ts", "bs", "top_cy", "bot_cy", "top_cx", "bot_cx", "capx", "bot_w"): ap.add_argument("--" + k, type=float, default=0.0)
    a = ap.parse_args()
    im = Image.open(a.base).convert("RGB"); W = a.size; H = W * 9 // 16
    sc = max(W / im.width, H / im.height); im = im.resize((int(im.width * sc + 0.5), int(im.height * sc + 0.5)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    # затемнение снизу справа (--dark) — по умолчанию ВЫКЛ: владелец 29.11 — «чёрная замазка делает фотку хуже»
    if a.dark > 0:
        darken(im, W, H, a.dark)
    maxw = int(W * a.w)
    if a.capx:                                             # по образцу: высота заглавных, ширина нижней строки, центры строк
        def inkbox(text, size):
            f = ImageFont.truetype("assets/fonts/Montserrat-Black.ttf", size)
            return ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), text, font=f)
        b100 = inkbox("КОНЕ", 400); size = int(400 * a.capx * H / (b100[3] - b100[1]))
        bw = inkbox(a.bottom, size); sq = (a.bot_w * W) / (bw[2] - bw[0])
        for text, kind, cy, cxx in ((a.top, "white", a.top_cy, a.top_cx or a.cx), (a.bottom, "red", a.bot_cy, a.bot_cx or a.cx)):
            L = juicy_line(text, size, kind, sq); bb = inkbox(text, size); pad = int(size * 0.25)
            capb = inkbox("КОНЕ", size); top_ink = pad + (capb[1] - bb[1])          # верх заглавных в картинке строки
            ink_cx = (pad + (bb[2] - bb[0]) / 2) * sq
            im.alpha_composite(L, (int(W * cxx - ink_cx), int(H * cy - a.capx * H / 2 - top_ink)))
        return save(im, a.out)
    if a.ts:                                               # точная раскладка: кегль и центр каждой строки (доли кадра)
        for text, kind, fs, cy, cxx in ((a.top, "white", a.ts, a.top_cy, a.top_cx or a.cx), (a.bottom, "red", a.bs, a.bot_cy, a.bot_cx or a.cx)):
            size = int(H * fs); L = juicy_line(text, size, kind)
            f = ImageFont.truetype("assets/fonts/Montserrat-Black.ttf", size)
            bb = ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), text, font=f); pad = int(size * 0.25)
            ink_cx = (pad + (bb[2] - bb[0]) / 2) * 0.86; ink_cy = pad + (bb[3] - bb[1]) / 2
            im.alpha_composite(L, (int(W * cxx - ink_cx), int(H * cy - ink_cy)))
        return save(im, a.out)
    cap = int(H * a.cap)                                   # не выше ~0,23 кадра: блок текста не налезает на лицо
    sb = fit(a.bottom, maxw, cap); st = min(sb, fit(a.top, maxw, cap))
    Lb = juicy_line(a.bottom, sb, "red"); Lt = juicy_line(a.top, st, "white")
    blk = Image.new("RGBA", (max(Lb.width, Lt.width), Lt.height + Lb.height), (0, 0, 0, 0))
    ov = int(sb * 0.42)                                                   # строки плотно, как у конкурента
    blk.alpha_composite(Lt, ((blk.width - Lt.width) // 2, 0)); blk.alpha_composite(Lb, ((blk.width - Lb.width) // 2, Lt.height - ov))
    blk = blk.crop((0, 0, blk.width, Lt.height - ov + Lb.height)).rotate(a.rot, expand=True, resample=Image.BICUBIC)
    cx = int(W * a.cx); yb = int(H * a.bottom_y) - blk.height
    im.alpha_composite(blk, (cx - blk.width // 2, yb))
    save(im, a.out)


def save(im, out):
    import os
    im = im.convert("RGB"); q = 92
    im.save(out, quality=q, optimize=True)
    while os.path.getsize(out) > 1_950_000 and q > 70: q -= 4; im.save(out, quality=q, optimize=True)
    print(out, im.size, os.path.getsize(out) // 1024, "КБ")


if __name__ == "__main__":
    main()
