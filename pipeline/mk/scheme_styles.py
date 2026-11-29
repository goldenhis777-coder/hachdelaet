"""Макеты стилей схем для «Рынков» (Седой): одна и та же схема в 4 стилях — владелец выбирает.
    python3 pipeline/mk/scheme_styles.py <out_dir>
Схема 1 — цепочка «почему падает биткоин»; схема 2 — колонки ✓/✗ «куда бегут деньги».
Стили: 1 «Доска как у Боша», 2 «Маркер», 3 «Терминал», 4 «Плакат»."""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import brand_mock as B
import importlib
ep = importlib.import_module("ep_v2")
W, H = 1920, 1080
F = B.F
INK, GREY, RED, GRN, YEL = (14, 14, 16), (120, 120, 128), (225, 29, 46), (22, 150, 70), (255, 210, 31)
FONTS = "/usr/share/fonts/opentype/inter/"


def inter(size, w="Bold"): return ImageFont.truetype(FONTS + f"Inter-{w}.otf", int(size))
def mono(size): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", int(size))
def caveat(size, bold=True):
    f = ImageFont.truetype("assets/fonts/Caveat.ttf", int(size))
    try: f.set_variation_by_name("Bold" if bold else "Regular")
    except Exception: pass
    return f
def oswald(size, w="Bold"):
    f = ImageFont.truetype("assets/fonts/Oswald-VF.ttf", int(size)); f.set_variation_by_name(w); return f
def dejavu(size): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(size))


CHAIN = [("ФРС держит\nставку", "%", "lock", (60, 110, 220)),
         ("Доллар\nдорожает", "$", "dollar", (22, 150, 70)),
         ("Фонды уходят\nиз риска", "←", "moneybag", (240, 160, 40)),
         ("Биткоин\nпадает", "₿", "bear", (225, 29, 46))]
TITLE = "Почему биткоин падает, когда ФРС держит ставку"
CAPTION = "Дорогие деньги = дешёвая крипта"
COLS = [("Облигации США", True), ("Акции роста", False), ("Биткоин", False)]
ROWS = [("Платят процент без риска", [1, 0, 0]),
        ("Выигрывают от высокой ставки", [1, 0, 0]),
        ("Растут, когда ставку снижают", [0, 1, 1])]
TITLE2 = "Куда бегут деньги, когда ставка высокая"
XS = [330, 750, 1170, 1590]; NY = 500


def tsize(d, t, f):
    bb = d.multiline_textbbox((0, 0), t, font=f, spacing=6, align="center"); return bb[2] - bb[0], bb[3] - bb[1]


# ---------------------------------------------------------------- 1. Доска как у Боша
def s1_chain():
    im = B.background("РЫНКИ").convert("RGBA"); B.card(im, (90, 60, 1830, 1020), radius=40); d = ImageDraw.Draw(im)
    d.text((960, 160), TITLE, font=F(54, 900), fill=INK, anchor="mm")
    for k, (lab, sym, ic, col) in enumerate(CHAIN):
        x = XS[k]; r = 108; NY = 460
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((x - r, NY - r + 12, x + r, NY + r + 12), fill=(0, 0, 0, 45))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        d = ImageDraw.Draw(im); d.ellipse((x - r, NY - r, x + r, NY + r), fill=col)
        B.put(im, ep.icon_img(ic, 150), x, NY); d = ImageDraw.Draw(im)
        d.multiline_text((x, NY + r + 95), lab, font=F(42, 800), fill=INK, anchor="mm", align="center", spacing=4)
        if k < 3:
            x0, x1 = x + r + 22, XS[k + 1] - r - 22
            d.line((x0, NY, x1 - 18, NY), fill=INK, width=8); d.polygon([(x1, NY), (x1 - 30, NY - 18), (x1 - 30, NY + 18)], fill=INK)
    # пометка: красный круг + подпись
    NY = 460; d.ellipse((XS[1] - 138, NY - 138, XS[1] + 138, NY + 138), outline=RED, width=9)
    d.text((XS[1] + 110, NY - 165), "индекс доллара ↑", font=F(34, 800), fill=RED, anchor="lm")
    f = F(44, 800); w = d.textlength(CAPTION, font=f)
    d.rounded_rectangle((960 - w / 2 - 50, 850, 960 + w / 2 + 50, 940), 45, fill=(20, 20, 24)); d.text((960, 895), CAPTION, font=f, fill=(255, 255, 255), anchor="mm")
    return im.convert("RGB")


def s1_cols():
    im = B.background("РЫНКИ").convert("RGBA"); d = ImageDraw.Draw(im)
    d.text((960, 95), TITLE2, font=F(60, 900), fill=INK, anchor="mm")
    cx = [470, 960, 1450]; heads = [(60, 110, 220), (240, 160, 40), (225, 29, 46)]; icons = ["shield", "rocket", "coin_btc"]
    for k, ((name, act), col) in enumerate(zip(COLS, heads)):
        lift = -26 if act else 0; x0, x1 = cx[k] - 215, cx[k] + 215; y0, y1 = 235 + lift, 1010 + lift
        B.card(im, (x0, y0, x1, y1), radius=34, border=YEL if act else None); d = ImageDraw.Draw(im)
        d.ellipse((cx[k] - 62, y0 + 40, cx[k] + 62, y0 + 164), fill=col); B.put(im, ep.icon_img(icons[k], 96), cx[k], y0 + 102); d = ImageDraw.Draw(im)
        d.text((cx[k], y0 + 205), name, font=F(40, 900), fill=INK, anchor="mm")
        for j, (rl, v) in enumerate(ROWS):
            yy = y0 + 330 + j * 180
            d.multiline_text((cx[k], yy - 40), rl.replace(" без", "\nбез").replace(" от", "\nот").replace(", когда", ",\nкогда"), font=F(26, 700), fill=(80, 80, 90), anchor="mm", align="center")
            c = GRN if v[k] else RED; d.ellipse((cx[k] - 34, yy + 10, cx[k] + 34, yy + 78), fill=c)
            d.text((cx[k], yy + 44), "✓" if v[k] else "✕", font=dejavu(40), fill=(255, 255, 255), anchor="mm")
        if act:
            f = F(28, 900); t = "СЕЙЧАС СЮДА"; w = d.textlength(t, font=f)
            d.rounded_rectangle((cx[k] - w / 2 - 26, y0 - 34, cx[k] + w / 2 + 26, y0 + 22), 28, fill=YEL); d.text((cx[k], y0 - 6), t, font=f, fill=INK, anchor="mm")
    return im.convert("RGB")


# ---------------------------------------------------------------- 2. Маркер (рисованная доска)
def paper():
    im = Image.new("RGBA", (W, H), (251, 250, 245, 255)); d = ImageDraw.Draw(im)
    for x in range(0, W, 48): d.line((x, 0, x, H), fill=(226, 234, 244), width=2)
    for y in range(0, H, 48): d.line((0, y, W, y), fill=(226, 234, 244), width=2)
    return im


def wob(d, pts, col, w=7, amp=2.4, seed=0):
    rnd = random.Random(seed); out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya); n = max(2, int(L / 18)); nx, ny = -(yb - ya) / (L or 1), (xb - xa) / (L or 1)
        ph = rnd.uniform(0, 6.28)
        for i in range(n + 1):
            u = i / n; o = amp * math.sin(ph + u * 5.5) + rnd.uniform(-0.6, 0.6)
            out.append((xa + (xb - xa) * u + nx * o, ya + (yb - ya) * u + ny * o))
    d.line(out, fill=col, width=w, joint="curve")


def wob_circle(d, cx, cy, rx, ry, col, w=7, seed=1):
    rnd = random.Random(seed); pts = []; a0 = rnd.uniform(0, 6.28)
    for i in range(80):
        a = a0 + i / 72 * 2 * math.pi; k = 1 + 0.04 * math.sin(a * 2 + seed) + rnd.uniform(-0.008, 0.008)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    d.line(pts, fill=col, width=w, joint="curve")


def wob_rect(d, box, col, w=6, seed=2):
    x0, y0, x1, y1 = box
    for k, seg in enumerate([((x0 - 6, y0), (x1 + 4, y0 + 2)), ((x1, y0 - 5), (x1 - 2, y1 + 5)), ((x1 + 5, y1), (x0 - 4, y1 - 2)), ((x0, y1 + 5), (x0 + 2, y0 - 6))]):
        wob(d, list(seg), col, w, 1.6, seed + k)


def marker_hl(im, box, col=(255, 222, 60), seed=3):
    rnd = random.Random(seed); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x0, y0, x1, y1 = box
    d.polygon([(x0 + rnd.uniform(-6, 6), y0 + 4), (x1 + rnd.uniform(-6, 6), y0 - 2), (x1 + rnd.uniform(-4, 4), y1 + 2), (x0 + rnd.uniform(-4, 4), y1 - 3)], fill=col + (150,))
    im.alpha_composite(lay)


def s2_chain():
    im = paper(); d = ImageDraw.Draw(im); BL, MR, MG = (30, 60, 140), (205, 30, 40), (20, 130, 60)
    t = TITLE; f = caveat(76); w = d.textlength(t, font=f)
    marker_hl(im, (960 - w / 2 - 10, 130, 960 + w / 2 + 10, 190)); d = ImageDraw.Draw(im)
    d.text((960, 150), t, font=f, fill=(20, 20, 24), anchor="mm")
    cols = [BL, MG, (210, 120, 20), MR]
    for k, (lab, sym, ic, _) in enumerate(CHAIN):
        x = XS[k]; c = cols[k]
        wob_circle(d, x, NY, 110, 100, c, 8, seed=k + 5)
        if sym in "%$": d.text((x, NY + 4), sym, font=caveat(130), fill=c, anchor="mm")
        elif sym == "₿":
            d.text((x, NY + 2), "B", font=caveat(120), fill=c, anchor="mm"); wob(d, [(x - 6, NY - 62), (x - 6, NY - 40)], c, 7, 0.5, 91); wob(d, [(x + 10, NY - 62), (x + 10, NY - 40)], c, 7, 0.5, 92); wob(d, [(x - 6, NY + 40), (x - 6, NY + 62)], c, 7, 0.5, 93); wob(d, [(x + 10, NY + 40), (x + 10, NY + 62)], c, 7, 0.5, 94)
        else:
            wob(d, [(x + 45, NY - 40), (x - 45, NY + 30)], c, 9, 1, 95); wob(d, [(x - 10, NY + 34), (x - 47, NY + 32), (x - 40, NY - 4)], c, 9, 1, 96)
        d.multiline_text((x, NY + 190), lab, font=caveat(56), fill=(20, 20, 24), anchor="mm", align="center", spacing=0)
        if k < 3:
            x0, x1 = x + 135, XS[k + 1] - 135
            wob(d, [(x0, NY + 6), ((x0 + x1) / 2, NY - 8), (x1, NY)], (20, 20, 24), 7, 2, seed=k)
            wob(d, [(x1 - 30, NY - 22), (x1, NY), (x1 - 32, NY + 20)], (20, 20, 24), 7, 1, seed=k + 9)
    d.text((XS[1] + 90, NY - 175), "индекс доллара", font=caveat(50), fill=MR, anchor="lm"); wob(d, [(XS[1] + 400, NY - 150), (XS[1] + 400, NY - 200)], MR, 6, 0.5, 97); wob(d, [(XS[1] + 386, NY - 185), (XS[1] + 400, NY - 202), (XS[1] + 414, NY - 185)], MR, 6, 0.5, 98)
    wob(d, [(XS[1] + 85, NY - 160), (XS[1] + 40, NY - 118)], MR, 6, 1, 11)
    f = caveat(72); w = d.textlength(CAPTION, font=f)
    marker_hl(im, (960 - w / 2 - 20, 880, 960 + w / 2 + 20, 950), (140, 230, 160)); d = ImageDraw.Draw(im)
    d.text((960, 905), CAPTION, font=f, fill=(20, 20, 24), anchor="mm")
    wob(d, [(960 - w / 2 - 10, 962), (960 + w / 2 + 10, 958)], MR, 6, 2, 21)
    return im.convert("RGB")


def s2_cols():
    im = paper(); d = ImageDraw.Draw(im); MR, MG = (205, 30, 40), (20, 130, 60)
    f = caveat(80); w = d.textlength(TITLE2, font=f); marker_hl(im, (960 - w / 2 - 10, 85, 960 + w / 2 + 10, 145)); d = ImageDraw.Draw(im)
    d.text((960, 105), TITLE2, font=f, fill=(20, 20, 24), anchor="mm")
    lx, cx = 160, [920, 1260, 1600]
    for k, (name, act) in enumerate(COLS):
        d.text((cx[k], 250), name.replace(" ", "\n", 1), font=caveat(56), fill=(20, 20, 24), anchor="mm", align="center")
        if act: wob_circle(d, cx[k], 250, 170, 85, (30, 60, 140), 7, 31)
    wob(d, [(lx, 340), (1780, 344)], (20, 20, 24), 5, 1.5, 41)
    for j, (rl, v) in enumerate(ROWS):
        y = 450 + j * 170
        d.text((lx, y), rl, font=caveat(54), fill=(20, 20, 24), anchor="lm")
        for k in range(3):
            if v[k]: wob(d, [(cx[k] - 34, y), (cx[k] - 8, y + 30), (cx[k] + 40, y - 36)], MG, 11, 1, 50 + j * 3 + k)
            else:
                wob(d, [(cx[k] - 30, y - 30), (cx[k] + 30, y + 30)], MR, 10, 1, 60 + j * 3 + k); wob(d, [(cx[k] + 30, y - 30), (cx[k] - 30, y + 30)], MR, 10, 1, 70 + j * 3 + k)
        if j < 2: wob(d, [(lx, y + 85), (1780, y + 87)], (180, 180, 190), 3, 1, 80 + j)
    d.text((cx[0] + 40, 980), "сейчас деньги здесь", font=caveat(54), fill=(30, 60, 140), anchor="lm"); wob(d, [(cx[0] + 20, 975), (cx[0] - 20, 940), (cx[0] - 10, 880)], (30, 60, 140), 7, 1, 99); wob(d, [(cx[0] - 30, 905), (cx[0] - 10, 878), (cx[0] + 8, 902)], (30, 60, 140), 7, 0.5, 100)
    return im.convert("RGB")


# ---------------------------------------------------------------- 3. Терминал (тёмный, как графики TradingView)
def dark_bg():
    y = np.linspace(0, 1, H)[:, None]; top, bot = np.array([10, 14, 22]), np.array([17, 22, 33])
    a = (top + (bot - top) * y)[:, None, :].repeat(W, 1)[:, :, 0, :] if False else np.tile((top + (bot - top) * y)[:, None, :], (1, W, 1))
    im = Image.fromarray(a.astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im)
    for x in range(0, W, 80): d.line((x, 0, x, H), fill=(24, 31, 44), width=1)
    for yy in range(0, H, 80): d.line((0, yy, W, yy), fill=(24, 31, 44), width=1)
    return im


def glow(im, draw_fn, col, rad=14, strength=1.6):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    g = lay.filter(ImageFilter.GaussianBlur(rad)); a = np.asarray(g).copy(); a[..., 3] = np.clip(a[..., 3] * strength, 0, 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(a)); im.alpha_composite(lay)


NEON = {"g": (38, 230, 140), "r": (255, 72, 92), "y": (255, 214, 64), "b": (80, 160, 255)}


def s3_chain():
    im = dark_bg(); d = ImageDraw.Draw(im)
    d.text((140, 130), "СХЕМА", font=mono(30), fill=NEON["g"], anchor="lm")
    d.text((140, 190), TITLE, font=inter(56, "Black"), fill=(240, 244, 250), anchor="lm")
    tags = [("FED RATE  ■", "b"), ("DXY  ▲", "g"), ("RISK-OFF  ◄", "y"), ("BTC  ▼", "r")]
    for k, (lab, sym, ic, _) in enumerate(CHAIN):
        x = XS[k]; c = NEON[tags[k][1]]; box = (x - 178, NY - 140, x + 178, NY + 140)
        ImageDraw.Draw(im).rounded_rectangle(box, 22, fill=(18, 25, 38))
        glow(im, lambda dd: dd.rounded_rectangle(box, 22, outline=c + (255,), width=4), c)
        d = ImageDraw.Draw(im); d.text((x, NY - 90), tags[k][0], font=mono(34), fill=c, anchor="mm")
        d.multiline_text((x, NY + 15), lab, font=inter(44, "Bold"), fill=(240, 244, 250), anchor="mm", align="center", spacing=6)
        if k == 3:   # мини-график вниз
            pts = [(x - 120 + i * 12, NY + 95 + 18 * math.sin(i * 0.9) * 0.4 + i * 1.6) for i in range(21)]
            glow(im, lambda dd: dd.line(pts, fill=c + (255,), width=4, joint="curve"), c, 6)
        if k < 3:
            x0, x1 = x + 190, XS[k + 1] - 190
            glow(im, lambda dd: (dd.line((x0, NY, x1 - 16, NY), fill=(200, 210, 225, 255), width=5), dd.polygon([(x1, NY), (x1 - 24, NY - 14), (x1 - 24, NY + 14)], fill=(200, 210, 225, 255))), (200, 210, 225), 8, 0.8)
    d = ImageDraw.Draw(im); d.text((XS[1] + 210, NY + 200), "доллар сильнее → крипта слабее", font=mono(30), fill=(140, 150, 170), anchor="mm")
    f = inter(46, "ExtraBold"); w = d.textlength(CAPTION, font=f); box = (960 - w / 2 - 50, 850, 960 + w / 2 + 50, 940)
    ImageDraw.Draw(im).rounded_rectangle(box, 40, fill=(30, 26, 10))
    glow(im, lambda dd: dd.rounded_rectangle(box, 40, outline=NEON["y"] + (255,), width=4), NEON["y"], 12)
    d = ImageDraw.Draw(im); d.text((960, 895), CAPTION, font=f, fill=NEON["y"], anchor="mm")
    d.text((1780, 1040), "РЫНКИ", font=mono(26), fill=(60, 70, 90), anchor="rm")
    return im.convert("RGB")


def s3_cols():
    im = dark_bg(); d = ImageDraw.Draw(im)
    d.text((140, 110), "СРАВНЕНИЕ", font=mono(30), fill=NEON["g"], anchor="lm")
    d.text((140, 170), TITLE2, font=inter(58, "Black"), fill=(240, 244, 250), anchor="lm")
    lx, cx = 140, [980, 1320, 1660]
    for k, (name, act) in enumerate(COLS):
        box = (cx[k] - 160, 260, cx[k] + 160, 960)
        ImageDraw.Draw(im).rounded_rectangle(box, 20, fill=(22, 32, 50) if act else (16, 22, 33))
        if act: glow(im, lambda dd: dd.rounded_rectangle(box, 20, outline=NEON["b"] + (255,), width=4), NEON["b"], 14)
        d = ImageDraw.Draw(im); d.multiline_text((cx[k], 330), name.replace(" ", "\n", 1), font=inter(34, "Bold"), fill=(240, 244, 250), anchor="mm", align="center")
    for j, (rl, v) in enumerate(ROWS):
        y = 520 + j * 160; d = ImageDraw.Draw(im)
        d.line((lx, y - 80, 1820, y - 80), fill=(36, 46, 64), width=2)
        d.text((lx, y), rl, font=inter(36, "SemiBold"), fill=(200, 208, 222), anchor="lm")
        for k in range(3):
            c = NEON["g"] if v[k] else NEON["r"]; t = "✓" if v[k] else "✕"
            glow(im, lambda dd: dd.text((cx[k], y), t, font=dejavu(64), fill=c + (255,), anchor="mm"), c, 10)
    d = ImageDraw.Draw(im); d.text((cx[0], 1005), "▲ деньги здесь", font=mono(28), fill=NEON["b"], anchor="mm")
    return im.convert("RGB")


# ---------------------------------------------------------------- 4. Плакат (толстая обводка, жёсткая тень)
CREAM = (244, 239, 227)


def poster_bg():
    im = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(im)
    for y in range(20, H, 40):
        for x in range(20 + (y // 40 % 2) * 20, W, 40): d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(222, 214, 196))
    return im


def brut(d, box, fill, r=18, off=12, ow=5):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), r, fill=INK)
    d.rounded_rectangle(box, r, fill=fill, outline=INK, width=ow)


def s4_chain():
    im = poster_bg(); d = ImageDraw.Draw(im)
    f = oswald(66); t = TITLE.upper(); w = d.textlength(t, font=f)
    kw = "ПАДАЕТ"; pre = t.split(kw)[0]; xk = 960 - w / 2 + d.textlength(pre, font=f); wk = d.textlength(kw, font=f)
    d.rectangle((xk - 8, 120, xk + wk + 8, 200), fill=YEL)
    d.text((960, 160), t, font=f, fill=INK, anchor="mm")
    fills = [(143, 184, 255), (123, 211, 176), (255, 196, 92), (255, 122, 110)]
    for k, (lab, sym, ic, _) in enumerate(CHAIN):
        x = XS[k]; box = (x - 165, NY - 150, x + 165, NY + 150)
        brut(d, box, fills[k])
        d.ellipse((x - 58, NY - 128, x + 58, NY - 12), fill=(255, 255, 255), outline=INK, width=5)
        d.text((x, NY - 70), sym, font=inter(66, "Black"), fill=INK, anchor="mm")
        d.multiline_text((x, NY + 70), lab.upper(), font=oswald(40, "SemiBold"), fill=INK, anchor="mm", align="center", spacing=2)
        if k < 3:
            x0, x1 = x + 185, XS[k + 1] - 175
            d.line((x0, NY, x1 - 26, NY), fill=INK, width=12); d.polygon([(x1, NY), (x1 - 34, NY - 24), (x1 - 34, NY + 24)], fill=INK)
    # бирка-пометка
    tb = (XS[1] + 40, NY - 250, XS[1] + 380, NY - 190); brut(d, tb, (255, 255, 255), 10, 6, 4)
    d.text(((tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2), "ИНДЕКС ДОЛЛАРА РАСТЁТ", font=oswald(30, "SemiBold"), fill=RED, anchor="mm")
    f = oswald(46); w = d.textlength(CAPTION.upper(), font=f); box = (960 - w / 2 - 40, 830, 960 + w / 2 + 40, 920)
    brut(d, box, INK, 14, 10, 0); d.rounded_rectangle((box[0] + 10, box[1] + 10, box[2] + 10, box[3] + 10), 14, fill=YEL)
    d.rounded_rectangle(box, 14, fill=INK); d.text((960, 875), CAPTION.upper(), font=f, fill=YEL, anchor="mm")
    return im.convert("RGB")


def s4_cols():
    im = poster_bg(); d = ImageDraw.Draw(im)
    d.text((960, 100), TITLE2.upper(), font=oswald(68), fill=INK, anchor="mm")
    cx = [520, 960, 1400]; fills = [(143, 184, 255), (255, 196, 92), (255, 122, 110)]
    for k, ((name, act), fl) in enumerate(zip(COLS, fills)):
        lift = -24 if act else 0; box = (cx[k] - 195, 250 + lift, cx[k] + 195, 990 + lift)
        brut(d, box, (255, 255, 255), 18, 16 if act else 10)
        d.rounded_rectangle((box[0], box[1], box[2], box[1] + 120), 18, fill=fl, outline=INK, width=5)
        d.rectangle((box[0] + 5, box[1] + 100, box[2] - 5, box[1] + 115), fill=fl); d.line((box[0], box[1] + 118, box[2], box[1] + 118), fill=INK, width=5)
        d.text((cx[k], box[1] + 60), name.upper(), font=oswald(40), fill=INK, anchor="mm")
        for j, (rl, v) in enumerate(ROWS):
            y = box[1] + 230 + j * 205
            d.multiline_text((cx[k], y - 50), rl.replace(" без", "\nбез").replace(" от", "\nот").replace(", когда", ",\nкогда"), font=inter(22, "SemiBold"), fill=(70, 70, 76), anchor="mm", align="center")
            c = (123, 211, 176) if v[k] else (255, 122, 110)
            d.rounded_rectangle((cx[k] - 40, y + 6, cx[k] + 40, y + 76), 12, fill=c, outline=INK, width=4)
            d.text((cx[k], y + 41), "✓" if v[k] else "✕", font=dejavu(44), fill=INK, anchor="mm")
        if act:
            tb = (cx[k] - 120, box[1] - 40, cx[k] + 120, box[1] + 10); brut(d, tb, YEL, 10, 6, 4)
            d.text((cx[k], box[1] - 15), "СЕЙЧАС СЮДА", font=oswald(30), fill=INK, anchor="mm")
    return im.convert("RGB")


STYLES = [("Доска как у Боша", s1_chain, s1_cols), ("Маркер на бумаге", s2_chain, s2_cols),
          ("Терминал (тёмный)", s3_chain, s3_cols), ("Плакат", s4_chain, s4_cols)]


def sheet(ims, path):
    S = Image.new("RGB", (1930, 1230), (255, 255, 255)); d = ImageDraw.Draw(S)
    for k, im in enumerate(ims):
        x, y = (k % 2) * 970, (k // 2) * 620; S.paste(im.resize((960, 540), Image.LANCZOS), (x, y + 64))
        d.rounded_rectangle((x + 2, y + 6, x + 56, y + 58), 12, fill=YEL, outline=INK, width=3)
        d.text((x + 29, y + 32), str(k + 1), font=F(38, 900), fill=INK, anchor="mm")
        d.text((x + 72, y + 32), STYLES[k][0], font=F(36, 900), fill=INK, anchor="lm")
    S.save(path, quality=90)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/w_mk/markets/scheme_styles"; os.makedirs(out, exist_ok=True)
    chains, cols = [], []
    for k, (name, fc, fl) in enumerate(STYLES, 1):
        a, b = fc(), fl(); a.save(f"{out}/style{k}_chain.jpg", quality=92); b.save(f"{out}/style{k}_cols.jpg", quality=92)
        chains.append(a); cols.append(b); print("ok", k, name, flush=True)
    sheet(chains, f"{out}/styles_chain.jpg"); sheet(cols, f"{out}/styles_cols.jpg")
