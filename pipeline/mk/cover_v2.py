"""Обложка «Рынки» в стиле Deepak Wadhwa: ведущий с эмоцией (фон и монета — из Nano Banana), сверху слева две плашки
(красная + жёлтая), справа карточка цены биткоина с графиком по реальным данным Kraken.

    python3 pipeline/mk/cover_v2.py <host.png> <out.jpg> "БИТКОИН РУХНУЛ" "ГДЕ ДНО?" [--price 55100 --peak 126000 --from 2025-10-06 --to 2026-11-21]
Выход 1280×720 JPG (YouTube) + рядом _1920.png."""
import argparse, datetime as D, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from brand_mock import F

W, H = 1920, 1080
RED, YEL, INK, WHITE, ORANGE = (225, 29, 46), (255, 210, 31), (14, 14, 16), (255, 255, 255), (247, 147, 26)


def bar(im, text, x, y, size, bg, fg, pad=(34, 14)):
    f = F(size, 900); d = ImageDraw.Draw(im); l, t, r, b = d.textbbox((0, 0), text, font=f)
    w, h = r - l + 2 * pad[0], b - t + 2 * pad[1]
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((x + 10, y + 12, x + w + 10, y + h + 12), fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im); d.rectangle((x, y, x + w, y + h), fill=bg)
    d.text((x + pad[0] - l, y + pad[1] - t), text, font=f, fill=fg); return w, h


def money(v): return "$" + f"{v:,.0f}".replace(",", " ")


def price_card(im, x, y, w, h, price, peak, series):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).rounded_rectangle((x - 6, y - 6, x + w + 6, y + h + 6), 40, outline=RED + (200,), width=10)
    lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((x, y, x + w, y + h), 34, fill=(18, 12, 14, 225), outline=RED + (255,), width=4)
    cx, cy, r = x + 78, y + 82, 42; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ORANGE)
    d.text((cx, cy + 2), "₿", font=F(58, 900), fill=WHITE, anchor="mm")
    d.text((cx + 66, cy), "Bitcoin", font=F(60, 800), fill=WHITE, anchor="lm")
    d.text((x + 40, y + 200), money(price), font=F(118, 900), fill=WHITE, anchor="lm")
    # график: реальный путь цены, сверху подпись пика
    gx0, gx1, gy0, gy1 = x + 40, x + w - 40, y + 300, y + h - 40
    v = np.array(series); v = np.convolve(v, np.ones(3) / 3, mode="same"); v[0], v[-1] = series[0], series[-1]
    lo, hi = min(v.min(), price) * 0.97, max(v.max(), peak) * 1.0
    pts = [(gx0 + (gx1 - gx0) * i / (len(v) - 1), gy0 + 30 + (gy1 - gy0 - 30) * (1 - (p - lo) / (hi - lo))) for i, p in enumerate(v)]
    fill = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fill)
    fd.polygon(pts + [(gx1, gy1), (gx0, gy1)], fill=RED + (90,))
    mask = Image.new("L", im.size, 0); md = ImageDraw.Draw(mask)
    for k in range(gy1 - gy0): md.line((gx0, gy0 + k, gx1, gy0 + k), fill=int(255 * (1 - k / (gy1 - gy0)) ** 1.3))
    fill.putalpha(Image.fromarray(np.minimum(np.asarray(fill.getchannel("A")), np.asarray(mask)))); lay.alpha_composite(fill)
    d = ImageDraw.Draw(lay); d.line(pts, fill=(255, 64, 76, 255), width=7, joint="curve")
    d.ellipse((pts[-1][0] - 11, pts[-1][1] - 11, pts[-1][0] + 11, pts[-1][1] + 11), fill=(255, 64, 76, 255))
    d.text((gx0, gy0 - 6), money(peak), font=F(36, 800), fill=(200, 200, 205), anchor="lt")
    im.alpha_composite(lay)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("host"); ap.add_argument("out"); ap.add_argument("l1"); ap.add_argument("l2")
    ap.add_argument("--price", type=float, default=55100); ap.add_argument("--peak", type=float, default=126000)
    ap.add_argument("--from_", default="2025-10-06"); ap.add_argument("--to", default="2026-11-21"); ap.add_argument("--shift", type=float, default=0.0)
    a = ap.parse_args()
    src = Image.open(a.host).convert("RGB"); s = max(W / src.width, H / src.height)
    src = src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS)
    x0 = int((src.width - W) / 2 - a.shift * W); im = src.crop((x0, 0, x0 + W, H)).convert("RGBA")
    # затемнение левого верха и правой трети — под текст и карточку
    g = np.zeros((H, W), np.float32); yy, xx = np.mgrid[0:H, 0:W]
    g += np.clip(1 - np.hypot(xx / 1100, yy / 620), 0, 1) * 0.55
    g += np.clip((xx - W * 0.66) / (W * 0.34), 0, 1) * 0.35
    sh = np.zeros((H, W, 4), np.uint8); sh[..., 3] = (np.clip(g, 0, 0.7) * 255).astype(np.uint8); im.alpha_composite(Image.fromarray(sh))
    rows = [r for r in json.load(open("data/markets/kraken_1440.json"))["rows"]]
    t0 = D.datetime.strptime(a.from_, "%Y-%m-%d").replace(tzinfo=D.UTC).timestamp(); t1 = D.datetime.strptime(a.to, "%Y-%m-%d").replace(tzinfo=D.UTC).timestamp()
    ser = [float(r[4]) for r in rows if t0 <= int(r[0]) <= t1]; ser[0] = a.peak; ser[-1] = a.price
    price_card(im, 1270, 300, 600, 560, a.price, a.peak, ser)
    w1, h1 = bar(im, a.l1, 46, 52, 104, RED, WHITE); bar(im, a.l2, 46, 52 + h1 + 14, 104, YEL, INK)
    im = im.convert("RGB"); im.save(a.out.replace(".jpg", "_1920.png"))
    im.resize((1280, 720), Image.LANCZOS).save(a.out, quality=92); print(a.out)


if __name__ == "__main__":
    main()
