"""Варианты оформления Veo-сценки (рамка/обводка), без текста. Каждая функция: кадр сценки (RGB np/PIL) + t → кадр 1920×1080.
    python3 pipeline/mk/scene_frames.py <clip.mp4> <секунда> <out.jpg>   # лист сравнения вариантов"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, YEL

NAME = "РЫНКИ"


def rounded(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    out = im.convert("RGBA"); out.putalpha(m); return out


def shadow(size, r, blur=28, alpha=90, pad=70):
    s = Image.new("RGBA", (size[0] + 2 * pad, size[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle((pad, pad + 16, pad + size[0], pad + size[1] + 16), r, fill=(0, 0, 0, alpha))
    return s.filter(ImageFilter.GaussianBlur(blur)), pad


def blur_bg(fr, k=0.5):
    b = Image.fromarray(fr).resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BICUBIC)
    a = np.asarray(b).astype(np.float32) * k; return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def v_full(fr, t=0):
    return Image.fromarray(fr).convert("RGBA")


def v_card_brand(fr, t=0, scale=0.80, rot=-1.5):
    """Карточка на фирменном светлом фоне (как инфографика)."""
    im = B.background(NAME); w, h = int(W * scale), int(H * scale)
    c = rounded(Image.fromarray(fr).resize((w, h), Image.LANCZOS), 30)
    sh, pad = shadow((w, h), 30); lay = Image.new("RGBA", sh.size, (0, 0, 0, 0)); lay.alpha_composite(sh); lay.alpha_composite(c, (pad, pad))
    lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True); A.over(im, lay, W / 2 - lay.width / 2, H / 2 - lay.height / 2); return im


def v_photo(fr, t=0, scale=0.80, rot=-2.0, border=22):
    """Как фото в толстой белой рамке поверх размытого того же кадра."""
    im = blur_bg(fr, 0.55); w, h = int(W * scale), int(H * scale)
    c = Image.new("RGBA", (w + 2 * border, h + 2 * border), (255, 255, 255, 255)); c.paste(Image.fromarray(fr).resize((w, h), Image.LANCZOS), (border, border))
    c = rounded(c, 14); sh, pad = shadow(c.size, 14, alpha=140)
    lay = Image.new("RGBA", sh.size, (0, 0, 0, 0)); lay.alpha_composite(sh); lay.alpha_composite(c, (pad, pad))
    lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True); A.over(im, lay, W / 2 - lay.width / 2, H / 2 - lay.height / 2); return im


def v_yellow(fr, t=0, scale=0.86, stroke=8, prog=1.0):
    """Жёлтая обводка фирменным цветом (prog — доля «прорисованной» обводки), фон — размытый тёмный тот же кадр."""
    im = blur_bg(fr, 0.4); w, h = int(W * scale), int(H * scale); x0, y0 = (W - w) // 2, (H - h) // 2
    sh, pad = shadow((w, h), 28, alpha=160); A.over(im, sh, x0 - pad, y0 - pad)
    im.alpha_composite(rounded(Image.fromarray(fr).resize((w, h), Image.LANCZOS), 28), (x0, y0))
    d = ImageDraw.Draw(im); o = stroke // 2 + 6
    if prog >= 1: d.rounded_rectangle((x0 - o, y0 - o, x0 + w + o, y0 + h + o), 34, outline=YEL, width=stroke)
    else:      # рисуется по периметру от левого верхнего угла по часовой
        per = 2 * (w + h + 4 * o); L = per * prog; pts = [(x0 - o, y0 - o), (x0 + w + o, y0 - o), (x0 + w + o, y0 + h + o), (x0 - o, y0 + h + o), (x0 - o, y0 - o)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            seg = abs(bx - ax) + abs(by - ay)
            if L <= 0: break
            f = min(1, L / seg); d.line((ax, ay, ax + (bx - ax) * f, ay + (by - ay) * f), fill=YEL, width=stroke); L -= seg
    return im


def v_cinema(fr, t=0, bars=0.12, grain=10):
    """Кино: чёрные полосы сверху/снизу, виньетка, лёгкое зерно — «история», без рамки."""
    a = fr.astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    a = a * v[..., None]; rng = np.random.default_rng(int(t * 1000)); a += rng.normal(0, grain, a.shape[:2])[..., None]
    b = int(H * bars); a[:b] = 0; a[H - b:] = 0
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def v_brand_corners(fr, t=0, L=120, th=10):
    """Во весь экран, по углам — жёлтые «уголки видоискателя» (как в камере)."""
    im = Image.fromarray(fr).convert("RGBA"); d = ImageDraw.Draw(im); m = 46
    for (x, y, sx, sy) in ((m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
        d.line((x, y, x + sx * L, y), fill=YEL, width=th); d.line((x, y, x, y + sy * L), fill=YEL, width=th)
    return im


def scene_yellow(clip, T=None, start=0.0, fps=30):
    """ВЫБРАННОЕ оформление (владелец 25.11.2026): кадр из полного экрана «отъезжает» в рамку, жёлтая обводка прорисовывается по периметру."""
    frs = A.clip_frames(clip, start, (T or 8.0) + 0.1); T = T or len(frs) / 24
    for k in range(int(T * fps)):
        t = k / fps; fr = frs[min(len(frs) - 1, int(t * 24))]
        u = B.ease_out(t / 0.45); sc = 1.0 - 0.14 * u
        yield v_yellow(fr, t, scale=sc, prog=B.ease_out((t - 0.25) / 0.7)) if u < 1 or t < 1.0 else v_yellow(fr, t)


VARIANTS = [("1", v_full), ("2", v_cinema), ("3", v_yellow), ("4", v_photo), ("5", v_card_brand), ("6", v_brand_corners)]

if __name__ == "__main__":
    clip, sec, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    fr = A.clip_frames(clip, sec, 0.1)[0]
    sheet = Image.new("RGB", (960 * 2 + 30, 540 * 3 + 40), (255, 255, 255)); d = ImageDraw.Draw(sheet)
    for i, (n, f) in enumerate(VARIANTS):
        x, y = (i % 2) * 990, (i // 2) * 560 + 20
        sheet.paste(f(fr).convert("RGB").resize((960, 540), Image.LANCZOS), (x, y))
        d.rounded_rectangle((x + 12, y + 12, x + 72, y + 72), 14, fill=(20, 20, 24)); d.text((x + 42, y + 42), n, font=B.F(40, 900), fill="white", anchor="mm")
    sheet.save(out, quality=88); print(out)
