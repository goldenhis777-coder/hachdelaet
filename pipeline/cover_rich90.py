"""Обложка long03 «три кадра»: Мэд бедный / средний / богатый. Обложка дополняет название (оно спрашивает сумму).
    python3 pipeline/cover_rich90.py episodes/long03_rich90 out.jpg"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import pfilm_cars as C
import pfilm_bros as B
import pfilm_minute as M
from pfilm import W, H, font, FONT

PANELS = (("БЕДНЫЙ", "worried", (70, 60, 66)), ("СРЕДНИЙ", "neutral", (64, 80, 104)), ("БОГАТЫЙ", "surprised", (44, 96, 66)))


def mad_panel(ep, expr, tint, seq):
    dst = C.bgarr("bg_study", B.bg_study).copy() * .55 + np.array(tint, np.float32) * .45
    C.draw_mad(dst, ep, 1.3, 960, 1080 + 700, 1650, seq, expr, talk=False)
    return np.clip(dst, 0, 255).astype(np.uint8)


def ruble_note(w=300, h=150, rot=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 2, h - 2], 14, fill=(214, 120, 80, 255), outline=(120, 60, 40, 255), width=4)
    d.rounded_rectangle([14, 14, w - 14, h - 14], 10, outline=(250, 220, 190, 255), width=3)
    d.text((w / 2, h / 2), "5000 ₽", font=font(FONT, int(h * .36), 900), fill=(255, 244, 230, 255), anchor="mm")
    return im.rotate(rot, Image.BICUBIC, expand=True)


def main(ep_dir, out):
    ep = F.Ep(ep_dir); pw = W // 3
    canvas = Image.new("RGB", (W, H), (10, 10, 12))
    rng = np.random.default_rng(4)
    for k, (lab, expr, tint) in enumerate(PANELS):
        seq = [(0, ("shrug", "rest", "thumb")[k])]
        fr = Image.fromarray(mad_panel(ep, expr, tint, seq)).crop((960 - pw // 2 - 40, 0, 960 + pw // 2 + 40, H)).resize((pw, H))
        lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d._image = lay
        if k == 0:
            for j, (nm, x, y, s) in enumerate((("Receipt", 120, 900, 220), ("Receipt", 470, 950, 200), ("Abacus", 300, 990, 200))):
                M.icon(d, nm, x, y, s, rot=(-12, 10, 0)[j])
        elif k == 1:
            M.icon(d, "Hot beverage", 470, 880, 230)
        else:
            for j in range(16):
                n = ruble_note(260, 130, rng.uniform(-40, 40)); lay.alpha_composite(n, (int(rng.uniform(-60, pw - 150)), int(rng.uniform(720, 1000))))
            M.icon(d, "Money bag", 500, 760, 260)
        fr = fr.convert("RGBA"); fr.alpha_composite(lay)
        dd = ImageDraw.Draw(fr); f = font(FONT, 104, 900)
        dd.text((pw / 2, 120), lab, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(10, 10, 12))
        canvas.paste(fr.convert("RGB"), (k * pw, 0))
    d = ImageDraw.Draw(canvas)
    for k in (1, 2): d.rectangle([k * pw - 6, 0, k * pw + 6, H], fill=(10, 10, 12))
    big = canvas.resize((3840, 2160), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    big.save(out, quality=95)                      # PIL не пишет EXIF/метаданные, если их не передать
    print(out)


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"), sys.argv[2])
