"""Плашки текста на готовую обложку (фирменный стиль: красная плашка с белым текстом + жёлтая с чёрным, Montserrat Black,
чуть сжатый по ширине, слева сверху, с тенью). Старые надписи можно стереть, подставив куски из «чистой» версии картинки.

    python3 pipeline/mk/cover_text.py <cover.jpg> <out.jpg> "СТРОКА 1" "СТРОКА 2" [--clean clean.png --box x0,y0,x1,y1 ...]
Выход: <out.jpg> 1280×720 для YouTube и <out>_full.png в исходном размере."""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from brand_mock import F

RED, YEL, INK, WHITE = (225, 29, 46), (255, 210, 31), (14, 14, 16), (255, 255, 255)


def text_img(text, size, color, squeeze=0.86):
    f = F(size, 900); d = ImageDraw.Draw(Image.new("RGBA", (4, 4))); l, t, r, b = d.textbbox((0, 0), text, font=f)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=f, fill=color)
    return im.resize((int(im.width * squeeze), im.height), Image.LANCZOS)


def plate(base, text, x, y, size, bg, fg, max_w, pad_x=0.22, pad_y=0.16):
    while True:
        t = text_img(text, size, fg)
        if t.width + 2 * pad_x * size <= max_w or size < 40: break
        size -= 4
    w, h = int(t.width + 2 * pad_x * size), int(t.height + 2 * pad_y * size)
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((x + 12, y + 14, x + w + 12, y + h + 14), fill=(0, 0, 0, 160))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(base).rectangle((x, y, x + w, y + h), fill=bg)
    base.alpha_composite(t, (int(x + (w - t.width) / 2), int(y + (h - t.height) / 2)))
    return w, h


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("l1"); ap.add_argument("l2")
    ap.add_argument("--clean"); ap.add_argument("--box", action="append", default=[]); ap.add_argument("--maxw", type=float, default=0.38)
    ap.add_argument("--size", type=float, default=0.105); ap.add_argument("--x", type=float, default=0.016); ap.add_argument("--y", type=float, default=0.04)
    a = ap.parse_args()
    im = Image.open(a.src).convert("RGBA"); W, H = im.size
    if a.clean:                                             # стереть старые надписи: куски из чистой версии по рамкам, с мягким краем
        cl = Image.open(a.clean).convert("RGBA").resize((W, H), Image.LANCZOS)
        m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
        for b in a.box: d.rectangle(tuple(int(v) for v in b.split(",")), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(10)); im = Image.composite(cl, im, m)
    size = int(H * a.size); x, y = int(W * a.x), int(H * a.y)
    w1, h1 = plate(im, a.l1, x, y, size, RED, WHITE, W * a.maxw)
    plate(im, a.l2, x, y + h1 + int(H * 0.012), size, YEL, INK, W * a.maxw)
    im = im.convert("RGB"); im.save(a.out.replace(".jpg", "_full.png"))
    k = max(1280 / W, 720 / H); r = im.resize((round(W * k), round(H * k)), Image.LANCZOS)          # ровно 1280×720 (YouTube)
    x0, y0 = (r.width - 1280) // 2, (r.height - 720) // 2; r.crop((x0, y0, x0 + 1280, y0 + 720)).save(a.out, quality=93); print(a.out)


if __name__ == "__main__":
    main()
