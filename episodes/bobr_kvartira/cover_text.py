"""Надпись обложки «Квартира»: «ВЫ НЕ ВИНОВАТЫ» — белым, в одну строку, шрифт как на первой обложке
(«БЕДНЫЙ / БОГАТЫЙ»: узкий жирный гротеск, белый с лёгким серым градиентом вниз, мягкая тень), без курсива (владелец 08.12.2026: «обратно не курсивным»).

python3 cover_text.py фон.jpg выход.jpg [высота_букв_доля=0.15] [наклон=0.12]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
TEXT = "ВЫ НЕ ВИНОВАТЫ"


def text_layer(W, H, cap_frac=0.15, slant=0.12, maxw=0.58):
    f_path = os.path.join(ROOT, "assets/fonts/Oswald-VF.ttf")
    size = int(H * cap_frac / 0.72)                     # высота заглавных ≈ 0,72 кегля
    while True:
        f = ImageFont.truetype(f_path, size)
        f.set_variation_by_axes([700])                  # Bold
        l, t, r, b = f.getbbox(TEXT)
        if r - l + (b - t) * slant <= W * maxw or size < 40:
            break
        size -= 4
    tw, th = r - l, b - t
    pad = int(th * 0.6)
    w, h = tw + 2 * pad + int(th * slant), th + 2 * pad
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((pad - l, pad - t), TEXT, font=f, fill=255)
    # лёгкий курсив — наклон вправо
    mask = mask.transform((w, h), Image.AFFINE, (1, slant, -h * slant * 0.5, 0, 1, 0), resample=Image.BICUBIC)
    # заливка: белый сверху → светло-серый снизу (как «БОГАТЫЙ»)
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        k = min(1, max(0, (y - pad) / max(1, th)))
        v = int(255 - 38 * k ** 1.3)
        grad.putpixel((0, y), (v, v, v))
    fill = grad.resize((w, h))
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    txt.paste(fill, (0, 0), mask)
    # тень: мягкая тёмная, чуть вниз
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.putalpha(mask.filter(ImageFilter.GaussianBlur(th * 0.06)).point(lambda v: int(v * 0.75)))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow.putalpha(mask.filter(ImageFilter.GaussianBlur(th * 0.22)).point(lambda v: int(v * 0.55)))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(sh, (0, int(th * 0.03)))
    out.alpha_composite(txt)
    return out, pad


def main(src, dst, cap_frac=0.15, slant=0.0, y_center=None):
    bg = Image.open(src).convert("RGB")
    W, H = bg.size
    lay, pad = text_layer(W, H, cap_frac, slant)
    x = int(W * 0.035) - pad // 2          # слева над домом, не залезая на голову ведущего справа
    y = int(H * 0.05) - pad if y_center is None else int(H * y_center) - lay.height // 2   # y_center — центр строки (доля высоты)
    img = bg.convert("RGBA")
    img.alpha_composite(lay, (max(0, x), max(0, y)))
    out = img.convert("RGB")
    Image.frombytes("RGB", out.size, out.tobytes()).save(dst, quality=95)   # без метаданных


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], float(a[3]) if len(a) > 3 else 0.15, float(a[4]) if len(a) > 4 else 0.0,
         float(a[5]) if len(a) > 5 else None)
