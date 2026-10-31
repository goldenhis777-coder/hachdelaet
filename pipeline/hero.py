"""Ведущий канала (персонаж владельца) и заголовки в «мульт-постерном» стиле.
hero.png — персонаж на прозрачном фоне (episodes/<ep>/assets/hero.png или assets/hero.png в корне).
Использование в сцене:
    from hero import Hero, poster_word
    HERO = Hero(path)
    HERO.draw(img, t, cx=820, base_y=1170, h=620, a=a_, pops=[t1, t2], shake=[t3], flip=False)
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from noir import W, H, put, ease, eio, _C

POSTER_FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
YELLOW = (255, 208, 36)
WHITE_P = (255, 255, 255)


def poster_word(text, size, fill=YELLOW, stroke=None, shadow=True):
    """Крупная надпись как на обложках: плоская заливка, толстая чёрная обводка, тень вниз."""
    key = ("poster", text, size, fill, stroke, shadow)
    if key in _C: return _C[key]
    f = ImageFont.truetype(POSTER_FONT, size)
    sw = stroke if stroke is not None else max(6, size // 9)
    l, t, r, b = f.getbbox(text, stroke_width=sw)
    pad = 30 + sw
    w, h = r - l + pad * 2, b - t + pad * 2 + 14
    org = (pad - l, pad - t)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sm = Image.new("L", (w, h)); ImageDraw.Draw(sm).text((org[0], org[1] + 12), text, font=f, fill=255, stroke_width=sw, stroke_fill=255)
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.putalpha(sm.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .75)))
        out.alpha_composite(sh)
    d = ImageDraw.Draw(out)
    d.text(org, text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=(8, 6, 4, 255))
    _C[key] = out
    return out


def speech(text, size=40, w_max=520):
    """Белое облачко-реплика с хвостиком вниз-вправо (реплика персонажа)."""
    key = ("speech", text, size, w_max)
    if key in _C: return _C[key]
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf", size)
    words, lines, cur = text.split(), [], ""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    for wd in words:
        nxt = (cur + " " + wd).strip()
        if d0.textlength(nxt, font=f) > w_max and cur: lines.append(cur); cur = wd
        else: cur = nxt
    lines.append(cur)
    lh = int(size * 1.2); tw = max(d0.textlength(s, font=f) for s in lines)
    bw, bh = int(tw + 70), int(lh * len(lines) + 50)
    out = Image.new("RGBA", (bw + 20, bh + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(out)
    d.rounded_rectangle([6, 6, bw + 6, bh + 6], 34, fill=(0, 0, 0, 120))
    d.rounded_rectangle([0, 0, bw, bh], 34, fill=(255, 255, 255, 255), outline=(10, 8, 6, 255), width=6)
    xa, xb = bw * .22, bw * .22 + 60          # хвостик внизу слева — к персонажу
    tail = [(xa, bh - 4), (xa - 30, bh + 48), (xb, bh - 4)]
    d.polygon(tail, fill=(255, 255, 255, 255), outline=(10, 8, 6, 255))
    d.line([tail[0], tail[1], tail[2]], fill=(10, 8, 6, 255), width=6)
    d.rectangle([xa + 4, bh - 10, xb - 4, bh - 2], fill=(255, 255, 255, 255))
    for i, s in enumerate(lines):
        d.text((bw / 2 - d0.textlength(s, font=f) / 2, 25 + i * lh), s, font=f, fill=(14, 10, 8, 255))
    _C[key] = out
    return out


class Hero:
    def __init__(self, path):
        self.src = Image.open(path).convert("RGBA")
        self.cache = {}

    def sprite(self, h, flip=False):
        key = (int(h), flip)
        if key not in self.cache:
            sp = self.src.resize((max(1, int(self.src.width * h / self.src.height)), int(h)), Image.LANCZOS)
            if flip: sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
            # мягкая тень-контур, чтобы персонаж «отлипал» от тёмного фона
            glow = Image.new("RGBA", (sp.width + 80, sp.height + 80), (255, 210, 140, 0))
            glow.putalpha(Image.new("L", glow.size, 0))
            m = Image.new("L", glow.size); m.paste(sp.getchannel("A"), (40, 40))
            glow.putalpha(m.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .45)))
            out = glow; out.alpha_composite(sp, (40, 40))
            self.cache[key] = out
        return self.cache[key]

    def draw(self, img, t, cx, base_y, h=620, a=1., pops=(), shake=(), flip=False, enter=None, rot=0.):
        """base_y — линия пола (низ кроссовок). pops — моменты «подпрыгнуть», shake — «мотнуть головой».
        enter — момент появления (выезд снизу)."""
        if a <= .01: return
        sc, dy, r = 1., 0., rot
        sc *= 1 + .012 * math.sin(t * 2.1)                       # дыхание
        for p in pops:
            if 0 <= t - p < .45:
                k = (t - p) / .45
                dy -= 46 * math.sin(math.pi * k) ; sc *= 1 + .05 * math.sin(math.pi * k)
        for s in shake:
            if 0 <= t - s < .6:
                k = (t - s) / .6
                r += 5 * math.sin(k * math.pi * 5) * (1 - k)
        if enter is not None:
            q = eio((t - enter) / .45) if t > enter else 0.
            dy += 260 * (1 - q); a *= q
        sp = self.sprite(h, flip)
        cy = base_y - sp.height / 2 + 40
        put(img, sp, cx, cy + dy, a, 0, sc, r)
