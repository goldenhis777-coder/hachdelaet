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


def fit(text, max_w, start):
    s = start
    while s > 20 and line_img(text, s, WHITE).width > max_w: s = int(s * 0.96)
    return s


def darken(im, W, H):
    g = Image.new("L", (W, H), 0); d = ImageDraw.Draw(g)
    for k in range(60):
        d.ellipse((W * 0.30 - k * 6, H * 0.50 - k * 4, W * 1.25 + k * 6, H * 1.35 + k * 4), fill=int(2.2 * k))
    g = g.filter(ImageFilter.GaussianBlur(60)); dark = Image.new("RGBA", (W, H), (4, 8, 24, 255)); dark.putalpha(g.point(lambda v: int(v * 0.75)))
    im.alpha_composite(dark)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("out"); ap.add_argument("top"); ap.add_argument("bottom")
    ap.add_argument("--cx", type=float, default=0.70); ap.add_argument("--w", type=float, default=0.56); ap.add_argument("--bottom_y", type=float, default=0.975)
    ap.add_argument("--size", type=int, default=2560); ap.add_argument("--cap", type=float, default=0.23); ap.add_argument("--dark", action="store_true")
    a = ap.parse_args()
    im = Image.open(a.base).convert("RGB"); W = a.size; H = W * 9 // 16
    sc = max(W / im.width, H / im.height); im = im.resize((int(im.width * sc + 0.5), int(im.height * sc + 0.5)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    # затемнение снизу справа (--dark) — по умолчанию ВЫКЛ: владелец 29.11 — «чёрная замазка делает фотку хуже»
    if a.dark:
        darken(im, W, H)
    maxw = int(W * a.w)
    cap = int(H * a.cap)                                   # не выше ~0,23 кадра: блок текста не налезает на лицо
    sb = fit(a.bottom, maxw, cap); st = min(sb, fit(a.top, maxw, cap))
    Lb = line_img(a.bottom, sb, RED); Lt = line_img(a.top, st, WHITE)
    cx = int(W * a.cx); yb = int(H * a.bottom_y) - Lb.height
    im.alpha_composite(Lb, (cx - Lb.width // 2, yb)); im.alpha_composite(Lt, (cx - Lt.width // 2, yb - Lt.height + int(sb * 0.16)))
    im = im.convert("RGB"); q = 92
    im.save(a.out, quality=q, optimize=True)
    import os
    while os.path.getsize(a.out) > 1_950_000 and q > 70: q -= 4; im.save(a.out, quality=q, optimize=True)
    print(a.out, im.size, os.path.getsize(a.out) // 1024, "КБ")


if __name__ == "__main__":
    main()
