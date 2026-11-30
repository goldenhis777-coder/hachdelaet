"""Обложка в стиле «полоса снизу»: огромный белый текст на красной полосе во всю ширину (как у конкурентов «НАС РЕШИЛИ ДОБИТЬ»).

    python3 pipeline/mk/cover_band.py <картинка без текста> <out.jpg> --text "ЭТО ЕЩЁ НЕ ДНО" [--band 0.25] [--font oswald|montserrat]

Картинка приводится к 2560×1440 (обрезка по центру до 16:9), полоса занимает нижние --band высоты, текст подгоняется по ширине
(~94 %) и высоте полосы, белый с тёмной тенью. JPEG ≤ 2 МБ (лимит YouTube)."""
import argparse, io, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 2560, 1440
FONTS = {"oswald": ("assets/fonts/Oswald-VF.ttf", 700), "montserrat": ("assets/fonts/Montserrat-Black.ttf", None)}
RED_TOP, RED_BOT = (232, 28, 40), (176, 10, 20)


def font(name, size):
    path, wght = FONTS[name]
    f = ImageFont.truetype(path, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f


def fit(text, name, max_w, max_h):
    lo, hi = 20, 900
    while hi - lo > 1:
        s = (lo + hi) // 2; b = font(name, s).getbbox(text)
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h: lo = s
        else: hi = s
    return font(name, lo)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--text", required=True); ap.add_argument("--band", type=float, default=0.25)
    ap.add_argument("--font", default="oswald"); ap.add_argument("--width", type=float, default=0.94)
    a = ap.parse_args()
    im = Image.open(a.src).convert("RGB")
    r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    bh = round(H * a.band); by = H - bh
    # тень над полосой
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((0, by - 30, W, by + 10), fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(22)))
    band = Image.new("RGBA", (W, bh)); d = ImageDraw.Draw(band)
    for y in range(bh):
        k = y / max(1, bh - 1); d.line((0, y, W, y), fill=tuple(round(RED_TOP[i] + (RED_BOT[i] - RED_TOP[i]) * k) for i in range(3)) + (255,))
    im.alpha_composite(band, (0, by))
    f = fit(a.text, a.font, W * a.width, bh * 0.80)
    bb = f.getbbox(a.text); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx, ty = (W - tw) // 2 - bb[0], by + (bh - th) // 2 - bb[1]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).text((tx + 8, ty + 10), a.text, font=f, fill=(40, 0, 4, 230))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((tx, ty), a.text, font=f, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(70, 0, 8, 255))
    out = im.convert("RGB")
    for q in (95, 92, 90, 87, 84, 80):
        buf = io.BytesIO(); out.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() <= 2 * 1024 * 1024: break
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "wb").write(buf.getvalue()); print(a.out, f"{buf.tell() / 1e6:.2f} МБ, q={q}, шрифт {f.size}px")


if __name__ == "__main__":
    main()
