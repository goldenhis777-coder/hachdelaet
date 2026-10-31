"""Antialiased prop sprites for Lux v2 episodes (drawn at 2x, downsampled with LANCZOS, cached)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from noir import *  # noqa
from noir import _C

SS = 2  # supersampling


def _ss(key, w, h, fn):
    if key in _C: return _C[key]
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    fn(big, ImageDraw.Draw(big), SS)
    out = big.resize((w, h), Image.LANCZOS)
    _C[key] = out
    return out


def shadowed(sp, blur=22, off=16, alpha=.75, pad=60):
    key = ("shad", id(sp), blur, off, alpha)
    if key in _C: return _C[key]
    out = Image.new("RGBA", (sp.width + pad * 2, sp.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    m = Image.new("L", out.size); m.paste(sp.getchannel("A"), (pad, pad + off))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha)))
    out.alpha_composite(sh); out.alpha_composite(sp, (pad, pad))
    _C[key] = out
    return out


def _paper_tex(w, h, base=(240, 230, 208), seed=1, vign=.16):
    rng = np.random.default_rng(seed)
    arr = np.full((h, w, 3), base, np.float32) + rng.normal(0, 5, (h, w, 1))
    arr *= (1 - vign * ((np.linspace(-1, 1, w)[None, :, None]) ** 2 + (np.linspace(-1, 1, h)[:, None, None]) ** 2))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def _text(d, xy, s, font, fill, anchor="la"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


# ----------------------------------------------------------------- lottery ticket
def ticket(date="DEC 25 2002", seed=7):
    w, h = 760, 430

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        paper = _paper_tex(W2, H2, (244, 236, 218), seed)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m)
        md.rounded_rectangle([0, 0, W2 - 1, H2 - 1], 22 * s, fill=255)
        for y in range(30 * s, H2 - 20 * s, 34 * s):  # perforation on the left edge
            md.ellipse([-9 * s, y - 9 * s, 9 * s, y + 9 * s], fill=0)
        paper.putalpha(m); img.alpha_composite(paper)
        d.rounded_rectangle([0, 0, W2 - 1, 92 * s], 22 * s, fill=(196, 34, 30, 255))
        d.rectangle([0, 60 * s, W2 - 1, 92 * s], fill=(196, 34, 30, 255))
        _text(d, (W2 / 2, 48 * s), "POWERBALL", inter("Black", 54 * s), (255, 246, 232), "mm")
        _text(d, (40 * s, 120 * s), "WEST VIRGINIA LOTTERY", inter("Bold", 20 * s), (90, 70, 50), "lm")
        _text(d, (W2 - 40 * s, 120 * s), "QUICK PICK", inter("Bold", 20 * s), (196, 34, 30), "rm")
        rng = random.Random(seed)
        for r in range(3):
            y = (176 + r * 70) * s
            _text(d, (44 * s, y), "ABC"[r] + ".", inter("Bold", 26 * s), (90, 70, 50), "lm")
            nums = sorted(rng.sample(range(1, 54), 5))
            for k, n in enumerate(nums):
                cx = (122 + k * 84) * s
                d.ellipse([cx - 29 * s, y - 29 * s, cx + 29 * s, y + 29 * s], fill=(255, 255, 255, 255), outline=(150, 130, 100, 255), width=2 * s)
                _text(d, (cx, y), f"{n:02d}", inter("Bold", 26 * s), (40, 30, 22), "mm")
            cx = 122 * s + 5 * 84 * s + 26 * s
            d.ellipse([cx - 29 * s, y - 29 * s, cx + 29 * s, y + 29 * s], fill=(206, 40, 34, 255))
            _text(d, (cx, y), f"{rng.randint(1, 42):02d}", inter("Bold", 26 * s), (255, 255, 255), "mm")
        d.line([(40 * s, 384 * s), (W2 - 40 * s, 384 * s)], fill=(160, 140, 110, 255), width=2 * s)
        _text(d, (40 * s, 404 * s), "DRAW: " + date, inter("Bold", 22 * s), (60, 46, 34), "lm")
        x = W2 - 300 * s
        for k in range(46):  # barcode
            bw = rng.choice((2, 2, 3, 5)) * s
            d.rectangle([x, 392 * s, x + bw, 418 * s], fill=(40, 30, 22, 255)); x += bw + rng.choice((2, 3, 4)) * s
    return _ss(("ticket", date, seed), w, h, fn)


def torn_halves(sp, seed=3):
    """Split a sprite along a jagged vertical tear -> (left, right) same-size sprites."""
    key = ("torn", id(sp), seed)
    if key in _C: return _C[key]
    w, h = sp.size; rng = random.Random(seed)
    pts, y = [], 0
    while y < h:
        pts.append((w / 2 + rng.uniform(-16, 16), y)); y += rng.uniform(10, 24)
    pts.append((w / 2, h))
    ml = Image.new("L", (w, h)); ImageDraw.Draw(ml).polygon([(0, 0)] + pts + [(0, h)], fill=255)
    mr = ml.point(lambda v: 255 - v)
    L = sp.copy(); L.putalpha(Image.fromarray(np.minimum(np.asarray(sp.getchannel("A")), np.asarray(ml))))
    R = sp.copy(); R.putalpha(Image.fromarray(np.minimum(np.asarray(sp.getchannel("A")), np.asarray(mr))))
    # paper fibre: light edge along the tear
    for im, m in ((L, ml), (R, mr)):
        edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        e = Image.new("RGBA", (w, h), (255, 250, 236, 0)); e.putalpha(Image.fromarray(np.minimum(np.asarray(edge), np.asarray(sp.getchannel("A")))))
        im.alpha_composite(e)
    _C[key] = (L, R)
    return L, R


# ----------------------------------------------------------------- briefcase full of cash
def briefcase():
    w, h = 640, 470

    def fn(img, d, s):
        # lid (open, behind)
        d.rounded_rectangle([40 * s, 10 * s, 600 * s, 150 * s], 26 * s, fill=(70, 44, 26, 255), outline=(40, 24, 14, 255), width=4 * s)
        d.rounded_rectangle([60 * s, 30 * s, 580 * s, 140 * s], 18 * s, fill=(46, 30, 18, 255))
        # body
        d.rounded_rectangle([20 * s, 140 * s, 620 * s, 460 * s], 30 * s, fill=(92, 58, 32, 255), outline=(44, 26, 14, 255), width=4 * s)
        d.rounded_rectangle([44 * s, 158 * s, 596 * s, 440 * s], 20 * s, fill=(58, 38, 22, 255))
        # cash stacks
        for row in range(2):
            for col in range(4):
                x0 = (62 + col * 132) * s; y0 = (176 + row * 128) * s
                for k in range(5, -1, -1):
                    yy = y0 + k * 4 * s
                    d.rounded_rectangle([x0, yy, x0 + 120 * s, yy + 100 * s], 6 * s, fill=(196, 206, 170, 255), outline=(120, 132, 100, 255), width=2 * s)
                d.rounded_rectangle([x0 + 8 * s, y0 + 8 * s, x0 + 112 * s, y0 + 92 * s], 5 * s, outline=(120, 140, 100, 255), width=2 * s)
                d.ellipse([x0 + 40 * s, y0 + 28 * s, x0 + 80 * s, y0 + 72 * s], outline=(110, 130, 96, 255), width=2 * s)
                _text(d, (x0 + 60 * s, y0 + 50 * s), "100", inter("Bold", 18 * s), (80, 100, 70), "mm")
                d.rectangle([x0 + 50 * s, y0 - 2 * s, x0 + 70 * s, y0 + 102 * s], fill=(226, 190, 110, 255))  # band
        # latches + handle
        for x in (150, 490):
            d.rounded_rectangle([(x - 26) * s, 132 * s, (x + 26) * s, 160 * s], 6 * s, fill=(220, 180, 100, 255), outline=(150, 110, 50, 255), width=2 * s)
    return _ss(("briefcase",), w, h, fn)


# ----------------------------------------------------------------- car icon
def car(col=(236, 196, 116)):
    w, h = 220, 110

    def fn(img, d, s):
        c = col + (255,)
        d.rounded_rectangle([8 * s, 44 * s, 212 * s, 84 * s], 18 * s, fill=c)
        d.polygon([(48 * s, 46 * s), (76 * s, 14 * s), (150 * s, 14 * s), (182 * s, 46 * s)], fill=c)
        d.polygon([(64 * s, 44 * s), (84 * s, 22 * s), (110 * s, 22 * s), (110 * s, 44 * s)], fill=(30, 22, 14, 255))
        d.polygon([(118 * s, 44 * s), (118 * s, 22 * s), (146 * s, 22 * s), (168 * s, 44 * s)], fill=(30, 22, 14, 255))
        for x in (58, 164):
            d.ellipse([(x - 24) * s, 62 * s, (x + 24) * s, 110 * s], fill=(24, 18, 12, 255))
            d.ellipse([(x - 11) * s, 75 * s, (x + 11) * s, 97 * s], fill=c)
    return _ss(("car", col), w, h, fn)


# ----------------------------------------------------------------- candle
def candle_body():
    w, h = 120, 300

    def fn(img, d, s):
        g = grad((84 * s, 250 * s), (250, 240, 220), (200, 184, 156))
        m = Image.new("L", g.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 10 * s, fill=255)
        g.putalpha(m); img.alpha_composite(g, (18 * s, 50 * s))
        d.ellipse([18 * s, 40 * s, 102 * s, 62 * s], fill=(255, 248, 232, 255))
        d.line([(60 * s, 52 * s), (60 * s, 22 * s)], fill=(40, 30, 22, 255), width=3 * s)
    return _ss(("candle",), w, h, fn)


def flame():
    w, h = 80, 150

    def fn(img, d, s):
        m = Image.new("L", (w * s, h * s)); md = ImageDraw.Draw(m)
        md.ellipse([20 * s, 50 * s, 60 * s, 140 * s], fill=255)
        md.polygon([(22 * s, 92 * s), (40 * s, 6 * s), (58 * s, 92 * s)], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(4 * s))
        f = grad((w * s, h * s), (255, 250, 220), (255, 150, 40)); f.putalpha(m)
        glow = Image.new("RGBA", (w * s, h * s), (255, 170, 60, 0)); glow.putalpha(m.filter(ImageFilter.GaussianBlur(16 * s)))
        img.alpha_composite(glow); img.alpha_composite(f)
        core = Image.new("L", (w * s, h * s)); ImageDraw.Draw(core).ellipse([32 * s, 104 * s, 48 * s, 136 * s], fill=200)
        cc = Image.new("RGBA", (w * s, h * s), (120, 160, 255, 0)); cc.putalpha(core.filter(ImageFilter.GaussianBlur(4 * s)))
        img.alpha_composite(cc)
    return _ss(("flame",), w, h, fn)


# ----------------------------------------------------------------- bank cheque
def cheque(payee="CASINO", amount="$1 500 000.00", words="ONE MILLION FIVE HUNDRED THOUSAND"):
    w, h = 860, 380

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (226, 236, 222), 4, .12)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rounded_rectangle([0, 0, W2 - 1, H2 - 1], 14 * s, fill=255)
        p.putalpha(m); img.alpha_composite(p)
        for y in range(0, H2, 8 * s):  # guilloche-ish fine lines
            d.line([(0, y), (W2, y + 40 * s)], fill=(180, 200, 186, 70), width=1 * s)
        d.rounded_rectangle([0, 0, W2 - 1, H2 - 1], 14 * s, outline=(110, 140, 120, 255), width=3 * s)
        _text(d, (36 * s, 44 * s), "CITY NATIONAL BANK", inter("Bold", 24 * s), (40, 70, 56), "lm")
        _text(d, (W2 - 36 * s, 44 * s), "No. 1007", inter("Medium", 22 * s), (40, 70, 56), "rm")
        _text(d, (36 * s, 130 * s), "PAY TO THE ORDER OF", inter("Medium", 18 * s), (60, 80, 70), "lm")
        _text(d, (270 * s, 124 * s), payee, fs("Italic", 44 * s), (24, 30, 60), "lm")
        d.line([(260 * s, 148 * s), (600 * s, 148 * s)], fill=(90, 110, 100, 255), width=2 * s)
        d.rounded_rectangle([620 * s, 100 * s, W2 - 36 * s, 160 * s], 8 * s, outline=(90, 110, 100, 255), width=2 * s, fill=(240, 246, 238, 255))
        _text(d, ((620 * s + W2 - 36 * s) / 2, 130 * s), amount, inter("Bold", 28 * s), (24, 30, 60), "mm")
        _text(d, (36 * s, 214 * s), words, fs("Italic", 28 * s), (24, 30, 60), "lm")
        d.line([(36 * s, 236 * s), (W2 - 36 * s, 236 * s)], fill=(90, 110, 100, 255), width=2 * s)
        _text(d, (36 * s, 330 * s), "C051900366C  104 7792 1", inter("Medium", 22 * s), (60, 80, 70), "lm")
        # signature squiggle
        pts = [(560 + 8 * k, 320 - 22 * math.sin(k * .9) * math.exp(-k * .03)) for k in range(30)]
        d.line([(x * s, y * s) for x, y in pts], fill=(24, 30, 80, 255), width=3 * s, joint="curve")
        d.line([(540 * s, 340 * s), (W2 - 36 * s, 340 * s)], fill=(90, 110, 100, 255), width=2 * s)
    return _ss(("cheque", payee, amount), w, h, fn)


# ----------------------------------------------------------------- lawsuit sheet
def sheet(seed=0):
    w, h = 170, 220

    def fn(img, d, s):
        p = _paper_tex(w * s, h * s, (236, 228, 210), seed, .1)
        img.alpha_composite(p)
        d.rectangle([0, 0, w * s - 1, h * s - 1], outline=(150, 130, 100, 255), width=2 * s)
        _text(d, (w * s / 2, 26 * s), "ИСК", inter("Black", 22 * s), (170, 40, 30), "mm")
        rng = random.Random(seed)
        for k in range(8):
            y = (54 + k * 19) * s
            d.line([(18 * s, y), ((18 + rng.uniform(80, 134)) * s, y)], fill=(120, 104, 84, 255), width=3 * s)
    return _ss(("sheet", seed), w, h, fn)


# ----------------------------------------------------------------- equalizer bar
def bar_sprite(hpx, col_top=(255, 236, 170), col_bot=(196, 132, 40)):
    hpx = max(8, int(hpx))
    key = ("eqbar", hpx)
    if key in _C: return _C[key]
    g = grad((46, hpx), col_top, col_bot)
    m = Image.new("L", g.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, 45, hpx - 1], 12, fill=255)
    g.putalpha(m); _C[key] = g
    return g


# ================================================================= story09 props
def vhs(label="VIDEO", col=(28, 26, 30)):
    w, h = 560, 320

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 18 * s, fill=col + (255,), outline=(70, 66, 72, 255), width=3 * s)
        d.rounded_rectangle([40 * s, 30 * s, 520 * s, 150 * s], 10 * s, fill=(236, 228, 210, 255))
        _text(d, (280 * s, 72 * s), label, inter("Black", 40 * s), (40, 30, 22), "mm")
        d.line([(70 * s, 116 * s), (490 * s, 116 * s)], fill=(160, 140, 110, 255), width=2 * s)
        _text(d, (280 * s, 134 * s), "VHS  ·  120 MIN", inter("Bold", 18 * s), (120, 100, 80), "mm")
        d.rounded_rectangle([120 * s, 180 * s, 440 * s, 290 * s], 14 * s, fill=(12, 12, 14, 255))
        for cx in (200, 360):
            d.ellipse([(cx - 44) * s, 191 * s, (cx + 44) * s, 279 * s], fill=(44, 40, 46, 255))
            d.ellipse([(cx - 18) * s, 217 * s, (cx + 18) * s, 253 * s], fill=(236, 228, 210, 255))
            for k in range(6):
                a = k * math.pi / 3
                d.line([(cx * s, 235 * s), ((cx + 16 * math.cos(a)) * s, (235 + 16 * math.sin(a)) * s)], fill=(44, 40, 46, 255), width=3 * s)
        d.rectangle([250 * s, 200 * s, 310 * s, 270 * s], fill=(70, 50, 36, 160))
    return _ss(("vhs", label), w, h, fn)


def dvd(r=150):
    w = h = r * 2 + 8

    def fn(img, d, s):
        R = r * s; c = w * s / 2
        yy, xx = np.mgrid[0:w * s, 0:h * s].astype(np.float32)
        ang = np.arctan2(yy - c, xx - c); dist = np.hypot(xx - c, yy - c)
        hue = (ang / (2 * np.pi) + .5) * 2 % 1
        rgb = np.stack([.5 + .5 * np.cos(2 * np.pi * (hue + k / 3)) for k in range(3)], -1)
        base = .72 + .28 * rgb * ((.5 + .5 * np.cos(ang * 4)) ** 2)[..., None]
        arr = np.clip(base * np.array([214, 214, 224]) + 30, 0, 255)
        a = ((dist <= R) & (dist >= R * .15)).astype(np.float32) * 255
        im = Image.fromarray(np.dstack([arr, a]).astype(np.uint8), "RGBA")
        img.alpha_composite(im)
        d.ellipse([c - R * .34, c - R * .34, c + R * .34, c + R * .34], outline=(190, 190, 200, 255), width=3 * s)
        d.ellipse([c - R, c - R, c + R, c + R], outline=(150, 150, 160, 255), width=2 * s)
    return _ss(("dvd", r), w, h, fn)


def envelope(text="DVD", col=(214, 52, 44)):
    w, h = 600, 380

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 16 * s, fill=col + (255,))
        d.polygon([(0, 0), (w * s / 2, 170 * s), (w * s, 0)], fill=tuple(int(c * .82) for c in col) + (255,))
        d.rectangle([40 * s, 250 * s, 330 * s, 340 * s], fill=(250, 244, 232, 255))
        for k in range(3): d.line([(56 * s, (272 + k * 22) * s), ((300 - k * 50) * s, (272 + k * 22) * s)], fill=(120, 110, 100, 255), width=3 * s)
        d.rectangle([470 * s, 250 * s, 560 * s, 340 * s], outline=(255, 236, 226, 255), width=3 * s)
        _text(d, (515 * s, 295 * s), text, inter("Black", 24 * s), (255, 236, 226), "mm")
    return _ss(("env", text, col), w, h, fn)


def receipt(lines, total, seed=2):
    w, h = 420, 560

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (246, 242, 232), seed, .08)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m); md.rectangle([0, 0, W2, H2 - 20 * s], fill=255)
        for x in range(0, W2, 24 * s): md.polygon([(x, H2 - 20 * s), (x + 12 * s, H2), (x + 24 * s, H2 - 20 * s)], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        _text(d, (W2 / 2, 50 * s), "ВИДЕОПРОКАТ", inter("Black", 34 * s), (40, 30, 22), "mm")
        _text(d, (W2 / 2, 90 * s), "КАССОВЫЙ ЧЕК", inter("Medium", 20 * s), (110, 96, 80), "mm")
        y = 140
        for k_, v in lines:
            _text(d, (36 * s, y * s), k_, inter("Medium", 24 * s), (60, 48, 36), "lm")
            _text(d, (W2 - 36 * s, y * s), v, inter("Bold", 24 * s), (60, 48, 36), "rm"); y += 48
        for x in range(36, w - 36, 14): d.line([(x * s, (y + 4) * s), ((x + 7) * s, (y + 4) * s)], fill=(140, 124, 104, 255), width=2 * s)
        _text(d, (36 * s, (y + 50) * s), "ИТОГО", inter("Black", 30 * s), (40, 30, 22), "lm")
        _text(d, (W2 - 36 * s, (y + 50) * s), total, inter("Black", 30 * s), (196, 40, 30), "rm")
    return _ss(("receipt", tuple(lines), total), w, h, fn)


def price_tag(text, brand="NETFLIX"):
    w, h = 640, 300

    def fn(img, d, s):
        pts = [(90, 0), (630, 0), (630, 300), (90, 300), (0, 150)]
        d.polygon([(x * s, y * s) for x, y in pts], fill=(248, 236, 206, 255))
        d.polygon([(x * s, y * s) for x, y in [(98, 10), (620, 10), (620, 290), (98, 290), (12, 150)]], outline=(196, 160, 96, 255))
        d.ellipse([60 * s, 128 * s, 104 * s, 172 * s], fill=(30, 22, 14, 255))
        _text(d, (370 * s, 96 * s), brand, inter("Black", 46 * s), (150, 30, 26), "mm")
        _text(d, (370 * s, 196 * s), text, fs("Bold", 88 * s), (40, 30, 22), "mm")
    return _ss(("ptag", text, brand), w, h, fn)


def browser(title, rows=2, cols=3, seed=1):
    w, h = 760, 520

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 22 * s, fill=(22, 26, 40, 255), outline=(90, 100, 130, 255), width=3 * s)
        d.rounded_rectangle([0, 0, w * s - 1, 64 * s], 22 * s, fill=(40, 46, 66, 255)); d.rectangle([0, 40 * s, w * s - 1, 64 * s], fill=(40, 46, 66, 255))
        for k, c in enumerate([(236, 96, 80), (236, 196, 80), (110, 200, 110)]):
            d.ellipse([(24 + k * 30) * s, 22 * s, (44 + k * 30) * s, 42 * s], fill=c + (255,))
        d.rounded_rectangle([130 * s, 16 * s, 730 * s, 48 * s], 14 * s, fill=(24, 28, 44, 255))
        _text(d, (150 * s, 32 * s), title, inter("Medium", 20 * s), (190, 200, 220), "lm")
        rng = random.Random(seed)
        cw, ch = 210, 190
        for r in range(rows):
            for c in range(cols):
                x0 = (34 + c * (cw + 22)) * s; y0 = (96 + r * (ch + 22)) * s
                col = rng.choice([(70, 90, 140), (120, 70, 90), (60, 110, 110), (130, 110, 60), (90, 70, 130)])
                g = grad((cw * s, (ch - 40) * s), tuple(min(255, c_ + 60) for c_ in col), col); mm = Image.new("L", g.size)
                ImageDraw.Draw(mm).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 12 * s, fill=255); g.putalpha(mm)
                img.alpha_composite(g, (int(x0), int(y0)))
                d.rounded_rectangle([x0, y0 + (ch - 30) * s, x0 + rng.uniform(.5, .9) * cw * s, y0 + (ch - 18) * s], 6 * s, fill=(120, 130, 160, 255))
    return _ss(("browser", title, rows, cols, seed), w, h, fn)


def store_icon(col=(236, 196, 116)):
    w, h = 40, 34

    def fn(img, d, s):
        c = col + (255,)
        d.polygon([(2 * s, 12 * s), (20 * s, 1 * s), (38 * s, 12 * s)], fill=c)
        d.rectangle([5 * s, 12 * s, 35 * s, 33 * s], fill=c)
        d.rectangle([16 * s, 20 * s, 24 * s, 33 * s], fill=(20, 14, 8, 255))
    return _ss(("store", col), w, h, fn)


# ----------------------------------------------------------------- story10 (Livermore, 1929)
def calendar_page(day="29", month="ОКТЯБРЯ", year="1929", top="ВТОРНИК", col=(176, 36, 28)):
    w, h = 460, 520

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (242, 234, 214), 11, .1)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rounded_rectangle([0, 0, W2 - 1, H2 - 1], 18 * s, fill=255)
        p.putalpha(m); img.alpha_composite(p)
        d.rounded_rectangle([0, 0, W2 - 1, 110 * s], 18 * s, fill=col + (255,)); d.rectangle([0, 70 * s, W2 - 1, 110 * s], fill=col + (255,))
        for x in (110, 350):
            d.ellipse([(x - 14) * s, 20 * s, (x + 14) * s, 48 * s], fill=(60, 20, 16, 255))
        _text(d, (W2 / 2, 80 * s), top, inter("Black", 36 * s), (255, 240, 228), "mm")
        _text(d, (W2 / 2, 270 * s), day, fs("Bold", 230 * s), (36, 26, 18), "mm")
        _text(d, (W2 / 2, 410 * s), month, inter("Black", 44 * s), (60, 44, 30), "mm")
        _text(d, (W2 / 2, 466 * s), year, inter("Medium", 34 * s), (120, 100, 80), "mm")
    return _ss(("cal", day, month, year, top, col), w, h, fn)


def chalkboard(rows, title="КОТИРОВКИ"):
    w, h = 820, 520

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        d.rounded_rectangle([0, 0, W2 - 1, H2 - 1], 16 * s, fill=(96, 62, 34, 255))
        rng = np.random.default_rng(4)
        arr = np.full((H2 - 48 * s, W2 - 48 * s, 3), (34, 46, 40), np.float32) + rng.normal(0, 4, (H2 - 48 * s, W2 - 48 * s, 1))
        img.alpha_composite(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA"), (24 * s, 24 * s))
        chalk = (236, 236, 226, 235)
        _text(d, (W2 / 2, 80 * s), title, inter("Bold", 40 * s), chalk, "mm")
        d.line([(70 * s, 120 * s), (W2 - 70 * s, 120 * s)], fill=(220, 220, 210, 160), width=3 * s)
        y = 180
        for k_, v in rows:
            _text(d, (90 * s, y * s), k_, fs("Italic", 52 * s), chalk, "lm")
            _text(d, (W2 - 90 * s, y * s), v, fs("Italic", 52 * s), chalk, "rm"); y += 78
    return _ss(("chalk", tuple(rows), title), w, h, fn)


def note_paper(lines, sign=""):
    w, h = 620, 420

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (236, 226, 204), 21, .2)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m)
        md.polygon([(0, 6 * s), (W2, 0), (W2 - 4 * s, H2), (6 * s, H2 - 8 * s)], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        for y in range(110, h - 30, 62): d.line([(40 * s, y * s), (W2 - 40 * s, y * s)], fill=(150, 160, 190, 110), width=2 * s)
        y = 96
        for ln in lines:
            _text(d, (56 * s, y * s), ln, fs("Italic", 54 * s), (40, 34, 60), "ls"); y += 62
        if sign: _text(d, (W2 - 60 * s, (h - 40) * s), sign, fs("Italic", 40 * s), (40, 34, 60), "rs")
    return _ss(("note", tuple(lines), sign), w, h, fn)


def ticker_tape(text, w=1400):
    h = 90

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (238, 228, 200), 31, .05)
        img.alpha_composite(p)
        for x in range(0, W2, 10 * s): d.ellipse([x, 6 * s, x + 3 * s, 9 * s], fill=(150, 130, 100, 255))
        _text(d, (20 * s, H2 / 2 + 6 * s), text, inter("Bold", 40 * s), (40, 32, 24), "lm")
    return _ss(("tape", text, w), w, h, fn)


# ----------------------------------------------------------------- story11: lost bitcoin drive
def hard_drive(label="WALLET.DAT", glow=0):
    """3.5" internal hard drive, top view."""
    w, h = 420, 560

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 22 * s, fill=(150, 154, 160, 255), outline=(70, 72, 78, 255), width=4 * s)
        d.rounded_rectangle([18 * s, 18 * s, (w - 18) * s, (h - 18) * s], 16 * s, fill=(178, 182, 188, 255))
        # platter dome
        cx, cy, r = w / 2 * s, 200 * s, 150 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(196, 200, 206, 255), outline=(120, 124, 132, 255), width=3 * s)
        d.ellipse([cx - 40 * s, cy - 40 * s, cx + 40 * s, cy + 40 * s], fill=(150, 154, 160, 255), outline=(100, 104, 110, 255), width=3 * s)
        # arm
        d.line([(w * s - 70 * s, 420 * s), (cx + 60 * s, cy + 70 * s)], fill=(90, 92, 98, 255), width=14 * s)
        d.ellipse([w * s - 96 * s, 394 * s, w * s - 44 * s, 446 * s], fill=(110, 112, 118, 255))
        # screws
        for x, y in [(36, 36), (w - 36, 36), (36, h - 36), (w - 36, h - 36), (36, h / 2), (w - 36, h / 2)]:
            d.ellipse([(x - 9) * s, (y - 9) * s, (x + 9) * s, (y + 9) * s], fill=(110, 112, 118, 255))
        # label
        d.rounded_rectangle([40 * s, 400 * s, 300 * s, 520 * s], 8 * s, fill=(240, 232, 214, 255))
        _text(d, (60 * s, 430 * s), "2 TB  ·  SATA", inter("Bold", 22 * s), (60, 50, 40), "lm")
        _text(d, (60 * s, 480 * s), label, inter("Black", 30 * s), (150, 40, 30), "lm")
    return _ss(("hdd", label), w, h, fn)


def laptop():
    w, h = 720, 470

    def fn(img, d, s):
        # screen
        d.rounded_rectangle([90 * s, 0, 630 * s, 340 * s], 18 * s, fill=(40, 40, 46, 255), outline=(20, 20, 24, 255), width=4 * s)
        d.rectangle([116 * s, 26 * s, 604 * s, 314 * s], fill=(14, 20, 18, 255))
        f = inter("Bold", 22 * s)
        for k, ln in enumerate(["$ ./bitcoin --gen", "Block found  +50 BTC", "Block found  +50 BTC", "Block found  +50 BTC", "balance: 8000 BTC"]):
            col = (240, 200, 110) if k == 4 else (120, 220, 140)
            _text(d, (140 * s, (62 + k * 50) * s), ln, f, col, "lm")
        # base
        d.polygon([(60 * s, 350 * s), (660 * s, 350 * s), (720 * s, 450 * s), (0, 450 * s)], fill=(70, 70, 78, 255))
        d.rectangle([0, 450 * s, 720 * s, 466 * s], fill=(44, 44, 50, 255))
        for r in range(4):
            y = (364 + r * 20) * s; x0 = (80 - r * 10) * s; x1 = (640 + r * 10) * s
            d.line([(x0, y), (x1, y)], fill=(50, 50, 56, 255), width=3 * s)
    return _ss(("laptop",), w, h, fn)


def spill(seed=5):
    w, h = 520, 260

    def fn(img, d, s):
        rng = random.Random(seed)
        for _ in range(16):
            x = rng.uniform(80, 440) * s; y = rng.uniform(60, 200) * s; r = rng.uniform(26, 70) * s
            d.ellipse([x - r, y - r * .6, x + r, y + r * .6], fill=(150, 90, 40, 190))
        for _ in range(12):
            x = rng.uniform(20, 500) * s; y = rng.uniform(20, 240) * s; r = rng.uniform(5, 12) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=(170, 110, 50, 200))
    return _ss(("spill", seed), w, h, fn)


def drawer():
    w, h = 700, 300

    def fn(img, d, s):
        d.rectangle([0, 0, w * s - 1, h * s - 1], fill=(74, 46, 26, 255))
        d.rectangle([20 * s, 20 * s, (w - 20) * s, (h - 20) * s], fill=(110, 70, 40, 255), outline=(60, 36, 20, 255), width=4 * s)
        d.rounded_rectangle([290 * s, 130 * s, 410 * s, 160 * s], 12 * s, fill=(226, 190, 110, 255), outline=(150, 110, 50, 255), width=2 * s)
    return _ss(("drawer",), w, h, fn)


def trash_bag(seed=2):
    w, h = 460, 540

    def fn(img, d, s):
        pts = [(230, 70), (330, 150), (420, 300), (440, 430), (380, 520), (80, 520), (20, 430), (40, 300), (130, 150)]
        d.polygon([(x * s, y * s) for x, y in pts], fill=(34, 36, 40, 255))
        # neck + tie
        d.polygon([(200 * s, 20 * s), (260 * s, 20 * s), (250 * s, 90 * s), (210 * s, 90 * s)], fill=(30, 32, 36, 255))
        d.rounded_rectangle([196 * s, 76 * s, 264 * s, 96 * s], 8 * s, fill=(220, 180, 70, 255))
        # highlights / folds
        rng = random.Random(seed)
        for _ in range(9):
            x = rng.uniform(80, 380); y = rng.uniform(180, 480)
            d.arc([(x - 60) * s, (y - 30) * s, (x + 60) * s, (y + 30) * s], 200, 330, fill=(90, 96, 106, 255), width=4 * s)
    return _ss(("bag", seed), w, h, fn)


def landfill(seed=8, w=1000, h=420):
    """Silhouette of a rubbish mound with debris."""
    def fn(img, d, s):
        rng = random.Random(seed)
        xs = np.linspace(0, w, 40)
        top = [h - (h - 60) * (math.sin(math.pi * x / w) ** 1.3) * (0.85 + .15 * rng.random()) for x in xs]
        poly = [(0, h * s)] + [(x * s, y * s) for x, y in zip(xs, top)] + [(w * s, h * s)]
        d.polygon(poly, fill=(44, 38, 34, 255))
        cols = [(70, 64, 58), (96, 84, 70), (60, 70, 80), (120, 90, 60), (80, 60, 50), (150, 140, 120)]
        for _ in range(260):
            x = rng.uniform(20, w - 20); yt = h - (h - 60) * (math.sin(math.pi * x / w) ** 1.3)
            y = rng.uniform(yt + 10, h - 6); a = rng.uniform(8, 30); b = rng.uniform(5, 16); r = rng.uniform(0, 180)
            c = rng.choice(cols)
            box = [(x - a) * s, (y - b) * s, (x + a) * s, (y + b) * s]
            if rng.random() < .5: d.rectangle(box, fill=c + (255,))
            else: d.ellipse(box, fill=c + (255,))
    return _ss(("landfill", seed, w, h), w, h, fn)


def btc_coin(r=150):
    w = h = 2 * r + 8

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        g = grad((int(2 * R), int(2 * R)), (255, 228, 150), (196, 128, 40))
        m = Image.new("L", g.size); ImageDraw.Draw(m).ellipse([0, 0, g.width - 1, g.height - 1], fill=255); g.putalpha(m)
        img.alpha_composite(g, (int(c[0] - R), int(c[1] - R)))
        d.ellipse([c[0] - R * .86, c[1] - R * .86, c[0] + R * .86, c[1] + R * .86], outline=(150, 96, 30, 255), width=int(5 * s))
        _text(d, c, "₿", inter("Black", int(r * 1.15 * s)), (120, 74, 20), "mm")
    return _ss(("btc", r), w, h, fn)


def gavel():
    w, h = 560, 420

    def fn(img, d, s):
        # sound block
        d.rounded_rectangle([20 * s, 330 * s, 330 * s, 400 * s], 14 * s, fill=(96, 58, 30, 255), outline=(54, 32, 16, 255), width=3 * s)
        # handle (rotated rectangle)
        a = math.radians(-32); cx, cy = 220, 200
        def rot(x, y): return (cx + x * math.cos(a) - y * math.sin(a)) * s, (cy + x * math.sin(a) + y * math.cos(a)) * s
        d.polygon([rot(-20, -14), rot(250, -14), rot(250, 14), rot(-20, 14)], fill=(140, 90, 46, 255))
        hx, hy = -60, 0
        d.polygon([rot(hx - 50, -70), rot(hx + 50, -70), rot(hx + 50, 70), rot(hx - 50, 70)], fill=(120, 74, 36, 255))
        for bx in (hx - 34, hx + 34):
            d.polygon([rot(bx - 8, -72), rot(bx + 8, -72), rot(bx + 8, 72), rot(bx - 8, 72)], fill=(226, 190, 110, 255))
    return _ss(("gavel",), w, h, fn)


# ----------------------------------------------------------------- story12: Enron (2001)
def award_plaque(title=("САМАЯ ИННОВАЦИОННАЯ", "КОМПАНИЯ АМЕРИКИ"), years=("1996", "1997", "1998", "1999", "2000", "2001")):
    """Gilded award plaque with a row of year medals (no brand marks)."""
    w, h = 760, 520

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        d.rounded_rectangle([0, 0, W2 - 1, H2 - 1], 26 * s, fill=(70, 44, 22, 255))
        g = grad((W2 - 36 * s, H2 - 36 * s), (255, 226, 150), (176, 114, 40))
        m = Image.new("L", g.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 18 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (18 * s, 18 * s))
        d.rounded_rectangle([44 * s, 44 * s, W2 - 44 * s, H2 - 44 * s], 12 * s, outline=(120, 74, 24, 255), width=3 * s)
        _text(d, (W2 / 2, 110 * s), "НАГРАДА", inter("Black", 30 * s), (110, 64, 18), "mm")
        _text(d, (W2 / 2, 180 * s), title[0], fs("Bold", 46 * s), (60, 34, 10), "mm")
        _text(d, (W2 / 2, 244 * s), title[1], fs("Bold", 46 * s), (60, 34, 10), "mm")
        n = len(years); step = (w - 160) / max(1, n - 1)
        for k, y in enumerate(years):
            cx = (80 + step * k) * s; cy = 380 * s; r = 46 * s
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(94, 56, 18, 255), outline=(255, 236, 180, 255), width=3 * s)
            _text(d, (cx, cy), y, inter("Black", 24 * s), (255, 232, 170), "mm")
    return _ss(("award", title, years), w, h, fn)


def tower(lit=1.0, seed=3):
    """Glass office skyscraper silhouette with lit windows."""
    w, h = 420, 760

    def fn(img, d, s):
        rng = random.Random(seed)
        body = [(60, 120), (360, 60), (360, 760), (60, 760)]
        d.polygon([(x * s, y * s) for x, y in body], fill=(40, 52, 64, 255))
        d.polygon([(60 * s, 120 * s), (200 * s, 92 * s), (200 * s, 760 * s), (60 * s, 760 * s)], fill=(54, 70, 86, 255))
        d.line([(210 * s, 40 * s), (210 * s, 80 * s)], fill=(120, 130, 140, 255), width=4 * s)
        for row in range(26):
            y = 150 + row * 23
            for col in range(10):
                x = 76 + col * 28
                if rng.random() < lit * .75:
                    c = (255, 214, 130, 255) if rng.random() < .8 else (210, 230, 250, 255)
                else:
                    c = (30, 38, 46, 255)
                d.rectangle([x * s, y * s, (x + 16) * s, (y + 12) * s], fill=c)
    return _ss(("tower", round(lit, 2), seed), w, h, fn)


def donut(pct=62, label="В АКЦИЯХ", col=(222, 156, 56), rest=(70, 60, 50)):
    w = h = 460

    def fn(img, d, s):
        R, r = 220 * s, 128 * s; c = w / 2 * s
        d.ellipse([c - R, c - R, c + R, c + R], fill=rest + (255,))
        d.pieslice([c - R, c - R, c + R, c + R], -90, -90 + 360 * pct / 100, fill=col + (255,))
        d.ellipse([c - r, c - r, c + r, c + r], fill=(20, 15, 10, 255))
        _text(d, (c, c - 14 * s), f"{pct}%", fs("Bold", 96 * s), (255, 230, 160), "mm")
        _text(d, (c, c + 62 * s), label, inter("Bold", 22 * s), (220, 200, 160), "mm")
    return _ss(("donut", pct, label, col), w, h, fn)


def report_sheet(rows, title="ГОДОВОЙ ОТЧЁТ", year="2000"):
    """Annual report page: rows of (label, value)."""
    w, h = 640, 760

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (240, 232, 214), 41, .12); img.alpha_composite(p)
        d.rectangle([0, 0, W2 - 1, H2 - 1], outline=(150, 130, 100, 255), width=2 * s)
        _text(d, (50 * s, 70 * s), title, inter("Black", 40 * s), (40, 32, 24), "lm")
        _text(d, (W2 - 50 * s, 70 * s), year, inter("Bold", 34 * s), (150, 110, 60), "rm")
        d.line([(50 * s, 110 * s), (W2 - 50 * s, 110 * s)], fill=(60, 50, 40, 255), width=3 * s)
        y = 180
        for k_, v in rows:
            _text(d, (50 * s, y * s), k_, fs("", 40 * s), (50, 42, 32), "lm")
            _text(d, (W2 - 50 * s, y * s), v, fs("Bold", 42 * s), (30, 60, 40), "rm")
            d.line([(50 * s, (y + 36) * s), (W2 - 50 * s, (y + 36) * s)], fill=(190, 176, 150, 255), width=1 * s)
            y += 92
        rng = random.Random(4)
        for k in range(5):
            yy = (y + 10 + k * 26) * s
            d.line([(50 * s, yy), ((50 + rng.uniform(300, 540)) * s, yy)], fill=(170, 156, 130, 255), width=4 * s)
    return _ss(("report", tuple(rows), title, year), w, h, fn)


def folder(label="LJM", seed=0):
    """Manila folder with a typed label (for shell companies)."""
    w, h = 300, 230

    def fn(img, d, s):
        d.rounded_rectangle([0, 18 * s, w * s - 1, h * s - 1], 12 * s, fill=(196, 160, 96, 255), outline=(130, 100, 50, 255), width=2 * s)
        d.rounded_rectangle([16 * s, 0, 130 * s, 40 * s], 10 * s, fill=(196, 160, 96, 255))
        d.rounded_rectangle([40 * s, 80 * s, (w - 40) * s, 150 * s], 6 * s, fill=(244, 238, 222, 255))
        _text(d, (w / 2 * s, 115 * s), label, inter("Black", 34 * s), (60, 40, 24), "mm")
        _text(d, (w / 2 * s, 190 * s), "СЕКРЕТНО", inter("Bold", 18 * s), (160, 40, 30), "mm")
    return _ss(("folder", label, seed), w, h, fn)


def padlock(r=1.0):
    w, h = 300, 380

    def fn(img, d, s):
        d.arc([60 * s, 10 * s, 240 * s, 200 * s], 180, 360, fill=(180, 184, 190, 255), width=30 * s)
        d.line([(75 * s, 105 * s), (75 * s, 170 * s)], fill=(180, 184, 190, 255), width=30 * s)
        d.line([(225 * s, 105 * s), (225 * s, 170 * s)], fill=(180, 184, 190, 255), width=30 * s)
        g = grad((w * s, 220 * s), (255, 222, 140), (180, 116, 36))
        m = Image.new("L", g.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 30 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (0, 160 * s))
        d.ellipse([125 * s, 225 * s, 175 * s, 275 * s], fill=(60, 36, 12, 255))
        d.polygon([(140 * s, 260 * s), (160 * s, 260 * s), (170 * s, 330 * s), (130 * s, 330 * s)], fill=(60, 36, 12, 255))
    return _ss(("padlock",), w, h, fn)


def office_box(seed=1):
    """Cardboard box with office things sticking out."""
    w, h = 560, 440

    def fn(img, d, s):
        # items behind
        d.rectangle([110 * s, 30 * s, 260 * s, 200 * s], fill=(60, 48, 36, 255), outline=(200, 170, 110, 255), width=6 * s)  # frame
        d.rectangle([126 * s, 46 * s, 244 * s, 184 * s], fill=(120, 140, 150, 255))
        d.ellipse([330 * s, 40 * s, 450 * s, 160 * s], fill=(70, 120, 60, 255))  # plant
        d.rectangle([380 * s, 150 * s, 400 * s, 210 * s], fill=(80, 60, 40, 255))
        d.rectangle([270 * s, 90 * s, 330 * s, 200 * s], fill=(230, 226, 214, 255))  # mug
        # box
        d.polygon([(30 * s, 180 * s), (530 * s, 180 * s), (500 * s, 440 * s), (60 * s, 440 * s)], fill=(176, 126, 70, 255))
        d.polygon([(30 * s, 180 * s), (530 * s, 180 * s), (520 * s, 220 * s), (40 * s, 220 * s)], fill=(146, 100, 52, 255))
        d.rounded_rectangle([230 * s, 260 * s, 330 * s, 290 * s], 14 * s, fill=(110, 76, 38, 255))
    return _ss(("obox", seed), w, h, fn)


def egg_basket(label="", n_eggs=7):
    w, h = 620, 440

    def fn(img, d, s):
        rng = random.Random(9)
        for k in range(n_eggs):
            x = 140 + k * (340 / max(1, n_eggs - 1)) + rng.uniform(-10, 10); y = 150 + rng.uniform(-20, 20)
            d.ellipse([(x - 46) * s, (y - 62) * s, (x + 46) * s, (y + 62) * s], fill=(246, 236, 214, 255), outline=(200, 180, 150, 255), width=2 * s)
        d.arc([110 * s, -40 * s, 510 * s, 360 * s], 180, 360, fill=(150, 100, 50, 255), width=18 * s)
        d.polygon([(40 * s, 180 * s), (580 * s, 180 * s), (520 * s, 430 * s), (100 * s, 430 * s)], fill=(160, 108, 54, 255))
        for k in range(6):
            y = (200 + k * 40) * s
            d.line([(50 * s + k * 10 * s, y), (570 * s - k * 10 * s, y)], fill=(118, 76, 34, 255), width=6 * s)
        for k in range(12):
            x = (90 + k * 40) * s
            d.line([(x, 185 * s), (x + 8 * s, 425 * s)], fill=(130, 86, 40, 255), width=4 * s)
        if label:
            d.rounded_rectangle([170 * s, 280 * s, 450 * s, 340 * s], 10 * s, fill=(240, 232, 214, 255))
            _text(d, (310 * s, 310 * s), label, inter("Black", 28 * s), (150, 40, 30), "mm")
    return _ss(("basket", label, n_eggs), w, h, fn)


# ----------------------------------------------------------------- story13: VW squeeze
def fish(col=(236, 196, 116), mouth=0.0, label="", flip=False):
    """Side-view fish facing right (left if flip); mouth 0..1 opens the jaw; optional label on the body."""
    w, h = 520, 300
    key = ("fish", col, round(mouth, 2), label, flip)

    def fn(img, d, s):
        c = col + (255,); dark = tuple(int(v * .62) for v in col) + (255,)
        cx, cy = 270 * s, 150 * s
        d.polygon([(40 * s, 60 * s), (130 * s, 150 * s), (40 * s, 240 * s), (70 * s, 150 * s)], fill=dark)  # tail
        d.ellipse([90 * s, 40 * s, 470 * s, 260 * s], fill=c)
        d.polygon([(220 * s, 50 * s), (300 * s, 6 * s), (330 * s, 52 * s)], fill=dark)  # dorsal fin
        d.polygon([(250 * s, 240 * s), (300 * s, 290 * s), (320 * s, 246 * s)], fill=dark)
        for k in range(0 if label else 3):  # scales hint
            x = (200 + k * 50) * s
            d.arc([x - 40 * s, cy - 60 * s, x + 40 * s, cy + 60 * s], -60, 60, fill=dark, width=4 * s)
        if mouth > 0:
            a = 34 * mouth
            d.polygon([(470 * s, cy), (520 * s, cy - a * 3 * s), (520 * s, cy + a * 3 * s)], fill=(0, 0, 0, 0))
            d.polygon([(470 * s, cy), (400 * s, cy - a * .4 * s), (520 * s, cy - a * 3 * s), (520 * s, cy + a * 3 * s), (400 * s, cy + a * .4 * s)], fill=(0, 0, 0, 0))
        d.ellipse([400 * s, 100 * s, 430 * s, 130 * s], fill=(250, 244, 230, 255))
        d.ellipse([410 * s, 108 * s, 426 * s, 124 * s], fill=(20, 14, 8, 255))
        d.arc([330 * s, 80 * s, 400 * s, 220 * s], -70, 70, fill=dark, width=5 * s)  # gill
        if flip:
            img.paste(img.transpose(Image.FLIP_LEFT_RIGHT))
        if label:
            _text(d, ((w - 250 if flip else 250) * s, cy + 6 * s), label, inter("Black", 40 * s), (40, 28, 12), "mm")
    return _ss(key, w, h, fn)


def share_grid(n_gold=74, n_silver=20, cell=58, gap=8, cols=10, lit=100, blink=1.0):
    """10x10 grid of 'shares': gold (Porsche), silver (state), the rest red (free float). lit = cells shown."""
    rows = 10
    w = h = cols * cell + (cols - 1) * gap
    key = ("sgrid", n_gold, n_silver, lit, round(blink, 2))

    def fn(img, d, s):
        for k in range(min(lit, cols * rows)):
            r_, c_ = divmod(k, cols)
            x0, y0 = c_ * (cell + gap) * s, r_ * (cell + gap) * s
            if k < n_gold: top, bot = (255, 226, 150), (200, 138, 44)
            elif k < n_gold + n_silver: top, bot = (226, 230, 236), (140, 148, 160)
            else:
                v = blink
                top, bot = (int(120 + 130 * v), int(60 + 40 * v), int(50 + 20 * v)), (int(90 + 90 * v), 30, 24)
            g = grad((cell * s, cell * s), top, bot); m = Image.new("L", g.size)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 10 * s, fill=255); g.putalpha(m)
            img.alpha_composite(g, (int(x0), int(y0)))
    return _ss(key, w, h, fn)


# ----------------------------------------------------------------- story14: FTX (2022)
def shorts(col=(70, 96, 150)):
    """Plain cargo shorts (the founder's trademark), no brand marks."""
    w, h = 420, 360

    def fn(img, d, s):
        c = col + (255,); dark = tuple(int(v * .66) for v in col) + (255,)
        d.rounded_rectangle([40 * s, 20 * s, 380 * s, 80 * s], 12 * s, fill=dark)  # waistband
        d.polygon([(40 * s, 70 * s), (380 * s, 70 * s), (400 * s, 330 * s), (230 * s, 340 * s), (210 * s, 170 * s),
                   (190 * s, 340 * s), (20 * s, 330 * s)], fill=c)
        for x0 in (60, 250):  # cargo pockets
            d.rounded_rectangle([x0 * s, 190 * s, (x0 + 110) * s, 290 * s], 10 * s, outline=dark, width=4 * s)
            d.line([(x0 * s, 215 * s), ((x0 + 110) * s, 215 * s)], fill=dark, width=4 * s)
        for x in range(70, 380, 40):  # belt loops
            d.rectangle([x * s, 18 * s, (x + 10) * s, 84 * s], fill=c)
        d.line([(210 * s, 80 * s), (210 * s, 170 * s)], fill=dark, width=4 * s)
    return _ss(("shorts", col), w, h, fn)


def palm(h=520):
    w = int(h * .9)

    def fn(img, d, s):
        trunk = (120, 84, 50, 255); leaf = (70, 120, 70, 255); leaf2 = (52, 92, 56, 255)
        pts = [(w * .55 + 30 * math.sin(k / 10 * 2.2) - k * 6, h - k * h * .072) for k in range(11)]
        left = [(x - (24 - k * 1.4), y) for k, (x, y) in enumerate(pts)]
        right = [(x + (24 - k * 1.4), y) for k, (x, y) in enumerate(pts)]
        d.polygon([(x * s, y * s) for x, y in left + right[::-1]], fill=trunk)
        for k in range(1, 10):
            x, y = pts[k]; r = 24 - k * 1.4
            d.arc([(x - r) * s, (y - 10) * s, (x + r) * s, (y + 10) * s], 0, 180, fill=(84, 58, 34, 255), width=3 * s)
        tx, ty = pts[-1]
        for k, ang in enumerate(range(-170, 20, 30)):
            a = math.radians(ang); L = h * .42
            ex, ey = tx + L * math.cos(a), ty + L * math.sin(a) * .7 + 60
            mx, my = tx + L * .5 * math.cos(a), ty + L * .5 * math.sin(a) * .7 - 40
            d.polygon([(tx * s, ty * s), (mx * s, (my - 26) * s), (ex * s, ey * s), (mx * s, (my + 26) * s)], fill=leaf if k % 2 else leaf2)
        for dx in (-14, 12):
            d.ellipse([(tx + dx - 16) * s, (ty + 4) * s, (tx + dx + 16) * s, (ty + 36) * s], fill=(96, 66, 36, 255))
    return _ss(("palm", h), w, h, fn)


def magazine_cover(headline=("НОВЫЙ", "БАФФЕТ?"), kicker="ДЕЛОВОЙ ЖУРНАЛ", issue="2022"):
    """Generic business magazine cover with a faceless silhouette (no real masthead)."""
    w, h = 520, 680

    def fn(img, d, s):
        img.alpha_composite(_paper_tex(w * s, h * s, (232, 222, 200), 4, .1))
        d.rectangle([0, 0, w * s, 110 * s], fill=(150, 34, 28, 255))
        _text(d, (w / 2 * s, 56 * s), kicker, inter("Black", 40 * s), (252, 240, 226), "mm")
        # silhouette with curly hair
        cx, cy = w / 2, 380
        hair, skin = (40, 36, 34, 255), (66, 60, 56, 255)
        for k in range(14):
            a = math.radians(-180 + k * 180 / 13)
            d.ellipse([(cx + 92 * math.cos(a) - 34) * s, (cy - 150 + 80 * math.sin(a) - 34) * s,
                       (cx + 92 * math.cos(a) + 34) * s, (cy - 150 + 80 * math.sin(a) + 34) * s], fill=hair)
        d.ellipse([(cx - 90) * s, (cy - 220) * s, (cx + 90) * s, (cy - 20) * s], fill=skin)
        d.pieslice([(cx - 190) * s, (cy - 10) * s, (cx + 190) * s, (cy + 360) * s], 180, 360, fill=skin)
        d.rectangle([0, 480 * s, w * s, h * s], fill=(244, 236, 220, 255))
        for k, ln in enumerate(headline):
            _text(d, (w / 2 * s, (545 + k * 74) * s), ln, fs("Bold", 76 * s), (150, 34, 28) if k == len(headline) - 1 else (30, 22, 14), "mm")
        _text(d, ((w - 30) * s, 150 * s), issue, inter("Bold", 26 * s), (60, 46, 34), "rm")
    return _ss(("mag", headline, kicker, issue), w, h, fn)


def token_coin(label="FTT", r=150, col=((150, 220, 236), (40, 120, 150))):
    """Generic exchange token coin: gradient disc with a text label (no logo)."""
    w = h = 2 * r + 8

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        g = grad((int(2 * R), int(2 * R)), *col)
        m = Image.new("L", g.size); ImageDraw.Draw(m).ellipse([0, 0, g.width - 1, g.height - 1], fill=255); g.putalpha(m)
        img.alpha_composite(g, (int(c[0] - R), int(c[1] - R)))
        d.ellipse([c[0] - R * .86, c[1] - R * .86, c[0] + R * .86, c[1] + R * .86], outline=(20, 70, 90, 255), width=int(5 * s))
        _text(d, c, label, inter("Black", int(r * .62 * s)), (16, 50, 66), "mm")
    return _ss(("token", label, r, col), w, h, fn)


def post_card(lines, name="Сэм", handle="@founder", date="7 НОЯБРЯ 2022"):
    """Generic social-media post card (no platform logo)."""
    w, h = 860, 430

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, (w - 1) * s, (h - 1) * s], 34 * s, fill=(24, 22, 22, 255), outline=(90, 80, 70, 255), width=3 * s)
        d.ellipse([40 * s, 40 * s, 130 * s, 130 * s], fill=(110, 86, 60, 255))
        for k in range(7):
            a = math.radians(-180 + k * 30)
            d.ellipse([(85 + 40 * math.cos(a) - 16) * s, (70 + 30 * math.sin(a) - 16) * s, (85 + 40 * math.cos(a) + 16) * s, (70 + 30 * math.sin(a) + 16) * s], fill=(60, 44, 30, 255))
        _text(d, (155 * s, 62 * s), name, inter("Bold", 40 * s), (240, 232, 220), "lm")
        _text(d, (155 * s, 108 * s), handle, inter("Regular", 30 * s), (150, 140, 128), "lm")
        for k, ln in enumerate(lines):
            _text(d, (50 * s, (205 + k * 72) * s), ln, inter("Medium", 54 * s), (246, 240, 230), "lm")
        _text(d, (50 * s, 380 * s), date, inter("Regular", 28 * s), (150, 140, 128), "lm")
    return _ss(("post", tuple(lines), name, handle, date), w, h, fn)


# ================================================================= story15 props (Weimar hyperinflation 1923)
def mark_note(denom="1 000 000", unit="МАРОК", year="1923", col=(206, 196, 168), ink=(70, 50, 36), top="БАНКНОТА", seed=1, mono="M"):
    """Generic 1920s-style banknote (invented design, no real-note copy)."""
    w, h = 640, 330

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, col, seed, .14)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rounded_rectangle([0, 0, W2 - 1, H2 - 1], 8 * s, fill=255)
        p.putalpha(m); img.alpha_composite(p)
        ik = ink + (255,); lt = ink + (90,)
        d.rectangle([14 * s, 14 * s, W2 - 14 * s, H2 - 14 * s], outline=ik, width=3 * s)
        d.rectangle([24 * s, 24 * s, W2 - 24 * s, H2 - 24 * s], outline=lt, width=1 * s)
        for k in range(0, w - 60, 14):  # border hatching
            d.line([((30 + k) * s, 18 * s), ((36 + k) * s, 22 * s)], fill=lt, width=1 * s)
            d.line([((30 + k) * s, H2 - 18 * s), ((36 + k) * s, H2 - 22 * s)], fill=lt, width=1 * s)
        cx, cy = 128 * s, H2 / 2  # rosette (guilloche)
        for k in range(18):
            a = k * math.pi / 18
            d.ellipse([cx - 78 * s * abs(math.cos(a)) - 14 * s, cy - 78 * s * abs(math.sin(a)) - 14 * s,
                       cx + 78 * s * abs(math.cos(a)) + 14 * s, cy + 78 * s * abs(math.sin(a)) + 14 * s], outline=lt, width=1 * s)
        d.ellipse([cx - 46 * s, cy - 46 * s, cx + 46 * s, cy + 46 * s], outline=ik, width=2 * s)
        _text(d, (cx, cy), mono, fs("Bold", 60 * s), ink, "mm")
        rx = (240 + (w - 260) / 2) * s
        _text(d, (rx, 62 * s), top, inter("Black", 24 * s), ink, "mm")
        fz = 76 if len(denom) <= 9 else (60 if len(denom) <= 13 else 46)
        _text(d, (rx, 160 * s), denom, fs("Bold", fz * s), ink, "mm")
        _text(d, (rx, 228 * s), unit, inter("Black", 34 * s), ink, "mm")
        _text(d, (W2 - 44 * s, H2 - 44 * s), year, inter("Medium", 22 * s), ink, "rm")
        rng = random.Random(seed)
        _text(d, (250 * s, H2 - 44 * s), f"№ {rng.randint(100000, 999999)}", inter("Medium", 20 * s), (150, 40, 30), "lm")
    return _ss(("marknote", denom, unit, year, col, ink, top, seed, mono), w, h, fn)


def loaf():
    w, h = 460, 250

    def fn(img, d, s):
        g = grad((w * s, h * s), (214, 150, 76), (130, 72, 30))
        m = Image.new("L", g.size); md = ImageDraw.Draw(m)
        md.rounded_rectangle([10 * s, 40 * s, (w - 10) * s, (h - 14) * s], 110 * s, fill=255)
        md.ellipse([30 * s, 10 * s, (w - 30) * s, 190 * s], fill=255)
        g.putalpha(m.filter(ImageFilter.GaussianBlur(2 * s))); img.alpha_composite(g)
        hl = Image.new("L", g.size); ImageDraw.Draw(hl).ellipse([80 * s, 28 * s, (w - 80) * s, 110 * s], fill=90)
        hi = Image.new("RGBA", g.size, (255, 220, 160, 0)); hi.putalpha(hl.filter(ImageFilter.GaussianBlur(20 * s))); img.alpha_composite(hi)
        for k in range(5):  # scores
            x = (110 + k * 62) * s
            d.line([(x - 26 * s, 120 * s), (x + 26 * s, 50 * s)], fill=(96, 50, 20, 255), width=8 * s)
            d.line([(x - 22 * s, 116 * s), (x + 22 * s, 56 * s)], fill=(240, 196, 120, 255), width=3 * s)
    return _ss(("loaf",), w, h, fn)


def printing_press(phase=0):
    """Rotary press: frame, two spinning rollers, a sheet of notes coming out. phase 0..11."""
    w, h = 620, 520
    phase = int(phase) % 12

    def fn(img, d, s):
        body = (58, 52, 48, 255); edge = (130, 116, 96, 255); gold = (214, 160, 70, 255)
        d.rounded_rectangle([40 * s, 120 * s, 580 * s, 440 * s], 24 * s, fill=body, outline=edge, width=4 * s)
        d.rectangle([80 * s, 440 * s, 140 * s, 500 * s], fill=body); d.rectangle([480 * s, 440 * s, 540 * s, 500 * s], fill=body)
        d.rectangle([60 * s, 494 * s, 560 * s, 512 * s], fill=(40, 36, 32, 255))
        for cx, cy, r in ((220, 250, 92), (400, 250, 92)):
            d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=(90, 82, 74, 255), outline=gold, width=5 * s)
            for k in range(6):
                a = math.radians(phase * 5 * (1 if cx < 300 else -1) + k * 60)
                d.line([(cx * s, cy * s), ((cx + (r - 10) * math.cos(a)) * s, (cy + (r - 10) * math.sin(a)) * s)], fill=edge, width=6 * s)
            d.ellipse([(cx - 18) * s, (cy - 18) * s, (cx + 18) * s, (cy + 18) * s], fill=gold)
        # gear on top
        gx, gy, gr = 310, 90, 56
        for k in range(12):
            a = math.radians(phase * 10 + k * 30)
            d.polygon([((gx + gr * math.cos(a - .12)) * s, (gy + gr * math.sin(a - .12)) * s),
                       ((gx + (gr + 16) * math.cos(a - .08)) * s, (gy + (gr + 16) * math.sin(a - .08)) * s),
                       ((gx + (gr + 16) * math.cos(a + .08)) * s, (gy + (gr + 16) * math.sin(a + .08)) * s),
                       ((gx + gr * math.cos(a + .12)) * s, (gy + gr * math.sin(a + .12)) * s)], fill=edge)
        d.ellipse([(gx - gr) * s, (gy - gr) * s, (gx + gr) * s, (gy + gr) * s], fill=(96, 86, 76, 255), outline=edge, width=3 * s)
        d.ellipse([(gx - 14) * s, (gy - 14) * s, (gx + 14) * s, (gy + 14) * s], fill=gold)
        d.rectangle([150 * s, 360 * s, 470 * s, 400 * s], fill=(30, 26, 24, 255))  # output slot
    return _ss(("press", phase), w, h, fn)


def money_bundle(col=(206, 196, 168), ink=(70, 50, 36), band="1 000 000", unit="МАРОК", year="1923", mono="M"):
    """A tied bundle of banknotes seen at an angle."""
    w, h = 380, 230

    def fn(img, d, s):
        for k in range(9, -1, -1):
            y = (60 + k * 12) * s; x = (10 + k * 2) * s
            c = tuple(max(0, int(v * (.78 + .02 * (9 - k)))) for v in col) + (255,)
            d.rounded_rectangle([x, y, x + 340 * s, y + 110 * s], 6 * s, fill=c, outline=ink + (160,), width=2 * s)
        top = mark_note(band, unit, year, col, ink, seed=3, mono=mono).resize((340 * s, 176 * s), Image.LANCZOS)
        img.alpha_composite(top.crop((0, 0, 340 * s, 110 * s)), (10 * s, 40 * s))
        d.rectangle([64 * s, 30 * s, 98 * s, 226 * s], fill=(236, 226, 196, 255), outline=(150, 120, 80, 255), width=2 * s)
    return _ss(("bundle", col, ink, band, unit, year, mono), w, h, fn)


def money_sack(label="МАРКИ"):
    w, h = 400, 460

    def fn(img, d, s):
        sack = (176, 146, 100, 255); dark = (120, 94, 60, 255)
        for k, (x, r) in enumerate(((120, -18), (200, 6), (270, 22))):  # notes sticking out
            n = mark_note("1 000 000", "МАРОК", "1923", seed=k + 5).resize((200 * s, 103 * s), Image.LANCZOS).rotate(80 + r, Image.BICUBIC, expand=True)
            img.alpha_composite(n, (int((x - n.width / s / 2) * s), 0))
        d.polygon([(140 * s, 140 * s), (260 * s, 140 * s), (300 * s, 200 * s), (100 * s, 200 * s)], fill=sack)
        d.ellipse([30 * s, 170 * s, 370 * s, 450 * s], fill=sack, outline=dark, width=4 * s)
        d.rounded_rectangle([118 * s, 150 * s, 282 * s, 186 * s], 16 * s, fill=dark)
        _text(d, (200 * s, 330 * s), label, inter("Black", 52 * s), (90, 64, 34), "mm")
    return _ss(("sack", label), w, h, fn)


def stove():
    """Cast-iron kitchen stove with an open fire door (fire drawn by the scene)."""
    w, h = 520, 600

    def fn(img, d, s):
        iron = (46, 42, 40, 255); edge = (110, 100, 90, 255); brass = (200, 150, 70, 255)
        d.rectangle([220 * s, 0, 290 * s, 120 * s], fill=iron, outline=edge, width=3 * s)  # pipe
        d.rounded_rectangle([30 * s, 110 * s, 490 * s, 160 * s], 10 * s, fill=(60, 56, 52, 255), outline=edge, width=3 * s)
        d.rounded_rectangle([50 * s, 150 * s, 470 * s, 540 * s], 18 * s, fill=iron, outline=edge, width=4 * s)
        d.rounded_rectangle([110 * s, 220 * s, 410 * s, 420 * s], 16 * s, fill=(20, 12, 8, 255), outline=brass, width=5 * s)  # open door
        for x in range(150, 400, 40):
            d.line([(x * s, 470 * s), ((x + 20) * s, 470 * s)], fill=edge, width=6 * s)
        d.rectangle([70 * s, 540 * s, 120 * s, 590 * s], fill=iron); d.rectangle([400 * s, 540 * s, 450 * s, 590 * s], fill=iron)
    return _ss(("stove",), w, h, fn)


def icon_house(sz=200, col=(236, 196, 116)):
    def fn(img, d, s):
        c = col + (255,); lw = int(10 * s * sz / 200); k = sz / 200 * s
        d.polygon([(20 * k, 100 * k), (100 * k, 26 * k), (180 * k, 100 * k)], outline=c, width=lw)
        d.rectangle([40 * k, 100 * k, 160 * k, 184 * k], outline=c, width=lw)
        d.rectangle([84 * k, 128 * k, 116 * k, 184 * k], fill=c)
    return _ss(("ihouse", sz, col), sz, sz, fn)


def icon_factory(sz=200, col=(236, 196, 116)):
    def fn(img, d, s):
        c = col + (255,); lw = int(10 * s * sz / 200); k = sz / 200 * s
        d.rectangle([140 * k, 30 * k, 166 * k, 110 * k], fill=c)
        d.polygon([(20 * k, 184 * k), (20 * k, 100 * k), (66 * k, 130 * k), (66 * k, 100 * k), (112 * k, 130 * k), (112 * k, 100 * k),
                   (180 * k, 100 * k), (180 * k, 184 * k)], outline=c, width=lw)
        for x in (42, 88, 134):
            d.rectangle([x * k, 148 * k, (x + 18) * k, 166 * k], fill=c)
    return _ss(("ifactory", sz, col), sz, sz, fn)


def icon_field(sz=200, col=(236, 196, 116)):
    def fn(img, d, s):
        c = col + (255,); lw = int(9 * s * sz / 200); k = sz / 200 * s
        d.polygon([(10 * k, 180 * k), (70 * k, 90 * k), (130 * k, 90 * k), (190 * k, 180 * k)], outline=c, width=lw)
        for j in range(1, 4):
            x0 = 70 + j * 15; x1 = 10 + j * 45
            d.line([(x0 * k, 90 * k), (x1 * k, 180 * k)], fill=c, width=lw // 2)
        d.ellipse([130 * k, 20 * k, 176 * k, 66 * k], outline=c, width=lw)
    return _ss(("ifield", sz, col), sz, sz, fn)


# ================================================================= story16 props (Buffett & Berkshire 1964)
def stock_cert(company=("ТЕКСТИЛЬНАЯ", "КОМПАНИЯ"), shares="100", year="1962", seed=2, col=(226, 218, 190), ink=(40, 70, 60), line=None):
    """Generic vintage share certificate (invented design, no real certificate copy)."""
    w, h = 720, 460

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, col, seed, .16)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rectangle([0, 0, W2 - 1, H2 - 1], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        ik = ink + (255,); lt = ink + (80,)
        d.rectangle([14 * s, 14 * s, W2 - 14 * s, H2 - 14 * s], outline=ik, width=4 * s)
        d.rectangle([30 * s, 30 * s, W2 - 30 * s, H2 - 30 * s], outline=ik, width=1 * s)
        for k in range(0, w - 70, 12):  # guilloche border waves
            d.arc([(34 + k) * s, 18 * s, (46 + k) * s, 28 * s], 0, 180, fill=lt, width=1 * s)
            d.arc([(34 + k) * s, H2 - 28 * s, (46 + k) * s, H2 - 18 * s], 180, 360, fill=lt, width=1 * s)
        for cx in (90, w - 90):  # corner rosettes
            for k in range(14):
                a = k * math.pi / 14
                d.ellipse([(cx - 44 * abs(math.cos(a)) - 8) * s, (110 - 44 * abs(math.sin(a)) - 8) * s,
                           (cx + 44 * abs(math.cos(a)) + 8) * s, (110 + 44 * abs(math.sin(a)) + 8) * s], outline=lt, width=1 * s)
            _text(d, (cx * s, 110 * s), shares, fs("Bold", 26 * s), ink, "mm")
        _text(d, (w / 2 * s, 72 * s), "АКЦИЯ", inter("Black", 30 * s), ink, "mm")
        for k, ln in enumerate(company):
            _text(d, (w / 2 * s, (160 + k * 58) * s), ln, fs("Bold", 50 * s), ink, "mm")
        _text(d, (w / 2 * s, 300 * s), line or f"{shares} ОБЫКНОВЕННЫХ АКЦИЙ", inter("Medium", 26 * s), ink, "mm")
        d.line([(120 * s, 380 * s), (300 * s, 380 * s)], fill=ik, width=2 * s)
        d.line([(w - 300) * s, 380 * s, (w - 120) * s, 380 * s], fill=ik, width=2 * s)
        _text(d, (210 * s, 400 * s), "ПРЕЗИДЕНТ", inter("Regular", 18 * s), ink, "mm")
        _text(d, ((w - 210) * s, 400 * s), "СЕКРЕТАРЬ", inter("Regular", 18 * s), ink, "mm")
        cx, cy = w / 2 * s, 385 * s  # seal
        d.ellipse([cx - 44 * s, cy - 44 * s, cx + 44 * s, cy + 44 * s], fill=(176, 40, 32, 230))
        d.ellipse([cx - 34 * s, cy - 34 * s, cx + 34 * s, cy + 34 * s], outline=(240, 200, 180, 255), width=2 * s)
        _text(d, (cx, cy), year, inter("Black", 22 * s), (250, 230, 220), "mm")
    return _ss(("cert", company, shares, year, seed, col, ink, line), w, h, fn)


def typed_letter(lines, date="6 МАЯ 1964", head="ПРЕДЛОЖЕНИЕ АКЦИОНЕРАМ", hl=-1, seed=6):
    """Typewritten letter on yellowish paper; line `hl` is drawn larger in red ink."""
    w, h = 640, 520

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (238, 230, 206), seed, .18)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).polygon([(0, 0), (W2, 4 * s), (W2 - 2 * s, H2), (4 * s, H2 - 2 * s)], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        ink = (44, 38, 34)
        mono = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf", 30 * s)
        _text(d, ((w - 50) * s, 60 * s), date, ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeMono.ttf", 24 * s), ink, "rm")
        _text(d, (50 * s, 120 * s), head, mono, ink, "lm")
        d.line([(50 * s, 146 * s), ((w - 50) * s, 146 * s)], fill=ink + (200,), width=2 * s)
        y = 200
        for k, ln in enumerate(lines):
            if k == hl:
                _text(d, (w / 2 * s, (y + 14) * s), ln, fs("Bold", 70 * s), (170, 34, 26), "mm"); y += 96
            else:
                _text(d, (50 * s, y * s), ln, mono, ink, "lm"); y += 52
    return _ss(("letter", tuple(lines), date, head, hl, seed), w, h, fn)


def anchor(col=(150, 140, 128)):
    """Ship anchor with a short chain stub (rope eye at top)."""
    w, h = 360, 460

    def fn(img, d, s):
        c = col + (255,); dk = tuple(int(v * .6) for v in col) + (255,)
        cx = w / 2
        d.ellipse([(cx - 34) * s, 20 * s, (cx + 34) * s, 88 * s], outline=c, width=14 * s)          # ring
        d.rounded_rectangle([(cx - 16) * s, 80 * s, (cx + 16) * s, 400 * s], 10 * s, fill=c)        # shank
        d.rounded_rectangle([(cx - 110) * s, 130 * s, (cx + 110) * s, 160 * s], 12 * s, fill=c)     # stock
        d.arc([(cx - 150) * s, 160 * s, (cx + 150) * s, 420 * s], 20, 160, fill=c, width=24 * s)   # arms
        for sx in (-1, 1):  # flukes
            x = cx + sx * 141; y = 335
            d.polygon([(x * s, (y - 56) * s), ((x + sx * 34) * s, (y + 8) * s), ((x - sx * 30) * s, (y + 2) * s)], fill=c)
        d.ellipse([(cx - 24) * s, 390 * s, (cx + 24) * s, 438 * s], fill=c)
        d.line([((cx - 6) * s, 100 * s), ((cx - 6) * s, 390 * s)], fill=dk, width=3 * s)
    return _ss(("anchor", col), w, h, fn)


def umbrella(col=((255, 226, 150), (196, 132, 40))):
    """Open umbrella — a symbol of insurance."""
    w, h = 460, 460

    def fn(img, d, s):
        g = grad((w * s, 240 * s), *col); m = Image.new("L", g.size); md = ImageDraw.Draw(m)
        md.pieslice([20 * s, 30 * s, (w - 20) * s, 420 * s], 180, 360, fill=255)
        for k in range(4):  # scalloped hem
            x0 = 20 + k * (w - 40) / 4
            md.ellipse([x0 * s, 200 * s, (x0 + (w - 40) / 4) * s, 260 * s], fill=0)
        g.putalpha(m); img.alpha_composite(g, (0, 0))
        for k in range(1, 4):
            x = 20 + k * (w - 40) / 4
            d.line([(w / 2 * s, 32 * s), (x * s, 228 * s)], fill=(140, 90, 26, 200), width=3 * s)
        d.line([(w / 2 * s, 10 * s), (w / 2 * s, 410 * s)], fill=(90, 70, 50, 255), width=10 * s)
        d.arc([(w / 2 - 50) * s, 370 * s, (w / 2 + 10) * s, 440 * s], 0, 180, fill=(90, 70, 50, 255), width=10 * s)
    return _ss(("umbrella", col), w, h, fn)


def name_plate(name="С. СТЭНТОН", role="ПРЕЗИДЕНТ"):
    """Brass desk name plate."""
    w, h = 620, 210

    def fn(img, d, s):
        d.polygon([(30 * s, 190 * s), (590 * s, 190 * s), (560 * s, 20 * s), (60 * s, 20 * s)], fill=(60, 40, 24, 255))
        g = grad((480 * s, 130 * s), (255, 226, 150), (176, 116, 40)); m = Image.new("L", g.size)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 10 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (70 * s, 40 * s))
        _text(d, (310 * s, 92 * s), name, fs("Bold", 58 * s), (70, 44, 14), "mm")
        _text(d, (310 * s, 146 * s), role, inter("Bold", 24 * s), (90, 60, 20), "mm")
    return _ss(("nameplate", name, role), w, h, fn)


def silver_coin(label="12½¢", r=150, col=((240, 240, 236), (130, 130, 140)), ink=(40, 44, 54)):
    """Plain silver coin with a reeded rim and a text label (no real coin design)."""
    w = h = 2 * r + 8

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        g = grad((int(2 * R), int(2 * R)), *col)
        m = Image.new("L", g.size); ImageDraw.Draw(m).ellipse([0, 0, g.width - 1, g.height - 1], fill=255); g.putalpha(m)
        img.alpha_composite(g, (int(c[0] - R), int(c[1] - R)))
        for k in range(120):
            a = k * math.pi / 60
            d.line([(c[0] + R * .93 * math.cos(a), c[1] + R * .93 * math.sin(a)), (c[0] + R * .995 * math.cos(a), c[1] + R * .995 * math.sin(a))], fill=ink + (90,), width=s)
        d.ellipse([c[0] - R * .84, c[1] - R * .84, c[0] + R * .84, c[1] + R * .84], outline=ink + (200,), width=int(4 * s))
        _text(d, c, label, fs("Bold", int(r * .5 * s)), ink, "mm")
    return _ss(("scoin", label, r, col, ink), w, h, fn)


# ================================================================= story17 props (Panic of 1907)
def bank_facade(label="ТРАСТ", sub="НЬЮ-ЙОРК", closed=0.0, col=(226, 214, 186)):
    """Classical bank front: pediment with a label, four columns, double doors (closed=1 → shut with bars)."""
    w, h = 560, 520

    def fn(img, d, s):
        c = col + (255,); dk = tuple(int(v * .55) for v in col) + (255,); sh = tuple(int(v * .78) for v in col) + (255,)
        d.polygon([(30 * s, 150 * s), (w / 2 * s, 30 * s), ((w - 30) * s, 150 * s)], fill=c)
        d.polygon([(70 * s, 138 * s), (w / 2 * s, 56 * s), ((w - 70) * s, 138 * s)], fill=sh)
        d.rectangle([30 * s, 150 * s, (w - 30) * s, 196 * s], fill=c)
        _text(d, (w / 2 * s, 174 * s), label, inter("Black", 30 * s), dk[:3], "mm")
        _text(d, (w / 2 * s, 112 * s), sub, inter("Bold", 18 * s), dk[:3], "mm")
        for k in range(4):
            x = 70 + k * (w - 140) / 3
            d.rectangle([(x - 22) * s, 196 * s, (x + 22) * s, 440 * s], fill=c)
            for f in (-11, 0, 11):
                d.line([((x + f) * s, 206 * s), ((x + f) * s, 430 * s)], fill=sh, width=2 * s)
            d.rectangle([(x - 28) * s, 196 * s, (x + 28) * s, 210 * s], fill=c)
        dx0, dx1 = w / 2 - 70, w / 2 + 70
        d.rectangle([dx0 * s, 290 * s, dx1 * s, 440 * s], fill=(40, 30, 22, 255))
        op = 1 - closed
        if op > 0:
            d.rectangle([(w / 2 - 66 * op) * s, 294 * s, (w / 2 + 66 * op) * s, 440 * s], fill=(255, 214, 130, int(200 * op)))
        if closed > .5:
            for k in range(7):
                x = dx0 + 10 + k * 20
                d.line([(x * s, 290 * s), (x * s, 440 * s)], fill=(150, 150, 156, 255), width=6 * s)
        d.rectangle([10 * s, 440 * s, (w - 10) * s, 470 * s], fill=c)
        d.rectangle([0, 470 * s, w * s, 500 * s], fill=sh)
    return _ss(("bankf", label, sub, round(closed, 2), col), w, h, fn)


def queue_crowd(n=9, seed=4, col=(104, 88, 72), w=980, hats=True):
    """Row of 1900s silhouettes (bowlers, top hats, long coats) standing in line."""
    h = 300

    def fn(img, d, s):
        rng = random.Random(seed)
        for k in range(n):
            x = 50 + k * (w - 100) / max(1, n - 1) + rng.uniform(-14, 14)
            hh = rng.uniform(230, 270); top = h - hh
            sh = tuple(min(255, v + rng.randint(-8, 14)) for v in col) + (255,)
            d.polygon([((x - 34) * s, h * s), ((x - 26) * s, (top + 70) * s), ((x + 26) * s, (top + 70) * s), ((x + 34) * s, h * s)], fill=sh)
            d.ellipse([(x - 18) * s, (top + 30) * s, (x + 18) * s, (top + 72) * s], fill=sh)
            if not hats:
                rng.random()
            elif rng.random() < .5:
                d.rectangle([(x - 14) * s, (top - 4) * s, (x + 14) * s, (top + 38) * s], fill=sh)
            else:
                d.chord([(x - 17) * s, (top + 14) * s, (x + 17) * s, (top + 54) * s], 180, 360, fill=sh)
            if hats: d.rectangle([(x - 26) * s, (top + 36) * s, (x + 26) * s, (top + 40) * s], fill=sh)
    return _ss(("queue", n, seed, col, w, hats), w, h, fn)


def old_key(col=((255, 230, 160), (190, 126, 40))):
    """Ornate skeleton key, horizontal."""
    w, h = 560, 220

    def fn(img, d, s):
        g = grad((w * s, h * s), *col); m = Image.new("L", g.size); md = ImageDraw.Draw(m)
        md.ellipse([10 * s, 30 * s, 170 * s, 190 * s], fill=255); md.ellipse([52 * s, 72 * s, 128 * s, 148 * s], fill=0)
        for a in range(0, 360, 45):
            x = 90 + 82 * math.cos(math.radians(a)); y = 110 + 82 * math.sin(math.radians(a))
            md.ellipse([(x - 12) * s, (y - 12) * s, (x + 12) * s, (y + 12) * s], fill=255)
        md.ellipse([66 * s, 86 * s, 114 * s, 134 * s], fill=0)
        md.rectangle([168 * s, 96 * s, 500 * s, 124 * s], fill=255)
        md.rectangle([180 * s, 86 * s, 200 * s, 134 * s], fill=255)
        md.rectangle([420 * s, 124 * s, 450 * s, 190 * s], fill=255); md.rectangle([466 * s, 124 * s, 500 * s, 172 * s], fill=255)
        md.rectangle([450 * s, 150 * s, 466 * s, 172 * s], fill=255)
        g.putalpha(m); img.alpha_composite(g)
    return _ss(("okey", col), w, h, fn)


def library_door(shut=1.0, seed=5):
    """Wood-panelled library wall: bookshelves left and right, tall double door in the middle."""
    w, h = 900, 620

    def fn(img, d, s):
        rng = random.Random(seed)
        d.rectangle([0, 0, w * s, h * s], fill=(46, 30, 20, 255))
        for x0 in (20, w - 300):
            d.rectangle([x0 * s, 20 * s, (x0 + 280) * s, (h - 20) * s], fill=(70, 46, 28, 255))
            for r in range(5):
                y1 = 40 + r * 112; y0 = y1 + 96
                d.rectangle([(x0 + 10) * s, (y0 + 2) * s, (x0 + 270) * s, (y0 + 12) * s], fill=(96, 64, 38, 255))
                x = x0 + 14
                while x < x0 + 262:
                    bw = rng.randint(14, 26); bh = rng.randint(70, 94)
                    if x + bw > x0 + 266: break
                    c = rng.choice([(120, 40, 32), (40, 70, 52), (150, 110, 50), (60, 50, 90), (110, 80, 50), (170, 140, 90)])
                    d.rectangle([x * s, (y0 - bh) * s, (x + bw - 2) * s, y0 * s], fill=c + (255,))
                    d.line([(x + 3) * s, (y0 - bh + 10) * s, (x + bw - 5) * s, (y0 - bh + 10) * s], fill=(230, 190, 110, 200), width=s)
                    x += bw
        dx0, dx1, dy0 = 330, w - 330, 70
        d.rectangle([(dx0 - 16) * s, (dy0 - 16) * s, (dx1 + 16) * s, h * s], fill=(110, 76, 44, 255))
        gap = 60 * (1 - shut)
        d.rectangle([dx0 * s, dy0 * s, dx1 * s, h * s], fill=(255, 210, 130, 255))
        for side in (0, 1):
            xa = dx0 if side == 0 else w / 2 + gap / 2
            xb = w / 2 - gap / 2 if side == 0 else dx1
            d.rectangle([xa * s, dy0 * s, xb * s, h * s], fill=(84, 52, 30, 255))
            for py in (dy0 + 30, dy0 + 280):
                d.rectangle([(xa + 22) * s, py * s, (xb - 22) * s, (py + 220) * s], outline=(130, 90, 54, 255), width=4 * s)
        d.ellipse([(w / 2 - 34) * s, 400 * s, (w / 2 - 14) * s, 420 * s], fill=(240, 200, 120, 255))
        d.ellipse([(w / 2 + 14) * s, 400 * s, (w / 2 + 34) * s, 420 * s], fill=(240, 200, 120, 255))
    return _ss(("libdoor", round(shut, 2), seed), w, h, fn)


def clock_face(hh=4, mm=45, r=170, sweep=0.0):
    """Antique clock face with Roman-free numerals; `sweep` (0..1) paints a gold sector of 15 minutes from 12."""
    w = h = 2 * r + 20

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        d.ellipse([c[0] - R, c[1] - R, c[0] + R, c[1] + R], fill=(236, 226, 200, 255), outline=(190, 140, 60, 255), width=14 * s)
        if sweep > 0:
            d.pieslice([c[0] - R * .86, c[1] - R * .86, c[0] + R * .86, c[1] + R * .86], -90, -90 + 90 * sweep, fill=(240, 190, 90, 200))
        for k in range(60):
            a = math.radians(k * 6 - 90); L = .12 if k % 5 == 0 else .05
            d.line([(c[0] + R * .9 * math.cos(a), c[1] + R * .9 * math.sin(a)), (c[0] + R * (.9 - L) * math.cos(a), c[1] + R * (.9 - L) * math.sin(a))],
                   fill=(50, 40, 30, 255), width=(4 if k % 5 == 0 else 2) * s)
        for k in range(1, 13):
            a = math.radians(k * 30 - 90)
            _text(d, (c[0] + R * .66 * math.cos(a), c[1] + R * .66 * math.sin(a)), str(k), fs("Bold", int(r * .2 * s)), (50, 40, 30), "mm")
        ah = math.radians((hh % 12 + mm / 60) * 30 - 90); am = math.radians(mm * 6 - 90)
        d.line([c, (c[0] + R * .45 * math.cos(ah), c[1] + R * .45 * math.sin(ah))], fill=(30, 22, 16, 255), width=12 * s)
        d.line([c, (c[0] + R * .74 * math.cos(am), c[1] + R * .74 * math.sin(am))], fill=(30, 22, 16, 255), width=7 * s)
        d.ellipse([c[0] - 12 * s, c[1] - 12 * s, c[0] + 12 * s, c[1] + 12 * s], fill=(176, 40, 32, 255))
    return _ss(("clock", hh, mm, r, round(sweep, 2)), w, h, fn)


def crown(col=((255, 228, 150), (196, 136, 44))):
    """Generic heraldic crown (no real regalia)."""
    w, h = 360, 260

    def fn(img, d, s):
        pts = [(20, 230), (20, 80), (95, 150), (180, 40), (265, 150), (340, 80), (340, 230)]
        g = grad((w * s, h * s), *col); m = Image.new("L", g.size)
        ImageDraw.Draw(m).polygon([(x * s, y * s) for x, y in pts], fill=255); g.putalpha(m); img.alpha_composite(g)
        d.rectangle([20 * s, 205 * s, 340 * s, 245 * s], fill=(176, 120, 36, 255))
        for cx, cy, r in [(20, 74, 16), (180, 34, 18), (340, 74, 16)]:
            d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=(255, 240, 200, 255))
        for k, cx in enumerate((80, 180, 280)):
            c = [(196, 40, 40), (40, 90, 170), (196, 40, 40)][k]
            d.ellipse([(cx - 16) * s, 210 * s, (cx + 16) * s, 240 * s], fill=c + (255,))
    return _ss(("crown",), w, h, fn)


# ----------------------------------------------------------------- story19 (Kodak)
def cassette(label="ЗАПИСЬ", col=(36, 34, 38)):
    """Generic compact audio cassette (no brand)."""
    w, h = 420, 270

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 18 * s, fill=col + (255,), outline=(90, 86, 92, 255), width=3 * s)
        d.rounded_rectangle([34 * s, 26 * s, (w - 34) * s, 170 * s], 10 * s, fill=(232, 222, 196, 255))
        d.rectangle([34 * s, 26 * s, (w - 34) * s, 62 * s], fill=(196, 52, 40, 255))
        _text(d, (w / 2 * s, 44 * s), label, inter("Black", 24 * s), (255, 240, 226), "mm")
        d.rounded_rectangle([110 * s, 84 * s, (w - 110) * s, 150 * s], 30 * s, fill=(40, 36, 34, 255))
        for cx in (150, w - 150):
            d.ellipse([(cx - 24) * s, 93 * s, (cx + 24) * s, 141 * s], fill=(120, 84, 50, 255))
            d.ellipse([(cx - 11) * s, 106 * s, (cx + 11) * s, 128 * s], fill=(236, 230, 214, 255))
            for k in range(6):
                a = k * math.pi / 3
                d.line([(cx * s, 117 * s), ((cx + 9 * math.cos(a)) * s, (117 + 9 * math.sin(a)) * s)], fill=(60, 50, 40, 255), width=2 * s)
        d.polygon([(90 * s, h * s), (120 * s, 200 * s), ((w - 120) * s, 200 * s), ((w - 90) * s, h * s)], fill=(60, 58, 64, 255))
        for cx in (80, w - 80):
            d.ellipse([(cx - 9) * s, 226 * s, (cx + 9) * s, 244 * s], fill=(20, 18, 20, 255))
    return _ss(("cassette", label, col), w, h, fn)


def proto_camera(rec=0.0):
    """1975-style toaster-sized prototype: grey box, side lens, cassette deck, panel lamps. `rec` lights the REC lamp."""
    w, h = 640, 430

    def fn(img, d, s):
        g = grad((520 * s, 330 * s), (176, 172, 164), (104, 100, 96)); m = Image.new("L", g.size)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 26 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (110 * s, 70 * s))
        d.rounded_rectangle([110 * s, 70 * s, 630 * s, 400 * s], 26 * s, outline=(60, 58, 56, 255), width=4 * s)
        # lens barrel on the left
        d.rectangle([20 * s, 170 * s, 120 * s, 300 * s], fill=(44, 42, 44, 255))
        for k, r in enumerate((70, 56, 40)):
            c = [(30, 30, 34), (64, 70, 88), (20, 26, 40)][k]
            d.ellipse([(30 - r * .45) * s, (235 - r) * s, (30 + r * .45) * s, (235 + r) * s], fill=c + (255,))
        d.ellipse([18 * s, 205 * s, 30 * s, 230 * s], fill=(200, 210, 240, 200))
        # cassette window
        d.rounded_rectangle([200 * s, 110 * s, 560 * s, 260 * s], 12 * s, fill=(30, 28, 30, 255), outline=(40, 38, 40, 255), width=3 * s)
        for cx in (300, 460):
            d.ellipse([(cx - 32) * s, 153 * s, (cx + 32) * s, 217 * s], fill=(120, 84, 50, 255))
            d.ellipse([(cx - 12) * s, 173 * s, (cx + 12) * s, 197 * s], fill=(230, 224, 208, 255))
        d.rectangle([300 * s, 200 * s, 460 * s, 210 * s], fill=(90, 62, 40, 255))
        # panel: lamps, switches, label strip
        for k in range(5):
            x = 210 + k * 40
            d.ellipse([x * s, 300 * s, (x + 22) * s, 322 * s], fill=(70, 66, 60, 255) if k else ((240, 60, 40, 255) if rec > .5 else (90, 40, 34, 255)))
        if rec > .5:
            gl = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse([200 * s, 290 * s, 242 * s, 332 * s], fill=(255, 80, 50, 140))
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10 * s)))
        for k in range(3):
            x = 450 + k * 50
            d.rectangle([x * s, 296 * s, (x + 20) * s, 330 * s], fill=(40, 38, 36, 255))
            d.rectangle([(x + 4) * s, 300 * s, (x + 16) * s, 312 * s], fill=(210, 206, 196, 255))
        d.rectangle([200 * s, 350 * s, 560 * s, 376 * s], fill=(226, 218, 196, 255))
        _text(d, (380 * s, 363 * s), "ПРОТОТИП  ·  1975", inter("Bold", 18 * s), (60, 50, 40), "mm")
        # carry handle
        d.rounded_rectangle([300 * s, 20 * s, 460 * s, 76 * s], 20 * s, outline=(70, 68, 66, 255), width=12 * s)
    return _ss(("protocam", rec > .5), w, h, fn)


def film_roll(col=((255, 222, 120), (214, 150, 40)), label="ПЛЁНКА", ext=0.0):
    """Generic 35mm film canister (gold), optional film leader pulled out by `ext` (0..1)."""
    w, h = 560, 360

    def fn(img, d, s):
        cw, ch = 210, 300; x0, y0 = 20, 30
        g = grad((cw * s, ch * s), *col); m = Image.new("L", g.size)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 24 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (x0 * s, y0 * s))
        d.rectangle([(x0 + 10) * s, (y0 - 14) * s, (x0 + cw - 10) * s, (y0 + 10) * s], fill=(60, 56, 52, 255))
        d.rectangle([(x0 + 70) * s, (y0 - 30) * s, (x0 + cw - 70) * s, (y0 - 12) * s], fill=(60, 56, 52, 255))
        d.rectangle([(x0 + 10) * s, (y0 + ch - 10) * s, (x0 + cw - 10) * s, (y0 + ch + 12) * s], fill=(60, 56, 52, 255))
        d.rectangle([x0 * s, (y0 + 110) * s, (x0 + cw) * s, (y0 + 190) * s], fill=(176, 40, 32, 255))
        _text(d, ((x0 + cw / 2) * s, (y0 + 150) * s), label, inter("Black", 28 * s), (255, 240, 220), "mm")
        _text(d, ((x0 + cw / 2) * s, (y0 + 230) * s), "36", fs("Bold", 46 * s), (90, 56, 14), "mm")
        L = int(300 * ext)
        if L > 4:
            fx, fy = x0 + cw, y0 + 90
            d.rectangle([fx * s, fy * s, (fx + L) * s, (fy + 120) * s], fill=(70, 46, 26, 255))
            for k in range(0, L - 10, 22):
                d.rectangle([(fx + 6 + k) * s, (fy + 8) * s, (fx + 18 + k) * s, (fy + 20) * s], fill=(20, 14, 10, 255))
                d.rectangle([(fx + 6 + k) * s, (fy + 100) * s, (fx + 18 + k) * s, (fy + 112) * s], fill=(20, 14, 10, 255))
            for k in range(0, L - 70, 80):
                d.rectangle([(fx + 10 + k) * s, (fy + 30) * s, (fx + 76 + k) * s, (fy + 90) * s], fill=(150, 96, 50, 255))
    return _ss(("filmroll", col, label, round(ext, 2)), w, h, fn)


def pixel_photo(n=12, cell=26, seed=4):
    """A coarse black-and-white 'first digital photo': a blocky face-like silhouette on a grey ground, n×n cells."""
    w = h = n * cell + 24

    def fn(img, d, s):
        rng = np.random.default_rng(seed)
        d.rectangle([0, 0, w * s - 1, h * s - 1], fill=(30, 28, 26, 255))
        for i in range(n):
            for j in range(n):
                x, y = (j + .5) / n - .5, (i + .5) / n - .5
                v = .55 + .25 * y
                if x * x / .07 + (y + .06) ** 2 / .1 < 1: v = .85 - .1 * (x + .2)  # head
                if y > .22 and abs(x) < .38: v = .3  # shoulders
                if abs(y + .08) < .04 and abs(abs(x) - .1) < .04: v = .2  # eyes
                v = max(0, min(1, v + rng.normal(0, .06)))
                q = int(round(v * 15)) / 15 * 235 + 10
                d.rectangle([(12 + j * cell) * s, (12 + i * cell) * s, (12 + (j + 1) * cell) * s - 1, (12 + (i + 1) * cell) * s - 1], fill=(int(q), int(q), int(q), 255))
    return _ss(("pixphoto", n, cell, seed), w, h, fn)


def smartphone(shot=0.0):
    """Generic modern smartphone with a photo grid on screen (no app branding); `shot` 0..1 fills the grid."""
    w, h = 300, 600

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 44 * s, fill=(22, 22, 26, 255), outline=(120, 118, 124, 255), width=4 * s)
        d.rounded_rectangle([14 * s, 14 * s, (w - 14) * s, (h - 14) * s], 34 * s, fill=(240, 236, 228, 255))
        d.rounded_rectangle([(w / 2 - 44) * s, 26 * s, (w / 2 + 44) * s, 50 * s], 12 * s, fill=(22, 22, 26, 255))
        rng = random.Random(3); k = 0
        for r in range(5):
            for c in range(3):
                x0, y0 = 26 + c * 86, 76 + r * 100
                on = k < int(15 * shot); k += 1
                col = (rng.randint(150, 240), rng.randint(110, 200), rng.randint(70, 160)) if on else (214, 208, 198)
                d.rounded_rectangle([x0 * s, y0 * s, (x0 + 78) * s, (y0 + 92) * s], 10 * s, fill=col + (255,))
                if on: d.ellipse([(x0 + 22) * s, (y0 + 20) * s, (x0 + 56) * s, (y0 + 54) * s], fill=(255, 246, 220, 160))
    return _ss(("smartphone", int(15 * shot)), w, h, fn)


# ================================================================= story20 props (Hunt brothers, Silver Thursday 1980)
SILVER_G = ((246, 248, 250), (128, 134, 146))


def silver_bar(label="1000 OZ", w=360, h=150):
    """A trapezoid silver ingot seen from the front-top (no real refiner marks)."""
    W2, H2 = w + 8, h + 8

    def fn(img, d, s):
        tw = .16 * w  # top inset
        top = [(4 * s + tw * s, 4 * s), ((w + 4 - tw) * s, 4 * s), ((w + 4 - tw * .55) * s, h * .38 * s), ((4 + tw * .55) * s, h * .38 * s)]
        front = [((4 + tw * .55) * s, h * .38 * s), ((w + 4 - tw * .55) * s, h * .38 * s), ((w + 4) * s, (h + 4) * s), (4 * s, (h + 4) * s)]
        g = grad((W2 * s, H2 * s), (226, 230, 236), (118, 124, 136))
        m = Image.new("L", g.size); ImageDraw.Draw(m).polygon(front, fill=255); g.putalpha(m); img.alpha_composite(g)
        g2 = grad((W2 * s, H2 * s), (255, 255, 255), (196, 202, 212))
        m2 = Image.new("L", g2.size); ImageDraw.Draw(m2).polygon(top, fill=255); g2.putalpha(m2); img.alpha_composite(g2)
        d.polygon(front, outline=(70, 74, 86, 255), width=2 * s); d.polygon(top, outline=(110, 114, 126, 255), width=2 * s)
        # sheen
        d.line([((w * .18) * s, h * .5 * s), ((w * .34) * s, h * .5 * s)], fill=(255, 255, 255, 150), width=4 * s)
        _text(d, ((w / 2 + 4) * s, h * .7 * s), label, inter("Bold", int(h * .2 * s)), (60, 64, 76), "mm")
    return _ss(("sbar", label, w, h), W2, H2, fn)


def bar_stack(n=10, label="", bw=220, bh=92):
    """Pyramid of silver ingots, n bars (rows 4-3-2-1 ...)."""
    rows = []; k = n; r = 1
    while k > 0: rows.append(min(r, k)); k -= r; r += 1
    rows = rows[::-1]  # widest at bottom
    nr = len(rows); wide = max(rows)
    w = int(wide * bw * .92 + 20); h = int(nr * bh * .72 + bh * .4 + 20)
    bar = silver_bar(label, bw, bh)

    def fn(img, d, s):
        b2 = bar.resize((bar.width * s, bar.height * s), Image.LANCZOS)
        for ri, cnt in enumerate(rows):
            y = (h - 10 - bh - ri * bh * .72) * s
            x0 = (w / 2 - cnt * bw * .92 / 2) * s
            for c in range(cnt):
                img.alpha_composite(b2, (int(x0 + c * bw * .92 * s), int(y)))
    return _ss(("bstack", n, label, bw, bh), w, h, fn)


def oil_derrick(h=520, col=(150, 120, 86)):
    """Simple lattice oil derrick silhouette."""
    w = int(h * .62)

    def fn(img, d, s):
        c = col + (255,); lw = int(5 * s)
        bx0, bx1, ty = w * .1, w * .9, h * .06
        tx0, tx1 = w * .42, w * .58
        d.line([(bx0 * s, h * s), (tx0 * s, ty * s)], fill=c, width=lw * 2)
        d.line([(bx1 * s, h * s), (tx1 * s, ty * s)], fill=c, width=lw * 2)
        n = 7
        for i in range(n + 1):
            f = i / n; y = h - (h - ty) * f
            xl = bx0 + (tx0 - bx0) * f; xr = bx1 + (tx1 - bx1) * f
            d.line([(xl * s, y * s), (xr * s, y * s)], fill=c, width=lw)
            if i < n:
                f2 = (i + 1) / n; y2 = h - (h - ty) * f2
                xl2 = bx0 + (tx0 - bx0) * f2; xr2 = bx1 + (tx1 - bx1) * f2
                d.line([(xl * s, y * s), (xr2 * s, y2 * s)], fill=c, width=lw)
                d.line([(xr * s, y * s), (xl2 * s, y2 * s)], fill=c, width=lw)
        d.rectangle([(tx0 - 14) * s, (ty - 24) * s, (tx1 + 14) * s, ty * s], fill=c)
        d.rectangle([0, (h - 12) * s, w * s, h * s], fill=tuple(int(v * .7) for v in col) + (255,))
    return _ss(("derrick", h, col), w, h + 2, fn)


def telegram_form(lines, head="ТРЕБОВАНИЕ ДОПЛАТЫ", date="МАРТ 1980", seed=3):
    """Yellowish broker notice / telex slip with typed lines."""
    w, h = 720, 120 + 74 * len(lines) + 90

    def fn(img, d, s):
        p = _paper_tex(w * s, h * s, (238, 226, 178), seed).copy()
        m = Image.new("L", p.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 10 * s, fill=255); p.putalpha(m)
        img.alpha_composite(p)
        ink = (52, 40, 26, 255)
        d.rectangle([0, 0, w * s, 82 * s], fill=(176, 36, 28, 255))
        _text(d, (w / 2 * s, 42 * s), head, inter("Black", 40 * s), (255, 240, 226), "mm")
        y = 140
        for ln in lines:
            _text(d, (52 * s, y * s), ln, ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf", 44 * s), ink, "lm"); y += 74
        d.line([(52 * s, (h - 70) * s), ((w - 52) * s, (h - 70) * s)], fill=(120, 100, 70, 200), width=2 * s)
        _text(d, ((w - 52) * s, (h - 40) * s), date, inter("Bold", 30 * s), (120, 90, 60), "rm")
    return _ss(("tgform", tuple(lines), head, date, seed), w, h, fn)


# ================================================================= story21 props (Squid token rug pull, 2021)
TOKEN_PINK = ((255, 150, 190), (176, 40, 96))


def marble(r=70, col=(90, 170, 230), seed=1):
    """Glass marble: radial-ish gradient sphere with a coloured swirl and a highlight."""
    w = h = 2 * r + 8

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        for k in range(24, 0, -1):
            f = k / 24
            cc = tuple(int(v * (.45 + .55 * (1 - f)) + 40 * (1 - f)) for v in col)
            d.ellipse([c[0] - R * f, c[1] - R * f, c[0] + R * f, c[1] + R * f], fill=tuple(min(255, v) for v in cc) + (255,))
        rng = random.Random(seed)
        a0 = rng.uniform(0, 6.28)
        pts = [(c[0] + R * .7 * math.cos(a0 + i * .12) * (i / 40), c[1] + R * .7 * math.sin(a0 + i * .12) * (i / 40)) for i in range(41)]
        d.line(pts, fill=(255, 255, 255, 120), width=int(10 * s), joint="curve")
        d.ellipse([c[0] - R * .55, c[1] - R * .62, c[0] - R * .15, c[1] - R * .3], fill=(255, 255, 255, 200))
    return _ss(("marble", r, col, seed), w, h, fn)


def trade_panel(price="$38", locked=1.0, sell_label="ПРОДАТЬ"):
    """Generic exchange order panel (no branding): price, green BUY button, SELL button with a lock."""
    w, h = 760, 520

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 30 * s, fill=(20, 22, 30, 255), outline=(80, 88, 110, 255), width=3 * s)
        _text(d, (44 * s, 62 * s), "СКВИД / USD", inter("Bold", 36 * s), (200, 206, 224), "lm")
        _text(d, (44 * s, 150 * s), price, inter("Black", 90 * s), (120, 230, 150), "lm")
        d.rounded_rectangle([40 * s, 300 * s, 360 * s, 440 * s], 26 * s, fill=(40, 170, 90, 255))
        _text(d, (200 * s, 370 * s), "КУПИТЬ", inter("Black", 46 * s), (255, 255, 255), "mm")
        g = (int(150 + 40 * (1 - locked)), int(60 - 20 * (1 - locked)), 60)
        d.rounded_rectangle([400 * s, 300 * s, 720 * s, 440 * s], 26 * s, fill=(70, 66, 72, 255) if locked > .5 else g + (255,))
        _text(d, (560 * s, 370 * s), sell_label, inter("Black", 46 * s), (150, 146, 150) if locked > .5 else (255, 255, 255), "mm")
    return _ss(("tpanel", price, round(locked, 2), sell_label), w, h, fn)


def tv_screen(lines=("СЕРИАЛ", "№1 В МИРЕ"), glow=(230, 80, 120)):
    """Generic flat TV with a glowing screen and two lines of text (no show branding)."""
    w, h = 820, 560

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, 480 * s], 24 * s, fill=(18, 18, 22, 255), outline=(90, 90, 100, 255), width=4 * s)
        g = grad(((w - 60) * s, (480 - 60) * s), tuple(min(255, v + 40) for v in glow), tuple(v // 3 for v in glow))
        m = Image.new("L", g.size); ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 12 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (30 * s, 30 * s))
        _text(d, (w / 2 * s, 190 * s), lines[0], inter("Black", 84 * s), (255, 240, 244), "mm")
        _text(d, (w / 2 * s, 310 * s), lines[1], inter("Bold", 60 * s), (255, 220, 230), "mm")
        d.polygon([((w / 2 - 70) * s, 480 * s), ((w / 2 + 70) * s, 480 * s), ((w / 2 + 120) * s, 550 * s), ((w / 2 - 120) * s, 550 * s)], fill=(60, 60, 68, 255))
    return _ss(("tv", tuple(lines), glow), w, h, fn)


def game_card(title="ИГРАЙ", sub="И ЗАРАБАТЫВАЙ", badge="СКОРО"):
    """Promo card of a 'coming soon' online game: gamepad glyph, title, badge."""
    w, h = 720, 460

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 32 * s, fill=(34, 20, 40, 255), outline=(200, 90, 150, 255), width=4 * s)
        cx, cy = 170, 200
        d.rounded_rectangle([(cx - 110) * s, (cy - 60) * s, (cx + 110) * s, (cy + 60) * s], 60 * s, fill=(230, 220, 236, 255))
        d.rectangle([(cx - 70) * s, (cy - 8) * s, (cx - 30) * s, (cy + 8) * s], fill=(34, 20, 40, 255))
        d.rectangle([(cx - 58) * s, (cy - 20) * s, (cx - 42) * s, (cy + 20) * s], fill=(34, 20, 40, 255))
        for dx, dy in ((50, -14), (76, 10)): d.ellipse([(cx + dx - 11) * s, (cy + dy - 11) * s, (cx + dx + 11) * s, (cy + dy + 11) * s], fill=(200, 60, 110, 255))
        _text(d, (330 * s, 165 * s), title, inter("Black", 64 * s), (255, 236, 246), "lm")
        _text(d, (330 * s, 240 * s), sub, inter("Bold", 36 * s), (236, 190, 216), "lm")
        d.rounded_rectangle([(w / 2 - 130) * s, 330 * s, (w / 2 + 130) * s, 410 * s], 40 * s, fill=(200, 60, 110, 255))
        _text(d, (w / 2 * s, 370 * s), badge, inter("Black", 40 * s), (255, 240, 246), "mm")
    return _ss(("gamecard", title, sub, badge), w, h, fn)


def wallet(empty=1.0, col=(120, 84, 52)):
    """Open leather wallet; when not empty shows banknotes peeking out."""
    w, h = 460, 340

    def fn(img, d, s):
        if empty < .5:
            for k in range(3):
                d.rounded_rectangle([(60 + k * 20) * s, (20 + k * 10) * s, (380 + k * 20) * s, (170 + k * 10) * s], 10 * s, fill=(150 + k * 20, 170 + k * 14, 120, 255))
        d.rounded_rectangle([0, 90 * s, w * s - 1, h * s - 1], 36 * s, fill=col + (255,))
        d.rounded_rectangle([18 * s, 108 * s, (w - 18) * s, (h - 18) * s], 26 * s, outline=tuple(min(255, v + 50) for v in col) + (255,), width=4 * s)
        d.rounded_rectangle([(w - 150) * s, 170 * s, (w + 10) * s, 260 * s], 30 * s, fill=tuple(max(0, v - 30) for v in col) + (255,))
        d.ellipse([(w - 90) * s, 200 * s, (w - 60) * s, 230 * s], fill=(214, 180, 110, 255))
    return _ss(("wallet", empty >= .5, col), w, h, fn)


def vortex(phase=0.0, r=230, col=(150, 120, 200)):
    """Swirling mixer funnel (spiral arms); `phase` rotates it."""
    w = h = 2 * r + 10
    ph = round(phase % 1, 2)

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s)
        for arm in range(5):
            pts = []
            for i in range(60):
                f = i / 59
                a = arm * 2 * math.pi / 5 + f * 5.2 + ph * 2 * math.pi
                rr = r * s * (1 - f) * .98
                pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a) * .62))
            for j in range(len(pts) - 1):
                f = j / 59
                cc = tuple(int(v * (.5 + .5 * f)) for v in col) + (int(255 * (.35 + .65 * f)),)
                d.line([pts[j], pts[j + 1]], fill=cc, width=int((14 - 10 * f) * s))
        d.ellipse([c[0] - 22 * s, c[1] - 14 * s, c[0] + 22 * s, c[1] + 14 * s], fill=(8, 6, 12, 255))
    return _ss(("vortex", ph, r, col), w, h, fn)


def jp_palace(col=(226, 214, 186), roof=((96, 112, 104), (52, 62, 58))):
    """Japanese castle/palace keep: stone base, three tiers with upturned roofs, moat line (no landmarks text)."""
    w, h = 620, 560

    def fn(img, d, s):
        c = col + (255,); sh = tuple(int(v * .78) for v in col) + (255,); dk = tuple(int(v * .5) for v in col) + (255,)
        # stone base (trapezoid) with joints
        d.polygon([(70 * s, 500 * s), (130 * s, 380 * s), ((w - 130) * s, 380 * s), ((w - 70) * s, 500 * s)], fill=(150, 140, 126, 255))
        for k in range(1, 5):
            y = 380 + k * 24
            x0 = 130 - (y - 380) / 120 * 60
            d.line([(x0 * s, y * s), ((w - x0) * s, y * s)], fill=(110, 102, 92, 255), width=2 * s)
        tiers = [(150, 380, 300, 70), (190, 300, 230, 62), (228, 228, 160, 54)]
        for i, (x0, yb, ww, hh) in enumerate(tiers):
            d.rectangle([x0 * s, (yb - hh) * s, (w - x0) * s, yb * s], fill=c)
            for k in range(1, int(ww / 50) + 1):
                xx = x0 + k * (w - 2 * x0) / (int(ww / 50) + 1)
                d.rectangle([(xx - 9) * s, (yb - hh + 16) * s, (xx + 9) * s, (yb - 14) * s], fill=dk)
            # roof above tier: wide, upturned ends
            rx0, rx1, ry = x0 - 46, w - x0 + 46, yb - hh
            pts = [(rx0 * s, (ry - 6) * s), ((rx0 + 40) * s, (ry - 22) * s), (w / 2 * s, (ry - 52) * s), ((rx1 - 40) * s, (ry - 22) * s),
                   (rx1 * s, (ry - 6) * s), ((rx1 - 30) * s, (ry + 4) * s), ((rx0 + 30) * s, (ry + 4) * s)]
            d.polygon(pts, fill=roof[0] + (255,))
            d.line([(rx0 * s, (ry - 6) * s), ((rx0 + 40) * s, (ry - 22) * s), (w / 2 * s, (ry - 52) * s), ((rx1 - 40) * s, (ry - 22) * s),
                    (rx1 * s, (ry - 6) * s)], fill=(150, 170, 160, 255), width=4 * s)
            d.rectangle([(rx0 + 30) * s, ry * s, (rx1 - 30) * s, (ry + 4) * s], fill=roof[1] + (255,))
        # top ridge ornaments
        d.polygon([((w / 2 - 70) * s, 128 * s), ((w / 2 - 60) * s, 98 * s), ((w / 2 - 50) * s, 128 * s)], fill=(236, 196, 116, 255))
        d.polygon([((w / 2 + 50) * s, 128 * s), ((w / 2 + 60) * s, 98 * s), ((w / 2 + 70) * s, 128 * s)], fill=(236, 196, 116, 255))
        # moat / water
        for k in range(3):
            y = 516 + k * 14
            d.line([(30 * s, y * s), ((w - 30) * s, y * s)], fill=(90, 130, 150, 200 - k * 50), width=4 * s)
        d.rectangle([(w / 2 - 22) * s, 330 * s, (w / 2 + 22) * s, 380 * s], fill=(40, 30, 22, 255))
    return _ss(("jppalace", col, roof), w, h, fn)


def balance_scale(tilt=0.0, col=((255, 226, 150), (196, 132, 40))):
    """Golden balance: post, beam rotated by `tilt` (−1..1, + = left side down), two hanging pans.
    Pans hang at x = w/2 ± 330, y = 210 + 60·tilt (left) / 210 − 60·tilt (right) + 150 (pan dish level)."""
    w, h = 900, 640
    tl = round(max(-1., min(1., tilt)), 2)

    def fn(img, d, s):
        g = grad((w * s, h * s), *col); m = Image.new("L", (w * s, h * s)); md = ImageDraw.Draw(m)
        cx, cy = w / 2, 200
        md.rectangle([(cx - 12) * s, cy * s, (cx + 12) * s, 590 * s], fill=255)
        md.polygon([((cx - 140) * s, 630 * s), ((cx - 60) * s, 580 * s), ((cx + 60) * s, 580 * s), ((cx + 140) * s, 630 * s)], fill=255)
        ang = math.atan2(60 * tl, 330)
        ex, ey = 330 * math.cos(ang), 330 * math.sin(ang)
        md.line([((cx - ex) * s, (cy + ey) * s), ((cx + ex) * s, (cy - ey) * s)], fill=255, width=14 * s)
        md.ellipse([(cx - 24) * s, (cy - 24) * s, (cx + 24) * s, (cy + 24) * s], fill=255)
        for sx, py in ((-1, cy + ey), (1, cy - ey)):
            px = cx + sx * ex
            for dx in (-110, 110):
                md.line([(px * s, py * s), ((px + dx) * s, (py + 150) * s)], fill=255, width=4 * s)
            md.chord([((px - 130) * s, (py + 120) * s), ((px + 130) * s, (py + 190) * s)], 0, 180, fill=255)
        g.putalpha(m); img.alpha_composite(g)
    return _ss(("bscale", tl, col), w, h, fn)


# ================================================================= story23 props (MMM, 1994)
def pyramid_blocks(levels=6, lit=99, hl=None, bw=120, bh=74, gap=8, col=((255, 226, 150), (196, 132, 40)),
                   dim=(92, 78, 62), red=((255, 130, 100), (186, 44, 32)), label="", hl_label=""):
    """Pyramid of rounded blocks (1 on top, `levels` at the bottom). Rows with index < lit are gold, others dim;
    row `hl` is drawn red (with `hl_label` in its middle block); `label` is written on the top block."""
    w = levels * (bw + gap) + gap; h = levels * (bh + gap) + gap

    def fn(img, d, s):
        for r in range(levels):
            n = r + 1; y = gap + r * (bh + gap); x0 = (w - n * (bw + gap) + gap) / 2
            for k in range(n):
                x = x0 + k * (bw + gap)
                cols = red if r == hl else (col if r < lit else (dim, tuple(max(0, v - 30) for v in dim)))
                g = grad((int(bw * s), int(bh * s)), *cols); m = Image.new("L", g.size)
                ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 12 * s, fill=255); g.putalpha(m)
                img.alpha_composite(g, (int(x * s), int(y * s)))
                if r == hl and hl_label and k == n // 2:
                    _text(d, ((x + bw / 2) * s, (y + bh / 2) * s), hl_label, inter("Black", 38 * s), (255, 240, 230), "mm")
            if r == 0 and label:
                _text(d, (w / 2 * s, (y + bh / 2) * s), label, inter("Black", 34 * s), (60, 36, 10), "mm")
    return _ss(("pyr", levels, lit, hl, bw, bh, gap, col, dim, red, label, hl_label), w, h, fn)


def exchange_booth(label="ПУНКТ ПРИЁМА", sign="ПОКУПКА · ПРОДАЖА", shut=0.0, col=(70, 64, 58)):
    """Street kiosk with a sign board, a small window and a counter; shut=1 → a red 'ЗАКРЫТО' board over the window."""
    w, h = 560, 520

    def fn(img, d, s):
        d.rounded_rectangle([20 * s, 40 * s, (w - 20) * s, 140 * s], 12 * s, fill=(176, 36, 28, 255))
        _text(d, (w / 2 * s, 78 * s), label, inter("Black", 40 * s), (255, 240, 226), "mm")
        _text(d, (w / 2 * s, 118 * s), sign, inter("Bold", 22 * s), (255, 214, 190), "mm")
        d.rectangle([40 * s, 140 * s, (w - 40) * s, (h - 20) * s], fill=col + (255,))
        d.rectangle([60 * s, 160 * s, (w - 60) * s, (h - 40) * s], outline=tuple(v + 30 for v in col) + (255,), width=3 * s)
        wx0, wy0, wx1, wy1 = 150, 200, w - 150, 360
        d.rectangle([wx0 * s, wy0 * s, wx1 * s, wy1 * s], fill=(255, 214, 130, int(255 * (1 - shut) * .8 + 30)))
        d.line([(w / 2 * s, wy0 * s), (w / 2 * s, wy1 * s)], fill=col + (255,), width=4 * s)
        d.rectangle([(wx0 - 30) * s, wy1 * s, (wx1 + 30) * s, (wy1 + 24) * s], fill=(120, 100, 80, 255))
        if shut > .5:
            d.rectangle([(wx0 - 20) * s, (wy0 + 40) * s, (wx1 + 20) * s, (wy0 + 120) * s], fill=(214, 52, 44, 255))
            _text(d, (w / 2 * s, (wy0 + 80) * s), "ЗАКРЫТО", inter("Black", 46 * s), (255, 244, 236), "mm")
    return _ss(("booth", label, sign, shut > .5, col), w, h, fn)


# ================================================================= story24 props (bottling rights for $1, 1899)
def soda_bottle(label="1899", glass=(120, 170, 140), liquid=(52, 26, 14), fill=0.85, w=170, h=480):
    """Generic straight-sided soda bottle of the 1900s (crown cap, shoulder, paper label band); no brand shape or logo.
    `fill` 0..1 = liquid level."""
    def fn(img, d, s):
        cx = w / 2 * s
        nw, bw = 26, w / 2 - 8  # neck half-width, body half-width
        top, sh0, sh1, bot = 30, 110, 190, h - 8
        body = [(cx - nw * s, top * s), (cx + nw * s, top * s), (cx + nw * s, sh0 * s), (cx + bw * s, sh1 * s),
                (cx + bw * s, (bot - 18) * s), (cx + (bw - 18) * s, bot * s), (cx - (bw - 18) * s, bot * s),
                (cx - bw * s, (bot - 18) * s), (cx - bw * s, sh1 * s), (cx - nw * s, sh0 * s)]
        m = Image.new("L", img.size); ImageDraw.Draw(m).polygon(body, fill=255)
        gl = grad(img.size, tuple(min(255, v + 40) for v in glass), tuple(max(0, v - 50) for v in glass))
        gl.putalpha(m.point(lambda v: int(v * .55)))
        img.alpha_composite(gl)
        ly = top + 40 + (bot - top - 40) * (1 - fill)  # liquid
        lm = Image.new("L", img.size); ImageDraw.Draw(lm).polygon(body, fill=255)
        ImageDraw.Draw(lm).rectangle([0, 0, img.size[0], int(ly * s)], fill=0)
        lq = grad(img.size, tuple(min(255, v + 30) for v in liquid), liquid); lq.putalpha(lm.point(lambda v: int(v * .92)))
        img.alpha_composite(lq)
        d.polygon(body, outline=tuple(min(255, v + 90) for v in glass) + (230,), width=3 * s)
        d.line([((cx - (bw - 16) * s), (sh1 + 10) * s), ((cx - (bw - 16) * s), (bot - 30) * s)], fill=(255, 255, 255, 120), width=8 * s)
        d.line([((cx - (nw - 8) * s), (top + 8) * s), ((cx - (nw - 8) * s), (sh0 - 4) * s)], fill=(255, 255, 255, 110), width=5 * s)
        d.rounded_rectangle([cx - (nw + 6) * s, (top - 26) * s, cx + (nw + 6) * s, (top + 4) * s], 6 * s, fill=(200, 160, 70, 255))
        for k in range(7):
            x = cx + (k - 3) * 9 * s
            d.line([(x, (top - 24) * s), (x, (top + 2) * s)], fill=(140, 100, 36, 255), width=2 * s)
        if label:
            ly0, ly1 = (sh1 + 70) * s, (sh1 + 170) * s
            g = grad((int(2 * bw * s), int(ly1 - ly0)), (248, 236, 206), (214, 196, 156))
            img.alpha_composite(g, (int(cx - bw * s), int(ly0)))
            d.line([(cx - bw * s, ly0 + 8 * s), (cx + bw * s, ly0 + 8 * s)], fill=(170, 40, 30, 255), width=4 * s)
            d.line([(cx - bw * s, ly1 - 8 * s), (cx + bw * s, ly1 - 8 * s)], fill=(170, 40, 30, 255), width=4 * s)
            _text(d, (cx, (ly0 + ly1) / 2), label, fs("Bold", int(min(52, 300 / max(1, len(label))) * s)), (120, 30, 22), "mm")
    return _ss(("sbottle", label, glass, liquid, round(fill, 2), w, h), w, h, fn)


def soda_glass(fill=0.8, bubbles=1, w=260, h=380):
    """Flared soda-fountain glass on a short stem with a dark drink and bubbles (generic, no logo)."""
    def fn(img, d, s):
        cx = w / 2 * s
        bowl = [(20 * s, 20 * s), ((w - 20) * s, 20 * s), (cx + 52 * s, 270 * s), (cx - 52 * s, 270 * s)]
        ly = 20 + 250 * (1 - fill)
        lm = Image.new("L", img.size); ImageDraw.Draw(lm).polygon(bowl, fill=255)
        ImageDraw.Draw(lm).rectangle([0, 0, img.size[0], int(ly * s)], fill=0)
        lq = grad(img.size, (120, 60, 26), (40, 18, 8)); lq.putalpha(lm.point(lambda v: int(v * .95)))
        gm = Image.new("L", img.size); ImageDraw.Draw(gm).polygon(bowl, fill=255)
        gl = grad(img.size, (230, 236, 236), (150, 160, 160)); gl.putalpha(gm.point(lambda v: int(v * .22)))
        img.alpha_composite(gl); img.alpha_composite(lq)
        if fill > .05:  # foam line
            x0 = 20 + (cx / s - 52 - 20) * (ly - 20) / 250
            d.rounded_rectangle([(x0 + 2) * s, (ly - 6) * s, (w - x0 - 2) * s, (ly + 8) * s], 7 * s, fill=(236, 214, 170, 230))
        rng = random.Random(bubbles)
        for _ in range(14):
            bx = cx + rng.uniform(-40, 40) * s; by = rng.uniform(ly + 20, 255) * s; br = rng.uniform(2, 5) * s
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=(236, 200, 150, 160), width=s)
        d.polygon(bowl, outline=(236, 236, 230, 220), width=3 * s)
        d.line([(34 * s, 34 * s), ((cx - 48 * s), 250 * s)], fill=(255, 255, 255, 110), width=6 * s)
        d.rectangle([cx - 10 * s, 270 * s, cx + 10 * s, 330 * s], fill=(220, 226, 226, 150))
        d.ellipse([cx - 80 * s, 322 * s, cx + 80 * s, 356 * s], fill=(220, 226, 226, 150), outline=(240, 240, 236, 220), width=2 * s)
    return _ss(("sglass", round(fill, 2), bubbles, w, h), w, h, fn)


def bottle_crate(cols=6, rows=2, label="", col=(150, 104, 60)):
    """Wooden crate seen from the front with rows of bottle necks/caps sticking out; optional stencil label."""
    cw = 72; w = cols * cw + 60; h = 300

    def fn(img, d, s):
        for r in range(rows):
            for k in range(cols):
                x = (30 + k * cw + cw / 2 + (r % 2) * 10 - 5) * s; yt = (14 + r * 30) * s
                d.rectangle([x - 14 * s, yt + 26 * s, x + 14 * s, 140 * s], fill=(70, 110, 86, 230))
                d.rectangle([x - 6 * s, yt + 30 * s, x - 2 * s, 130 * s], fill=(200, 236, 210, 110))
                d.rounded_rectangle([x - 18 * s, yt, x + 18 * s, yt + 26 * s], 5 * s, fill=(206, 166, 76, 255))
        g = _paper_tex(w * s, 170 * s, col, 3, .2)
        img.alpha_composite(g, (0, 130 * s))
        dk = tuple(max(0, v - 60) for v in col) + (255,)
        d.rectangle([0, 130 * s, w * s - 1, h * s - 1], outline=dk, width=5 * s)
        for y in (185, 240):
            d.line([(0, y * s), (w * s, y * s)], fill=dk, width=3 * s)
        d.rectangle([22 * s, 150 * s, (w - 22) * s, 168 * s], fill=(40, 26, 14, 200))
        if label:
            _text(d, (w / 2 * s, 242 * s), label, inter("Black", 46 * s), (50, 30, 14), "mm")
    return _ss(("crate", cols, rows, label, col), w, h, fn)


# ----------------------------------------------------------------- story25: obelisk tower, sheet music, power pylon
def obelisk_tower(lit=1.0, name="ФОШЕЙ", seed=5, col=(214, 200, 170)):
    """Art-deco tapered obelisk skyscraper (Washington-monument shape) with a name band near the top and lit windows."""
    w, h = 420, 1000

    def fn(img, d, s):
        rng = random.Random(seed)
        cx = w / 2; top, base = 150, 960
        hw_t, hw_b = 92, 140  # half widths at top / base of shaft
        c = col + (255,); sh = tuple(int(v * .72) for v in col) + (255,); dk = tuple(int(v * .45) for v in col) + (255,)
        d.polygon([((cx - hw_t) * s, top * s), (cx * s, top * s), (cx * s, base * s), ((cx - hw_b) * s, base * s)], fill=c)
        d.polygon([(cx * s, top * s), ((cx + hw_t) * s, top * s), ((cx + hw_b) * s, base * s), (cx * s, base * s)], fill=sh)
        d.polygon([((cx - hw_t - 4) * s, (top + 2) * s), (cx * s, 40 * s), ((cx + hw_t + 4) * s, (top + 2) * s)], fill=c)
        d.polygon([(cx * s, 40 * s), ((cx + hw_t + 4) * s, (top + 2) * s), (cx * s, (top + 2) * s)], fill=sh)
        d.line([(cx * s, 0), (cx * s, 44 * s)], fill=dk, width=4 * s)
        # name band
        by = top + 40
        d.rectangle([(cx - hw_t - 2) * s, (by - 26) * s, (cx + hw_t + 2) * s, (by + 26) * s], fill=(40, 32, 24, 255))
        f = inter("Black", 30 * s)
        _text(d, (cx * s, by * s), name, f, (255, 222, 140), "mm")
        # windows: vertical strips per side
        for row in range(30):
            y = by + 50 + row * 24
            if y > base - 40: break
            k = (y - top) / (base - top); hw = hw_t + (hw_b - hw_t) * k
            for col_i in range(-3, 3):
                x = cx + (col_i + .5) * hw / 3.3
                on = rng.random() < lit * .8
                cc = (255, 214, 130, 255) if on else (54, 46, 38, 255)
                d.rectangle([(x - 6) * s, y * s, (x + 6) * s, (y + 13) * s], fill=cc)
        d.rectangle([(cx - hw_b - 20) * s, base * s, (cx + hw_b + 20) * s, (base + 30) * s], fill=sh)
        d.rectangle([(cx - 34) * s, (base - 60) * s, (cx + 34) * s, base * s], fill=(40, 30, 22, 255))
    return _ss(("obelisk", round(lit, 2), name, seed, col), w, h, fn)


def sheet_music(title="МАРШ", sub="ДЖ. Ф. СУЗА · 1929", seed=8):
    """Printed march sheet: title block and five staves with notes (generic, invented engraving)."""
    w, h = 600, 780

    def fn(img, d, s):
        rng = random.Random(seed)
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (238, 228, 200), seed, .2)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rectangle([0, 0, W2 - 1, H2 - 1], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        ink = (40, 32, 26)
        d.rectangle([18 * s, 18 * s, W2 - 18 * s, H2 - 18 * s], outline=ink + (255,), width=2 * s)
        _text(d, (w / 2 * s, 80 * s), title, fs("Bold", 52 * s), ink, "mm")
        _text(d, (w / 2 * s, 136 * s), sub, inter("Bold", 22 * s), ink, "mm")
        for st in range(5):
            y0 = 210 + st * 108
            for k in range(5):
                d.line([(50 * s, (y0 + k * 12) * s), ((w - 50) * s, (y0 + k * 12) * s)], fill=ink + (255,), width=1 * s + 1)
            for bx in (50, w - 50, 50 + (w - 100) / 2):
                d.line([(bx * s, y0 * s), (bx * s, (y0 + 48) * s)], fill=ink + (255,), width=2 * s)
            for n in range(12):
                x = 80 + n * 38 + rng.uniform(-3, 3)
                y = y0 + rng.randint(-2, 9) * 6
                d.ellipse([(x - 8) * s, (y - 6) * s, (x + 8) * s, (y + 6) * s], fill=ink + (255,))
                up = y > y0 + 24
                d.line([((x + 7 if up else x - 7) * s, y * s), ((x + 7 if up else x - 7) * s, (y - 40 if up else y + 40) * s)],
                       fill=ink + (255,), width=2 * s)
    return _ss(("sheetmus", title, sub, seed), w, h, fn)


def power_pylon(h=420, col=(196, 186, 168)):
    """Steel lattice transmission tower with three cross-arms and insulators."""
    w = int(h * .62)

    def fn(img, d, s):
        c = col + (255,); lw = max(2, int(h / 140)) * s
        cx = w / 2
        legs_b = (cx - w * .42, cx + w * .42); top = h * .04
        pts = [(cx - w * .08, top + h * .12), (cx + w * .08, top + h * .12)]
        d.line([(legs_b[0] * s, h * s), (pts[0][0] * s, pts[0][1] * s)], fill=c, width=lw * 2)
        d.line([(legs_b[1] * s, h * s), (pts[1][0] * s, pts[1][1] * s)], fill=c, width=lw * 2)
        d.line([(cx * s, top * s), (pts[0][0] * s, pts[0][1] * s)], fill=c, width=lw)
        d.line([(cx * s, top * s), (pts[1][0] * s, pts[1][1] * s)], fill=c, width=lw)
        n = 8
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n
            y0 = pts[0][1] + (h - pts[0][1]) * f0; y1 = pts[0][1] + (h - pts[0][1]) * f1
            xl0 = pts[0][0] + (legs_b[0] - pts[0][0]) * f0; xr0 = pts[1][0] + (legs_b[1] - pts[1][0]) * f0
            xl1 = pts[0][0] + (legs_b[0] - pts[0][0]) * f1; xr1 = pts[1][0] + (legs_b[1] - pts[1][0]) * f1
            d.line([(xl0 * s, y0 * s), (xr1 * s, y1 * s)], fill=c, width=lw)
            d.line([(xr0 * s, y0 * s), (xl1 * s, y1 * s)], fill=c, width=lw)
            d.line([(xl1 * s, y1 * s), (xr1 * s, y1 * s)], fill=c, width=lw)
        for k, (ay, aw) in enumerate([(.16, .5), (.3, .42), (.44, .34)]):
            y = h * ay
            d.line([((cx - w * aw) * s, y * s), ((cx + w * aw) * s, y * s)], fill=c, width=lw * 2)
            for sx in (-1, 1):
                x = cx + sx * w * aw * .92
                d.line([(x * s, y * s), (x * s, (y + h * .05) * s)], fill=(140, 150, 160, 255), width=lw * 2)
    return _ss(("pylon", h, col), w, h + 2, fn)


def gpu_chip(label="ЧИП", sub="1995", sz=420, die=(70, 160, 110), dead=0.0):
    """Square graphics-chip package seen from above: pins on four sides, metal lid, printed label (generic, no brand)."""
    w = h = sz
    dd = round(dead, 2)

    def fn(img, d, s):
        m = sz * .12; body = (m, m, sz - m, sz - m)
        pin = (214, 186, 110, 255); n = 12; step = (sz - 2 * m) / (n + 1)
        for k in range(1, n + 1):
            p = m + k * step
            for (x0, y0, x1, y1) in [(p - 6, 6, p + 6, m + 4), (p - 6, sz - m - 4, p + 6, sz - 6),
                                     (6, p - 6, m + 4, p + 6), (sz - m - 4, p - 6, sz - 6, p + 6)]:
                d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=pin)
        d.rounded_rectangle([body[0] * s, body[1] * s, body[2] * s, body[3] * s], 14 * s, fill=(30, 32, 34, 255), outline=(80, 84, 88, 255), width=3 * s)
        lid = sz * .2
        g = grad((int((sz - 2 * lid) * s), int((sz - 2 * lid) * s)), (206, 210, 214), (120, 126, 132))
        mk = Image.new("L", g.size); ImageDraw.Draw(mk).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 10 * s, fill=255); g.putalpha(mk)
        img.alpha_composite(g, (int(lid * s), int(lid * s)))
        dc = tuple(int(v * (1 - dd) + 60 * dd) for v in die)
        d.ellipse([(lid + 16) * s, (lid + 16) * s, (lid + 34) * s, (lid + 34) * s], fill=dc + (255,))
        _text(d, (sz / 2 * s, (sz / 2 - sz * .04) * s), label, inter("Black", int(sz * .13) * s), (34, 36, 40), "mm")
        _text(d, (sz / 2 * s, (sz / 2 + sz * .1) * s), sub, inter("Bold", int(sz * .065) * s), (60, 64, 70), "mm")
    return _ss(("gpuchip", label, sub, sz, die, dd), w, h, fn)


def graphics_card(label="RIVA 128", sub="1997"):
    """Late-90s AGP graphics card: green PCB, gold edge connector, bracket with port, chip in the middle (generic)."""
    w, h = 860, 470

    def fn(img, d, s):
        d.rectangle([0, 20 * s, 40 * s, 440 * s], fill=(170, 174, 180, 255))
        d.rounded_rectangle([12 * s, 120 * s, 30 * s, 200 * s], 6 * s, fill=(40, 60, 120, 255))
        d.rectangle([40 * s, 30 * s, (w - 10) * s, 380 * s], fill=(28, 92, 56, 255), outline=(60, 140, 90, 255), width=3 * s)
        rng = random.Random(4)
        for _ in range(60):  # traces
            x = rng.uniform(60, w - 40); y = rng.uniform(50, 360); L = rng.uniform(30, 120)
            if rng.random() < .5: d.line([(x * s, y * s), (min(w - 20, x + L) * s, y * s)], fill=(54, 130, 82, 255), width=2 * s)
            else: d.line([(x * s, y * s), (x * s, min(370, y + L) * s)], fill=(54, 130, 82, 255), width=2 * s)
        for k in range(4):  # memory chips
            d.rectangle([(90 + k * 70) * s, 60 * s, (140 + k * 70) * s, 130 * s], fill=(24, 24, 26, 255))
            d.rectangle([(90 + k * 70) * s, 280 * s, (140 + k * 70) * s, 350 * s], fill=(24, 24, 26, 255))
        for k in range(8):  # capacitors
            cx = 640 + (k % 4) * 46; cy = 80 + (k // 4) * 240
            d.ellipse([(cx - 16) * s, (cy - 16) * s, (cx + 16) * s, (cy + 16) * s], fill=(70, 80, 160, 255), outline=(190, 196, 210, 255), width=2 * s)
        x0 = 120
        for k in range(40):  # gold edge connector
            x = x0 + k * 15
            if 330 < x < 350: continue
            d.rectangle([x * s, 382 * s, (x + 9) * s, 440 * s], fill=(222, 182, 90, 255))
        ch = gpu_chip(label, sub, 240)
        img.alpha_composite(ch.resize((240 * s, 240 * s), Image.LANCZOS), (int(400 * s), int(85 * s)))
    return _ss(("gcard", label, sub), w, h, fn)


def game_console(screen="ПРИСТАВКА", cross=0.0):
    """Generic late-90s home game console (rounded box, disc lid, gamepad); optional red cross over it. No brand."""
    w, h = 760, 560
    cr = round(cross, 2)

    def fn(img, d, s):
        d.rounded_rectangle([60 * s, 90 * s, 700 * s, 360 * s], 60 * s, fill=(226, 224, 218, 255), outline=(150, 148, 142, 255), width=3 * s)
        d.ellipse([220 * s, 110 * s, 540 * s, 300 * s], fill=(204, 202, 196, 255), outline=(160, 158, 152, 255), width=3 * s)
        d.ellipse([350 * s, 175 * s, 410 * s, 235 * s], fill=(180, 178, 172, 255))
        for k in range(2):
            d.rounded_rectangle([(110 + k * 60) * s, 300 * s, (150 + k * 60) * s, 330 * s], 8 * s, fill=(70, 70, 76, 255))
        d.ellipse([600 * s, 290 * s, 640 * s, 330 * s], fill=(230, 120, 40, 255))
        _text(d, (380 * s, 60 * s), screen, inter("Black", 46 * s), (236, 220, 190), "mm")
        cx, cy = 380, 470  # gamepad
        d.rounded_rectangle([(cx - 150) * s, (cy - 55) * s, (cx + 150) * s, (cy + 55) * s], 55 * s, fill=(210, 208, 202, 255), outline=(150, 148, 142, 255), width=3 * s)
        d.line([(cx * s, 360 * s), (cx * s, (cy - 55) * s)], fill=(90, 90, 96, 255), width=5 * s)
        d.rectangle([(cx - 110) * s, (cy - 8) * s, (cx - 60) * s, (cy + 8) * s], fill=(60, 60, 66, 255))
        d.rectangle([(cx - 93) * s, (cy - 25) * s, (cx - 77) * s, (cy + 25) * s], fill=(60, 60, 66, 255))
        for dx, dy, c in ((70, -16, (210, 60, 50)), (100, 8, (60, 120, 210)), (40, 8, (60, 170, 90)), (70, 30, (230, 190, 50))):
            d.ellipse([(cx + dx - 11) * s, (cy + dy - 11) * s, (cx + dx + 11) * s, (cy + dy + 11) * s], fill=c + (255,))
        if cr > 0:
            a = int(255 * min(1, cr)); L = cr
            d.line([(140 * s, 110 * s), ((140 + 480 * L) * s, (110 + 380 * L) * s)], fill=(220, 50, 40, a), width=26 * s)
            if cr > .5:
                L2 = (cr - .5) * 2
                d.line([(620 * s, 110 * s), ((620 - 480 * L2) * s, (110 + 380 * L2) * s)], fill=(220, 50, 40, a), width=26 * s)
    return _ss(("console", screen, cr), w, h, fn)


def coffee_mug(col=(232, 228, 220), steam=True):
    """Diner coffee mug on a saucer with optional steam."""
    w, h = 360, 380

    def fn(img, d, s):
        d.ellipse([20 * s, 300 * s, 340 * s, 370 * s], fill=(214, 210, 202, 255), outline=(170, 166, 158, 255), width=3 * s)
        d.rounded_rectangle([70 * s, 150 * s, 260 * s, 335 * s], 30 * s, fill=col + (255,), outline=(170, 166, 158, 255), width=3 * s)
        d.ellipse([70 * s, 130 * s, 260 * s, 175 * s], fill=(90, 56, 30, 255), outline=(170, 166, 158, 255), width=3 * s)
        d.arc([225 * s, 180 * s, 310 * s, 290 * s], -90, 90, fill=col + (255,), width=18 * s)
        d.rectangle([80 * s, 220 * s, 250 * s, 240 * s], fill=(186, 50, 40, 255))
        if steam:
            for k in range(3):
                x = 115 + k * 50
                pts = [((x + 14 * math.sin(i / 3 + k)) * s, (120 - i * 9) * s) for i in range(12)]
                d.line(pts, fill=(236, 232, 224, 110), width=6 * s)
    return _ss(("mug", col, steam), w, h, fn)


def napkin_sketch(lines=("3D-ЧИП", "ДЛЯ ИГР"), seed=3):
    """Paper napkin with a hand-drawn chip doodle and two scribbled lines."""
    w, h = 520, 420

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (246, 244, 238), seed, .08)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m)
        md.polygon([(10 * s, 20 * s), (W2 - 6 * s, 6 * s), (W2 - 14 * s, H2 - 10 * s), (4 * s, H2 - 20 * s)], fill=255)
        p.putalpha(m); img.alpha_composite(p)
        ink = (40, 60, 130, 255)
        for k in range(0, w, 26): d.line([(k * s, 30 * s), (k * s, 36 * s)], fill=(210, 206, 196, 255), width=2 * s)
        d.rectangle([60 * s, 90 * s, 200 * s, 230 * s], outline=ink, width=4 * s)
        d.rectangle([95 * s, 125 * s, 165 * s, 195 * s], outline=ink, width=3 * s)
        for k in range(5):
            y = 105 + k * 28
            d.line([(40 * s, y * s), (60 * s, y * s)], fill=ink, width=3 * s); d.line([(200 * s, y * s), (220 * s, y * s)], fill=ink, width=3 * s)
            x = 75 + k * 28
            d.line([(x * s, 70 * s), (x * s, 90 * s)], fill=ink, width=3 * s); d.line([(x * s, 230 * s), (x * s, 250 * s)], fill=ink, width=3 * s)
        d.line([(230 * s, 160 * s), (290 * s, 160 * s)], fill=ink, width=4 * s)
        d.polygon([(290 * s, 145 * s), (315 * s, 160 * s), (290 * s, 175 * s)], fill=ink)
        _text(d, (330 * s, 160 * s), "$$$", fs("BoldItalic", 56 * s), (40, 60, 130), "lm")
        for k, ln in enumerate(lines):
            _text(d, (60 * s, (300 + k * 54) * s), ln, fs("BoldItalic", 46 * s), (40, 60, 130), "lm")
    return _ss(("napkin", tuple(lines), seed), w, h, fn)


def people_grid(n=100, cols=10, cell=62, gone=0, gone_q=1.0, col=(236, 200, 120), gone_col=(200, 60, 46)):
    """Grid of little person icons; the last `gone` icons turn red and fade by `gone_q`."""
    rows = (n + cols - 1) // cols
    w, h = cols * cell, rows * cell
    gq = round(gone_q, 2)

    def fn(img, d, s):
        for i in range(n):
            r, c = divmod(i, cols)
            cx, cy = (c + .5) * cell, (r + .5) * cell
            if i >= n - gone:
                cc = tuple(int(col[j] * (1 - gq) + gone_col[j] * gq) for j in range(3)) + (int(255 * (1 - .75 * gq)),)
            else:
                cc = col + (255,)
            hr = cell * .14
            d.ellipse([(cx - hr) * s, (cy - cell * .32) * s, (cx + hr) * s, (cy - cell * .32 + 2 * hr) * s], fill=cc)
            d.rounded_rectangle([(cx - cell * .22) * s, (cy - cell * .02) * s, (cx + cell * .22) * s, (cy + cell * .36) * s], int(cell * .14) * s, fill=cc)
    return _ss(("people", n, cols, cell, gone, gq, col, gone_col), w, h, fn)


# ----------------------------------------------------------------- story27 (John Law)
def crossed_swords(col=((240, 240, 236), (130, 134, 146)), hilt=((255, 226, 150), (196, 132, 40))):
    """Two rapiers crossed in an X (generic, for a duel)."""
    w, h = 520, 520

    def fn(img, d, s):
        for sgn in (1, -1):
            lay = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            # vertical sword drawn centred, then rotated
            cx = w / 2
            bl = grad((int(18 * s), int(400 * s)), *col); m = Image.new("L", bl.size)
            ImageDraw.Draw(m).polygon([(0, 0), (18 * s, 0), (9 * s, 400 * s)], fill=255)
            bl = bl.transpose(Image.FLIP_TOP_BOTTOM); m = m.transpose(Image.FLIP_TOP_BOTTOM); bl.putalpha(m)
            lay.alpha_composite(bl, (int((cx - 9) * s), int(20 * s)))
            hg = grad((int(150 * s), int(22 * s)), *hilt); hm = Image.new("L", hg.size)
            ImageDraw.Draw(hm).rounded_rectangle([0, 0, hg.width - 1, hg.height - 1], 10 * s, fill=255); hg.putalpha(hm)
            lay.alpha_composite(hg, (int((cx - 75) * s), int(418 * s)))
            ld.rounded_rectangle([(cx - 11) * s, 438 * s, (cx + 11) * s, 494 * s], 6 * s, fill=(110, 70, 40, 255))
            ld.ellipse([(cx - 18) * s, 488 * s, (cx + 18) * s, 516 * s], fill=hilt[0] + (255,))
            ld.arc([(cx - 52) * s, 400 * s, (cx + 52) * s, 500 * s], 200, 340, fill=hilt[1] + (255,), width=6 * s)
            lay = lay.rotate(38 * sgn, Image.BICUBIC, center=(cx * s, 260 * s))
            img.alpha_composite(lay)
    return _ss(("swords", col, hilt), w, h, fn)


def colony_map(label="ЛУИЗИАНА", sub="МИССИСИПИ", seed=4, gold=0.0):
    """Old parchment map: coastline, a winding river, a compass rose; optional golden glow 'promised riches'."""
    w, h = 680, 560

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (226, 204, 160), seed, .28)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m)
        rng = random.Random(seed)
        edge = [(x * s, rng.uniform(0, 12) * s) for x in range(0, w + 1, 40)]
        edge += [((w - rng.uniform(0, 12)) * s, y * s) for y in range(0, h + 1, 40)]
        edge += [(x * s, (h - rng.uniform(0, 12)) * s) for x in range(w, -1, -40)]
        edge += [(rng.uniform(0, 12) * s, y * s) for y in range(h, -1, -40)]
        md.polygon(edge, fill=255); p.putalpha(m); img.alpha_composite(p)
        ink = (96, 66, 36, 255); lt = (96, 66, 36, 110); sea = (120, 140, 140, 90)
        # sea at bottom: gulf coast line
        coast = [(40 + k * 30, 470 + 22 * math.sin(k * .9) + rng.uniform(-6, 6)) for k in range(21)]
        d.polygon([(x * s, y * s) for x, y in coast] + [(w * s - 20 * s, H2 - 20 * s), (20 * s, H2 - 20 * s)], fill=(178, 182, 160, 255))
        d.line([(x * s, y * s) for x, y in coast], fill=ink, width=3 * s)
        for k in range(3):  # wave hatching
            for x in range(70, w - 60, 70):
                y = 515 + k * 14
                d.arc([(x - 14) * s, (y - 6) * s, (x + 14) * s, (y + 6) * s], 200, 340, fill=lt, width=2 * s)
        # river from top to coast
        pts = [(330 + 60 * math.sin(t * 5.2) + 20 * math.sin(t * 13), 40 + t * 430) for t in np.linspace(0, 1, 60)]
        d.line([(x * s, y * s) for x, y in pts], fill=(60, 96, 120, 255), width=7 * s, joint="curve")
        for b in (.25, .5, .7):  # tributaries
            x0, y0 = pts[int(b * 59)]
            d.line([(x0 * s, y0 * s), ((x0 - 140) * s, (y0 - 60) * s)], fill=(60, 96, 120, 200), width=3 * s)
            d.line([(x0 * s, y0 * s), ((x0 + 150) * s, (y0 - 40) * s)], fill=(60, 96, 120, 200), width=3 * s)
        for k in range(14):  # little mountain marks
            x, y = rng.uniform(60, 620), rng.uniform(70, 380)
            if abs(x - 330) < 90 or (x > 500 and y < 180): continue
            d.line([((x - 16) * s, (y + 12) * s), (x * s, (y - 12) * s), ((x + 16) * s, (y + 12) * s)], fill=lt, width=2 * s)
        # compass rose
        cx, cy = 580, 110
        for a, L in ((0, 46), (90, 46), (180, 46), (270, 46), (45, 26), (135, 26), (225, 26), (315, 26)):
            r = math.radians(a)
            d.polygon([(cx * s, cy * s), ((cx + 8 * math.cos(r + 1.57)) * s, (cy + 8 * math.sin(r + 1.57)) * s),
                       ((cx + L * math.cos(r)) * s, (cy + L * math.sin(r)) * s)], fill=ink)
        _text(d, (cx * s, (cy - 58) * s), "N", fs("Bold", 26 * s), ink[:3], "mm")
        _text(d, (180 * s, 440 * s), label, fs("BoldItalic", 48 * s), ink[:3], "mm")
        _text(d, (420 * s, 300 * s), sub, fs("Italic", 30 * s), (60, 96, 120), "lm")
        d.rectangle([14 * s, 14 * s, W2 - 14 * s, H2 - 14 * s], outline=lt, width=2 * s)
    base = _ss(("map", label, sub, seed), w, h, fn)
    gq = round(gold, 2)
    if gq <= 0: return base
    key = ("mapgold", label, sub, seed, gq)
    if key in _C: return _C[key]
    out = base.copy()
    gl = Image.new("L", out.size); gd = ImageDraw.Draw(gl)
    for (x, y) in ((180, 300), (470, 210), (300, 120)):
        gd.ellipse([x - 70, y - 70, x + 70, y + 70], fill=int(200 * gq))
    glow = Image.new("RGBA", out.size, (255, 210, 110, 0)); glow.putalpha(gl.filter(ImageFilter.GaussianBlur(30)))
    out.alpha_composite(glow)
    od = ImageDraw.Draw(out)
    for (x, y) in ((180, 300), (470, 210), (300, 120)):
        od.ellipse([x - 24, y - 24, x + 24, y + 24], fill=(255, 214, 110, int(255 * gq)), outline=(170, 110, 30, int(255 * gq)), width=3)
        od.ellipse([x - 14, y - 14, x + 14, y + 14], outline=(190, 130, 40, int(255 * gq)), width=2)
    _C[key] = out
    return out


def street_plaque(line1="RUE", line2="QUINCAMPOIX", col=(28, 50, 96)):
    """Enamel Paris-style street plaque (generic)."""
    w, h = 640, 220

    def fn(img, d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], 26 * s, fill=(236, 232, 220, 255))
        d.rounded_rectangle([12 * s, 12 * s, (w - 12) * s, (h - 12) * s], 18 * s, fill=col + (255,))
        d.rounded_rectangle([24 * s, 24 * s, (w - 24) * s, (h - 24) * s], 12 * s, outline=(236, 232, 220, 255), width=4 * s)
        _text(d, (w / 2 * s, 74 * s), line1, inter("Bold", 34 * s), (236, 232, 220), "mm")
        _text(d, (w / 2 * s, 140 * s), line2, inter("Black", 64 * s), (236, 232, 220), "mm")
    return _ss(("plaque", line1, line2, col), w, h, fn)


def treasure_chest(open_=1.0, coins=1.0):
    """Wooden chest; lid opens by open_ (0..1); coins=0 -> empty inside."""
    w, h = 520, 440
    o, c = round(open_, 2), round(coins, 2)

    def fn(img, d, s):
        wood, dark, band = (130, 84, 44, 255), (70, 44, 24, 255), (214, 160, 70, 255)
        if o > .5:  # open lid stands up behind the box
            d.rounded_rectangle([40 * s, 60 * s, 480 * s, 200 * s], 18 * s, fill=(110, 70, 36, 255), outline=dark, width=5 * s)
            for x in (70, 450):
                d.rectangle([(x - 14) * s, 64 * s, (x + 14) * s, 200 * s], fill=band)
            d.rectangle([50 * s, 190 * s, 470 * s, 250 * s], fill=(34, 22, 14, 255))
            if c > 0:
                rng = random.Random(3)
                for k in range(int(40 * c)):
                    x, y = rng.uniform(70, 450), rng.uniform(200, 250)
                    d.ellipse([(x - 22) * s, (y - 10) * s, (x + 22) * s, (y + 10) * s], fill=(255, 214, 110, 255), outline=(170, 110, 30, 255), width=2 * s)
        d.rounded_rectangle([40 * s, 240 * s, 480 * s, 430 * s], 14 * s, fill=wood, outline=dark, width=5 * s)
        for x in (70, 450):
            d.rectangle([(x - 14) * s, 240 * s, (x + 14) * s, 430 * s], fill=band)
        for y in (300, 370):
            d.line([(48 * s, y * s), (472 * s, y * s)], fill=dark, width=3 * s)
        d.rounded_rectangle([230 * s, 260 * s, 290 * s, 330 * s], 8 * s, fill=band, outline=dark, width=3 * s)
        d.ellipse([252 * s, 282 * s, 268 * s, 298 * s], fill=dark)
        if o <= .5:  # closed domed lid
            d.chord([40 * s, 130 * s, 480 * s, 350 * s], 180, 360, fill=wood, outline=dark, width=5 * s)
            d.rectangle([40 * s, 226 * s, 480 * s, 250 * s], fill=wood, outline=dark, width=4 * s)
            for x in (70, 450):
                d.rectangle([(x - 14) * s, 200 * s, (x + 14) * s, 250 * s], fill=band)
    return _ss(("chest", o, c), w, h, fn)


# ----------------------------------------------------------------- story28 (WeWork)
def private_jet(col=(236, 236, 240), stripe=(214, 160, 70)):
    """Generic business jet, side view (no markings)."""
    w, h = 900, 340

    def fn(img, d, s):
        body, dark = col + (255,), (150, 154, 166, 255)
        # tail fin + stabiliser
        d.polygon([(700 * s, 150 * s), (790 * s, 20 * s), (850 * s, 20 * s), (800 * s, 160 * s)], fill=body, outline=dark)
        d.polygon([(760 * s, 40 * s), (880 * s, 36 * s), (880 * s, 54 * s), (770 * s, 58 * s)], fill=body, outline=dark)
        # fuselage
        d.rounded_rectangle([90 * s, 140 * s, 830 * s, 230 * s], 45 * s, fill=body, outline=dark, width=2 * s)
        d.polygon([(40 * s, 200 * s), (120 * s, 140 * s), (160 * s, 140 * s), (160 * s, 230 * s), (90 * s, 230 * s)], fill=body)
        d.ellipse([20 * s, 170 * s, 120 * s, 230 * s], fill=body)
        # cockpit window
        d.polygon([(70 * s, 176 * s), (110 * s, 152 * s), (150 * s, 152 * s), (140 * s, 176 * s)], fill=(40, 52, 70, 255))
        # cabin windows
        for k in range(8):
            x = 220 + k * 52
            d.ellipse([x * s, 162 * s, (x + 26) * s, 188 * s], fill=(40, 52, 70, 255))
        d.rectangle([150 * s, 204 * s, 820 * s, 214 * s], fill=stripe + (255,))
        # engine on the rear fuselage
        d.rounded_rectangle([600 * s, 110 * s, 760 * s, 160 * s], 25 * s, fill=(210, 212, 220, 255), outline=dark, width=2 * s)
        d.ellipse([594 * s, 112 * s, 616 * s, 158 * s], fill=(60, 64, 72, 255))
        # wing (seen slightly from below)
        d.polygon([(330 * s, 215 * s), (520 * s, 215 * s), (420 * s, 320 * s), (370 * s, 320 * s)], fill=(206, 208, 216, 255), outline=dark)
        d.polygon([(370 * s, 320 * s), (420 * s, 320 * s), (424 * s, 296 * s), (380 * s, 296 * s)], fill=(190, 194, 204, 255))
    return _ss(("jet", col, stripe), w, h, fn)


def beer_glass(fill=1.0, w=240, h=420):
    """Pint glass of beer with a foam head."""
    f = round(fill, 2)

    def fn(img, d, s):
        top, bot = 20, h - 20
        lx0, rx0, lx1, rx1 = 20, w - 20, 50, w - 50
        def xl(y): return lx0 + (lx1 - lx0) * (y - top) / (bot - top)
        def xr(y): return rx0 + (rx1 - rx0) * (y - top) / (bot - top)
        d.polygon([(lx0 * s, top * s), (rx0 * s, top * s), (rx1 * s, bot * s), (lx1 * s, bot * s)], fill=(220, 230, 236, 60))
        ly = bot - (bot - top - 60) * f
        if f > 0:
            beer = grad((w * s, h * s), (250, 196, 70), (196, 116, 24))
            m = Image.new("L", beer.size)
            ImageDraw.Draw(m).polygon([(xl(ly) * s, ly * s), (xr(ly) * s, ly * s), (rx1 * s, (bot - 6) * s), (lx1 * s, (bot - 6) * s)], fill=255)
            beer.putalpha(m); img.alpha_composite(beer)
            rng = random.Random(5)
            for k in range(26):
                y = rng.uniform(ly + 20, bot - 20); x = rng.uniform(xl(y) + 14, xr(y) - 14); r = rng.uniform(2, 5)
                d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(255, 236, 170, 200))
            fy = ly - 50
            for k in range(7):
                x = xl(ly) + 10 + k * (xr(ly) - xl(ly) - 20) / 6
                d.ellipse([(x - 30) * s, (fy - 6 + (k % 2) * 10) * s, (x + 30) * s, (fy + 54) * s], fill=(252, 248, 236, 255))
            d.rectangle([(xl(ly) + 2) * s, (fy + 26) * s, (xr(ly) - 2) * s, (ly + 6) * s], fill=(252, 248, 236, 255))
        d.line([(lx0 * s, top * s), (lx1 * s, bot * s), (rx1 * s, bot * s), (rx0 * s, top * s)], fill=(230, 236, 240, 220), width=4 * s)
        d.line([((lx0 + 18) * s, (top + 40) * s), ((lx1 + 14) * s, (bot - 40) * s)], fill=(255, 255, 255, 90), width=8 * s)
    return _ss(("beer", f, w, h), w, h, fn)


def tm_certificate(mark="WE", owner="А. НЕЙМАН", price="$5,9 МЛН", seed=8):
    """Trademark assignment paper: big serif mark with ®, owner line and price."""
    w, h = 600, 520

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, (242, 236, 220), seed, .12); img.alpha_composite(p)
        d.rectangle([10 * s, 10 * s, W2 - 10 * s, H2 - 10 * s], outline=(150, 120, 70, 255), width=3 * s)
        d.rectangle([22 * s, 22 * s, W2 - 22 * s, H2 - 22 * s], outline=(190, 160, 110, 255), width=1 * s)
        _text(d, (W2 / 2, 70 * s), "ТОВАРНЫЙ ЗНАК", inter("Black", 34 * s), (60, 46, 30), "mm")
        _text(d, (W2 / 2, 220 * s), mark, fs("Bold", 190 * s), (40, 30, 20), "mm")
        bb = d.textbbox((W2 / 2, 220 * s), mark, font=fs("Bold", 190 * s), anchor="mm")
        _text(d, (bb[2] + 8 * s, bb[1] + 10 * s), "®", fs("Bold", 50 * s), (40, 30, 20), "lt")
        d.line([(60 * s, 345 * s), (W2 - 60 * s, 345 * s)], fill=(120, 100, 70, 255), width=2 * s)
        _text(d, (60 * s, 385 * s), "ПРОДАВЕЦ", inter("Bold", 22 * s), (120, 100, 70), "lm")
        _text(d, (W2 - 60 * s, 385 * s), owner, fs("Bold", 36 * s), (40, 30, 20), "rm")
        _text(d, (60 * s, 445 * s), "ЦЕНА", inter("Bold", 22 * s), (120, 100, 70), "lm")
        _text(d, (W2 - 60 * s, 445 * s), price, fs("Bold", 40 * s), (150, 40, 30), "rm")
    return _ss(("tmcert", mark, owner, price, seed), w, h, fn)


def cowork_desk(n=4, seed=2):
    """Long shared desk with laptops and lamps (coworking)."""
    w, h = 900, 360

    def fn(img, d, s):
        rng = random.Random(seed)
        # pendant lamps
        for k in range(3):
            x = 180 + k * 270
            d.line([(x * s, 0), (x * s, 70 * s)], fill=(120, 110, 90, 255), width=3 * s)
            d.polygon([((x - 50) * s, 120 * s), ((x + 50) * s, 120 * s), ((x + 22) * s, 70 * s), ((x - 22) * s, 70 * s)], fill=(214, 160, 70, 255))
            d.ellipse([(x - 30) * s, 112 * s, (x + 30) * s, 130 * s], fill=(255, 236, 170, 255))
        # desk
        d.rectangle([20 * s, 250 * s, 880 * s, 272 * s], fill=(150, 104, 60, 255))
        d.rectangle([20 * s, 272 * s, 880 * s, 282 * s], fill=(96, 64, 36, 255))
        for x in (60, 840):
            d.rectangle([(x - 8) * s, 282 * s, (x + 8) * s, 360 * s], fill=(60, 60, 64, 255))
        # laptops (open, seen from behind) + mugs
        for k in range(n):
            x = 130 + k * (640 / max(1, n - 1))
            d.polygon([((x - 70) * s, 250 * s), ((x + 70) * s, 250 * s), ((x + 62) * s, 160 * s), ((x - 62) * s, 160 * s)], fill=(190, 194, 204, 255), outline=(120, 124, 134, 255))
            d.ellipse([(x - 10) * s, 196 * s, (x + 10) * s, 216 * s], fill=(236, 238, 242, 255))
            if rng.random() < .7:
                mx = x + 95
                d.rounded_rectangle([(mx - 16) * s, 214 * s, (mx + 16) * s, 250 * s], 6 * s, fill=(236, 230, 218, 255))
    return _ss(("cowork", n, seed), w, h, fn)


def reply_coupon(country="ИТАЛИЯ", value="1 ЦЕНТ", seed=5, col=(214, 226, 200), ink=(40, 84, 60)):
    """Generic international postal reply coupon (invented design): guilloche frame, globe, country and value."""
    w, h = 640, 400

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        p = _paper_tex(W2, H2, col, seed, .14)
        m = Image.new("L", (W2, H2)); md = ImageDraw.Draw(m)
        md.rectangle([0, 0, W2 - 1, H2 - 1], fill=255)
        for y in range(10 * s, H2, 24 * s):  # perforated left/right edges
            md.ellipse([-8 * s, y - 8 * s, 8 * s, y + 8 * s], fill=0)
            md.ellipse([W2 - 8 * s, y - 8 * s, W2 + 8 * s, y + 8 * s], fill=0)
        p.putalpha(m); img.alpha_composite(p)
        ik = ink + (255,); lt = ink + (70,)
        d.rectangle([20 * s, 16 * s, W2 - 20 * s, H2 - 16 * s], outline=ik, width=3 * s)
        for k in range(0, w - 60, 14):
            d.arc([(26 + k) * s, 22 * s, (40 + k) * s, 34 * s], 0, 180, fill=lt, width=1 * s)
            d.arc([(26 + k) * s, H2 - 34 * s, (40 + k) * s, H2 - 22 * s], 180, 360, fill=lt, width=1 * s)
        _text(d, (W2 / 2, 66 * s), "МЕЖДУНАРОДНЫЙ", inter("Black", 30 * s), ink, "mm")
        _text(d, (W2 / 2, 104 * s), "ПОЧТОВЫЙ КУПОН", inter("Black", 30 * s), ink, "mm")
        cx, cy, r = 140 * s, 236 * s, 74 * s  # globe
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ik, width=3 * s)
        for k in (-.5, 0, .5):
            d.ellipse([cx - r * abs(math.cos(k * 2)) * .9 - 2, cy - r, cx + r * abs(math.cos(k * 2)) * .9 + 2, cy + r], outline=lt, width=2 * s)
        for k in (-.5, 0, .5):
            yy = cy + k * r * 1.2
            hw = math.sqrt(max(0, r * r - (yy - cy) ** 2))
            d.line([(cx - hw, yy), (cx + hw, yy)], fill=lt, width=2 * s)
        d.line([(cx, cy - r), (cx, cy + r)], fill=lt, width=2 * s)
        _text(d, (420 * s, 180 * s), country, fs("Bold", 46 * s), ink, "mm")
        d.line([(260 * s, 222 * s), (580 * s, 222 * s)], fill=lt, width=2 * s)
        _text(d, (420 * s, 270 * s), value, fs("Bold", 62 * s), (150, 40, 30), "mm")
        _text(d, (W2 / 2, 352 * s), "ОБМЕН НА ПОЧТОВЫЕ МАРКИ", inter("Bold", 20 * s), ink, "mm")
    return _ss(("coupon", country, value, seed, col, ink), w, h, fn)


def newspaper_page(masthead="ГАЗЕТА", headline=("РАССЛЕДОВАНИЕ",), date="ИЮЛЬ 1920", seed=8):
    """Generic broadsheet front page (invented masthead text, no real logo): headline + column lines."""
    w, h = 620, 760

    def fn(img, d, s):
        W2, H2 = w * s, h * s
        img.alpha_composite(_paper_tex(W2, H2, (232, 224, 204), seed, .14))
        ik = (30, 24, 18, 255); lt = (90, 80, 66, 150)
        _text(d, (W2 / 2, 70 * s), masthead, fs("Bold", 64 * s), ik, "mm")
        d.line([(30 * s, 120 * s), (W2 - 30 * s, 120 * s)], fill=ik, width=3 * s)
        _text(d, (36 * s, 140 * s), "БОСТОН", inter("Bold", 18 * s), ik, "lm")
        _text(d, (W2 - 36 * s, 140 * s), date, inter("Bold", 18 * s), ik, "rm")
        d.line([(30 * s, 160 * s), (W2 - 30 * s, 160 * s)], fill=ik, width=1 * s)
        y = 220
        for ln in headline:
            _text(d, (W2 / 2, y * s), ln, inter("Black", 56 * s), ik, "mm"); y += 70
        rng = random.Random(seed)
        y += 10
        cols = 3; cw = (w - 60 - (cols - 1) * 20) / cols
        for c in range(cols):
            x0 = 30 + c * (cw + 20)
            yy = y
            while yy < h - 40:
                ln = cw * rng.uniform(.7, 1.0)
                d.line([(x0 * s, yy * s), ((x0 + ln) * s, yy * s)], fill=lt, width=4 * s)
                yy += 18
    return _ss(("news", masthead, headline, date, seed), w, h, fn)


# ----------------------------------------------------------------- story30 (McDonald brothers & Kroc, 1954–1961)
def burger(w=360):
    """Generic burger seen from the side: sesame bun, lettuce, cheese, patty, bottom bun."""
    h = int(w * .78)

    def fn(img, d, s):
        W2 = w * s; u = w / 360 * s
        d.rounded_rectangle([18 * u, 196 * u, W2 - 18 * u, 262 * u], 26 * u, fill=(206, 140, 66, 255))     # bottom bun
        d.rounded_rectangle([10 * u, 150 * u, W2 - 10 * u, 204 * u], 24 * u, fill=(96, 52, 30, 255))      # patty
        for k in range(9):
            x = 30 + k * 37
            d.ellipse([(x - 4) * u, 160 * u, (x + 4) * u, 168 * u], fill=(70, 36, 20, 255))
        d.polygon([(14 * u, 150 * u), (W2 - 14 * u, 150 * u), (W2 - 40 * u, 176 * u), (W2 / 2, 158 * u), (40 * u, 178 * u)], fill=(246, 186, 52, 255))  # cheese
        pts = [(6 * u, 140 * u)]
        for k in range(13):
            pts.append(((6 + k * 27 + 13) * u, (152 if k % 2 == 0 else 138) * u))
        pts += [(W2 - 6 * u, 140 * u), (W2 - 6 * u, 128 * u), (6 * u, 128 * u)]
        d.polygon(pts, fill=(118, 170, 62, 255))                                                           # lettuce
        d.pieslice([14 * u, 10 * u, W2 - 14 * u, 250 * u], 180, 360, fill=(222, 154, 70, 255))             # top bun
        d.rectangle([14 * u, 126 * u, W2 - 14 * u, 136 * u], fill=(222, 154, 70, 255))
        d.arc([44 * u, 28 * u, W2 - 120 * u, 200 * u], 200, 250, fill=(255, 214, 150, 200), width=int(10 * u))
        rng = random.Random(3)
        for _ in range(16):
            a = rng.uniform(math.pi * 1.08, math.pi * 1.92); r = rng.uniform(.25, .9)
            x = W2 / 2 + math.cos(a) * (W2 / 2 - 30 * u) * r; y = 130 * u + math.sin(a) * 105 * u * r
            d.ellipse([x - 6 * u, y - 3 * u, x + 6 * u, y + 3 * u], fill=(255, 240, 206, 255))
    return _ss(("burger", w), w, h, fn)


def fries_box(w=220):
    """Paper box of fries (plain cream/brown stripes, no branding)."""
    h = int(w * 1.3)

    def fn(img, d, s):
        u = w / 220 * s
        rng = random.Random(5)
        for k in range(11):
            x = (34 + k * 15 + rng.uniform(-4, 4)) * u; top = rng.uniform(6, 60) * u; tilt = rng.uniform(-12, 12) * u
            d.polygon([(x - 7 * u, 150 * u), (x + 7 * u, 150 * u), (x + 7 * u + tilt, top), (x - 7 * u + tilt, top)], fill=(250, 206, 92, 255), outline=(206, 150, 50, 255))
        box = [(16 * u, 110 * u), ((w - 16) * u, 110 * u), ((w - 40) * u, (h - 6) * u), (40 * u, (h - 6) * u)]
        g = grad((w * s, h * s), (236, 222, 196), (190, 170, 140)); m = Image.new("L", g.size); ImageDraw.Draw(m).polygon(box, fill=255)
        g.putalpha(m); img.alpha_composite(g)
        for k in range(4):
            x0 = 40 + k * 44
            d.polygon([(x0 * u, 116 * u), ((x0 + 18) * u, 116 * u), ((x0 + 14) * u, (h - 10) * u), ((x0 + 4) * u, (h - 10) * u)], fill=(176, 60, 44, 200))
        d.arc([16 * u, 80 * u, (w - 16) * u, 140 * u], 0, 180, fill=(150, 130, 100, 255), width=int(3 * u))
    return _ss(("fries", w), w, h, fn)


def milkshake_mixer(spindles=5, w=520, spin=0.0):
    """1950s multi-spindle milkshake mixer: chrome head, N spindles with steel cups, green enamel base."""
    h = 520

    def fn(img, d, s):
        u = s
        base_c = (110, 168, 140, 255); dk = (60, 100, 82, 255); chrome = (220, 226, 230, 255); shd = (150, 158, 164, 255)
        d.rounded_rectangle([40 * u, 460 * u, (w - 40) * u, 510 * u], 20 * u, fill=base_c, outline=dk, width=3 * u)
        d.rounded_rectangle([(w / 2 - 34) * u, 120 * u, (w / 2 + 34) * u, 470 * u], 14 * u, fill=base_c, outline=dk, width=3 * u)
        hg = grad((w * s, 110 * s), (246, 248, 250), (150, 156, 164)); hm = Image.new("L", hg.size)
        ImageDraw.Draw(hm).rounded_rectangle([30 * u, 10 * u, (w - 30) * u, 100 * u], 46 * u, fill=255); hg.putalpha(hm)
        img.alpha_composite(hg, (0, 20 * s))
        d.rounded_rectangle([30 * u, 30 * u, (w - 30) * u, 120 * u], 46 * u, outline=shd, width=3 * u)
        d.line([(70 * u, 52 * u), ((w - 70) * u, 52 * u)], fill=(255, 255, 255, 180), width=6 * u)
        n = spindles
        for k in range(n):
            x = 80 + k * (w - 160) / max(1, n - 1) if n > 1 else w / 2
            if abs(x - w / 2) < 40 and n > 1: x += 0  # spindles pass in front of the column
            d.rectangle([(x - 5) * u, 120 * u, (x + 5) * u, 300 * u], fill=chrome)
            sw = 10 * math.sin(spin * 9 + k)
            d.ellipse([(x - 16 + sw * .3) * u, 292 * u, (x + 16 + sw * .3) * u, 308 * u], fill=shd)
            cup = [((x - 34) * u, 250 * u), ((x + 34) * u, 250 * u), ((x + 24) * u, 430 * u), ((x - 24) * u, 430 * u)]
            cg = grad((w * s, h * s), (238, 242, 244), (130, 138, 146)); cm = Image.new("L", cg.size); ImageDraw.Draw(cm).polygon(cup, fill=255)
            cg.putalpha(cm); img.alpha_composite(cg)
            d.polygon(cup, outline=shd, width=2 * u)
            d.line([((x - 22) * u, 262 * u), ((x - 16) * u, 420 * u)], fill=(255, 255, 255, 170), width=5 * u)
            d.rounded_rectangle([(x - 38) * u, 244 * u, (x + 38) * u, 256 * u], 5 * u, fill=chrome)
            d.rectangle([(x - 20) * u, 430 * u, (x + 20) * u, 460 * u], fill=dk)
    return _ss(("mixer", spindles, w, round(spin, 1)), w, h, fn)


def roadside_sign(text="МАКДОНАЛДС", sub="ГАМБУРГЕРЫ", lit=1.0, col=(214, 52, 40), w=640):
    """1950s roadside drive-in sign on a pole: box with neon border, big name, small line, arrow of bulbs (no logo)."""
    h = 560

    def fn(img, d, s):
        u = s
        d.rectangle([(w / 2 - 14) * u, 280 * u, (w / 2 + 14) * u, h * u], fill=(90, 84, 80, 255))
        g = grad((w * s, 260 * s), col, tuple(int(v * .6) for v in col)); m = Image.new("L", g.size)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, 250 * s], 26 * s, fill=255); g.putalpha(m)
        img.alpha_composite(g, (0, 40 * s))
        neon = (255, 236, 170, int(120 + 135 * lit))
        d.rounded_rectangle([12 * u, 52 * u, (w - 12) * u, 278 * u], 20 * u, outline=neon, width=6 * u)
        z = 96
        while z > 30 and inter("Black", z * u).getlength(text) > (w - 80) * u: z -= 2
        tc = (255, 246, 222) if lit > .5 else (190, 170, 150)
        _text(d, (w / 2 * u, 150 * u), text, inter("Black", z * u), tc, "mm")
        _text(d, (w / 2 * u, 232 * u), sub, inter("Bold", 32 * u), (255, 220, 160), "mm")
        nb = max(5, int((w - 120) / 50))
        for k in range(nb):  # row of bulbs on top
            x = w / 2 + (k - (nb - 1) / 2) * 50
            on = lit > .5 and (k % 2 == 0 or lit > .9)
            d.ellipse([(x - 9) * u, 12 * u, (x + 9) * u, 30 * u], fill=(255, 230, 150, 255) if on else (110, 96, 80, 255))
    return _ss(("rsign", text, sub, round(lit, 2), col, w), w, h, fn)


# ----------------------------------------------------------------- story31 (Pets.com, 2000)
def pet_food_bag(label="КОРМ", sub="ДЛЯ СОБАК", kg="20 КГ", col=(196, 120, 52), w=360):
    """Generic big paper sack of pet food: folded top, paw print, label (invented, no brand)."""
    h = int(w * 1.32)

    def fn(img, d, s):
        u = w / 360 * s
        body = [(26 * u, 70 * u), ((w - 26) * u, 70 * u), ((w - 10) * u, (h - 14) * u), (10 * u, (h - 14) * u)]
        g = grad((w * s, h * s), tuple(min(255, c + 40) for c in col), tuple(int(c * .55) for c in col))
        m = Image.new("L", g.size); ImageDraw.Draw(m).polygon(body, fill=255); g.putalpha(m); img.alpha_composite(g)
        d.polygon(body, outline=tuple(int(c * .45) for c in col) + (255,), width=int(3 * u))
        d.rounded_rectangle([20 * u, 30 * u, (w - 20) * u, 82 * u], 8 * u, fill=tuple(int(c * .8) for c in col) + (255,))   # folded top
        for k in range(12):
            x = 34 + k * (w - 68) / 11
            d.line([(x * u, 40 * u), (x * u, 72 * u)], fill=tuple(int(c * .6) for c in col) + (255,), width=int(2 * u))
        d.rounded_rectangle([46 * u, 130 * u, (w - 46) * u, 300 * u], 18 * u, fill=(250, 240, 218, 255))
        z = 70
        while z > 24 and inter("Black", z * u).getlength(label) > (w - 120) * u: z -= 2
        _text(d, (w / 2 * u, 196 * u), label, inter("Black", z * u), (60, 34, 16), "mm")
        _text(d, (w / 2 * u, 262 * u), sub, inter("Bold", 30 * u), (150, 80, 40), "mm")
        cx, cy = w / 2, 370                                                         # paw print
        pc = (250, 236, 210, 230)
        d.ellipse([(cx - 36) * u, (cy - 10) * u, (cx + 36) * u, (cy + 46) * u], fill=pc)
        for dx, dy in ((-44, -34), (-16, -58), (16, -58), (44, -34)):
            d.ellipse([(cx + dx - 14) * u, (cy + dy - 18) * u, (cx + dx + 14) * u, (cy + dy + 18) * u], fill=pc)
        _text(d, ((w - 46) * u, (h - 50) * u), kg, inter("Black", 34 * u), (255, 240, 214), "rm")
    return _ss(("petbag", label, sub, kg, col, w), w, h, fn)


def shipping_box(w=360, label="ДОСТАВКА", tape=(206, 170, 110)):
    """Closed cardboard shipping box in 3/4 view with tape and a label."""
    h = int(w * .86)

    def fn(img, d, s):
        u = w / 360 * s
        top = [(40 * u, 70 * u), (230 * u, 20 * u), (340 * u, 70 * u), (150 * u, 120 * u)]
        front = [(40 * u, 70 * u), (150 * u, 120 * u), (150 * u, 300 * u), (40 * u, 250 * u)]
        side = [(150 * u, 120 * u), (340 * u, 70 * u), (340 * u, 250 * u), (150 * u, 300 * u)]
        d.polygon(top, fill=(214, 172, 116, 255)); d.polygon(front, fill=(170, 124, 74, 255)); d.polygon(side, fill=(196, 150, 96, 255))
        for p in (top, front, side): d.polygon(p, outline=(110, 76, 40, 255), width=int(2 * u))
        d.polygon([(130 * u, 45 * u), (152 * u, 40 * u), (245 * u, 90 * u), (222 * u, 96 * u)], fill=tape + (255,))
        d.polygon([(222 * u, 96 * u), (245 * u, 90 * u), (245 * u, 170 * u), (222 * u, 176 * u)], fill=tape + (255,))
        lab = [(262 * u, 120 * u), (326 * u, 104 * u), (326 * u, 160 * u), (262 * u, 176 * u)]
        d.polygon(lab, fill=(246, 240, 226, 255))
        for k in range(3):
            d.line([(270 * u, (136 + k * 12) * u), (318 * u, (122 + k * 12) * u)], fill=(120, 110, 100, 255), width=int(2 * u))
        _text(d, (95 * u, 190 * u), "↑↑", inter("Black", 34 * u), (90, 60, 30), "mm")
    return _ss(("shipbox", w, label, tape), w, h, fn)


def plain_sock(w=220, col=(214, 210, 200), stripe=(186, 60, 48)):
    """A plain striped sock (no face, no character) — stands in for 'the sock mascot' without drawing it."""
    h = int(w * 1.5)

    def fn(img, d, s):
        u = w / 220 * s
        d.rounded_rectangle([60 * u, 10 * u, 150 * u, 240 * u], 30 * u, fill=col + (255,))
        dk = tuple(int(c * .82) for c in col) + (255,)
        d.rounded_rectangle([60 * u, 190 * u, 212 * u, 296 * u], 52 * u, fill=col + (255,))
        d.arc([120 * u, 190 * u, 190 * u, 296 * u], 300, 60, fill=dk, width=int(5 * u))      # toe seam
        for k in range(3):
            y = 30 + k * 26
            d.rectangle([60 * u, y * u, 150 * u, (y + 12) * u], fill=stripe + (255,))
        d.rounded_rectangle([56 * u, 4 * u, 154 * u, 22 * u], 8 * u, fill=tuple(int(c * .9) for c in col) + (255,))
    return _ss(("sock", w, col, stripe), w, h, fn)


def lotto_ball(n=7, r=90, col=(214, 52, 40)):
    """Glossy lottery ball: coloured sphere with a white disc and the number."""
    w = h = 2 * r + 8

    def fn(img, d, s):
        c = (w / 2 * s, h / 2 * s); R = r * s
        for k in range(28, 0, -1):
            f = k / 28
            cc = tuple(min(255, int(v * (.55 + .45 * (1 - f)) + 60 * (1 - f) ** 2)) for v in col)
            d.ellipse([c[0] - R * f, c[1] - R * f, c[0] + R * f, c[1] + R * f], fill=cc + (255,))
        rr = R * .5
        d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], fill=(250, 246, 238, 255))
        _text(d, c, str(n), inter("Black", int(r * .58) * s), (30, 26, 24), "mm")
        d.ellipse([c[0] - R * .62, c[1] - R * .74, c[0] - R * .18, c[1] - R * .44], fill=(255, 255, 255, 150))
    return _ss(("lball", n, r, col), w, h, fn)


def lotto_slip(marks=(8, 11, 13, 15, 19, 20), title="ЛОТЕРЕЯ ВИРДЖИНИИ", sub="6 ИЗ 44", seed=3, w=560):
    """Paper lottery slip with a 1..44 number grid; `marks` are circled in red."""
    h = int(w * 1.32)

    def fn(img, d, s):
        u = w / 560 * s
        W2, H2 = int(w * s), int(h * s)
        paper = _paper_tex(W2, H2, (246, 240, 226), seed)
        m = Image.new("L", (W2, H2)); ImageDraw.Draw(m).rounded_rectangle([0, 0, W2 - 1, H2 - 1], 18 * u, fill=255)
        paper.putalpha(m); img.alpha_composite(paper)
        d.rounded_rectangle([0, 0, W2 - 1, 96 * u], 18 * u, fill=(40, 70, 130, 255))
        d.rectangle([0, 60 * u, W2 - 1, 96 * u], fill=(40, 70, 130, 255))
        _text(d, (W2 / 2, 50 * u), title, inter("Black", int(34 * u)), (250, 244, 230), "mm")
        _text(d, (W2 / 2, 128 * u), sub, inter("Bold", int(26 * u)), (40, 70, 130), "mm")
        cols, cell = 7, 66 * u
        x0 = W2 / 2 - cols * cell / 2 + cell / 2; y0 = 196 * u
        for n in range(1, 45):
            i = (n - 1) % cols; j = (n - 1) // cols
            cx, cy = x0 + i * cell, y0 + j * cell
            d.rounded_rectangle([cx - 26 * u, cy - 22 * u, cx + 26 * u, cy + 22 * u], 6 * u, outline=(196, 120, 110, 255), width=int(2 * u))
            _text(d, (cx, cy), str(n), inter("Bold", int(24 * u)), (120, 70, 60), "mm")
            if n in marks:
                d.ellipse([cx - 31 * u, cy - 31 * u, cx + 31 * u, cy + 31 * u], outline=(206, 34, 30, 255), width=int(5 * u))
        y = H2 - 46 * u; x = 40 * u; rng = random.Random(seed)
        while x < W2 - 40 * u:
            bw = rng.choice((2, 2, 3, 5)) * u
            d.rectangle([x, y - 16 * u, x + bw, y + 16 * u], fill=(40, 30, 22, 255)); x += bw + rng.choice((2, 3, 4)) * u
    return _ss(("lslip", tuple(marks), title, sub, seed, w), w, h, fn)


def slip_stack(n=8, w=300, seed=2):
    """A tall messy stack of printed lottery slips (paper edges)."""
    h = int(n * 30 + w * .4 + 50)

    def fn(img, d, s):
        u = w / 300 * s; rng = random.Random(seed)
        for k in range(n * 3):
            y = (h - 40) * s - k * 10 * u
            dx = rng.uniform(-12, 12) * u
            tone = rng.choice(((246, 240, 226), (238, 230, 212), (250, 246, 236)))
            d.rounded_rectangle([20 * u + dx, y - 12 * u, w * s - 20 * u + dx, y], 3 * u, fill=tone + (255,), outline=(150, 136, 112, 255), width=max(1, int(u)))
            if k % 3 == 0: d.line([(20 * u + dx, y - 6 * u), (w * s - 20 * u + dx, y - 6 * u)], fill=(40, 70, 130, 120), width=max(1, int(u)))
        yt = (h - 40) * s - (n * 3 - 1) * 10 * u - 12 * u
        d.rounded_rectangle([20 * u, yt - int(w * .3) * u, w * s - 20 * u, yt + 4 * u], 4 * u, fill=(250, 246, 236, 255), outline=(150, 136, 112, 255), width=max(1, int(u)))
        d.rectangle([20 * u, yt - int(w * .3) * u, w * s - 20 * u, yt - int(w * .3) * u + 22 * u], fill=(40, 70, 130, 255))
    return _ss(("sstack", n, w, seed), w, h, fn)
